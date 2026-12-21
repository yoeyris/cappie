"""Novidades: daily no site, RP, casamento e imagens de ship/tops."""
import asyncio, base64, hashlib, hmac, html, io, os, random, secrets
from urllib.parse import urlencode

import aiohttp, discord
from aiohttp import web
from discord import app_commands
from PIL import Image, ImageDraw, ImageFont

B = None  # módulo bot.py
SITE_URL = os.getenv("SITE_URL", "").rstrip("/")
SECRET = os.getenv("DISCORD_CLIENT_SECRET", "")
# SPONSORS="id_do_servidor|Nome|https://discord.gg/convite;outro_id|Nome|link"
SPONSORS = [p for p in (s.split("|") for s in os.getenv("SPONSORS", "").split(";")) if len(p) == 3]
PRICE, BONUS = 25_000, 2.5
married: dict[int, int] = {}


# ---------------------------------------------------------------- site do daily
def sign(data: str) -> str:
    return data + "." + hmac.new(SECRET.encode(), data.encode(), hashlib.sha256).hexdigest()


def read(token: str):
    data = token.rpartition(".")[0]
    return data if data and hmac.compare_digest(sign(data).encode(), token.encode()) else None


CSS = """*{box-sizing:border-box}body{margin:0;min-height:100vh;font:17px/1.6 'Nunito',sans-serif;color:#24305e;
background:#eaf5ff radial-gradient(#cfe6fb 2px,transparent 2px) 0 0/28px 28px}
nav{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:12px 5vw;background:#4a86e8;
color:#fff;font-weight:800;box-shadow:0 3px 12px #24305e33}nav a{color:#fff;text-decoration:none}
nav .in{background:#fff;color:#24305e;padding:8px 20px;border-radius:99px}
main{max-width:620px;margin:40px auto;padding:36px 24px;background:#fff;border-radius:32px;text-align:center;
box-shadow:0 10px 0 #bcdcf8;width:calc(100% - 32px)}h1{font:700 clamp(36px,8vw,56px)/1.1 'Pacifico',cursive;
color:#4a86e8;margin:0 0 16px}.cloud{font-size:96px;line-height:1.2}
button,.b{display:inline-block;border:0;border-radius:99px;padding:14px 34px;background:#24305e;color:#fff;
font:800 18px 'Nunito',sans-serif;cursor:pointer;text-decoration:none}a{color:#2456a6}
.vip{margin-top:28px;padding:18px;border-radius:20px;background:#24305e;color:#fff}.vip a{color:#bfe0ff}
small{display:block;margin-top:20px;color:#5b678f}"""


