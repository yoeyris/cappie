"""Novidades: daily no site, RP, casamento e imagens de ship/tops."""
import asyncio, base64, functools, hashlib, hmac, html, io, json, math, os, random, re, secrets
import unicodedata, urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlencode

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
# patrocinador fixo; o ID vem do link do ícone do servidor
MAIN_ID = "1568321888013258755"
MAIN_ICON = f"https://cdn.discordapp.com/icons/{MAIN_ID}/a_b090c1f1c38d7dce97aabbe71c64ef1d.gif?size=256"
if not any(p[0] == MAIN_ID for p in SPONSORS):
    SPONSORS.insert(0, [MAIN_ID, "nosso servidor patrocinador", "https://discord.gg/KzETrpyHBh"])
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
small{display:block;margin-top:20px;color:#5b678f}.warn{color:#d60000}
.gift{position:relative;width:130px;height:120px;margin:56px auto 30px;border-radius:8px;box-shadow:0 14px 28px #24305e55;
background:linear-gradient(90deg,transparent 54px,#d62828 54px 76px,transparent 76px),#8cc4ff}
.gift:before{content:"";position:absolute;left:-8px;right:-8px;top:-8px;height:28px;border-radius:6px;
background:linear-gradient(90deg,transparent 62px,#d62828 62px 84px,transparent 84px),#6fb0f7}
.gift:after{content:"🎀";position:absolute;left:0;right:0;top:-62px;font-size:56px}
.ad{display:flex;align-items:center;gap:16px;margin-top:24px;padding:14px;border-radius:18px;text-align:left;
text-decoration:none;color:#fff;background:linear-gradient(110deg,#171a4a,#3552c9)}.ad b{color:#d8ff4f}
.ad img,.ad i{width:72px;height:72px;border-radius:50%;flex:none;font:40px/72px sans-serif;text-align:center}"""


MENU_CSS = """.brand,.me summary{display:flex;align-items:center;gap:10px;cursor:pointer}
nav img{width:40px;height:40px;border-radius:50%;object-fit:cover;border:2px solid #fff}
.me{position:relative}summary{list-style:none}summary::-webkit-details-marker{display:none}
.menu{position:absolute;right:0;top:52px;width:220px;padding:8px;background:#fff;border-radius:16px;
box-shadow:0 8px 24px #24305e44;z-index:5}.menu a,.menu button{display:block;width:100%;text-align:left;
padding:10px 14px;border:0;border-radius:10px;background:none;color:#24305e;font:800 15px 'Nunito',sans-serif}
.menu a:hover,.menu button:hover{background:#eaf5ff}.menu button{color:#d60000}"""


def cappie_url():
    return "/cappie.jpg" if os.path.exists("cappie.jpg") else B.client.user.display_avatar.url


FX_CSS = """.sky{position:fixed;inset:0;overflow:hidden;pointer-events:none;z-index:-1}
.sky i{position:absolute;left:-160px;font-style:normal;opacity:.55;animation:drift linear infinite}
body{background-attachment:fixed}@keyframes drift{to{transform:translateX(calc(100vw + 320px))}}
.gift{animation:shake 3s ease-in-out infinite}@keyframes shake{0%,80%,100%{rotate:0deg}85%{rotate:-7deg}90%{rotate:7deg}95%{rotate:-4deg}}
.gift.open{animation:none}.gift.open:before{animation:lid .9s ease-out forwards}.gift.open:after{animation:bow .9s ease-out forwards}
@keyframes lid{to{transform:translate(-40px,-55px) rotate(-22deg)}}@keyframes bow{to{transform:translate(50px,-50px) rotate(30deg)}}
.big{font-size:44px;font-weight:800;margin:0}.theme{margin-left:auto;background:none;padding:4px 8px;font-size:22px}
.top5{width:calc(100% - 32px);max-width:620px;margin:0 auto 40px;padding:18px;background:#fff;border-radius:24px}
.top5 p{display:flex;justify-content:space-between;gap:12px;margin:6px 0}
@media(min-width:1200px){.top5{position:fixed;right:24px;top:100px;width:260px}}
html.dark body{color:#e8ecff;background:#0e1230 radial-gradient(#ffffff55 1px,transparent 1px) 0 0/46px 46px fixed}
html.dark nav{background:#1c2460}html.dark :is(main,.top5,.menu){background:#1a2050;box-shadow:none}
html.dark :is(.menu a,.menu button,a,small){color:#bfd0ff}html.dark .menu button{color:#ff8a8a}
html.dark .menu a:hover,html.dark .menu button:hover{background:#28306b}html.dark .b,html.dark main button{background:#4a86e8;color:#fff}
html.dark nav .in{color:#24305e}html.dark .warn{color:#ff8a8a}html.dark .ad{color:#fff}
html.dark .sky i{opacity:.18}html.dark .sky:after{content:"🌙";position:absolute;left:6vw;top:90px;font-size:60px}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01s!important;animation-iteration-count:1!important}.sky i{display:none}}"""

SKY = '<div class="sky">' + "".join(
    f'<i style="top:{t}vh;font-size:{z}px;animation-duration:{d}s;animation-delay:-{w}s">☁️</i>'
    for t, z, d, w in ((12, 90, 60, 5), (30, 55, 85, 40), (55, 120, 70, 25), (72, 70, 95, 70), (86, 45, 55, 15))) + "</div>"

JS = """<script>
const root=document.documentElement;
function theme(){const d=root.classList.toggle('dark');try{localStorage.t=d?'d':'l'}catch(e){}}
for(const el of document.querySelectorAll('[data-count]')){const end=+el.dataset.count,t0=performance.now();
(function step(t){const k=Math.min(1,(t-t0)/1500);el.textContent=Math.round(end*k).toLocaleString('pt-BR');
if(k<1)requestAnimationFrame(step)})(t0)}
const c=document.querySelector('[data-reset]');
if(c){const tick=()=>{const s=Math.max(0,Math.floor(c.dataset.reset-Date.now()/1000));
c.textContent=[s/3600,s/60%60,s%60].map(n=>String(Math.floor(n)).padStart(2,'0')).join(':');
if(!s)location.href='/'};tick();setInterval(tick,1000)}
// musiquinha original gerada no navegador (sem arquivo de áudio)
function jingle(ac){const t=ac.currentTime+.05;
[523,659,784,1047,880,1047,1319,1568].forEach((f,i)=>{const o=ac.createOscillator(),g=ac.createGain(),a=t+i*.16;
o.type='triangle';o.frequency.value=f;g.gain.setValueAtTime(.0001,a);g.gain.exponentialRampToValueAtTime(.2,a+.02);
g.gain.exponentialRampToValueAtTime(.0001,a+(i<7?.22:.8));o.connect(g).connect(ac.destination);o.start(a);o.stop(a+.85)})}
if(document.querySelector('.gift.open')){const ac=new (window.AudioContext||window.webkitAudioContext)();
const play=()=>ac.resume().then(()=>jingle(ac));
if(ac.state==='running')jingle(ac);else addEventListener('pointerdown',play,{once:true});
const b=document.createElement('button');b.textContent='🔊 Ouvir a musiquinha';
b.onpointerdown=e=>{e.stopPropagation();play()};document.querySelector('main').append(b)}
</script>"""


def countdown():
    now = datetime.now(timezone(timedelta(hours=-3)))
    reset = int((now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
    return f'<p>Próximo daily em <b data-reset="{reset}"></b></p>'


def yesterday():
    return str((datetime.now(timezone(timedelta(hours=-3))) - timedelta(days=1)).date())


async def top5():
    rows = ""
    best = sorted(B.store.aura.items(), key=lambda t: t[1]["total"], reverse=True)[:5]
    for k, (uid, a) in enumerate(best, 1):
        u = B.client.get_user(uid)
        if not u:
            try:
                u = await B.client.fetch_user(uid)
            except discord.HTTPException:
                pass
        rows += (f"<p><span>{k}. {html.escape(u.display_name if u else 'Alguém')}</span>"
                 f"<b>{B.fmt_num(a['total'])}</b></p>")
    return f'<aside class="top5"><b>🏆 Top 5 de nuvens</b>{rows}</aside>' if rows else ""


def doodles(color):
    """Fundo de rabiscos próprios: nuvens, corações, estrelas, carinhas e brilhos."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" fill="none" stroke="{color}" '
           'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">'
           '<path d="M24 52c-12 0-12-18 2-18 2-16 26-16 30-2 14-4 20 20 2 20z"/>'
           '<path d="M170 40c-8-14-28 0 0 20 28-20 8-34 0-20z"/><path d="M108 92l6 13 14 2-10 10 3 14-13-7-13 7 3-14-10-10 14-2z"/>'
           '<circle cx="52" cy="160" r="22"/><path d="M43 155h1M61 155h1M43 168q9 8 18 0"/>'
           '<path d="M180 140v24M168 152h24M208 100l8 8M216 100l-8 8M120 200q10-14 20 0t20 0"/>'
           '<path d="M196 202h26v22h-26zM196 211h26M209 202v22M209 202q-12-14 0 0q12-14 0 0"/></svg>')
    return f'url("data:image/svg+xml,{quote(svg)}")'


DASH_POLISH = f"""body{{font-size:14px;background:#171927 {doodles("#22253a")};animation:pan 40s linear infinite}}
@keyframes pan{{to{{background-position:240px 240px}}}}@keyframes up{{from{{opacity:0;transform:translateY(14px)}}}}
aside{{width:220px;padding:12px;position:sticky;top:0;height:100vh;overflow-y:auto;box-shadow:4px 0 20px #0006}}
.logo{{font-size:30px}}h4{{font-size:11px;letter-spacing:1px;margin:14px 8px 4px}}
aside a{{padding:6px 10px;transition:.2s}}aside a:hover{{transform:translateX(4px)}}
aside a.on{{box-shadow:inset 3px 0 #7db7f0}}
aside a .ico{{width:16px;height:16px;vertical-align:-3px;margin-right:8px}}.card>.ico{{width:30px;height:30px}}section{{padding:22px;max-width:860px;animation:up .45s ease-out}}
h1{{font:700 30px 'Pacifico',cursive;margin:4px 0 18px}}h2{{font-size:16px}}.hero{{padding:12px 18px;border-radius:14px;
background-size:200% 100%;background-image:linear-gradient(120deg,#2b3a78,#4a86e8,#6b5bd6,#2b3a78);animation:flow 9s linear infinite}}
@keyframes flow{{to{{background-position:200% 0}}}}.hero .ico{{width:36px;height:36px}}
.tiles{{grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:10px}}.tile{{padding:14px 12px;gap:6px;border-radius:14px;animation:up .5s ease-out both}}
.tile .ico{{width:32px;height:32px;transition:.25s}}.tile:hover{{box-shadow:0 8px 22px #4a86e855}}.tile:hover .ico{{transform:scale(1.25) rotate(-8deg)}}
.card{{padding:12px;transition:.2s;animation:up .5s ease-out both}}.card:hover{{transform:translateY(-2px);background:#272a42}}
.card img:not(.ico){{width:44px;height:44px}}.btn,button{{padding:7px 14px;font-size:13px;transition:.2s}}
.btn:hover,button:hover{{filter:brightness(1.15);transform:translateY(-1px)}}
@media(max-width:720px){{aside{{width:100%;height:auto;position:static}}aside h4{{display:none}}.logo{{font-size:24px}}
aside a{{display:inline-block}}}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important;transition:none!important}}}}"""


def page(body: str, user: dict = None, opened: bool = False, extra: str = "", title: str = "Prêmio diário"):
    gift_box = "" if title != "Prêmio diário" else f'<div class="gift{" open" if opened else ""}"></div>'
    right = '<a class="in" href="/login">Login</a>'
    if user:
        right = f'''<details class="me"><summary><img src="{html.escape(user["a"])}" alt="">
<span>{html.escape(user["n"])} ▾</span></summary><div class="menu"><a href="/">🎁 Prêmio diário</a>
<a href="{html.escape(SPONSORS[0][2])}" target="_blank" rel="noopener">⭐ Servidor patrocinador</a>
<a href="/login?trocar=1">🔁 Trocar de conta</a>
<form method="post" action="/logout"><button>🚪 Sair da conta</button></form></div></details>'''
    return web.Response(content_type="text/html", text=f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Daily da Cappie</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;800&family=Pacifico&display=swap">
<style>{CSS}{MENU_CSS}{FX_CSS}</style>
<script>try{{if(localStorage.t==='d'||(!localStorage.t&&matchMedia('(prefers-color-scheme: dark)').matches))document.documentElement.classList.add('dark')}}catch(e){{}}</script><nav><a class="brand" href="/"><img src="{cappie_url()}" alt="">Cappie</a><a href="/">🎁 Daily</a><a href="/loja">🛒 Lojinha</a><a href="/inicio">⚙️ Painel</a><button class="theme" onclick="theme()" aria-label="Modo noturno">🌓</button>{right}</nav>{SKY}
<main><h1>{title}</h1>{gift_box}{body}
<small>Um resgate por dia, uma conta por pessoa. No 7º dia seguido o prêmio dobra.</small></main>{extra}{JS}</html>''')


def sponsor_links():
    out = ""
    for sid, name, url in SPONSORS:
        icon = f'<img src="{MAIN_ICON}" alt="">' if sid == MAIN_ID else "<i>☁️</i>"
        out += (f'<a class="ad" href="{html.escape(url)}" target="_blank" rel="noopener">{icon}'
                f'<span><b>Clique para entrar no {html.escape(name)}</b><br>{BONUS}x de nuvens no daily!</span></a>')
    return out


API = "https://discord.com/api/v10"
MONTH = 30 * 86400


def session(req):
    data = read(req.cookies.get("s", ""))
    try:
        return json.loads(base64.urlsafe_b64decode(data)) if data else None
    except ValueError:
        return None


async def check_vip(token):
    """True/False se é membro de um patrocinador; None se o login venceu."""
    guilds = await get_guilds(token)
    if guilds is None:
        return None
    return any(g["id"] == p[0] for g in guilds for p in SPONSORS)


# (pergunta, [(resposta, reação), (resposta, reação)])
QUESTIONS = [
    ("Nuvem tem gosto de quê?", [("Algodão-doce", "Errado, mas respeito."), ("Chuva sem sal", "Gourmet demais.")]),
    ("Você dorme de meia?", [("Claro, sou civilizado", "Pezinho quentinho aprovado."), ("Nunca, sou livre", "Seus dedos pedem socorro.")]),
    ("Um pombo te encara. O que você faz?", [("Encaro de volta", "O pombo anotou seu nome."), ("Peço desculpa", "Ele vai pensar no caso.")]),
    ("Feijão vai por cima ou por baixo do arroz?", [("Por cima", "A ordem natural das coisas."), ("Por baixo", "Vou fingir que não li.")]),
    ("Quantos travesseiros é exagero?", [("Três", "Amador."), ("Não existe exagero", "Rei do conforto.")]),
    ("Se seu gato falasse, ele te elogiaria?", [("Com certeza", "Que confiança bonita."), ("Ele me processaria", "E ganharia.")]),
    ("Abacaxi na pizza?", [("Sim!", "Polêmica registrada."), ("Jamais!", "O abacaxi chorou.")]),
    ("Você lê os termos de uso?", [("Leio tudinho", "Mentir é feio."), ("Aceito no escuro", "Sinceridade paga bem.")]),
]


def question(uid):
    day = datetime.now(timezone(timedelta(hours=-3))).toordinal()
    return QUESTIONS[(uid + day) % len(QUESTIONS)]


def gains(uid):
    info = B.store.earned.get(uid)
    if not info:
        return ""
    rows = "".join(f"<br>{d[8:10]}/{d[5:7]}: <b>+{B.fmt_num(v)}</b>" for d, v in reversed(info["last"]))
    return (f"<p>💰 Ganho no site: <b>{B.fmt_num(info['total'])}</b> nuvens</p>"
            f"<details><summary>Ver últimos resgates</summary><p>{rows}</p></details>")


async def home(req):
    user = session(req)
    if not user:
        return page('<p class="warn">Você precisa entrar na sua conta do Discord antes de receber o seu prêmio!</p>'
                    '<a class="b" href="/login">Entrar com Discord</a>' + sponsor_links())
    vip = await check_vip(user["t"])
    if vip is None:
        raise web.HTTPFound("/login")
    st, uid = B.store, int(user["i"])
    body = f"<p>☁️ Você tem <b>{B.fmt_num(await st.claim_aura(uid))}</b> nuvens.</p>"
    last = st.daily.get(uid)
    days = st.streak.get(uid, 0) if last in (B.today_br(), yesterday()) else 0
    body += f"<p>🔥 Sequência: <b>{days}</b> dia(s). Faltam {7 - days % 7} para o prêmio dobrado.</p>"
    if last == B.today_br():
        body += "<p>Você já pegou hoje. Volte amanhã!</p>" + countdown()
    else:
        q, answers = question(uid)
        buttons = " ".join(f'<button name="r" value="{n}">{html.escape(a)}</button>' for n, (a, _) in enumerate(answers))
        body += (f'<form method="post" action="/claim"><p><b>{q}</b></p>{buttons}'
                 '<small>Responda qualquer uma para ganhar suas nuvens.</small></form>')
    body += gains(uid)
    body += f"<p>Bônus de {BONUS}x ativo!</p>" if vip else sponsor_links()
    return page(body, user, extra=await top5())


async def login(req):
    state = secrets.token_urlsafe(16)
    params = {"client_id": B.client.application_id, "redirect_uri": SITE_URL + "/callback",
              "response_type": "code", "scope": "identify guilds", "state": state}
    # quem já autorizou entra direto, sem a tela de confirmação
    params["prompt"] = "consent" if "trocar" in req.query else "none"
    r = web.HTTPFound("https://discord.com/oauth2/authorize?" + urlencode(params))
    r.set_cookie("state", state, max_age=600, httponly=True, secure=True, samesite="Lax")
    return r


async def callback(req):
    code = req.query.get("code")
    if not code or not req.query.get("state") or req.query.get("state") != req.cookies.get("state"):
        raise web.HTTPFound("/")
    form = {"grant_type": "authorization_code", "code": code, "redirect_uri": SITE_URL + "/callback",
            "client_id": str(B.client.application_id), "client_secret": SECRET}
    async with aiohttp.ClientSession() as s:
        async with s.post(API + "/oauth2/token", data=form) as r:
            token = (await r.json()).get("access_token")
        if not token:
            return page('<p>O Discord não confirmou o login.</p><a href="/login">Tentar de novo</a>')
        async with s.get(API + "/users/@me", headers={"Authorization": "Bearer " + token}) as r:
            u = await r.json()
    if "id" not in u:
        return page('<p>Não consegui ler sua conta.</p><a href="/login">Tentar de novo</a>')
    avatar_url = (f"https://cdn.discordapp.com/avatars/{u['id']}/{u['avatar']}.png?size=80" if u.get("avatar")
                  else "https://cdn.discordapp.com/embed/avatars/0.png")
    data = {"i": u["id"], "n": u["username"], "a": avatar_url, "t": token}
    res = web.HTTPFound("/")
    res.set_cookie("s", sign(base64.urlsafe_b64encode(json.dumps(data).encode()).decode()), max_age=MONTH,
                   httponly=True, secure=True, samesite="Lax")
    return res


async def logout(req):
    res = web.HTTPFound("/")
    res.del_cookie("s")
    return res


async def picture(req):
    return web.FileResponse("cappie.jpg")


async def claim(req):
    user = session(req)
    if not user:
        raise web.HTTPFound("/login")
    vip = await check_vip(user["t"])
    if vip is None:
        raise web.HTTPFound("/login")
    uid, today, st = int(user["i"]), B.today_br(), B.store
    if st.off:
        return page("<p>A Cappie está desligada agora. Volte mais tarde.</p>", user)
    if st.daily.get(uid) == today:
        return page("<p>Você já pegou hoje. Volte amanhã!</p>" + countdown(), user)
    days = st.streak.get(uid, 0) + 1 if st.daily.get(uid) == yesterday() else 1
    st.daily[uid], st.streak[uid] = today, days  # marca antes do próximo await: impede resgate em dobro
    gain = random.randint(1000, 5000)
    if vip:
        gain = int(gain * BONUS)
    if days % 7 == 0:
        gain *= 2
    reaction = question(uid)[1][1 if (await req.post()).get("r") == "1" else 0][1]
    total = await st.add_aura(uid, gain)
    info = st.earned.setdefault(uid, {"total": 0, "last": []})
    info["total"] += gain
    info["last"] = (info["last"] + [[today, gain]])[-7:]
    await st._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) "
                   "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", f"earned:{uid}", json.dumps(info))
    await st._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) "
                   "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", f"daily:{uid}", today)
    await st._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) "
                   "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", f"streak:{uid}", str(days))
    extra_msg = "<p>🎉 Sétimo dia seguido: prêmio dobrado!</p>" if days % 7 == 0 else ""
    return page(f'<p><i>{reaction}</i></p><p>Você ganhou:</p><p class="big">+<span data-count="{gain}">{B.fmt_num(gain)}</span> ☁️</p>{extra_msg}'
                f"<p>Total: {B.fmt_num(total)} nuvens</p><p>🔥 Sequência: {days} dia(s)</p>" + gains(uid) + countdown(),
                user, opened=True, extra=await top5())


async def cmd_daily(ctx):
    if not SITE_URL or not SECRET:
        return await ctx.send("O site do daily ainda não foi configurado.")
    now = datetime.now(timezone(timedelta(hours=-3)))
    reset = int((now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
    got = B.store.daily.get(ctx.author.id) == B.today_br()
    status = ("Você já pegou a de hoje. A próxima libera" if got
              else "Sua recompensa está esperando! Se pegar agora, a próxima libera")
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Resgatar Recompensa Diária", emoji="🎁", url=SITE_URL))
    await ctx.send(f"☁️ **|** Resgate a sua **Recompensa Diária de Nuvens**! {status} em <t:{reset}:f> (<t:{reset}:R>).\n"
                   "📜 **| Não se esqueça:** é proibido vender ou trocar nuvens por coisas com valor real "
                   "e usar várias contas para pegar o daily.", view=view)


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
    if await add_love(ctx.author.id, target.id, kind):
        e.set_footer(text="💞 O casal ganhou pontos de afinidade!")
    await ctx.send(embed=e)
    await bump(ctx.author.id, "rp")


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
            love[tuple(sorted(ids))] = 0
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
    key = tuple(sorted((ctx.author.id, other)))
    love.pop(key, None)
    await B.store._exec("DELETE FROM bot_state WHERE key=$1", f"love:{key[0]}:{key[1]}")
    await B.store._exec("DELETE FROM marriages WHERE a=$1 OR b=$1", ctx.author.id)
    await ctx.send(f"💔 {ctx.author.mention} se divorciou de <@{other}>. As nuvens não voltam.")


# ---------------------------------------------------------------- imagens
FONT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "DejaVuSans-Bold.ttf")
FONT_URL = "https://cdn.jsdelivr.net/npm/dejavu-fonts-ttf@2.37.3/ttf/DejaVuSans-Bold.ttf"


@functools.lru_cache(maxsize=None)
def font(size):
    for path in (FONT_FILE, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    try:
        urllib.request.urlretrieve(FONT_URL, FONT_FILE)
        return ImageFont.truetype(FONT_FILE, size)
    except Exception as e:
        print("Sem fonte com acentos:", e)
        return ImageFont.load_default(size=size)


def clean(text, fallback="Usuário"):
    """Converte letras estilizadas (𝓛, Ｌ) em normais e tira o que a fonte não desenha."""
    f = font(30)
    missing = bytes(f.getmask("\U0010ffff"))
    text = unicodedata.normalize("NFKC", text).replace("・", "•")
    out = "".join(c for c in text if c.isspace() or (c.isprintable() and bytes(f.getmask(c)) not in (missing, b"")))
    return " ".join(out.split()) or fallback


icons: dict = {}


async def icon(emoji, size):
    """Emoji colorido (Twemoji) para colar na imagem; None se não baixar."""
    code = "-".join(f"{ord(c):x}" for c in emoji if ord(c) != 0xFE0F or "\u200d" in emoji)
    if code not in icons:
        try:
            url = f"https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/72x72/{code}.png"
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=6)) as h:
                async with h.get(url) as r:
                    r.raise_for_status()
                    icons[code] = Image.open(io.BytesIO(await r.read())).convert("RGBA")
        except Exception as e:
            print("Erro no ícone:", e)
            return None
    return icons[code].resize((size, size))


async def stamp(img, emoji, x, y, size):
    pic = await icon(emoji, size)
    if pic:
        img.paste(pic, (x, y), pic)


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


def heart(d, x, y, r, color):
    """Coração em curva única, sem emendas."""
    k, pts = r / 8, []
    for n in range(120):
        t = n * math.tau / 120
        px = 16 * math.sin(t) ** 3
        py = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x + px * k, y - r + (12 - py) * k))
    d.polygon(pts, fill=color)


async def cmd_ship(ctx, a, b):
    if not await B.guard(ctx):
        return
    async with ctx.thinking():
        wed = married.get(a.id) == b.id
        bribe = bribes.get(tuple(sorted((a.id, b.id))))
        pct = (100 if wed else bribe[0] if bribe and bribe[1] > datetime.now().timestamp()
               else max(B.stable_int(seed, *sorted([a.id, b.id]), mod=101) for seed in ("ship", "ship2")))
        img = Image.new("RGB", (900, 420), "#ffc2dd")
        d = ImageDraw.Draw(img)
        for row in range(8):
            for col in range(16):
                heart(d, col * 62 + (row % 2) * 31, row * 58, 7, "#ffadd0")
        d.rounded_rectangle((25, 60, 875, 370), 40, fill="#f78fbd", outline="white", width=6)
        heart(d, 450, 100, 62, "#e63970")
        for user, x in ((a, 60), (b, 600)):
            d.ellipse((x - 8, 82, x + 248, 338), fill="white")
            av, mask = await avatar(user, 240)
            img.paste(av, (x, 90), mask)
        for x, y, r in ((330, 280, 16), (570, 285, 16), (60, 40, 14), (840, 40, 14), (450, 30, 10)):
            heart(d, x, y, r, "#e63970")
        d.rounded_rectangle((180, 345, 720, 405), 30, fill="#3b1f30", outline="white", width=5)
        if pct:
            d.rounded_rectangle((186, 351, 186 + max(48, 528 * pct // 100), 399), 24, fill="#ff2d75")
        d.text((450, 375), f"{pct}%", font=font(38), fill="white", anchor="mm")
        file = as_file(img, "ship.png")
    mix = a.name[:(len(a.name) + 1) // 2] + b.name[len(b.name) // 2:]
    phrase = ("Já são casados, amor garantido!" if wed else "Isso aí já é quase casamento!" if pct >= 80
              else "Tem química no ar..." if pct >= 50 else "Vai precisar de um empurrãozinho." if pct >= 25
              else "Melhor ficar só na amizade.")
    text = (f"💞 **Hmmm, será que temos um novo casal aqui?** 💞\n`{a.name}` + `{b.name}` = ✨ `{mix}` ✨\n💗 {phrase}")
    kw = {"file": file, "content": text, "allowed_mentions": B.NO_PINGS}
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
            d.rounded_rectangle((30, y, 770, y + 84), 42, fill="white")
            d.text((75, y + 42), f"#{self.n * 5 + k + 1}", font=font(30), fill="#2456a6", anchor="mm")
            names, x = [], 125
            for one in (uid if isinstance(uid, tuple) else (uid,)):
                user = self.guild and self.guild.get_member(one) or B.client.get_user(one)
                if not user:
                    try:
                        user = await B.client.fetch_user(one)
                    except discord.HTTPException:
                        pass
                if user:
                    av, mask = await avatar(user, 68)
                    img.paste(av, (x, y + 8), mask)
                    x += 50
                names.append(clean(user.display_name)[:12 if isinstance(uid, tuple) else 20] if user else str(one))
            d.text((x + 40, y + 42), " & ".join(names), font=font(28), fill="#1d2b53", anchor="lm")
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


love: dict[tuple, int] = {}
love_today: dict = {}
LOVE = {"beijar": 15, "abraçar": 10, "cafune": 10, "morder": 5}


async def add_love(a, b, kind):
    if married.get(a) != b or kind not in LOVE:
        return 0
    key = tuple(sorted((a, b)))
    day, got = love_today.get(key, (B.today_br(), 0))
    got = got if day == B.today_br() else 0
    gain = min(LOVE[kind], 100 - got)
    if gain:
        love_today[key] = (B.today_br(), got + gain)
        love[key] = love.get(key, 0) + gain
        await B.store._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) ON CONFLICT (key) "
                            "DO UPDATE SET value = EXCLUDED.value", f"love:{key[0]}:{key[1]}", str(love[key]))
    return gain


async def cmd_marriage(ctx):
    other = married.get(ctx.author.id)
    if other is None:
        return await ctx.send("Você ainda não é casado(a). Use `/marry`.", ephemeral=True)
    pts = love.get(tuple(sorted((ctx.author.id, other))), 0)
    e = discord.Embed(title="💒 Casamento", color=0xFF5C9D, description=(
        f"{ctx.author.mention} 💞 <@{other}>\n\n**Afinidade:** {pts} pontos\n**Nível:** {pts // 100 + 1}\n"
        "Beijos, abraços, cafunés e mordidas dão pontos (até 100 por dia)."))
    await ctx.send(embed=e)


async def top_couples(ctx):
    rows = sorted(love.items(), key=lambda t: t[1], reverse=True)
    await send_top(ctx, "Top de casais", [(k, f"{v} pts") for k, v in rows])


async def cmd_block(ctx, user, value: bool):
    if not await B.require_owner(ctx):
        return
    if user.bot or B.is_owner(user):
        return await ctx.send("Não dá para bloquear essa conta.", ephemeral=True)
    await B.store.set_blocked(ctx.gid, user.id, value)
    await ctx.send(f"{user.mention} foi {'bloqueado' if value else 'desbloqueado'}.")


async def cmd_resetdaily(ctx, user):
    if not await B.require_owner(ctx):
        return
    st, uid = B.store, user.id
    if st.daily.get(uid) != B.today_br():
        return await ctx.send(f"{user.mention} já pode pegar o daily de hoje.", ephemeral=True)
    # volta para "ontem" e desconta o dia, para não perder nem duplicar a sequência
    st.daily[uid], st.streak[uid] = yesterday(), max(0, st.streak.get(uid, 1) - 1)
    for key, value in ((f"daily:{uid}", st.daily[uid]), (f"streak:{uid}", str(st.streak[uid]))):
        await st._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) "
                       "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value", key, value)
    await ctx.send(f"🔄 O daily de {user.mention} foi resetado.")


# ---------------------------------------------------------------- moderação
PERMS = {"mute": "moderate_members", "unmute": "moderate_members", "ban": "ban_members"}


async def moderate(ctx, action, member, minutes=10, reason="sem motivo"):
    async def no(text):
        await ctx.send(text, ephemeral=True)
    if not ctx.guild:
        return await no("Só funciona em servidor.")
    perm = PERMS[action]
    if not getattr(ctx.author.guild_permissions, perm):
        return await no("Você não tem permissão para isso.")
    if not getattr(ctx.guild.me.guild_permissions, perm):
        return await no("Eu não tenho essa permissão no servidor.")
    if member.id in (ctx.author.id, ctx.guild.me.id, ctx.guild.owner_id):
        return await no("Não dá para fazer isso com essa pessoa.")
    if ctx.author.id != ctx.guild.owner_id and member.top_role >= ctx.author.top_role:
        return await no("Essa pessoa tem cargo igual ou maior que o seu.")
    why = f"{ctx.author}: {reason}"[:500]
    try:
        if action == "ban":
            await member.ban(reason=why, delete_message_seconds=0)
            done = "foi banido(a) 🔨"
        elif action == "mute":
            minutes = max(1, min(minutes, 40320))
            await member.timeout(timedelta(minutes=minutes), reason=why)
            done = f"foi mutado(a) por {minutes} min 🔇"
        else:
            await member.timeout(None, reason=why)
            done = "foi desmutado(a) 🔊"
    except discord.HTTPException:
        return await no("Não consegui. Meu cargo precisa estar acima do cargo dessa pessoa.")
    await ctx.send(f"{member.mention} {done}\nMotivo: {reason}", allowed_mentions=B.NO_PINGS)
    await post(ctx.guild, "log_ch", f"🔨 {member} {done} por {ctx.author}. Motivo: {reason}")


def mod_slash():
    async def mute(i: discord.Interaction, pessoa: discord.Member, minutos: int = 10, motivo: str = "sem motivo"):
        await moderate(B.sctx(i), "mute", pessoa, minutos, motivo)

    async def unmute(i: discord.Interaction, pessoa: discord.Member):
        await moderate(B.sctx(i), "unmute", pessoa)

    async def ban(i: discord.Interaction, pessoa: discord.Member, motivo: str = "sem motivo"):
        await moderate(B.sctx(i), "ban", pessoa, reason=motivo)

    for fn in (mute, unmute, ban):
        B.tree.add_command(app_commands.Command(name=fn.__name__, description=f"Moderação: {fn.__name__}",
                                                callback=fn))


async def mod_prefix(ctx, action, args):
    found = re.fullmatch(r"<@!?(\d+)>|(\d{15,20})", args[0]) if args else None
    if not found or not ctx.guild:
        return await ctx.send(f"Use: `c!{action} @pessoa`" + (" `minutos motivo`" if action == "mute" else ""))
    try:
        member = await ctx.guild.fetch_member(int(found[1] or found[2]))
    except discord.HTTPException:
        return await ctx.send("Não achei essa pessoa no servidor.")
    rest, minutes = args[1:], 10
    if action == "mute" and rest and rest[0].isdigit():
        minutes, rest = int(rest[0]), rest[1:]
    await moderate(ctx, action, member, minutes, " ".join(rest) or "sem motivo")


# ---------------------------------------------------------------- loja, presentes, conquistas, sorteios
SHOP = {"estrela": ("⭐", "Estrelinha", 5000), "gato": ("🐱", "Pessoa dos gatos", 8000),
        "flor": ("🌸", "Florzinha", 10000), "lua": ("🌙", "Dono da madrugada", 15000),
        "fogo": ("🔥", "Lenda do chat", 30000), "coroa": ("👑", "Realeza das nuvens", 75000),
        "diamante": ("💎", "Podre de rico", 200000), "arco": ("🌈", "Dono do céu", 500000),
        "trevo": ("🍀", "Sortudo nato", 12000), "fantasma": ("👻", "Assombração", 18000),
        "cogumelo": ("🍄", "Cogumelo mágico", 25000), "raposa": ("🦊", "Raposa esperta", 45000),
        "raio": ("⚡", "Elétrico", 60000), "dragao": ("🐉", "Dragão das nuvens", 350000)}
SHOP.update({"pizza": ("🍕", "Devorador de pizza", 7000), "sapo": ("🐸", "Sapinho", 9000), "pinguim": ("🐧", "Pinguim elegante", 14000), "game": ("🎮", "Gamer", 20000), "musica": ("🎵", "Maestro", 28000), "alien": ("👽", "De outro planeta", 40000), "unicornio": ("🦄", "Unicórnio", 65000), "tubarao": ("🦈", "Tubarão das apostas", 90000), "foguete": ("🚀", "Rumo ao infinito", 150000), "trofeu": ("🏆", "Campeão supremo", 750000)})
GIFTS = {"flowers": ("💐", "flores", 1000, 20), "chocolate": ("🍫", "chocolate", 2500, 60),
         "teddy": ("🧸", "um ursinho", 5000, 130), "ring": ("💍", "um anel", 15000, 450)}
# (emoji, nome, o que mede, meta)
ACH = [("🌱", "Primeiro passo", "best", 1), ("🔥", "Três seguidos", "best", 3), ("📅", "Semana perfeita", "best", 7),
       ("🏅", "Mês inteiro", "best", 30), ("🪙", "Poupador", "money", 25000), ("💰", "Cofre cheio", "money", 100000),
       ("🏦", "Banco ambulante", "money", 500000), ("💒", "Sim, aceito", "wed", 1), ("💞", "Casal fofo", "love", 100),
       ("💖", "Grude", "love", 500), ("👩‍❤️‍👨", "Almas gêmeas", "love", 2000), ("🎀", "Mimo", "gifts", 1),
       ("🎁", "Coração generoso", "gifts", 10), ("🤗", "Carinhoso", "rp", 10), ("🫂", "Fábrica de abraços", "rp", 100),
       ("🛒", "Primeira compra", "items", 1), ("🛍️", "Colecionador", "items", 4), ("🏆", "Tem tudo", "items", len(SHOP)),
       ("🍀", "Sortudo", "wins", 1), ("🎰", "Pé quente", "wins", 5)]


async def keep(kind, uid, data):
    await B.store._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) ON CONFLICT (key) "
                        "DO UPDATE SET value = EXCLUDED.value", f"{kind}:{uid}", json.dumps(data))


def inventory(uid):
    return B.store.inv.setdefault(uid, {"items": [], "on": None})


async def bump(uid, field, n=1):
    st = B.store.stats.setdefault(uid, {})
    st[field] = st.get(field, 0) + n
    await keep("stats", uid, st)


async def progress(uid):
    other = married.get(uid)
    return {**{k: v for k, v in B.store.stats.get(uid, {}).items() if k != "ach"},
            "best": B.store.streak.get(uid, 0), "money": await B.store.claim_aura(uid), "wed": int(other is not None),
            "love": love.get(tuple(sorted((uid, other))), 0) if other else 0, "items": len(inventory(uid)["items"])}


async def achievements(uid):
    st = B.store.stats.setdefault(uid, {})
    now = await progress(uid)
    have = set(st.get("ach", []))
    new = {n for _, n, key, goal in ACH if now.get(key, st.get(key, 0)) >= goal} - have
    if new:
        st["ach"] = sorted(have | new)
        await keep("stats", uid, st)
    return have | new


def title_of(uid):
    item = SHOP.get(inventory(uid)["on"])
    return f"{item[0]} {item[1]}" if item else "sem título"


async def cmd_achievements(ctx):
    have = await achievements(ctx.author.id)
    goals = {"best": "dias seguidos", "money": "nuvens guardadas", "wed": "casamento", "love": "pontos de casal",
             "gifts": "presentes", "rp": "ações de RP", "items": "itens", "wins": "sorteios ganhos"}
    text = "\n".join(f"{e if n in have else '🔒'} **{n}**: {g} {goals[k]}" for e, n, k, g in ACH)
    await ctx.send(embed=discord.Embed(title=f"Conquistas ({len(have)}/{len(ACH)})", color=0x7DB7F0,
                                       description=f"Título: {title_of(ctx.author.id)}\n\n{text}"))


async def cmd_shop(ctx):
    if not SITE_URL:
        return await ctx.send("O site ainda não foi configurado.")
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Abrir a Lojinha de Nuvens", emoji="🛒", url=SITE_URL + "/loja"))
    await ctx.send("☁️ Gaste suas nuvens em emblemas e títulos!", view=view)


async def cmd_gift(ctx, item: str = ""):
    other = married.get(ctx.author.id)
    if other is None:
        return await ctx.send("Presentes são para casais. Use `/marry` primeiro.", ephemeral=True)
    if item not in GIFTS:
        return await ctx.send("Escolha: " + ", ".join(f"`{k}` ({B.fmt_num(v[2])})" for k, v in GIFTS.items()))
    emoji, name, price, pts = GIFTS[item]
    uid = ctx.author.id
    if uid in B.busy or await B.store.claim_aura(uid) < price:
        return await ctx.send("Faltam nuvens ou você está em um desafio.", ephemeral=True)
    await B.store.add_aura(uid, -price)
    key = tuple(sorted((uid, other)))
    love[key] = love.get(key, 0) + pts
    await B.store._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) ON CONFLICT (key) "
                        "DO UPDATE SET value = EXCLUDED.value", f"love:{key[0]}:{key[1]}", str(love[key]))
    await bump(uid, "gifts")
    await ctx.send(f"{emoji} {ctx.author.mention} deu {name} para <@{other}>! **+{pts}** pontos de afinidade.")


ABOUT = {"estrela": "Para quem está começando a brilhar.", "gato": "Miau. Não precisa explicar.",
         "flor": "Delicado e cheiroso.", "lua": "Para quem nunca dorme.", "fogo": "Você não sai do chat.",
         "coroa": "Ajoelhem-se.", "diamante": "Ostentação pura.", "arco": "O título mais raro da Cappie.",
         "trevo": "A sorte te persegue.", "fantasma": "Buu!", "cogumelo": "Cresce 1-up.",
         "raposa": "Sempre um passo à frente.", "raio": "Rápido demais.", "dragao": "Cuidado com o fogo."}

ABOUT.update({"pizza": "Sempre cabe mais uma fatia.", "sapo": "Ribbit.", "pinguim": "De terno o ano inteiro.", "game": "Só mais uma partida.", "musica": "Vive de fone.", "alien": "Não é daqui.", "unicornio": "Raro e brilhante.", "tubarao": "Cheiro de nuvem na água.", "foguete": "Decolou.", "trofeu": "O topo de tudo."})

async def shop_page(req, note=""):
    user = session(req)
    if not user:
        return page('<p class="warn">Faça login para usar a lojinha.</p><a class="b" href="/login">Entrar</a>',
                    title="Lojinha de nuvens")
    uid = int(user["i"])
    inv, money = inventory(uid), await B.store.claim_aura(uid)
    cards = ""
    for key, (emoji, name, price) in SHOP.items():
        owned, using = key in inv["items"], inv["on"] == key
        label = "✔ Em uso" if using else "Usar" if owned else f"Comprar · {B.fmt_num(price)}"
        info = ABOUT[key] + ("" if owned or money >= price else f"<br>Faltam {B.fmt_num(price - money)}")
        cards += tile(emoji, name, info, f'<form method="post" action="/loja"><button name="item" value="{key}">'
                      f'{label}</button></form>', "on" if using else "")
    gifts = "".join(tile(e, n.capitalize(), f"+{pts} pontos de afinidade<br>{B.fmt_num(price)} nuvens<br>"
                         f"<code>c!gift {k}</code>") for k, (e, n, price, pts) in GIFTS.items())
    return dash(user, "/loja", "Lojinha de nuvens",
                hero("2601", f"Você tem <b>{B.fmt_num(money)} nuvens</b>. Compre uma insígnia e ela fica sua para sempre; "
                     "ela aparece com medalha, cor e brilho no seu perfil.")
                + (f"<p><b>{note}</b></p>" if note else "")
                + f'<h2>Insígnias</h2><div class="tiles">{cards}</div>'
                + f'<h2>Presentes de casal (comprados no Discord)</h2><div class="tiles">{gifts}</div>')


async def buy(req):
    user = session(req)
    key = (await req.post()).get("item")
    if not user or key not in SHOP or B.store.off:
        raise web.HTTPFound("/loja")
    uid, inv, note = int(user["i"]), inventory(int(user["i"])), "Título equipado!"
    if key not in inv["items"]:
        if uid in B.busy or await B.store.claim_aura(uid) < SHOP[key][2]:
            return await shop_page(req, "Faltam nuvens (ou você está em um desafio).")
        if key not in inv["items"]:  # sem await até marcar: evita cobrar duas vezes
            inv["items"].append(key)
            await B.store.add_aura(uid, -SHOP[key][2])
            note = "Compra feita!"
    inv["on"] = key
    await keep("inv", uid, inv)
    return await shop_page(req, note)


class Giveaway(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.people = set()

    @discord.ui.button(label="Participar", emoji="🎉", style=discord.ButtonStyle.success)
    async def join(self, i, _):
        self.people.add(i.user.id)
        await i.response.send_message(f"Você está no sorteio! ({len(self.people)} participando)", ephemeral=True)


async def cmd_giveaway(ctx, prize: int, minutes: int):
    me, free = ctx.author, B.is_owner(ctx.author)
    if not ctx.guild or not (free or me.guild_permissions.manage_guild):
        return await ctx.send("Só a administração pode criar sorteios.", ephemeral=True)
    if not (0 < prize <= 1_000_000 and 0 < minutes <= 1440):
        return await ctx.send("Prêmio de 1 a 1.000.000 e duração de 1 a 1440 minutos.", ephemeral=True)
    if not free and await B.store.claim_aura(me.id) < prize:
        return await ctx.send("O prêmio sai do seu saldo, e faltam nuvens.", ephemeral=True)
    view = Giveaway()
    end = int(datetime.now().timestamp()) + minutes * 60
    msg = await ctx.channel.send(f"🎉 **SORTEIO** de ☁️ **{B.fmt_num(prize)}** nuvens! Termina <t:{end}:R>.", view=view)
    await ctx.send("Sorteio criado!", ephemeral=True)

    async def draw():
        await asyncio.sleep(minutes * 60)
        view.stop()
        people = list(view.people - {me.id})
        if not people or (not free and await B.store.claim_aura(me.id) < prize):
            return await msg.edit(content="Sorteio cancelado: sem participantes ou sem saldo.", view=None)
        winner = random.choice(people)
        if not free:
            await B.store.add_aura(me.id, -prize)
        await B.store.add_aura(winner, prize)
        await bump(winner, "wins")
        await msg.edit(content=f"🎉 <@{winner}> ganhou ☁️ **{B.fmt_num(prize)}** nuvens!", view=None)

    view.task = asyncio.create_task(draw())


def extra_slash():
    async def gift(i: discord.Interaction, item: str):
        await cmd_gift(B.sctx(i), item)

    async def giveaway(i: discord.Interaction, premio: int, minutos: int):
        await cmd_giveaway(B.sctx(i), premio, minutos)

    gift = app_commands.choices(item=[app_commands.Choice(name=f"{v[0]} {v[1]} ({v[2]} nuvens)", value=k)
                                      for k, v in GIFTS.items()])(gift)
    for name, fn in (("gift", gift), ("giveaway", giveaway)):
        B.tree.add_command(app_commands.Command(name=name, description=name, callback=fn))


# ---------------------------------------------------------------- painel
guild_cache: dict = {}
no_invites: set[int] = set()
INVITE = re.compile(r"(discord\.gg|discord(app)?\.com/invite)/\w+", re.I)
MENU = (("PAINEL", (("/inicio", "1f3e0", "Início"), ("/painel", "2699", "Seus servidores"))),
        ("NUVENS", (("/", "1f381", "Recompensa diária"), ("/loja", "1f6d2", "Lojinha"), ("/ranking", "1f3c6", "Ranking"))),
        ("PERSONALIZAÇÃO", (("/bugigangas", "1f6cd", "Bugigangas"), ("/estilo", "1f5bc", "Meu perfil"),
                             ("/conquistas", "1f3c5", "Insígnias"), ("/oraculo", "1f52e", "Oráculo do ship"))),
        ("AJUDA", (("/comandos", "1f4d6", "Comandos"),)))


def png(emoji, size=40):
    """Ícone PNG (Twemoji) a partir do emoji ou do código."""
    code = emoji if emoji.isascii() else "-".join(
        f"{ord(c):x}" for c in emoji if ord(c) != 0xFE0F or "\u200d" in emoji)
    return (f'<img class="ico" width="{size}" height="{size}" alt="" '
            f'src="https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/72x72/{code}.png">')


def tile(emoji, title, text, extra="", cls=""):
    return f'<div class="tile {cls}">{png(emoji, 48)}<b>{title}</b><small>{text}</small>{extra}</div>'


def hero(emoji, text):
    return f'<div class="hero">{png(emoji, 56)}<p>{text}</p></div>'


DASH_CSS = """*{box-sizing:border-box}body{margin:0;display:flex;min-height:100vh;background:#181a2b;color:#e8ecff;
font:16px/1.5 'Nunito',sans-serif}aside{width:260px;flex:none;background:#11121f;padding:16px;display:flex;flex-direction:column}
.logo{font:700 40px 'Pacifico',cursive;color:#7db7f0;text-align:center}h4{color:#7db7f0;margin:18px 8px 4px}
aside a{display:block;padding:9px 12px;border-radius:10px;color:#b8bdd6;text-decoration:none;font-weight:800}
aside a:hover,aside a.on{background:#222442;color:#7db7f0}.who{margin-top:auto;display:flex;gap:10px;align-items:center}
img{width:56px;height:56px;border-radius:14px;object-fit:cover}.who img{width:36px;height:36px;border-radius:50%}
section{flex:1;padding:28px;max-width:980px;margin:0 auto}h1{color:#7db7f0;text-align:center}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}
.card{display:flex;align-items:center;gap:14px;background:#202236;border-radius:14px;padding:16px}
.card div{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.card small{display:block;color:#9aa0bd}
.btn,button{background:#4a86e8;color:#fff;border:0;border-radius:10px;padding:10px 18px;font:800 15px 'Nunito',sans-serif;
text-decoration:none;cursor:pointer}select{padding:9px;border-radius:10px;background:#181a2b;color:#fff}
.ico{width:auto;height:auto;border-radius:0;object-fit:contain;flex:none}aside a .ico{vertical-align:-5px;margin-right:10px}
.hero{display:flex;gap:18px;align-items:center;padding:20px 24px;margin-bottom:22px;border-radius:20px;
background:linear-gradient(120deg,#2b3a78,#4a86e8)}.hero p{margin:0}h2{margin:28px 0 12px;font-size:20px}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:14px}
.tile{display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center;padding:20px;border-radius:18px;
background:#202236;border:1px solid #2e3152;transition:.15s;color:inherit;text-decoration:none}
.tile:hover{transform:translateY(-3px);border-color:#4a86e8}.tile small{color:#9aa0bd;flex:1}.tile form{margin:0}
.tile.off{opacity:.55;filter:grayscale(1)}.tile.on{border-color:#ffd45c}.bar{width:100%;height:8px;border-radius:9px;background:#11121f}
.bar i{display:block;height:100%;border-radius:9px;background:#7db7f0}
@media(max-width:720px){body{display:block}aside{width:100%}section{padding:16px}}"""


def dash(user, active, title, content, menu=None):
    menu = "".join(f"<h4>{h}</h4>" + "".join(
        f'<a class="{"on" if url == active else ""}" href="{url}">{png(icon, 20)}{name}</a>' for url, icon, name in links)
        for h, links in (menu or MENU))
    return web.Response(content_type="text/html", text=f'''<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} · Cappie</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;800&family=Pacifico&display=swap">
<style>{DASH_CSS}{DASH_POLISH}</style><aside><div class="logo">Cappie</div>{menu}<div class="who"><img src="{html.escape(user["a"])}" alt="">
<b>{html.escape(user["n"])}</b></div><form method="post" action="/logout"><button>Sair</button></form></aside>
<section><h1>{html.escape(title)}</h1>{content}</section></html>''')


async def get_guilds(token):
    """Servidores do usuário, com cache de 1 minuto. None se o login venceu."""
    hit = guild_cache.get(token)
    if hit and hit[0] > asyncio.get_running_loop().time():
        return hit[1]
    async with aiohttp.ClientSession() as s:
        async with s.get(API + "/users/@me/guilds", headers={"Authorization": "Bearer " + token}) as r:
            if r.status == 401:
                return None
            guilds = await r.json()
    if not isinstance(guilds, list):
        raise web.HTTPServiceUnavailable(text="O Discord pediu um tempinho. Recarregue a página.")
    guild_cache[token] = (asyncio.get_running_loop().time() + 60, guilds)
    return guilds


async def logged(req):
    user = session(req)
    guilds = await get_guilds(user["t"]) if user else None
    if guilds is None:
        raise web.HTTPFound("/login")
    return user, guilds


def role_of(g):
    perms = int(g.get("permissions", 0))
    return "Dono" if g.get("owner") else "Administrador" if perms & 8 else "Gerenciador" if perms & 32 else None


async def servers(req):
    user, guilds = await logged(req)
    cards = ""
    for g in sorted(guilds, key=lambda g: B.client.get_guild(int(g["id"])) is None):
        role = role_of(g)
        if not role:
            continue
        icon = (f"https://cdn.discordapp.com/icons/{g['id']}/{g['icon']}.png?size=96" if g.get("icon")
                else "https://cdn.discordapp.com/embed/avatars/0.png")
        if B.client.get_guild(int(g["id"])):
            link = f'<a class="btn" href="/painel/{g["id"]}">Configurar</a>'
        else:
            url = "https://discord.com/oauth2/authorize?" + urlencode({
                "client_id": B.client.application_id, "scope": "bot applications.commands",
                "permissions": 1099511753796, "guild_id": g["id"]})
            link = f'<a class="btn" href="{html.escape(url)}" target="_blank">Adicionar</a>'
        cards += (f'<div class="card"><img src="{icon}" alt=""><div><b>{html.escape(g["name"])}</b>'
                  f"<small>{role}</small></div>{link}</div>")
    return dash(user, "/painel", "Escolha um Servidor",
                f'<div class="grid">{cards or "Você não administra nenhum servidor."}</div>')


SECTIONS = {"geral": ("2699", "Geral"), "entrada": ("1f44b", "Entrada e saída"), "autorole": ("1f3ad", "Autorole"),
            "moderacao": ("1f6e1", "Moderação"), "registro": ("1f4dc", "Registro de eventos"),
            "comandos": ("2728", "Comandos personalizados"), "armadilha": ("1faa4", "Canal de armadilha")}
EVENTS = {"ban": "alguém for banido", "unban": "alguém for desbanido", "delete": "uma mensagem for apagada",
          "edit": "uma mensagem for editada", "join": "alguém entrar", "leave": "alguém sair"}
DESC = {"comandos": "Crie comandos para avisos importantes ou piadas internas. Exemplo: c!regras.",
        "registro": "Acompanhe o que acontece no servidor. Sem canal próprio, o evento vai para o canal padrão.",
        "armadilha": "Contas hackeadas costumam mandar spam em todos os canais. Quem escrever no canal de armadilha "
                     "é punido na hora. A equipe (Gerenciar mensagens) não é afetada. Avise no próprio canal para "
                     "ninguém escrever ali."}
last_test: dict[int, float] = {}
SAVE_BAR = """<style>.savebar{position:fixed;left:50%;bottom:-90px;translate:-50% 0;display:flex;gap:10px;align-items:center;
background:#11121f;border:1px solid #4a86e8;border-radius:14px;padding:10px 16px;box-shadow:0 10px 30px #000a;
transition:bottom .3s;white-space:nowrap;z-index:9}.savebar.show{bottom:18px}.savebar .ghost{background:#2e3152}
textarea,input[type=number]{width:100%;background:#11121f;color:#e8ecff;border:1px solid #2e3152;border-radius:10px;padding:10px;font:inherit}
.box{background:#202236;border:1px solid #2e3152;border-radius:14px;padding:16px;margin-bottom:14px}
.box>b{display:block}.box small{display:block;color:#9aa0bd;margin-bottom:8px}.box select{width:100%}
.preview{margin:10px 0;padding:10px 12px;border-left:3px solid #4a86e8;background:#2b2d31;border-radius:6px;white-space:pre-wrap;
overflow-wrap:anywhere}#f{padding-bottom:80px}.row{display:flex;justify-content:space-between;align-items:center;gap:12px}
input.sw{appearance:none;width:46px;height:26px;border-radius:99px;background:#3a3d5c;position:relative;cursor:pointer;flex:none}
input.sw:before{content:"";position:absolute;width:20px;height:20px;top:3px;left:3px;border-radius:50%;background:#fff;transition:.2s}
input.sw:checked{background:#4a86e8}input.sw:checked:before{left:23px}input[name=cmd]{width:100%;background:#11121f;color:#e8ecff;
border:1px solid #2e3152;border-radius:10px;padding:10px}.red{background:#c0394b}.green{background:#2e8b57}
.empty{text-align:center;color:#9aa0bd}</style>
<script>const f=document.getElementById('f'),bar=document.querySelector('.savebar');let dirty=f.dataset.dirty==='1';
const show=v=>{dirty=v;bar.classList.toggle('show',v)};show(dirty);
const prev=()=>document.querySelectorAll('[data-prev]').forEach(p=>{const t=f.elements[p.dataset.prev].value;
p.textContent=t.replaceAll('{user}','@você').replaceAll('{server}',f.dataset.server).replaceAll('{count}',f.dataset.count)||'(sem mensagem)'});
f.addEventListener('input',()=>{show(true);prev()});f.addEventListener('reset',()=>setTimeout(()=>{show(false);prev()}));
f.addEventListener('submit',()=>dirty=false);addEventListener('beforeunload',e=>{if(dirty)e.preventDefault()});prev()</script>"""


def box(title, about, control):
    return f'<div class="box"><b>{title}</b><small>{about}</small>{control}</div>'


def fields(guild, section, v):
    def select(name, items):
        opts = "".join(f'<option value="{x.id}" {"selected" if str(v.get(name)) == str(x.id) else ""}>'
                       f'{html.escape(x.name)}</option>' for x in items)
        return f'<select name="{name}"><option value="0">Desligado</option>{opts}</select>'

    def area(name, hint):
        return f'<textarea name="{name}" maxlength="1000" rows="5" placeholder="{hint}">{html.escape(v.get(name, ""))}</textarea>'

    def number(name, top):
        return f'<input type="number" name="{name}" min="0" max="{top}" value="{int(v.get(name) or 0)}">'

    if section == "geral":
        opts = "".join(f'<option {"selected" if m == v.get("mode") else ""}>{m}</option>' for m in B.MODES)
        return box("Personalidade", "Como a Cappie conversa neste servidor.", f'<select name="mode">{opts}</select>')
    if section == "entrada":
        out = ""
        for ch, text, title in (("welcome_ch", "welcome", "Boas-vindas"), ("leave_ch", "leave", "Despedida")):
            out += box(title, "Use {user}, {server} e {count}.", select(ch, guild.text_channels) + "<br><br>"
                       + area(text, "Escreva a mensagem") + f'<div class="preview" data-prev="{text}"></div>'
                       f'<button name="test" value="{text}">📨 Enviar teste</button>')
        return out
    if section == "autorole":
        return box("Cargo automático", "Dado a quem entra. Cargos com poder de moderação não aparecem.",
                   select("role", [r for r in guild.roles if safe_role(r)]))
    if section == "moderacao":
        checked = "checked" if v.get("invites") else ""
        return (box("Bloqueador de convites", "Apaga convites de quem não pode gerenciar mensagens.",
                    f'<label><input type="checkbox" name="invites" value="1" {checked}> Ativado</label>')
                + box("Palavras proibidas", "Separe por vírgula. A mensagem com a palavra é apagada.",
                      area("words", "palavra1, palavra2"))
                + box("Mute automático", "A cada quantos avisos a pessoa é mutada? 0 desliga.", number("warn_limit", 20))
                + box("Duração do mute automático", "Em minutos.", number("warn_minutes", 40320)))
    def switch(name, label, default=False):
        return (f'<label class="row"><b>{label}</b><input class="sw" type="checkbox" name="{name}" value="1" '
                f'{"checked" if v.get(name, default) else ""}></label>')

    if section == "comandos":
        cmds = v.get("cmds", {})
        rows = "".join(box(f"c!{html.escape(n)}", html.escape(r[:150]), f'<button name="delete" value="{html.escape(n)}" '
                           'class="red">Excluir</button>') for n, r in cmds.items())
        empty = (f'<div class="box empty">{png("1f63f", 90)}<p>Mais vazio que céu sem nuvem.</p></div>')
        new = box("Criar comando", "Nome sem espaços (letras, números, - ou _) e a resposta da Cappie.",
                  '<input name="cmd" maxlength="20" placeholder="regras"><br><br>' + area("answer", "Resposta")
                  + '<br><br><button class="green">Criar comando</button>')
        return new + f"<p>{len(cmds)}/30 comandos</p>" + (rows or empty)
    if section == "armadilha":
        actions = "".join(f'<option value="{k}" {"selected" if v.get("trap_action") == k else ""}>{n}</option>'
                          for k, n in (("kick", "Expulsar e apagar mensagens"), ("ban", "Banir e apagar mensagens"),
                                       ("mute", "Mutar por 1 dia")))
        return (box("Ativar", "Liga a armadilha.", switch("trap_on", "Canal de armadilha ativado"))
                + box("Canal", "Use um canal criado só para isso.", select("trap_ch", guild.text_channels))
                + box("Ação", "O que acontece com quem cair.", f'<select name="trap_action">{actions}</select>')
                + box("Dias de mensagens para apagar", "De 0 a 7 (expulsar e banir).", number("trap_days", 7))
                + box("Motivo da punição", "Aparece no registro de auditoria.", area("trap_reason", "Caiu na armadilha")))
    out = box("Canal padrão", "Recebe punições, avisos e limpezas.", select("log_ch", guild.text_channels))
    for key, label in EVENTS.items():
        out += (f'<div class="box">{switch("ev_" + key, "Avisar quando " + label, key == "delete")}<br>'
                f'{select("evch_" + key, guild.text_channels)}</div>')
    return out


async def server(req):
    user, guilds = await logged(req)
    g = next((g for g in guilds if g["id"] == req.match_info["gid"] and role_of(g)), None)
    guild = g and B.client.get_guild(int(g["id"]))
    if not guild:
        raise web.HTTPForbidden(text="Você não pode configurar esse servidor.")
    gid, section, note, dirty = guild.id, req.match_info.get("sec", "geral"), "", 0
    bad = ""
    if section not in SECTIONS:
        raise web.HTTPNotFound()
    values = {**cfg.get(gid, {}), "mode": B.store.get_mode(gid), "invites": gid in no_invites}
    if req.method == "POST":
        form = await req.post()
        new = {}
        for name in ("welcome_ch", "leave_ch", "log_ch", "role", "warn_limit", "warn_minutes"):
            if name in form:
                new[name] = int(form[name]) if form[name].isdigit() else 0
        for name in ("welcome", "leave", "words"):
            if name in form:
                new[name] = form[name].replace("\r", "")[:1000]
        for name in ("welcome_ch", "leave_ch", "log_ch"):
            if new.get(name) and not any(c.id == new[name] for c in guild.text_channels):
                new[name] = 0
        if new.get("role") and not safe_role(guild.get_role(new["role"])):
            new["role"] = 0
        channels = {c.id for c in guild.text_channels}
        if section == "registro":
            for key in EVENTS:
                chosen = form.get("evch_" + key, "")
                new["ev_" + key] = "ev_" + key in form
                new["evch_" + key] = int(chosen) if chosen.isdigit() and int(chosen) in channels else 0
        if section == "armadilha":
            chosen, days = form.get("trap_ch", ""), form.get("trap_days", "")
            new.update(trap_on="trap_on" in form, trap_reason=form.get("trap_reason", "")[:300],
                       trap_ch=int(chosen) if chosen.isdigit() and int(chosen) in channels else 0,
                       trap_days=min(int(days), 7) if days.isdigit() else 0,
                       trap_action=form.get("trap_action") if form.get("trap_action") in ("kick", "ban", "mute") else "kick")
        if section == "comandos":
            cmds = dict(values.get("cmds", {}))
            cmds.pop(form.get("delete", ""), None)
            name, answer = form.get("cmd", "").strip().lower(), form.get("answer", "").strip()[:1500]
            reserved = {*EN, *EN.values(), *BASIC, *PERMS, "gift", "giveaway", "topafeto",
                        *getattr(B, "PREFIX_COMMANDS", ())}
            if name and "delete" not in form:
                if not re.fullmatch(r"[\w-]{1,20}", name) or name in reserved or not answer or len(cmds) >= 30:
                    bad = "⚠️ Nome inválido ou já usado, resposta vazia ou limite de 30. "
                else:
                    cmds[name] = answer
            new["cmds"] = cmds
        values.update(new, mode=form.get("mode", values["mode"]), invites=form.get("invites") == "1")
        test = form.get("test")
        if test in ("welcome", "leave"):
            dirty = 1
            channel = guild.get_channel(values.get(test + "_ch") or 0)
            now = asyncio.get_running_loop().time()
            if not channel or not values.get(test):
                note = "⚠️ Escolha o canal e escreva a mensagem."
            elif now - last_test.get(gid, -10) < 10:
                note = "⏳ Espere 10 segundos entre os testes."
            else:
                last_test[gid] = now
                text = (values[test].replace("{user}", f"<@{user['i']}>").replace("{server}", guild.name)
                        .replace("{count}", str(guild.member_count)))
                try:
                    await channel.send(text[:2000], allowed_mentions=B.NO_PINGS)
                    note = f"📨 Teste enviado em #{html.escape(channel.name)}. Falta salvar."
                except discord.HTTPException:
                    note = "⚠️ Não consigo falar nesse canal."
        else:
            if section == "geral" and values["mode"] in B.MODES:
                await B.store.set_mode(gid, values["mode"])
            if section == "moderacao":
                (no_invites.add if values["invites"] else no_invites.discard)(gid)
                await keep("invites", gid, int(values["invites"]))
            cfg[gid] = {**cfg.get(gid, {}), **new}
            await keep("cfg", gid, cfg[gid])
            note = bad or "✅ Salvo!"
    menu = ((html.escape(guild.name[:24]), tuple((f"/painel/{gid}/{k}", i, n) for k, (i, n) in SECTIONS.items())),
            ("VOLTAR", (("/painel", "2b05", "Seus servidores"),)))
    warn = ("<p>⚠️ Para funcionar, ligue o Server Members Intent e crie a variável MEMBERS_INTENT=1.</p>"
            if not MEMBERS and section in ("entrada", "autorole") else "")
    return dash(user, f"/painel/{gid}/{section}", SECTIONS[section][1],
                f'<p>{DESC.get(section, "")}</p><p><b>{note}</b></p>{warn}<form method="post" id="f" data-dirty="{dirty}" '
                f'data-server="{html.escape(guild.name)}" data-count="{guild.member_count}">'
                f'{fields(guild, section, values)}<div class="savebar"><span>Há alterações não salvas</span>'
                f'<button type="reset" class="ghost">Redefinir</button><button>Salvar</button></div></form>{SAVE_BAR}', menu)


async def achievements_page(req):
    user, _ = await logged(req)
    uid = int(user["i"])
    have, now = await achievements(uid), await progress(uid)
    goals = {"best": "dias seguidos no daily", "money": "nuvens guardadas", "wed": "casamento (/marry)",
             "love": "pontos de afinidade", "gifts": "presentes dados", "rp": "ações de RP", "items": "títulos comprados",
             "wins": "sorteios ganhos"}
    cards = ""
    for e, n, key, goal in ACH:
        value = goal if n in have else min(now.get(key, 0), goal)
        cards += tile(e, n, f"{B.fmt_num(goal)} {goals[key]}<br>{B.fmt_num(value)}/{B.fmt_num(goal)}",
                      f'<div class="bar"><i style="width:{100 * value // goal}%"></i></div>',
                      "on" if n in have else "off")
    return dash(user, "/conquistas", "Insígnias",
                hero("1f3c5", f"Você liberou <b>{len(have)} de {len(ACH)}</b>. Elas são salvas sozinhas e não se "
                     "perdem, mesmo que você gaste as nuvens.") + f'<div class="tiles">{cards}</div>')


async def overview(req):
    user, _ = await logged(req)
    uid = int(user["i"])
    now, have = await progress(uid), await achievements(uid)
    links = (("/", "1f381", "Recompensa diária", "Pegue de 1.000 a 5.000 nuvens por dia."),
             ("/loja", "1f6d2", "Lojinha", "Troque nuvens por títulos."),
             ("/painel", "2699", "Servidores", "Ajuste a Cappie no seu servidor."),
             ("/comandos", "1f4d6", "Comandos", "Veja o que cada um faz."))
    stats = (tile("2601", B.fmt_num(now["money"]), "nuvens") + tile("1f525", str(now["best"]), "dias de sequência")
             + tile("1f3c5", f"{len(have)}/{len(ACH)}", "conquistas") + tile("1f49e", str(now["love"]), "afinidade"))
    cards = "".join(f'<a class="tile" href="{u}">{png(i, 48)}<b>{n}</b><small>{d}</small></a>' for u, i, n, d in links)
    return dash(user, "/inicio", "Início", hero("1f44b", f"Oi, <b>{html.escape(user['n'])}</b>! Título atual: "
                f"<b>{title_of(uid)}</b>.") + f'<div class="tiles">{stats}</div><h2>Atalhos</h2><div class="tiles">{cards}</div>')


async def ranking(req):
    user, _ = await logged(req)
    best = sorted(B.store.aura.items(), key=lambda t: t[1]["total"], reverse=True)[:10]
    rows = ""
    for k, (uid, a) in enumerate(best):
        u = B.client.get_user(uid)
        if not u:
            try:
                u = await B.client.fetch_user(uid)
            except discord.HTTPException:
                pass
        medal = png(("1f947", "1f948", "1f949")[k], 36) if k < 3 else f"<b>#{k + 1}</b>"
        rows += (f'<div class="card">{medal}<div><b>{html.escape(u.display_name if u else "Alguém")}</b>'
                 f"<small>{B.fmt_num(a['total'])} nuvens</small></div></div><br>")
    return dash(user, "/ranking", "Ranking de nuvens", hero("1f3c6", "As 10 pessoas com mais nuvens guardadas.") + rows)


HELP_PAGE = (
    ("Básico", (("1f3d3", "ping", "Mostra se a bot está rápida."), ("1f5bc", "avatar", "Mostra a foto de alguém."),
                ("1f464", "userinfo", "Dados de uma pessoa."), ("1f3f0", "serverinfo", "Dados do servidor."),
                ("1f4ca", "poll", "Cria uma enquete."), ("1f9f9", "clear", "Apaga até 100 mensagens."),
                ("26a0", "warn", "Dá um aviso."), ("1f4cb", "warnings", "Lista os avisos."))),
    ("Nuvens", (("2601", "daily", "Abre a recompensa diária."), ("1f4b0", "clouds", "Mostra seu saldo."),
                ("1f91d", "give", "Dá nuvens para alguém."), ("1f3c6", "topclouds", "Ranking em imagem."),
                ("1f6d2", "shop", "Abre a lojinha."), ("1f389", "giveaway", "Sorteia nuvens (administração)."))),
    ("Casal", (("1f48d", "marry", "Pede em casamento (25.000 cada)."), ("1f492", "marriage", "Mostra o casal."),
               ("1f381", "gift", "Presenteia seu par."), ("1f498", "ship", "Calcula o amor entre duas pessoas."),
               ("1f494", "divorce", "Termina o casamento."))),
    ("Interação", (("1f917", "hug", "Abraça."), ("1f48b", "kiss", "Beija."), ("1f486", "pat", "Faz cafuné."),
                   ("1f44a", "punch", "Dá um soco."), ("1f62c", "bite", "Morde."))),
    ("Moderação", (("1f507", "mute", "Silencia por um tempo."), ("1f50a", "unmute", "Tira o silêncio."),
                   ("1f528", "ban", "Bane do servidor."))))


async def commands_page(req):
    user, _ = await logged(req)
    body = "".join(f'<h2>{name}</h2><div class="tiles">' + "".join(tile(i, f"/{c}", d) for i, c, d in items) + "</div>"
                   for name, items in HELP_PAGE)
    return dash(user, "/comandos", "Comandos", hero("1f4d6", "Use com <b>/</b> ou com <b>c!</b> na frente.") + body)


async def cmd_dashboard(ctx):
    if not SITE_URL:
        return await ctx.send("O site ainda não foi configurado.")
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Abrir o Painel", emoji="⚙️", url=SITE_URL + "/inicio"))
    await ctx.send("Configure a Cappie pelo site:", view=view)


# ---------------------------------------------------------------- básico
cfg: dict[int, dict] = {}
MEMBERS = os.getenv("MEMBERS_INTENT") == "1"
DANGER = ("administrator", "manage_guild", "manage_roles", "manage_channels", "manage_messages", "manage_webhooks",
          "kick_members", "ban_members", "moderate_members", "mention_everyone")
BASIC = ("ping", "avatar", "userinfo", "serverinfo", "poll", "clear", "warn", "warnings")


def safe_role(role):
    return (role and not role.is_default() and not role.managed and role < role.guild.me.top_role
            and not any(getattr(role.permissions, p) for p in DANGER))


async def post(guild, key, text):
    channel = guild.get_channel(cfg.get(guild.id, {}).get(key) or 0)
    if channel and text:
        try:
            await channel.send(text[:2000], allowed_mentions=discord.AllowedMentions(
                users=True, roles=False, everyone=False))
        except discord.HTTPException:
            pass


def fill(text, user, guild):
    return (text or "").replace("{user}", user.mention).replace("{server}", guild.name).replace(
        "{count}", str(guild.member_count))


async def log(guild, key, text):
    conf = cfg.get(guild.id, {})
    if not conf.get("ev_" + key, key == "delete"):
        return
    channel = guild.get_channel(conf.get("evch_" + key) or conf.get("log_ch") or 0)
    if channel and channel.permissions_for(guild.me).send_messages:
        try:
            await channel.send(text[:2000], allowed_mentions=B.NO_PINGS)
        except discord.HTTPException:
            pass


async def member_banned(guild, user):
    await log(guild, "ban", f"🔨 {user} foi banido(a).")


async def member_unbanned(guild, user):
    await log(guild, "unban", f"🕊️ {user} foi desbanido(a).")


async def edited(before, after):
    if before.guild and not before.author.bot and before.content != after.content:
        await log(before.guild, "edit", f"✏️ {before.author} editou em {before.channel.mention}:\n"
                  f"> {before.content[:700]}\n**Depois:**\n> {after.content[:700]}")


async def trap(message):
    """Pune quem escreve no canal de armadilha. True se caiu."""
    guild, author = message.guild, message.author
    conf = cfg.get(guild.id, {}) if guild else {}
    if (not conf.get("trap_on") or message.channel.id != conf.get("trap_ch") or author.bot
            or not isinstance(author, discord.Member) or author.id == guild.owner_id
            or message.channel.permissions_for(author).manage_messages):
        return False
    reason = conf.get("trap_reason") or "Caiu na armadilha"
    action, seconds = conf.get("trap_action", "kick"), conf.get("trap_days", 1) * 86400
    try:
        if action == "mute":
            await author.timeout(timedelta(days=1), reason=reason)
            await message.delete()
        elif action == "ban":
            await author.ban(reason=reason, delete_message_seconds=seconds)
        elif seconds:  # expulsar apagando mensagens = banir e desbanir
            await author.ban(reason=reason, delete_message_seconds=seconds)
            await guild.unban(author, reason="Expulsão pela armadilha")
        else:
            await author.kick(reason=reason)
        await post(guild, "log_ch", f"🪤 {author} caiu na armadilha ({action}).")
    except discord.HTTPException:
        await post(guild, "log_ch", f"⚠️ {author} caiu na armadilha, mas não consegui punir. Confira meu cargo.")
    return True


async def member_join(member):
    conf = cfg.get(member.guild.id, {})
    role = member.guild.get_role(conf.get("role") or 0)
    if safe_role(role) and not member.bot:
        try:
            await member.add_roles(role, reason="Autorole")
        except discord.HTTPException:
            pass
    await log(member.guild, "join", f"📥 {member} entrou.")
    await post(member.guild, "welcome_ch", fill(conf.get("welcome"), member, member.guild))


async def member_leave(payload):
    guild = B.client.get_guild(payload.guild_id)
    if guild:
        await log(guild, "leave", f"📤 {payload.user} saiu.")
        await post(guild, "leave_ch", fill(cfg.get(guild.id, {}).get("leave"), payload.user, guild))


async def basic(ctx, name, member=None, text="", number=0):
    guild, who = ctx.guild, member or ctx.author
    async def no(msg):
        await ctx.send(msg, ephemeral=True)
    if name == "ping":
        return await ctx.send(f"🏓 Pong! {round(B.client.latency * 1000)} ms")
    if name == "avatar":
        return await ctx.send(embed=discord.Embed(title=who.display_name).set_image(url=who.display_avatar.url))
    if not guild:
        return await no("Só funciona em servidor.")
    if name in ("userinfo", "serverinfo"):
        if name == "userinfo":
            e = discord.Embed(title=str(who), color=0x7DB7F0).set_thumbnail(url=who.display_avatar.url)
            e.add_field(name="ID", value=who.id)
            e.add_field(name="Conta criada", value=f"<t:{int(who.created_at.timestamp())}:D>")
            if getattr(who, "joined_at", None):
                e.add_field(name="Entrou aqui", value=f"<t:{int(who.joined_at.timestamp())}:D>")
        else:
            e = discord.Embed(title=guild.name, color=0x7DB7F0)
            e.add_field(name="Membros", value=guild.member_count)
            e.add_field(name="Canais", value=len(guild.channels))
            e.add_field(name="Cargos", value=len(guild.roles))
            e.add_field(name="Criado em", value=f"<t:{int(guild.created_at.timestamp())}:D>")
        return await ctx.send(embed=e)
    if name == "poll":
        if not text:
            return await no("Escreva a pergunta: `c!poll vai ter evento?`")
        msg = await ctx.channel.send(f"📊 **{text[:1800]}**\n— {ctx.author.display_name}",
                                     allowed_mentions=B.NO_PINGS)
        for emoji in ("👍", "👎"):
            await msg.add_reaction(emoji)
        return await no("Enquete criada!")
    if name == "clear":
        if not ctx.channel.permissions_for(ctx.author).manage_messages:
            return await no("Você precisa de Gerenciar mensagens.")
        if not 1 <= number <= 100:
            return await no("Escolha de 1 a 100.")
        try:
            gone = await ctx.channel.purge(limit=number)
        except discord.HTTPException:
            return await no("Não consegui. Preciso de Gerenciar mensagens.")
        await post(guild, "log_ch", f"🧹 {ctx.author} apagou {len(gone)} mensagens em {ctx.channel.mention}.")
        return await ctx.channel.send(f"🧹 {len(gone)} mensagens apagadas.", delete_after=5)
    if not ctx.author.guild_permissions.moderate_members:
        return await no("Você precisa de Castigar membros.")
    if not member:
        return await no("Marque a pessoa.")
    key = f"warns:{guild.id}:{who.id}"
    old = await B.store.pool.fetchval("SELECT value FROM bot_state WHERE key=$1", key) if B.store.pool else None
    warns = json.loads(old) if old else []
    if name == "warn":
        warns = (warns + [f"{B.today_br()} · {ctx.author}: {text or 'sem motivo'}"[:200]])[-20:]
        await B.store._exec("INSERT INTO bot_state (key, value) VALUES ($1, $2) ON CONFLICT (key) "
                            "DO UPDATE SET value = EXCLUDED.value", key, json.dumps(warns))
        msg = f"⚠️ {who.mention} recebeu um aviso ({len(warns)}). Motivo: {text or 'sem motivo'}"
        limit = cfg.get(guild.id, {}).get("warn_limit", 0)
        if limit and len(warns) % limit == 0 and who.top_role < guild.me.top_role:
            minutes = cfg[guild.id].get("warn_minutes") or 10
            try:
                await who.timeout(timedelta(minutes=min(minutes, 40320)), reason="Limite de avisos")
                msg += f"\n🔇 Mute automático de {minutes} min."
            except discord.HTTPException:
                pass
        await post(guild, "log_ch", msg)
        return await ctx.send(msg)
    await no("\n".join(warns)[-1900:] or "Nenhum aviso.")


def basic_slash():
    async def ping(i: discord.Interaction):
        await basic(B.sctx(i), "ping")

    async def avatar(i: discord.Interaction, pessoa: discord.Member = None):
        await basic(B.sctx(i), "avatar", pessoa)

    async def userinfo(i: discord.Interaction, pessoa: discord.Member = None):
        await basic(B.sctx(i), "userinfo", pessoa)

    async def serverinfo(i: discord.Interaction):
        await basic(B.sctx(i), "serverinfo")

    async def poll(i: discord.Interaction, pergunta: str):
        await basic(B.sctx(i), "poll", text=pergunta)

    async def clear(i: discord.Interaction, quantidade: int):
        await i.response.defer(ephemeral=True)
        await basic(B.sctx(i), "clear", number=quantidade)

    async def warn(i: discord.Interaction, pessoa: discord.Member, motivo: str = ""):
        await basic(B.sctx(i), "warn", pessoa, motivo)

    async def warnings(i: discord.Interaction, pessoa: discord.Member):
        await basic(B.sctx(i), "warnings", pessoa)

    for fn in (ping, avatar, userinfo, serverinfo, poll, clear, warn, warnings):
        B.tree.add_command(app_commands.Command(name=fn.__name__, description=fn.__name__, callback=fn))


async def basic_prefix(ctx, name, args):
    member, found = None, re.fullmatch(r"<@!?(\d+)>|(\d{15,20})", args[0]) if args else None
    if found and ctx.guild:
        try:
            member, args = await ctx.guild.fetch_member(int(found[1] or found[2])), args[1:]
        except discord.HTTPException:
            return await ctx.send("Não achei essa pessoa.")
    number = int(args[0]) if args and args[0].isdigit() and len(args[0]) < 5 else 0
    await basic(ctx, name, member, " ".join(args), number)


# ---------------------------------------------------------------- perfil em imagem
THEMES = {None: ("#9fd0ff", "#4a86e8"), "estrela": ("#ffe9a8", "#e0a100"), "gato": ("#ffd9b0", "#e07b39"),
          "flor": ("#ffd0e4", "#e0558f"), "lua": ("#3b3f7a", "#14163a"), "fogo": ("#ffb08a", "#d63a1f"),
          "coroa": ("#d9c2ff", "#7a45d1"), "diamante": ("#c5f6ff", "#1f9fb8"), "arco": ("#ffc2dd", "#6a8cff"),
          "trevo": ("#c9f7b5", "#2f9e44"), "fantasma": ("#e5dbff", "#5f4b8b"), "cogumelo": ("#ffc9c9", "#c92a2a"),
          "raposa": ("#ffd8a8", "#d9480f"), "raio": ("#fff3a3", "#c99700"), "dragao": ("#b2f2bb", "#0b7a5c")}

THEMES.update({"pizza": ("#ffe8a1", "#d9480f"), "sapo": ("#d3f9d8", "#2b8a3e"), "pinguim": ("#d0ebff", "#1c3d5a"), "game": ("#d0bfff", "#5f3dc4"), "musica": ("#c5f6fa", "#0b7285"), "alien": ("#b2f2bb", "#364fc7"), "unicornio": ("#ffdeeb", "#ae3ec9"), "tubarao": ("#a5d8ff", "#1864ab"), "foguete": ("#ffc9c9", "#862e9c"), "trofeu": ("#fff3bf", "#b07800")})

async def render_profile(user, gid, inv):
    uid = user.id
    now, have = await progress(uid), await achievements(uid)
    top, bottom = THEMES.get(inv["on"], THEMES[None])
    mask = Image.linear_gradient("L").resize((900, 630))
    img = Image.composite(Image.new("RGB", (900, 630), bottom), Image.new("RGB", (900, 630), top), mask)
    bg = inv.get("bg")
    if bg == "sorteio":
        mine = [k for k in owned(uid) if DECO[k][0] == "bg"]
        bg = random.choice(mine) if mine else None
    if bg in DECO:
        img = background(bg)
    d = ImageDraw.Draw(img)
    look = DECO.get(inv.get("look"))
    fill, ink = (look[3], look[4]) if look else ("white", "#1d2b53")
    badge = SHOP.get(inv["on"])
    light, dark = THEMES.get(inv["on"], THEMES[None])
    frame = DECO.get(inv.get("frame"))
    if frame:
        draw_frame(d, inv["frame"], frame[3], frame[4])
    else:
        d.ellipse((42, 42, 238, 238), fill=dark if badge else "white")
    av, round_mask = await avatar(user, 180)
    img.paste(av, (50, 50), round_mask)
    d.text((270, 90), clean(user.display_name)[:18], font=font(46), fill="white", anchor="lm",
           stroke_width=3, stroke_fill="#1d2b53")
    # insígnia: placa com raridade + medalha no avatar + brilhos
    title = badge[1] if badge else "Sem insígnia"
    price = badge[2] if badge else 0
    rarity = ("Lendária" if price >= 200000 else "Épica" if price >= 45000 else "Rara" if price >= 15000
              else "Comum" if price else "Visite a lojinha")
    d.rounded_rectangle((265, 130, 700, 214), 42, fill=dark, outline=light, width=5)
    d.text((355, 157), title, font=font(28), fill="white", anchor="lm", stroke_width=2, stroke_fill="#1d2b53")
    d.text((355, 191), rarity, font=font(19), fill=light, anchor="lm", stroke_width=2, stroke_fill="#1d2b53")
    d.ellipse((276, 138, 344, 206), fill="white")
    if badge:
        await stamp(img, badge[0], 284, 146, 52)
        d.ellipse((168, 168, 250, 250), fill=light, outline=dark, width=6)
        await stamp(img, badge[0], 182, 182, 54)
        for n in range(3 if price >= 200000 else 2 if price >= 45000 else 1 if price >= 15000 else 0):
            await stamp(img, "✨", 718 + n * 55, 148 - (n % 2) * 30, 44)
    if inv.get("bio_ok") and inv.get("bio"):
        d.text((270, 248), f"“{clean(inv['bio'], '')}”", font=font(21), fill="white", anchor="lm",
               stroke_width=2, stroke_fill="#1d2b53")
    rank = 1 + sum(a["total"] > now["money"] for a in B.store.aura.values())
    mood = 30 if B.is_owner(user) else B.store.get_affinity(gid, uid)
    boxes = (("Nuvens", B.fmt_num(now["money"])), ("Ranking", f"#{rank}"), ("Sequência", f"{now['best']} dias"),
             ("Conquistas", f"{len(have)}/{len(ACH)}"), ("Afeto da Cappie", f"{mood:+d}"),
             ("Itens", f"{now['items']}/{len(SHOP)}"))
    for k, (label, value) in enumerate(boxes):
        x, y = 40 + (k % 3) * 280, 275 + (k // 3) * 85
        d.rounded_rectangle((x, y, x + 260, y + 72), 18, fill=fill)
        d.text((x + 130, y + 22), label, font=font(18), fill=ink, anchor="mm")
        d.text((x + 130, y + 50), value, font=font(27), fill=ink, anchor="mm")
    # vitrine das conquistas desbloqueadas
    d.rounded_rectangle((40, 447, 860, 537), 24, fill=fill)
    d.text((65, 492), "Vitrine", font=font(22), fill=ink, anchor="lm")
    got = [e for e, n, _, _ in ACH if n in have][-10:]
    for k, emoji in enumerate(got):
        x = 185 + k * 66
        d.ellipse((x, 462, x + 60, 522), fill=light, outline=dark, width=4)
        await stamp(img, emoji, x + 10, 472, 40)
    if not got:
        d.text((185, 492), "Nenhuma conquista ainda", font=font(20), fill=ink, anchor="lm")
    d.rounded_rectangle((40, 550, 860, 610), 30, fill=fill)
    other = married.get(uid)
    partner = None
    if other:
        partner = B.client.get_user(other)
        if not partner:
            try:
                partner = await B.client.fetch_user(other)
            except discord.HTTPException:
                pass
    heart(d, 75, 572, 9, "#e63970" if other else "#b9bfd4")
    if partner:
        pav, pmask = await avatar(partner, 48)
        img.paste(pav, (105, 556), pmask)
    text = (f"Casado(a) com {clean(partner.display_name)[:18] if partner else 'alguém'} · {now['love']} pts"
            if other else "Solteiro(a)")
    d.text((170 if partner else 110, 580), text, font=font(25), fill=ink, anchor="lm")
    return img


async def cmd_profile(ctx, user):
    if not await B.guard(ctx):
        return
    async with ctx.thinking():
        file = as_file(await render_profile(user, ctx.gid, inventory(user.id)), "perfil.png")
    if ctx.message:
        await ctx.message.reply(file=file, mention_author=False)
    else:
        await ctx.interaction.followup.send(file=file)


async def my_profile(req):
    """Prévia do /profile no site; ?testar=item mostra sem comprar."""
    session_user, _ = await logged(req)
    uid = int(session_user["i"])
    user = B.client.get_user(uid) or await B.client.fetch_user(uid)
    inv, key = dict(inventory(uid)), req.query.get("testar")
    if key in DECO:
        inv[DECO[key][0]] = key
    elif key in SHOP:
        inv["on"] = key
    gid = next((g for g, u in B.store.affinity if u == uid), 0)
    buf = io.BytesIO()
    (await render_profile(user, gid, inv)).save(buf, "PNG")
    return web.Response(body=buf.getvalue(), content_type="image/png", headers={"Cache-Control": "no-store"})


# ---------------------------------------------------------------- bugigangas, estilo do perfil e oráculo
# id: (tipo, nome, preço, cor1, cor2)
DECO = {"ceu": ("bg", "Céu estrelado", 25000, "#141a4a", "#4b3a8f"), "doce": ("bg", "Chuva de corações", 20000, "#ffb3d1", "#ff6fa5"),
        "mar": ("bg", "Bolhas do mar", 18000, "#0f7ea8", "#6fe0d5"), "tarde": ("bg", "Fim de tarde", 22000, "#ff9966", "#8a4f9e"),
        "menta": ("bg", "Nuvens de menta", 15000, "#bdf5d8", "#4cc49a"), "brasa": ("bg", "Noite em brasa", 30000, "#3a0d0d", "#e0551f"),
        "noite": ("look", "Estilo noturno", 40000, "#1d2038", "#e8ecff"), "rosa": ("look", "Estilo rosinha", 35000, "#ffe3ef", "#8a1e52"),
        "ouro": ("look", "Estilo dourado", 90000, "#fff1c2", "#7a5300"),
        "galaxia": ("bg", "Galáxia", 60000, "#07051c", "#6b1f8f"), "sakura": ("bg", "Sakura", 35000, "#ffdbe9", "#c96b9b"),
        "neve": ("bg", "Noite de neve", 28000, "#1b3a5c", "#9cc4e4"), "floresta": ("bg", "Floresta", 24000, "#0f3d2e", "#5fa463"),
        "menta_look": ("look", "Estilo menta", 30000, "#d8f8e8", "#0b5c41"), "lilas": ("look", "Estilo lilás", 45000, "#eadcff", "#4b2a85"),
        "f_neon": ("frame", "Moldura neon", 30000, "#39f3ff", "#ff3df2"), "f_coracao": ("frame", "Moldura de corações", 40000, "#ff4d88", "#ffc2dd"),
        "f_estrela": ("frame", "Moldura estelar", 55000, "#ffd43b", "#fff3bf"), "f_arco": ("frame", "Moldura arco-íris", 80000, "#ff6b6b", "#4dabf7")}
DECO["aurora"] = ("bg", "Aurora boreal", 55000, "#06283d", "#2ec4a6")
DECO["chuva"] = ("bg", "Dia de chuva", 16000, "#2f3e55", "#7d93ad")
DECO["inverno"] = ("bg", "Cristais de gelo", 26000, "#2b5c8a", "#cfeaff")
DECO["outono"] = ("bg", "Folhas de outono", 24000, "#7a2e0e", "#f0a04b")
DECO["festa"] = ("bg", "Festa de confete", 32000, "#3b1c6b", "#d6458f")
DECO["joias"] = ("bg", "Chuva de joias", 70000, "#111a3a", "#2b6f9e")
DECO["lavanda"] = ("bg", "Campo de lavanda", 19000, "#cdb4ff", "#6c4ab6")
DECO["limonada"] = ("bg", "Limonada", 15000, "#fff3a0", "#f59f00")
DECO["abismo"] = ("bg", "Fundo do abismo", 42000, "#020b1a", "#0b4f6c")
DECO["vulcao"] = ("bg", "Vulcão", 48000, "#1a0505", "#b3240b")
DECO["l_oceano"] = ("look", "Estilo oceano", 30000, "#d6f0ff", "#0a4a73")
DECO["l_sangue"] = ("look", "Estilo carmim", 45000, "#4a0d18", "#ffd6dc")
DECO["l_neon"] = ("look", "Estilo neon", 70000, "#0d0d1f", "#39f3ff")
DECO["l_cafe"] = ("look", "Estilo cafézinho", 25000, "#efe0cf", "#5a3a22")
DECO["l_limao"] = ("look", "Estilo limão", 25000, "#f4ffd1", "#4d6300")
DECO["l_uva"] = ("look", "Estilo uva", 35000, "#3d1d63", "#f0ddff")
DECO["l_pessego"] = ("look", "Estilo pêssego", 28000, "#ffe1cc", "#9a3b12")
DECO["l_floresta"] = ("look", "Estilo musgo", 32000, "#173d2b", "#d9f7e3")
DECO["l_gelo"] = ("look", "Estilo gelo", 38000, "#eefaff", "#2b5c8a")
DECO["l_matrix"] = ("look", "Estilo hacker", 80000, "#04110a", "#4dff88")
DECO["f_flocos"] = ("frame", "Moldura de flocos", 45000, "#74c0fc", "#e7f5ff")
DECO["f_folhas"] = ("frame", "Moldura de folhas", 35000, "#2f9e44", "#d3f9d8")
DECO["f_bolhas"] = ("frame", "Moldura de bolhas", 30000, "#22b8cf", "#e3fafc")
DECO["f_joias"] = ("frame", "Moldura de joias", 95000, "#66d9e8", "#5f3dc4")
DECO["f_nuvens"] = ("frame", "Moldura de nuvens", 40000, "#ffffff", "#74c0fc")
DECO["f_confete"] = ("frame", "Moldura de festa", 38000, "#ff6b6b", "#ffe066")
DECO["f_gotas"] = ("frame", "Moldura de gotas", 28000, "#339af0", "#d0ebff")
DECO["f_ouro"] = ("frame", "Moldura de ouro", 120000, "#ffd43b", "#b07800")
DECO["f_sombra"] = ("frame", "Moldura sombria", 50000, "#212529", "#845ef7")
DECO["f_amor"] = ("frame", "Moldura apaixonada", 42000, "#e03131", "#ffdeeb")
BIO_PRICE = 20000
KINDS = {"bg": "Fundo", "look": "Estilo", "frame": "Moldura"}
SHAPES = {"ceu": "star", "doce": "heart", "mar": "dot", "tarde": "dot", "menta": "cloud", "brasa": "star",
          "galaxia": "star", "sakura": "heart", "neve": "dot", "floresta": "dot"}
SHAPES.update({"aurora": "dot", "chuva": "drop", "inverno": "flake", "outono": "leaf", "festa": "confetti", "joias": "diamond", "lavanda": "leaf", "limonada": "bubble", "abismo": "bubble", "vulcao": "diamond"})
FRAME_SHAPES = {"f_coracao": "heart", "f_estrela": "star", "f_flocos": "flake", "f_folhas": "leaf", "f_bolhas": "bubble", "f_joias": "diamond", "f_nuvens": "cloud", "f_confete": "confetti", "f_gotas": "drop", "f_ouro": "dot", "f_sombra": "star", "f_amor": "heart"}
ORACLE = 3000
bribes: dict[tuple, list] = {}


def owned(uid):
    return inventory(uid).setdefault("deco", [])


def today_offers():
    day = datetime.now(timezone(timedelta(hours=-3))).toordinal()
    rng = random.Random(day)
    bgs = [k for k, v in DECO.items() if v[0] == "bg"]
    looks = [k for k, v in DECO.items() if v[0] == "look"]
    frames = [k for k, v in DECO.items() if v[0] == "frame"]
    return rng.sample(bgs, 4) + rng.sample(looks, 3) + rng.sample(frames, 3)


def draw_shape(d, shape, x, y, r, color=None):
    white = color or "#ffffff"
    if shape == "heart":
        heart(d, x, y, r // 2 + 3, white)
    elif shape == "cloud":
        for dx, k in ((-r * .7, .6), (0, .9), (r * .7, .6)):
            d.ellipse((x + dx - r * k, y - r * k, x + dx + r * k, y + r * k), fill=white)
    elif shape in ("star", "diamond"):
        q = r / 4 if shape == "star" else r * .6
        p = q if shape == "star" else 0
        d.polygon([(x, y - r), (x + (p or q), y - p), (x + r if shape == "star" else x + q, y), (x + (p or q), y + p),
                   (x, y + r), (x - (p or q), y + p), (x - r if shape == "star" else x - q, y), (x - (p or q), y - p)],
                  fill=color or "#ffe9a8")
    elif shape == "flake":
        for n in range(3):
            dx, dy = r * math.cos(n * math.pi / 3), r * math.sin(n * math.pi / 3)
            d.line((x - dx, y - dy, x + dx, y + dy), fill=white, width=3)
    elif shape == "drop":
        d.ellipse((x - r / 2, y, x + r / 2, y + r), fill=color or "#cfe8ff")
        d.polygon([(x, y - r), (x - r / 2, y + r / 2), (x + r / 2, y + r / 2)], fill=color or "#cfe8ff")
    elif shape == "leaf":
        d.ellipse((x - r, y - r / 2, x + r, y + r / 2), fill=color or "#ffe3b0")
        d.line((x - r, y, x + r, y), fill="#7a5a30", width=2)
    elif shape == "confetti":
        tone = color or ("#ffe066", "#69db7c", "#4dabf7", "#ff8787")[(x + y) % 4]
        d.polygon([(x - r / 2, y - r), (x + r, y - r / 3), (x + r / 2, y + r), (x - r, y + r / 3)], fill=tone)
    elif shape == "bubble":
        d.ellipse((x - r, y - r, x + r, y + r), outline=white, width=3)
        d.ellipse((x - r / 2, y - r / 2, x - r / 5, y - r / 5), fill=white)
    else:
        d.ellipse((x - r, y - r, x + r, y + r), outline=white, width=3)


def background(key):
    _, _, _, c1, c2 = DECO[key]
    mask = Image.linear_gradient("L").resize((900, 630))
    img = Image.composite(Image.new("RGB", (900, 630), c2), Image.new("RGB", (900, 630), c1), mask)
    d, rng = ImageDraw.Draw(img), random.Random(key)
    for _ in range(46):
        x, y, r = rng.randrange(900), rng.randrange(630), rng.randrange(6, 18)
        draw_shape(d, SHAPES[key], x, y, r)
    return img
def draw_frame(d, key, c1, c2, cx=140, cy=140):
    def ring(r, color):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color)
    if key == "f_arco":
        for n, color in enumerate(("#ff6b6b", "#ffa94d", "#ffe066", "#69db7c", "#4dabf7", "#b197fc")):
            d.pieslice((cx - 108, cy - 108, cx + 108, cy + 108), n * 60, n * 60 + 60, fill=color)
        return ring(94, "white")
    ring(106, c2 if key == "f_neon" else c1)
    ring(100, c1 if key == "f_neon" else c2)
    ring(94, "#151528" if key == "f_neon" else "white")
    if key in FRAME_SHAPES:
        for n in range(12):
            x, y = cx + 101 * math.cos(n * math.tau / 12), cy + 101 * math.sin(n * math.tau / 12)
            draw_shape(d, FRAME_SHAPES[key], round(x), round(y), 12, c2 if key in ("f_sombra", "f_ouro") else c1)


async def preview(req):
    key = req.match_info["key"]
    kind = DECO.get(key, ("",))[0]
    if kind not in ("bg", "frame"):
        raise web.HTTPNotFound()
    buf = io.BytesIO()
    if kind == "bg":
        pic = background(key).resize((450, 315))
    else:
        pic = Image.new("RGB", (240, 240), "#202236")
        d = ImageDraw.Draw(pic)
        draw_frame(d, key, DECO[key][3], DECO[key][4], 120, 120)
        d.ellipse((30, 30, 210, 210), fill="#7db7f0")
    pic.save(buf, "PNG")
    return web.Response(body=buf.getvalue(), content_type="image/png", headers={"Cache-Control": "max-age=86400"})


def deco_tile(uid, key, price=True):
    kind, name, cost, c1, c2 = DECO[key]
    pic = (f'<img src="/fundo/{key}" alt="" style="width:100%;height:auto">' if kind != "look" else
           f'<div style="width:100%;padding:28px 0;border-radius:10px;background:{c1};color:{c2}">Aa 123</div>')
    has, using = key in owned(uid), inventory(uid).get(kind) == key
    label = "✔ Em uso" if using else "Ativar" if has else f"Comprar · {B.fmt_num(cost)}"
    return (f'<form class="tile {"on" if using else ""}" method="post">{pic}<b>{name}</b>'
            f'<small>{KINDS[kind]} de perfil</small>'
            f'<a href="/estilo?testar={key}">👁 Testar no perfil</a><button name="key" value="{key}">{label}</button></form>')


async def cosmetics(req):
    user, _ = await logged(req)
    uid, shop = int(user["i"]), req.path == "/bugigangas"
    inv, note = inventory(uid), ""
    if req.method == "POST" and not B.store.off:
        form = await req.post()
        key = form.get("key")
        if "bio" in form:
            if not inv.get("bio_ok"):
                if uid in B.busy or await B.store.claim_aura(uid) < BIO_PRICE:
                    note = "⚠️ Faltam nuvens para liberar a frase."
                elif not inv.get("bio_ok"):
                    inv["bio_ok"] = True
                    await B.store.add_aura(uid, -BIO_PRICE)
            if inv.get("bio_ok"):
                inv["bio"] = " ".join(form["bio"].split())[:45]
                note = "Frase salva!"
        elif key in ("", "sorteio"):
            inv["bg"] = key or None
            if not key:
                inv["look"] = inv["frame"] = None
        elif key and key.startswith("off:") and key[4:] in ("on", "bg", "look", "frame"):
            inv[key[4:]] = None
        elif key in SHOP and key in inv["items"]:
            inv["on"] = key
        elif key in DECO:
            if key not in owned(uid):
                cost = DECO[key][2]
                if key not in today_offers() or uid in B.busy or await B.store.claim_aura(uid) < cost:
                    note = "⚠️ Faltam nuvens, há um desafio aberto ou o item saiu da loja."
                elif key not in owned(uid):  # sem await até marcar: não cobra duas vezes
                    owned(uid).append(key)
                    await B.store.add_aura(uid, -cost)
            if key in owned(uid):
                inv[DECO[key][0]] = key
        await keep("inv", uid, inv)
    money = f"Saldo: <b>{B.fmt_num(await B.store.claim_aura(uid))} nuvens</b>"
    label = "Salvar" if inv.get("bio_ok") else f"Comprar · {B.fmt_num(BIO_PRICE)}"
    bio = ('<form method="post" class="card" style="display:block;margin-bottom:14px"><b>Frase do perfil</b> '
           f'<input name="bio" maxlength="45" value="{html.escape(inv.get("bio", ""))}"> <button>{label}</button>'
           '<small>Paga uma vez, troque quando quiser.</small></form>')
    if shop:
        cards = "".join(deco_tile(uid, k) for k in today_offers())
        return dash(user, "/bugigangas", "Lojinha de bugigangas", hero("1f6cd", "Todo dia à meia-noite (Brasília) "
                    f"chegam itens novos. O que você compra fica para sempre.<br>{money}") + countdown().replace("Próximo daily em", "Itens novos em")
                    + COUNT_JS + f'<p>{note}</p>{bio}<div class="tiles">{cards}</div>')
    test = req.query.get("testar", "")
    test = test if test in DECO or test in SHOP else ""
    stamp_ = int(datetime.now().timestamp())  # evita o navegador mostrar a prévia antiga
    view = (f'<img src="/meuperfil.png?testar={test}&v={stamp_}" alt="Prévia do seu perfil" '
            'style="display:block;width:100%;max-width:640px;height:auto;margin:0 auto 10px;border-radius:18px">')
    if test:
        where = "/loja" if test in SHOP else "/bugigangas"
        view += f'<p style="text-align:center">Isto é só um teste. <a href="{where}">Ir comprar</a> · <a href="/estilo">Voltar ao meu</a></p>'
    jump = "".join(f'<a class="btn" href="#{a}">{n}</a> ' for a, n in
                   (("on", "Insígnias"), ("bg", "Fundos"), ("look", "Estilos"), ("frame", "Molduras")))

    def section(kind, title, cards):
        none = f'<form method="post"><button name="key" value="off:{kind}">Tirar</button></form>'
        return (f'<h2 id="{kind}">{title}</h2>{none}<div class="tiles" style="margin-top:10px">'
                f'{cards or "<p>Você ainda não tem nenhum.</p>"}</div>')

    badges = "".join(
        tile(SHOP[k][0], SHOP[k][1], ABOUT[k], f'<form method="post"><button name="key" value="{k}">'
             f'{"✔ Em uso" if inv["on"] == k else "Usar"}</button></form>', "on" if inv["on"] == k else "")
        for k in inv["items"] if k in SHOP)
    shelves = section("on", "Insígnias", badges) + "".join(
        section(kind, title, "".join(deco_tile(uid, k) for k in owned(uid) if DECO[k][0] == kind))
        for kind, title in (("bg", "Fundos"), ("look", "Estilos"), ("frame", "Molduras")))
    basics = ('<form method="post" style="margin:12px 0"><button name="key" value="">Visual padrão</button> '
              '<button name="key" value="sorteio">🔀 Fundo aleatório</button></form>')
    return dash(user, "/estilo", "Meu perfil", view + f"<p>{money}</p><p>{note}</p><p>{jump}</p>" + basics + bio + shelves)


COUNT_JS = """<script>const c=document.querySelector('[data-reset]'),t=()=>{const s=Math.max(0,c.dataset.reset-Date.now()/1000|0);
c.textContent=[s/3600,s/60%60,s%60].map(n=>String(n|0).padStart(2,'0')).join(':')};t();setInterval(t,1000)</script>"""


async def oracle(req):
    user, _ = await logged(req)
    uid, note = int(user["i"]), ""
    if req.method == "POST" and not B.store.off:
        form = await req.post()
        other, pct = form.get("other", "").strip(), form.get("pct", "")
        if not (re.fullmatch(r"\d{15,20}", other) and int(other) != uid and pct.isdigit() and int(pct) <= 100):
            note = "⚠️ Preencha com o ID de outra pessoa e um número de 0 a 100."
        elif married.get(uid) == int(other):
            note = "⚠️ Vocês são casados: o oráculo não mexe no 100%."
        elif uid in B.busy or await B.store.claim_aura(uid) < ORACLE:
            note = "⚠️ O oráculo não trabalha de graça."
        else:
            key = tuple(sorted((uid, int(other))))
            await B.store.add_aura(uid, -ORACLE)
            bribes[key] = [int(pct), int(datetime.now().timestamp()) + 7 * 86400]
            await keep("ship", f"{key[0]}:{key[1]}", bribes[key])
            note = f"🔮 O oráculo mudou de ideia: {pct}% por uma semana."
    return dash(user, "/oraculo", "Subornar o oráculo", hero("1f52e", "O oráculo do ship nunca erra... mas "
                f"{B.fmt_num(ORACLE)} nuvens ajudam ele a rever a opinião. O efeito dura 7 dias.")
                + f'<p><b>{note}</b></p><form method="post">' + box_("ID da outra pessoa", "No Discord, ative o Modo "
                "desenvolvedor e use Copiar ID.", '<input name="other" inputmode="numeric" maxlength="20">')
                + box_("Nova porcentagem", "De 0 a 100.", '<input name="pct" type="number" min="0" max="100" value="100">')
                + f'<button>Subornar por {B.fmt_num(ORACLE)}</button></form>')


def box_(title, about, control):
    return (f'<div class="card" style="display:block;margin-bottom:12px"><b>{title}</b>'
            f'<small style="display:block">{about}</small>{control}</div>')


# inglês -> nome interno
EN = {"help": "ajuda", "today": "hoje", "clouds": "nuvens", "duel": "duelo", "compliment": "elogiar",
      "judge": "julgar", "mood": "humor", "profile": "perfil", "forget": "esquecer", "tod": "vd",
      "whosaid": "quemdisse", "hangman": "forca", "guess": "letra", "remind": "lembrar", "mode": "modo",
      "purge": "apagar", "nickname": "apelido", "memory": "memoria", "setclouds": "setnuvens",
      "addclouds": "addnuvens", "topclouds": "topnuvens", "coinflip": "moeda", "dice": "dado",
      "race": "cavalos", "potato": "batata", "rps": "jokenpo", "typing": "digitar", "quizbet": "quizaposta",
      "give": "dar", "luck": "sorte", "setmood": "sethumor", "block": "bloquear", "unblock": "desbloquear",
      "blocked": "bloqueados", "random": "aleatorio", "topaffection": "rank", "marry": "casar",
      "divorce": "divorciar", "marriage": "casamento", "topcouples": "topcasais", "punch": "soco",
      "slap": "tapa", "kiss": "beijar", "hug": "abraçar", "pat": "cafune", "bite": "morder"}

HELP = ("**Fale comigo:** me marque ou responda uma mensagem minha. Comandos com `c!` ou `/`.\n\n"
        "**Diversão:** `ship` `rate` `roast` `compliment` `duel` `judge`\n"
        "**Jogos:** `tod` `quiz` `whosaid` `hangman` `guess`\n"
        "**Apostas:** `coinflip` `dice` `race` `potato` `rps` `typing` `quizbet` `mines`\n"
        "**Nuvens:** `daily` `clouds` `give` `topclouds`\n"
        "**Casamento:** `marry` `marriage` `divorce` `topcouples`\n"
        "**RP:** `hug` `kiss` `pat` `bite` `slap` `punch`\n"
        "**Loja:** `dashboard` `shop` `gift` `achievements` `giveaway`\n"
        "**Básico:** `ping` `avatar` `userinfo` `serverinfo` `poll` `clear` `warn` `warnings`\n"
        "**Outros:** `profile` `mood` `topaffection` `forget` `remind` `today`")


# ---------------------------------------------------------------- mines (solo)
MINES_MAX_BET = 50_000
MINES_MAX_WIN = 5_000_000
playing: set[int] = set()


def mines_mult(mines, found):
    return round(0.97 * math.comb(16, found) / math.comb(16 - mines, found), 2) if found else 1.0


class Mines(discord.ui.View):
    def __init__(self, player, bet, mines):
        super().__init__(timeout=180)
        self.player, self.bet, self.mines = player, bet, mines
        self.bombs = set(random.sample(range(16), mines))
        self.opened, self.over, self.message = set(), False, None
        self.cells = []
        for n in range(16):
            b = discord.ui.Button(label=str(n + 1), row=n // 4)
            b.callback = functools.partial(self.pick, n=n)
            self.add_item(b)
            self.cells.append(b)
        self.cash = discord.ui.Button(style=discord.ButtonStyle.primary, emoji="💰", row=4, disabled=True)
        self.cash.callback = self.withdraw
        self.luck = discord.ui.Button(label="Aleatório", emoji="🎲", row=4)
        self.luck.callback = self.random_pick
        self.add_item(self.cash)
        self.add_item(self.luck)
        self.cash.label = f"Sacar ({B.fmt_num(bet)})"

    def prize(self, found=None):
        found = len(self.opened) if found is None else found
        return min(MINES_MAX_WIN, int(round(self.bet * mines_mult(self.mines, found))))

    def embed(self, result=""):
        k, safe = len(self.opened), 16 - self.mines
        fmt = lambda x: f"{x:.2f}x".replace(".", ",")
        text = (f"🪙 **Aposta:** {B.fmt_num(self.bet)} nuvens\n💣 **Minas:** {self.mines} ({k}/{safe})\n"
                f"🔥 **Multiplicador:** {fmt(mines_mult(self.mines, k))}\n")
        if k < safe:
            text += f"📈 **Próximo:** {fmt(mines_mult(self.mines, k + 1))} ({B.fmt_num(self.prize(k + 1))})\n"
        text += f"💎 **Máximo:** {fmt(mines_mult(self.mines, safe))} ({B.fmt_num(self.prize(safe))})"
        return discord.Embed(title="💣 Mines", description=text + (f"\n\n{result}" if result else ""), color=0x7DB7F0)

    async def interaction_check(self, i):
        if i.user.id != self.player.id:
            await i.response.send_message("Essa partida não é sua.", ephemeral=True)
            return False
        return True

    def finish(self, boom=None):
        self.over = True
        playing.discard(self.player.id)
        self.stop()
        for n, b in enumerate(self.cells):
            b.label, b.disabled = None, True
            b.emoji = "💥" if n == boom else "💣" if n in self.bombs else "💎"
        self.cash.disabled = self.luck.disabled = True

    async def pay(self):
        value = self.prize()
        total = await B.store.add_aura(self.player.id, value)
        return f"💰 Você sacou **{B.fmt_num(value)}** nuvens! Saldo: **{B.fmt_num(total)}**"

    async def pick(self, i, n):
        if self.over or n in self.opened:
            return await i.response.defer()
        if n in self.bombs:
            self.finish(n)
            return await i.response.edit_message(
                embed=self.embed(f"💥 BOOM! Você perdeu **{B.fmt_num(self.bet)}** nuvens."), view=self)
        self.opened.add(n)
        b = self.cells[n]
        b.label, b.emoji, b.disabled, b.style = None, "💎", True, discord.ButtonStyle.success
        self.cash.disabled, self.cash.label = False, f"Sacar ({B.fmt_num(self.prize())})"
        if len(self.opened) == 16 - self.mines:
            return await self.withdraw(i)
        await i.response.edit_message(embed=self.embed(), view=self)

    async def random_pick(self, i):
        if self.over:
            return await i.response.defer()
        await self.pick(i, random.choice([n for n in range(16) if n not in self.opened]))

    async def withdraw(self, i):
        if self.over or not self.opened:
            return await i.response.defer()
        self.finish()  # trava antes de pagar: não paga duas vezes
        await i.response.defer()
        result = await self.pay()
        await i.edit_original_response(embed=self.embed(result), view=self)

    async def on_timeout(self):
        if self.over:
            return
        self.finish()
        result = await self.pay()  # sem jogada, devolve a aposta
        if self.message:
            await self.message.edit(embed=self.embed("⏰ Tempo esgotado. " + result), view=self)


async def cmd_mines(ctx, bet: int, mines: int = 3):
    uid = ctx.author.id
    if not (1 <= bet <= MINES_MAX_BET and 1 <= mines <= 15):
        return await ctx.send(f"Aposta de 1 a {B.fmt_num(MINES_MAX_BET)} e de 1 a 15 minas.", ephemeral=True)
    if uid in playing or uid in B.busy:
        return await ctx.send("Termine sua partida ou desafio primeiro.", ephemeral=True)
    if not await B.guard(ctx):
        return
    if uid in playing or await B.store.claim_aura(uid) < bet:
        return await ctx.send("Você não tem nuvens suficientes (ou já está jogando).", ephemeral=True)
    playing.add(uid)
    await B.store.add_aura(uid, -bet)
    view = Mines(ctx.author, bet, mines)
    try:
        view.message = await ctx.send(embed=view.embed(), view=view)
    except Exception:
        view.finish()
        await B.store.add_aura(uid, bet)
        raise


def mines_slash():
    async def mines(i: discord.Interaction, valor: app_commands.Range[int, 1, MINES_MAX_BET],
                    minas: app_commands.Range[int, 1, 15] = 3):
        await cmd_mines(B.sctx(i), valor, minas)

    B.tree.add_command(app_commands.Command(name="mines", description="Campo minado apostando nuvens (solo)",
                                            callback=mines))


# ---------------------------------------------------------------- ligação com o bot
async def start():
    st = B.store
    st.daily, st.streak, st.earned, st.inv, st.stats = {}, {}, {}, {}, {}
    if st.pool:
        await st._exec("CREATE TABLE IF NOT EXISTS marriages (a BIGINT PRIMARY KEY, b BIGINT NOT NULL)")
        for r in await st.pool.fetch("SELECT a, b FROM marriages"):
            married[r["a"]] = r["b"]
        for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE 'daily:%'"):
            st.daily[int(r["key"][6:])] = r["value"]
        for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE 'streak:%'"):
            st.streak[int(r["key"][7:])] = int(r["value"])
        for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE 'earned:%'"):
            st.earned[int(r["key"][7:])] = json.loads(r["value"])
        for kind, store in (("inv", st.inv), ("stats", st.stats)):
            for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE $1", kind + ":%"):
                store[int(r["key"].split(":")[1])] = json.loads(r["value"])
        for r in await st.pool.fetch("SELECT key FROM bot_state WHERE key LIKE 'invites:%' AND value = '1'"):
            no_invites.add(int(r["key"].split(":")[1]))
        for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE 'cfg:%'"):
            cfg[int(r["key"][4:])] = json.loads(r["value"])
        for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE 'ship:%'"):
            _, x, y = r["key"].split(":")
            bribes[(int(x), int(y))] = json.loads(r["value"])
        for r in await st.pool.fetch("SELECT key, value FROM bot_state WHERE key LIKE 'love:%'"):
            _, x, y = r["key"].split(":")
            love[(int(x), int(y))] = int(r["value"])
        for x, y in married.items():
            love.setdefault(tuple(sorted((x, y))), 0)
    if SITE_URL and SECRET:
        app = web.Application()
        app.add_routes([web.get("/", home), web.get("/login", login),
                        web.get("/callback", callback), web.post("/claim", claim),
                        web.post("/logout", logout), web.get("/loja", shop_page), web.post("/loja", buy), web.get("/painel", servers),
                        web.get(r"/painel/{gid:\d+}", server), web.post(r"/painel/{gid:\d+}", server),
                        web.get(r"/painel/{gid:\d+}/{sec}", server), web.post(r"/painel/{gid:\d+}/{sec}", server),
                        web.get("/conquistas", achievements_page), web.get("/inicio", overview),
                        web.get("/ranking", ranking), web.get("/fundo/{key}", preview), web.get("/meuperfil.png", my_profile),
                        web.get("/bugigangas", cosmetics), web.post("/bugigangas", cosmetics),
                        web.get("/estilo", cosmetics), web.post("/estilo", cosmetics),
                        web.get("/oraculo", oracle), web.post("/oraculo", oracle), web.get("/comandos", commands_page), web.get("/cappie.jpg", picture)])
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

    solo = {"daily": cmd_daily, "divorciar": cmd_divorciar, "casamento": cmd_marriage, "topcasais": top_couples,
            "shop": cmd_shop, "achievements": cmd_achievements, "dashboard": cmd_dashboard}
    pair = {"casar": cmd_casar, "resetdaily": cmd_resetdaily}
    for kind in RP:
        pair[kind] = lambda ctx, u, k=kind: cmd_rp(ctx, k, u)
    for name, fn in solo.items():
        slash(name, f"Comando {name}", fn, False)
    for name, fn in pair.items():
        slash(name, f"Comando {name}", fn, True)
    slash("topafeto", "Top de afeto da Cappie", top_afeto, False)

    B.cmd_bloquear = cmd_block
    B.HELP_BASE = HELP
    B.HELP_ADMIN = "**Admins:** `mode` `larp` `tsundere` `random` `say` `mute` `unmute` `ban`"
    B.HELP_OWNER = ("**Só a criadora:** `block` `unblock` `setmood` `setclouds` `addclouds` `nickname` "
                    "`memory` `status` `purge` `resetdaily`")
    pt_en = {v: k for k, v in EN.items()}
    pt_en["topafeto"] = "topaffection"
    B.tree.remove_command("rank")  # fica só o topaffection
    for c in list(B.tree.get_commands()):
        if c.name in pt_en:
            B.tree.remove_command(c.name)
            c.name = pt_en[c.name]
            B.tree.add_command(c)

    B.cmd_perfil = cmd_profile
    B.tree.remove_command("luck")
    B.tree.remove_command("sorte")
    B.PREFIX_COMMANDS.discard("sorte")
    B.CMD_KINDS.discard("sorte")
    mod_slash()
    basic_slash()
    if MEMBERS:  # só liga se o intent foi ativado no Developer Portal
        B.client._connection._intents.members = True
        B.client.on_member_join = member_join
        B.client.on_raw_member_remove = member_leave
    extra_slash()
    mines_slash()

    original = B.handle_command

    async def handle(message):
        parts = message.content.strip().split()
        first = parts[0].lower() if parts else ""
        name = first[len(B.PREFIX):] if first.startswith(B.PREFIX) else ""
        if name in EN:  # traduz o nome em inglês para o interno
            name = EN[name]
            message.content = B.PREFIX + name + message.content.strip()[len(parts[0]):]
        name = {"abracar": "abraçar", "cafuné": "cafune", "beixar": "beijar"}.get(name, name)
        if name not in solo and name not in pair and name not in ("topafeto", "gift", "giveaway", "mines", "minas", *BASIC) and name not in PERMS:
            return await original(message)
        ctx = B.Ctx(guild=message.guild, channel=message.channel, author=message.author, message=message)
        if message.guild and B.store.is_blocked(ctx.gid, ctx.author.id) and not B.is_owner(ctx.author):
            return True
        if name in BASIC:
            await basic_prefix(ctx, name, parts[1:])
        elif name == "gift":
            await cmd_gift(ctx, parts[1].lower() if len(parts) > 1 else "")
        elif name in ("mines", "minas"):
            nums = [int(x) for x in parts[1:] if x.isdigit()]
            if nums:
                await cmd_mines(ctx, *nums[:2])
            else:
                await ctx.send("Use: `c!mines valor minas` (ex.: `c!mines 5000 2`)")
        elif name == "giveaway":
            if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
                await cmd_giveaway(ctx, int(parts[1]), int(parts[2]))
            else:
                await ctx.send("Use: `c!giveaway premio minutos`")
        elif name in PERMS:
            await mod_prefix(ctx, name, parts[1:])
        elif name == "topafeto":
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
    on_message = B.client.on_message

    async def guarded(message):
        if await trap(message):
            return
        text = message.content.strip()
        if message.guild and not message.author.bot and text.lower().startswith(B.PREFIX):
            words_ = text[len(B.PREFIX):].split()
            answer = cfg.get(message.guild.id, {}).get("cmds", {}).get(words_[0].lower() if words_ else "")
            if answer and not B.store.off and not B.store.is_blocked(message.guild.id, message.author.id):
                return await message.channel.send(answer, allowed_mentions=B.NO_PINGS)
        if (message.guild and message.guild.id in no_invites and not message.author.bot
                and INVITE.search(message.content)
                and not message.channel.permissions_for(message.author).manage_messages):
            try:
                await message.delete()
                return await message.channel.send(f"{message.author.mention}, convites não são permitidos aqui.",
                                                  delete_after=8)
            except discord.HTTPException:
                pass
        words = [w.strip() for w in cfg.get(getattr(message.guild, "id", 0), {}).get("words", "").split(",") if w.strip()]
        if (words and not message.author.bot and not message.channel.permissions_for(message.author).manage_messages
                and any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", message.content, re.I) for w in words)):
            try:
                return await message.delete()
            except discord.HTTPException:
                pass
        await on_message(message)

    B.client.on_message = guarded

    async def deleted(message):
        if message.guild and not message.author.bot:
            await log(message.guild, "delete", f"🗑️ Mensagem de {message.author} apagada em "
                       f"{message.channel.mention}:\n> {message.content[:1500] or '(sem texto)'}")

    B.client.on_message_delete = deleted
    B.client.on_message_edit = edited
    B.client.on_member_ban = member_banned
    B.client.on_member_unban = member_unbanned
    hook = B.client.setup_hook

    async def setup_hook():
        await hook()  # conecta o banco primeiro
        await start()

    B.client.setup_hook = setup_hook