def page(body: str, user: str = ""):
    right = f"<span>Oi, {html.escape(user)}</span>" if user else '<a class="in" href="/login">Login</a>'
    return web.Response(content_type="text/html", text=f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Daily da Cappie</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;800&family=Pacifico&display=swap">
<style>{CSS}</style><nav><a href="/">☁️ Cappie</a>{right}</nav>
<main><h1>Prêmio diário</h1><div class="cloud">☁️</div>{body}
<small>Um resgate por dia, uma conta por pessoa.</small></main></html>''')


def sponsor_links():
    if not SPONSORS:
        return ""
    return f'<div class="vip"><b>Quer {BONUS}x nuvens?</b><br>Entre num servidor patrocinador:' + "".join(
        f'<br><a href="{html.escape(u)}">{html.escape(n)}</a>' for _, n, u in SPONSORS) + "</div>"


async def home(req):
    return page('<p>Entre com o Discord para pegar suas nuvens de hoje.</p>'
                '<a class="b" href="/login">Entrar com Discord</a>' + sponsor_links())


async def login(req):
    state = secrets.token_urlsafe(16)
    r = web.HTTPFound("https://discord.com/oauth2/authorize?" + urlencode({
        "client_id": B.client.application_id, "redirect_uri": SITE_URL + "/callback",
        "response_type": "code", "scope": "identify guilds", "state": state}))
    r.set_cookie("state", state, max_age=600, httponly=True, secure=True, samesite="Lax")
    return r


async def callback(req):
    code = req.query.get("code")
    if not code or not req.query.get("state") or req.query.get("state") != req.cookies.get("state"):
        raise web.HTTPFound("/")
    form = {"grant_type": "authorization_code", "code": code, "redirect_uri": SITE_URL + "/callback",
            "client_id": str(B.client.application_id), "client_secret": SECRET}
    api = "https://discord.com/api/v10"
    async with aiohttp.ClientSession() as s:
        async with s.post(api + "/oauth2/token", data=form) as r:
            token = (await r.json()).get("access_token")
        if not token:
            return page('<p>O Discord não confirmou o login.</p><a href="/login">Tentar de novo</a>')
        auth = {"Authorization": "Bearer " + token}
        async with s.get(api + "/users/@me", headers=auth) as r:
            user = await r.json()
        async with s.get(api + "/users/@me/guilds", headers=auth) as r:
            guilds = await r.json()
    if "id" not in user or not isinstance(guilds, list):
        return page('<p>Não consegui ler sua conta.</p><a href="/login">Tentar de novo</a>')
    vip = int(any(g["id"] == p[0] for g in guilds for p in SPONSORS))
    bonus = f"<p>Bônus de {BONUS}x ativo!</p>" if vip else sponsor_links()
    res = page('<form method="post" action="/claim"><button>Pegar minhas nuvens</button></form>' + bonus,
               user["username"])
    res.set_cookie("s", sign(f"{user['id']}:{B.today_br()}:{vip}"), max_age=3600,
                   httponly=True, secure=True, samesite="Lax")
    return res


async def claim(req):
    data = read(req.cookies.get("s", ""))
    if not data:
        raise web.HTTPFound("/login")
    uid, day, vip = data.split(":")
    uid, today, st = int(uid), B.today_br(), B.store
    if day != today:
        raise web.HTTPFound("/login")
    if st.off:
        return page("<p>A Cappie está desligada agora. Volte mais tarde.</p>")
    if st.daily.get(uid) == today:
        return page("<p>Você já pegou hoje. Volte amanhã!</p>")
    st.daily[uid] = today  # marca antes de qualquer await: impede resgate em dobro
    gain = random.randint(1000, 5000)
    if vip == "1":
        gain = int(gain * BONUS)
    total = await st.add_aura(uid, gain)
    await st._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) "
                   "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", f"daily:{uid}", today)
    return page(f"<p>Você ganhou <b>{B.fmt_num(gain)}</b> nuvens.</p><p>Total: {B.fmt_num(total)}</p>")


async def cmd_daily(ctx):
    if not SITE_URL or not SECRET:
        return await ctx.send("O site do daily ainda não foi configurado.")
    await ctx.send(f"☁️ Pegue suas nuvens do dia aqui: {SITE_URL}")


# ---------------------------------------------------------------- RP
RP = {"soco": ("punch", "deu um soco em", "👊"), "tapa": ("slap", "deu um tapa em", "🖐️"),
      "beijar": ("kiss", "beijou", "💋"), "abraçar": ("hug", "abraçou", "🤗"),
      "cafune": ("pat", "fez cafuné em", "💆"), "morder": ("bite", "mordeu", "😬")}


async def cmd_rp(ctx, kind, target):
    if target.id == ctx.author.id:
        return await ctx.send("Escolha outra pessoa.", ephemeral=True)
    if not await B.guard(ctx):
        return
    api, verb, emoji = RP[kind]
    async with ctx.thinking():
        e = discord.Embed(description=f"{emoji} {ctx.author.mention} {verb} {target.mention}!", color=0x7DB7F0)
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as s:
                async with s.get(f"https://nekos.best/api/v2/{api}",
                                 headers={"User-Agent": "CappieBot"}) as r:
                    e.set_image(url=(await r.json())["results"][0]["url"])
        except Exception as ex:
            print("Erro no GIF:", ex)
    await ctx.send(embed=e)


# ---------------------------------------------------------------- casamento
async def save_pair(a, b):
    for x, y in ((a, b), (b, a)):
        await B.store._exec("INSERT INTO marriages (a, b) VALUES ($1, $2) ON CONFLICT (a) DO NOTHING", x, y)


class Proposal(discord.ui.View):
    def __init__(self, a, b):
        super().__init__(timeout=120)
        self.a, self.b, self.message = a, b, None

    def close(self):
        B.busy.difference_update((self.a.id, self.b.id))
        self.stop()

    @discord.ui.button(label="Aceitar", emoji="💍", style=discord.ButtonStyle.success)
    async def yes(self, i, _):
        if i.user.id != self.b.id:
            return await i.response.send_message("Esse pedido não é para você.", ephemeral=True)
        if self.is_finished():
            return
        self.stop()
        ids, st = (self.a.id, self.b.id), B.store
        try:
            await i.response.defer()
            poor = [u for u in ids if await st.claim_aura(u) < PRICE]
            if poor or any(u in married for u in ids):
                return await i.message.edit(content="💔 Cancelado: faltam nuvens ou alguém já casou.", view=None)
            married[ids[0]], married[ids[1]] = ids[1], ids[0]
            for u in ids:
                await st.add_aura(u, -PRICE)
            await save_pair(*ids)
            await i.message.edit(content=f"💒 {self.a.mention} e {self.b.mention} se casaram!", view=None)
        finally:
            self.close()

    @discord.ui.button(label="Recusar", style=discord.ButtonStyle.danger)
    async def no(self, i, _):
        if i.user.id not in (self.a.id, self.b.id):
            return await i.response.send_message("Esse pedido não é para você.", ephemeral=True)
        await i.response.edit_message(content="💔 Pedido recusado.", view=None)
        self.close()

    async def on_timeout(self):
        self.close()
        if self.message:
            await self.message.edit(content="⏰ O pedido expirou.", view=None)


async def cmd_casar(ctx, other):
    me = ctx.author
    if other.bot or other.id == me.id:
        return await ctx.send("Escolha outra pessoa.", ephemeral=True)
    if me.id in married or other.id in married:
        return await ctx.send("Uma das pessoas já é casada.", ephemeral=True)
    if me.id in B.busy or other.id in B.busy:
        return await ctx.send("Uma das pessoas está em um desafio.", ephemeral=True)
    if min(await B.store.claim_aura(me.id), await B.store.claim_aura(other.id)) < PRICE:
        return await ctx.send(f"Cada um precisa ter {B.fmt_num(PRICE)} nuvens.", ephemeral=True)
    B.busy.update((me.id, other.id))
    view = Proposal(me, other)
    view.message = await ctx.send(
        f"💍 {other.mention}, {me.mention} quer casar com você! Cada um paga {B.fmt_num(PRICE)} nuvens.",
        view=view, ping=[other])


async def cmd_divorciar(ctx):
    other = married.pop(ctx.author.id, None)
    if other is None:
        return await ctx.send("Você não é casado(a).", ephemeral=True)
    married.pop(other, None)
    await B.store._exec("DELETE FROM marriages WHERE a=$1 OR b=$1", ctx.author.id)
    await ctx.send(f"💔 {ctx.author.mention} se divorciou de <@{other}>. As nuvens não voltam.")


# ---------------------------------------------------------------- imagens
def font(size):
    return ImageFont.load_default(size=size)


async def avatar(user, size):
    try:
        raw = await user.display_avatar.replace(size=256, static_format="png").read()
        img = Image.open(io.BytesIO(raw)).convert("RGB").resize((size, size))
    except Exception:
        img = Image.new("RGB", (size, size), "#7db7f0")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size, size), fill=255)
    return img, mask


def as_file(img, name):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    buf.seek(0)
    return discord.File(buf, name)


async def cmd_ship(ctx, a, b):
    if not await B.guard(ctx):
        return
    async with ctx.thinking():
        wed = married.get(a.id) == b.id
        pct = 100 if wed else B.stable_int("ship", *sorted([a.id, b.id]), mod=101)
        img = Image.new("RGB", (900, 360), "#d9efff")
        d = ImageDraw.Draw(img)
        for user, x in ((a, 40), (b, 620)):
            av, mask = await avatar(user, 240)
            img.paste(av, (x, 40), mask)
            d.text((x + 120, 315), user.display_name[:18], font=font(30), fill="#1d2b53", anchor="mm")
        d.text((450, 140), f"{pct}%", font=font(90), fill="#d6336c", anchor="mm")
        d.rounded_rectangle((320, 210, 580, 240), 15, fill="white")
        if pct:
            d.rounded_rectangle((320, 210, 320 + max(30, 260 * pct // 100), 240), 15, fill="#d6336c")
        if wed:
            d.text((450, 275), "casados", font=font(30), fill="#1d2b53", anchor="mm")
        file = as_file(img, "ship.png")
    kw = {"file": file, "allowed_mentions": B.NO_PINGS, "content": f"💘 {a.mention} + {b.mention}"}
    if ctx.message:
        await ctx.message.reply(mention_author=False, **kw)
    else:
        await ctx.interaction.followup.send(**kw)


class Top(discord.ui.View):
    def __init__(self, title, rows, guild):
        super().__init__(timeout=180)
        self.title, self.rows, self.guild, self.n = title, rows, guild, 0
        self.pages = max(1, (len(rows) + 4) // 5)

    async def render(self):
        img = Image.new("RGB", (800, 620), "#d9efff")
        d = ImageDraw.Draw(img)
        d.text((400, 50), self.title, font=font(44), fill="#1d2b53", anchor="mm")
        for k, (uid, value) in enumerate(self.rows[self.n * 5:self.n * 5 + 5]):
            y = 100 + k * 96
            user = self.guild and self.guild.get_member(uid) or B.client.get_user(uid)
            if not user:
                try:
                    user = await B.client.fetch_user(uid)
                except discord.HTTPException:
                    user = None
            d.rounded_rectangle((30, y, 770, y + 84), 42, fill="white")
            d.text((75, y + 42), f"#{self.n * 5 + k + 1}", font=font(30), fill="#2456a6", anchor="mm")
            if user:
                av, mask = await avatar(user, 68)
                img.paste(av, (125, y + 8), mask)
            name = user.display_name[:20] if user else str(uid)
            d.text((215, y + 42), name, font=font(30), fill="#1d2b53", anchor="lm")
            d.text((735, y + 42), value, font=font(30), fill="#2456a6", anchor="rm")
        d.text((400, 595), f"Página {self.n + 1}/{self.pages}", font=font(22), fill="#1d2b53", anchor="mm")
        return as_file(img, "top.png")

    async def turn(self, i, step):
        await i.response.defer()
        self.n = (self.n + step) % self.pages
        await i.message.edit(attachments=[await self.render()])

    @discord.ui.button(label="Anterior", emoji="⬅️")
    async def prev(self, i, _):
        await self.turn(i, -1)

    @discord.ui.button(label="Próxima", emoji="➡️")
    async def next(self, i, _):
        await self.turn(i, 1)


async def send_top(ctx, title, rows):
    if not rows:
        return await ctx.send("Ainda não tem ninguém nesse top.")
    async with ctx.thinking():
        view = Top(title, rows[:100], ctx.guild)
        file = await view.render()
    if ctx.message:
        await ctx.message.reply(file=file, view=view, mention_author=False)
    else:
        await ctx.interaction.followup.send(file=file, view=view)


async def top_nuvens(ctx):
    items = sorted(B.store.aura.items(), key=lambda t: t[1]["total"], reverse=True)
    await send_top(ctx, "Top de nuvens", [(u, B.fmt_num(a["total"])) for u, a in items])


async def top_afeto(ctx):
    await send_top(ctx, "Top de afeto", [(u, f"{s:+d}") for u, s in B.store.ranking(ctx.gid)])


# ---------------------------------------------------------------- ligação com o bot
async def start():
    st = B.store
    st.daily = {}
    if st.pool:
        await st._exec("CREATE TABLE IF NOT EXISTS marriages (a BIGINT PRIMARY KEY, b BIGINT NOT NULL)")
        for r in await st.pool.fetch("SELECT a, b FROM marriages"):
            married[r["a"]] = r["b"]
        for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE 'daily:%'"):
            st.daily[int(r["key"][6:])] = r["value"]
    if SITE_URL and SECRET:
        app = web.Application()
        app.add_routes([web.get("/", home), web.get("/login", login),
                        web.get("/callback", callback), web.post("/claim", claim)])
        runner = web.AppRunner(app)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "8080"))).start()
        print(f"SITE DO DAILY ligado na porta {os.getenv('PORT', '8080')} ({SITE_URL})", flush=True)
    else:
        print(f"SITE DO DAILY desligado. SITE_URL definida: {bool(SITE_URL)} | "
              f"DISCORD_CLIENT_SECRET definida: {bool(SECRET)}", flush=True)


def slash(name, desc, fn, needs_user):
    if needs_user:
        async def cb(i: discord.Interaction, pessoa: discord.Member):
            await fn(B.sctx(i), pessoa)
    else:
        async def cb(i: discord.Interaction):
            await fn(B.sctx(i))
    B.tree.add_command(app_commands.Command(name=name, description=desc, callback=cb))


def setup(module):
    global B
    B = module
    B.cmd_ship, B.cmd_rankaura, B.cmd_rank = cmd_ship, top_nuvens, top_afeto

    solo = {"daily": cmd_daily, "divorciar": cmd_divorciar}
    pair = {"casar": cmd_casar}
    for kind in RP:
        pair[kind] = lambda ctx, u, k=kind: cmd_rp(ctx, k, u)
    for name, fn in solo.items():
        slash(name, f"Comando {name}", fn, False)
    for name, fn in pair.items():
        slash(name, f"Comando {name}", fn, True)
    slash("topafeto", "Top de afeto da Cappie", top_afeto, False)

    original = B.handle_command

    async def handle(message):
        parts = message.content.strip().split()
        first = parts[0].lower() if parts else ""
        name = first[len(B.PREFIX):] if first.startswith(B.PREFIX) else ""
        name = {"abracar": "abraçar", "cafuné": "cafune", "beixar": "beijar"}.get(name, name)
        if name not in solo and name not in pair and name != "topafeto":
            return await original(message)
        ctx = B.Ctx(guild=message.guild, channel=message.channel, author=message.author, message=message)
        if message.guild and B.store.is_blocked(ctx.gid, ctx.author.id) and not B.is_owner(ctx.author):
            return True
        if name == "topafeto":
            await top_afeto(ctx)
        elif name in solo:
            await solo[name](ctx)
        else:
            users = B.mentioned_users(message)
            if users:
                await pair[name](ctx, users[0])
            else:
                await ctx.send(f"Use: `c!{name} @pessoa`")
        return True

    B.handle_command = handle
    hook = B.client.setup_hook

    async def setup_hook():
        await hook()  # conecta o banco primeiro
        await start()

    B.client.setup_hook = setup_hook
