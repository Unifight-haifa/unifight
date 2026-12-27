#!/usr/bin/env python3
"""Builds the landing page from content/*.json.

Default: writes src/generated/*, src/styles/landing.css for the Astro site.
--preview DIR: also writes a single-file preview (images resolve against public/).
"""
import base64, html, io, json, re, sys, urllib.parse
from pathlib import Path
from PIL import Image

R = Path(__file__).resolve().parents[2]
HERE = Path(__file__).parent
PUB = R / "public"


def load(name):
    return json.loads((R / "content" / name).read_text())


C = {**load("site.json"), **{p.stem: json.loads(p.read_text()) for p in sorted((R / "content/site").glob("*.json"))}}
CO, VENUES = load("coaches/_section.json"), load("venues.json")
COACHES = sorted((load(f"coaches/{p.name}") for p in (R / "content/coaches").glob("[!_]*.json")), key=lambda c: c["order"])
# coaches edit their files from the panel; color goes into style="" unescaped
for _c in COACHES:
    if "color" in _c and not re.fullmatch(r"#[0-9a-fA-F]{3,8}", str(_c["color"])):
        sys.exit(f"content/coaches/{_c.get('id')}.json: color must be a #hex value")
SC = load("schedule/natanel-zhurovel.json")  # days, grade letters, slogan and values are shared
# schedule id = coach id; coaches' order on the site
SCHEDS = {c["id"]: load(f"schedule/{c['id']}.json") for c in COACHES if (R / f"content/schedule/{c['id']}.json").exists()}
VIDEOS = {v["id"]: v for v in load("videos.json")}
LANGS = ("he", "ru", "en")
P0 = C["contact"]["phones"][0]  # the club's WhatsApp and tel number
WA = "https://wa.me/" + re.sub(r"\D", "", P0["tel"])
WA_NUM = P0["phone"]
TEL = html.escape(P0["tel"])
USED = []  # local asset paths, in order of first use
PHOTO_ALT = C["photos"]["alt"]
IMAGES = C["images"]  # slot -> {src, alt?}
SITE, PFX = True, "%BASE%"
PREVIEW = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None

# Hebrew: isolate numbers/ranges/phones/weights and Latin runs so bidi can't reorder them
BIDI = re.compile(r"(?P<lat>[A-Za-z][A-Za-z0-9'’\-]*(?:[ .][A-Za-z0-9][A-Za-z0-9'’\-]*)*)"
                  r"|(?P<num>(?<![\w])[-+~]?\d+(?:[.,:/]\d+)*(?:(?:\s?[–-]\s?|,\s)\d+(?:[.,:/]\d+)*)*\+?)")


def esc(s):
    return html.escape(s, quote=False)


def he_bidi(s):
    out, i = [], 0
    for m in BIDI.finditer(s):
        out.append(esc(s[i:m.start()]))
        out.append(f'<bdi dir="ltr">{esc(m.group(0))}</bdi>')
        i = m.end()
    out.append(esc(s[i:]))
    return "".join(out)


def one(lang, s):
    return he_bidi(s) if lang == "he" else esc(s)


def t(o, tag="span", cls=None):
    """Three language spans; placeholder objects become dashed chips."""
    if isinstance(o, str):
        return esc(o)
    # unanswered owner questions never reach the public page
    if isinstance(o, dict) and o.get("placeholder"):
        return ""
    inner = "".join(f'<{tag} data-l="{l}">{one(l, o[l])}</{tag}>' for l in LANGS)
    return f'<span class="{cls}">{inner}</span>' if cls else inner


def ltr(s):
    return f'<bdi dir="ltr">{esc(s)}</bdi>'


def num(s):
    # Russian doesn't use a comma as the thousands separator
    if "," not in s:
        return ltr(s)
    return "".join(f'<span data-l="{l}">{ltr(s.replace(",", "") if l == "ru" else s)}</span>' for l in LANGS)


KANJI, GLYPHS = load("kanji.json"), json.loads((R / "src/generated/kanji-glyphs.json").read_text())
# a seal stacks a word with <br>, still one word
CJK = re.compile(r"[\u3000-\u9fff]+(?:<br>[\u3000-\u9fff]+)*")


def kanji(s, style):
    """Kanji words in s become SVG glyphs, as in src/lib/kanji.ts; kanji_defs() supplies the outlines."""
    def word(m):
        w = m.group().replace("<br>", "")
        assert w in KANJI[style], f"{w}: add it with its meaning to content/kanji.json ({style})"
        svgs = "<br>".join("".join(f'<svg class="kg" viewBox="{GLYPHS[style]["viewBox"]}" aria-hidden="true"><use href="#k-{style}-{ord(c):x}"/></svg>' for c in part)
                           for part in m.group().split("<br>"))
        # inline SVGs are bidi-neutral, so on RTL pages a word would read backwards
        return f'<bdi dir="ltr">{svgs}</bdi>' if len(w) > 1 else svgs
    return CJK.sub(word, s)


def kanji_defs(s):
    ids = sorted(set(re.findall(r'href="#k-(\w+)-([0-9a-f]+)"', s)))
    paths = "".join(f'<path id="k-{st}-{h}" d="{GLYPHS[st]["glyphs"][chr(int(h, 16))]}" vector-effect="non-scaling-stroke"/>' for st, h in ids)
    return f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>{paths}</defs></svg>'


def attr(name, o):
    """A per-language attribute: pages/[lang]/index.astro keeps the page language's <name>-<l>."""
    if SITE:
        return " ".join(f'{name}-{l}="{html.escape(o[l])}"' for l in LANGS)
    return f'{name}="{html.escape(o["en"])}"'


def img(name, cls="", eager=False, alt=None, sizes=None):
    """alt: {he, ru, en}, or "" for decorative; photos default to content's photos.alt."""
    p = name if "/" in name else f"img-night/{name}"
    gal = p.startswith("gallery/")
    root = ASSETS if gal else PUB
    if p not in USED:
        USED.append(p)
    w, h = Image.open(root / p).size
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    a = (GAL[p[8:]] if gal else PHOTO_ALT.get(Path(name).name, "")) if alt is None else alt
    a = f'alt="{html.escape(a)}"' if isinstance(a, str) else attr("alt", a)
    src = webp(p, w, h, root)[-1][0] if gal else p
    return (f'<img class="{cls}" src="{PFX}{src}" srcset="{srcset(p, w, h, root)}" sizes="{sizes or SIZES.get(cls, "100vw")}" '
            f'width="{w}" height="{h}" {a} {load} decoding="async">')


# widest each class renders (measured at 390 and 1440 px); the browser picks a copy from it
HALF = "(max-width: 700px) 45vw, 320px"
CARD = "(max-width: 700px) 90vw, 420px"
SIZES = {"ava-i": "68px", "portrait": "320px", "pic": "(max-width: 700px) 90vw, 640px", "tour-img": CARD}
ASSETS = R / "src/assets"
GAL = {p["file"]: p["alt"] for a in load("gallery.json") for p in a["photos"]}


def srcset(p, w, h, root=PUB):
    return ", ".join(f"{PFX}{v} {vw}w" for v, vw in webp(p, w, h, root))


def webp(p, w, h, root=PUB):
    """WebP copies at 320, 640 and full width under public/_img/ (gitignored, made on each gen)."""
    out = []
    for vw in [x for x in (320, 640) if x < w] + [w]:
        rel = f"_img/{Path(p).with_suffix('')}-{vw}.webp"
        dst = PUB / rel
        if not dst.exists() or dst.stat().st_mtime < (root / p).stat().st_mtime:
            dst.parent.mkdir(parents=True, exist_ok=True)
            Image.open(root / p).convert("RGB").resize((vw, round(h * vw / w)), Image.LANCZOS).save(dst, "WEBP", quality=78)
        out.append((rel, vw))
    return out


def ratio(name):
    """--ar lets a flex row give photos of different shapes one height without cropping any."""
    w, h = Image.open(PUB / "img-night" / name).size
    return f"--ar:{w / h:.3f}"


def slot(name, cls="", eager=False):
    s = IMAGES[name]
    return img(s["src"], cls, eager, s.get("alt"))


def nav_label(i):
    return next(n for n in C["nav"] if n["id"] == i)


WA_SVG = ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm5.6 14.2c-.2.7-1.4 1.3-2 1.3-.5.1-1.2.1-1.9-.1a17 17 0 0 1-1.7-.6 13.3 13.3 0 0 1-5-4.5c-.4-.5-1-1.5-1-2.8 0-1.4.7-2 1-2.3.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .5l-.3.5-.4.5c-.1.1-.3.3-.1.6.2.3.7 1.2 1.6 2 1.1 1 2 1.3 2.3 1.4.3.1.5.1.6-.1l.9-1c.2-.3.4-.2.6-.1l2 1c.3.1.5.2.5.3.1.1.1.7-.1 1.4Z"/></svg>')
ARROW = '<span class="arrow" aria-hidden="true">→</span>'


def ga(event, **params):
    """Analytics hook read by the site's one click listener (src/components/Consent.astro)."""
    return f'data-ga="{event}"' + "".join(f' data-ga-{k}="{v}"' for k, v in params.items())


def wa(label, placement, extra="", msg=None):
    """msg: {he, ru, en} text prefilled in the chat, in the page language."""
    href = attr("href", {l: f"{WA}?text={urllib.parse.quote(msg[l])}" for l in LANGS}) if msg else f'href="{WA}"'
    return (f'<div class="wa-row {extra}"><a class="btn btn-wa" {href} target="_blank" rel="noopener" {ga("whatsapp_click", placement=placement)}>{WA_SVG}{t(label)}</a>'
            f'<a class="wa-num" href="tel:{TEL}" {ga("phone_click", placement=placement)}>{ltr(WA_NUM)}</a></div>')


HOME = C["home"]


def stick(o, cls=""):
    return f'<p class="stick {cls}">{t(o)}</p>'


def head(sticker, title, intro=None):
    p = f'<p class="lead">{t(intro)}</p>' if intro else ""
    return f'<div class="sh rv">{stick(sticker) if sticker else ""}<h2 class="h2">{t(title)}</h2>{p}</div>'


def filled(o, **kw):
    return {l: o[l].format(**kw) for l in LANGS}


def more_link(sec, href):
    """Link from a landing block to its full page; relative href keeps the visitor's language."""
    return f'<p class="more-link"><a class="btn btn-ghost" href="{href}">{t(sec["more"])} {ARROW}</a></p>'


def split_dash(o):
    """'Name — event' titles -> (name, event) per language, or None."""
    if all(" — " in o[l] for l in LANGS):
        return ({l: o[l].split(" — ", 1)[0] for l in LANGS}, {l: o[l].split(" — ", 1)[1] for l in LANGS})
    return None


def newest(items, field="year"):
    """Latest year first (a range counts by its end); same-year items keep file order, undated go last."""
    def key(i):
        v = i.get(field)
        y = [int(x) for x in re.findall(r"\d{4}", str(v["en"] if isinstance(v, dict) else v or ""))]
        return (not y, -max(y, default=0), -min(y, default=0))
    return sorted(items, key=key)


# ---------- sections ----------
club, hero, kids, fc = C["club"], C["hero"], C["kids"], C["kids"]["first_class"]
USED.append(IMAGES["logo"]["src"])
webp(IMAGES["logo"]["src"], 256, 256)  # the copy Header.astro and Footer.astro load


A11Y = {
    "film_pause": {"he": "עצירת הסרטון", "ru": "Остановить видео", "en": "Pause video"},
    "coach_video": {"he": "סרטון היכרות", "ru": "Видеопрофиль", "en": "Video profile"},
}


PAUSE = {"he": "עצירת אנימציות", "ru": "Остановить анимацию", "en": "Pause animations"}


def still_btn(cls=""):
    """night.js toggles every loop on the page; CSS shows it only where something loops."""
    return f'<button type="button" class="still-btn {cls}" aria-pressed="false" {attr("aria-label", PAUSE)}></button>'


def ga_video(vid, placement):
    v = VIDEOS[vid]  # KeyError: list the upload in content/videos.json first
    return (f'href="https://youtu.be/{vid}" data-video="{vid}" data-kind="{v["kind"]}" {attr("data-title", v["title"])} '
            f'{ga("video_play", video_id=vid, placement=placement)}')


def yt(vid, cls, label, placement):
    """A youtu.be link that the page's VideoModal plays in place; nothing from YouTube loads until the click."""
    return f'<a class="{cls}" {ga_video(vid, placement)}><span class="v-tri" aria-hidden="true"></span>{t(label)}</a>'


def mmss(vid):
    return f'{VIDEOS[vid]["duration"] // 60}:{VIDEOS[vid]["duration"] % 60:02d}'


def hero_sec():
    h, hh, film_id = hero["headline"], HOME["hero"], C["film"]["video"]
    h1 = ""
    for l in LANGS:
        a, b = h[l].split(". ", 1)
        head_, last = b.rsplit(" ", 1) if " " in b else ("", b)
        h1 += f'<span data-l="{l}">{one(l, a + ".")} {one(l, head_)} <mark>{one(l, last)}</mark></span>'
    hand = lambda o, cls: f'<p class="hw {cls}" aria-hidden="true">{t(o)}</p>' if o else ""
    pics = "".join(
        f'<figure class="shot c{i} px" style="--k:{k}px">{img("gallery/" + p["photo"], sizes=HALF, eager=True)}{hand(p.get("hand"), "")}</figure>'
        for i, (p, k) in enumerate(zip(hh["photos"], (30, 44)), 2))
    ring = {l: f'{club["name"][l]} · {HOME["join_title"][l]} · ' for l in LANGS}
    ringt = "".join(f'<text data-l="{l}" direction="ltr"><textPath href="#ring" textLength="350">{esc(ring[l])}</textPath></text>' for l in LANGS)
    words = {l: C["taglines"][1][l].rstrip(".").split(". ") for l in LANGS}
    # drawn by CSS: this strip is ornament, the tagline is real text in the proverb band below
    word = lambda i: "".join(f'<span data-l="{l}" data-w="{html.escape(words[l][i])}."></span>' for l in LANGS)
    group = "".join(f'<span class="mq-w">{word(i)}</span>' for i in range(len(words["ru"]))) + '<i class="mq-dot"></i>'
    return f'''
<section class="hero" id="top">
 <div class="wrap hero-g">
  <div class="hero-c">
   {stick(hero["eyebrow"])}
   <h1 class="h1">{h1}</h1>
   <p class="hero-p">{t(hero["subline"])}</p>
   <div class="cta-row">
    <a class="btn btn-wa btn-lg" href="{html.escape(hero["cta_primary"]["href"])}">{t(hero["cta_primary"])} {ARROW}</a>
    <a class="btn btn-ghost btn-lg hero-film" {ga_video(film_id, "hero")}><span class="play" aria-hidden="true"><span class="v-tri"></span></span><span>{t(C["film"]["title"])} · {ltr(mmss(film_id))}</span></a>
    <a class="btn btn-ghost btn-lg" href="{html.escape(hero["cta_secondary"]["href"])}">{t(hero["cta_secondary"])}</a>
   </div>
   <p class="hw hero-hw">{t(hh["hand"])}</p>
   <p class="hero-disc">{t(club["disciplines"])}</p>
  </div>
  <div class="collage">
   <figure class="shot c1 px" style="--k:-16px">{slot("hero", eager=True)}{hand(hh["main_hand"], "")}</figure>
   {pics}
   <div class="badge px" style="--k:60px" aria-hidden="true"><div class="bob"><svg class="spin" viewBox="0 0 150 150"><circle cx="75" cy="75" r="75"/><defs><path id="ring" d="M75,75 m-56,0 a56,56 0 1,1 112,0 a56,56 0 1,1 -112,0"/></defs>{ringt}</svg><b>{t(HOME["badge"])}</b></div></div>
  </div>
 </div>
 <div class="mq" aria-hidden="true"><div class="mq-t"><div class="mq-g">{group}</div><div class="mq-g">{group}</div></div></div>
 {still_btn("mq-still")}
</section>'''


def stories():
    st = HOME["stories"]
    items = ""
    for i in st["items"]:
        w, h = Image.open(ASSETS / "gallery" / i["photo"]).size
        thumb = webp("gallery/" + i["photo"], w, h, ASSETS)[0][0]
        # a CSS background: the ring is decoration beside its label
        items += (f'<li><a class="story" href="gallery/#album-{i["album"]}"><span class="ring"><span style="background-image:url({PFX}{thumb});background-position:{html.escape(i["pos"])}"></span></span>'
                  f'<span>{t(i["label"])}</span></a></li>')
    return f'''
<section class="stories" aria-labelledby="stories-t">
 <div class="wrap st-row">
  <div class="st-h"><h2 id="stories-t">{t(st["title"])}</h2><p>{t(st["sub"])}</p></div>
  <ul>{items}</ul>
 </div>
</section>'''


PROVERB = {"he": "ננאקורובי יאוקי · ליפול שבע פעמים, לקום שמונה", "ru": "Нанакороби яоки · упасть семь раз, подняться восемь", "en": "Nanakorobi yaoki · fall seven times, get up eight"}


def proverb():
    return (f'<div class="prov"><div class="wrap"><span class="prov-k kj" aria-hidden="true">七転八起</span>'
            f'<div><p class="prov-t">{t(C["taglines"][1])}</p><p class="prov-m">{t(PROVERB)}</p></div></div></div>')


def season():
    s = HOME["season"]
    # src/pages/[lang]/index.astro puts the latest championship posts at the marker
    return f'''
<section class="sec season" id="season">
 <div class="wrap">
  {head(s["sticker"], s["title"])}
  <!--SEASON-->
 </div>
</section>'''


def film():
    f, v, src = C["film"], HOME["video"], f"{PFX}videos/club-teaser"
    cards = ""
    for vid in v["ids"]:
        meta = VIDEOS[vid]
        w, h = Image.open(PUB / "videos" / meta["thumb"]).size
        cards += (f'<a class="vid rv" {ga_video(vid, "landing_video")}><span class="vid-th"><img src="{PFX}videos/{meta["thumb"]}" width="{w}" height="{h}" {attr("alt", meta["title"])} loading="lazy" decoding="async">'
                  f'<span class="play" aria-hidden="true"><span class="v-tri"></span></span><span class="vid-d">{ltr(mmss(vid))}</span></span><span class="vid-t">{t(meta["title"])}</span></a>')
    nav = nav_label("video")
    # night.js plays the loop only while in view; under reduced motion or Save-Data the poster stays
    return f'''
<section class="sec film" id="film">
 <div class="wrap">
  <div class="sh-row">
   {head({l: nav[l] for l in LANGS}, v["title"], f["intro"])}
   <a class="btn btn-ghost sec-go" href="video/">{t(filled(v["all"], n=len(VIDEOS)))} {ARROW}</a>
  </div>
  <div class="vids">
   <div class="vids-main rv">
    <div class="film-box">
     <video class="film-v" muted playsinline loop preload="none" poster="{src}.jpg" width="960" height="540" aria-hidden="true"><source src="{src}.webm" type="video/webm; codecs=av01.0.04M.08"><source src="{src}.mp4" type="video/mp4"></video>
     {yt(f["video"], "btn btn-wa btn-lg film-cta", f["cta"], "landing_film")}
     <button type="button" class="film-pause" aria-pressed="false" {attr("aria-label", A11Y["film_pause"])}></button>
    </div>
    <p class="vid-t">{t(VIDEOS[f["video"]]["title"])}</p>
   </div>
   <div class="vids-side">{cards}</div>
  </div>
 </div>
</section>'''


BEN_TONES = ("yel", "wht", "blu", "wht", "yel", "ink")


def parents():
    bens = "".join(
        f'<article class="ben {BEN_TONES[i % len(BEN_TONES)]} rv"><span class="ben-n" aria-hidden="true">{i + 1:02d}</span>'
        f'<h3 class="h3">{t(b["title"])}</h3><p>{t(b["text"])}</p></article>'
        for i, b in enumerate(kids["benefits"]))
    mos = "".join(f'<figure class="shot" style="{ratio(n)}">{img(n, "pic", sizes=HALF)}</figure>' for n in ["kids-coach.jpg", "rope-climb.jpg", "belt-class.jpg", "kids-belt-cheer.jpg"])
    st = C["success_triangle"]
    nav = nav_label("parents")
    return f'''
<section class="sec bone" id="parents">
 <div class="wrap">
  {head({l: nav[l] for l in LANGS}, kids["title"], kids["intro"])}
  <div class="jrow rv">{mos}</div>
  <div class="bens">{bens}</div>
  <p class="st-intro rv">{t(st["intro"])}</p>
  {TRIANGLE.replace("%BASE%", PFX)}
 </div>
</section>'''


RAIL_UI = {
    "all": {"he": "כולם", "ru": "Все", "en": "All"},
    "lead": {"he": "מאמנים בכירים", "ru": "Ведущие", "en": "Senior"},
    "title": {"he": "צוות המאמנים", "ru": "Команда тренеров", "en": "The coaching team"},
    "prev": {"he": "הקודם", "ru": "Назад", "en": "Previous"},
    "next": {"he": "הבא", "ru": "Дальше", "en": "Next"},
    "more": {"he": "לקריאה נוספת", "ru": "Подробнее", "en": "Read more"},
    "approach": {"he": "הגישה המקצועית והחינוכית", "ru": "Подход к тренировкам и воспитанию", "en": "Coaching approach"},
    "close": {"he": "סגירה", "ru": "Закрыть", "en": "Close"},
}


AVA_ZOOM = 2.0  # keep in step with .ava img scale() in night.css


def ava(c):
    # zoom origin that lands photo.face (centre of the face, as fractions of the portrait) in the circle's centre
    ph, z = c["photo"], AVA_ZOOM
    fx, fy = ph.get("face", (0.5, 0.2))
    w, h = Image.open(PUB / ph["src"]).size
    # where the face sits in the square before zooming: cover fits the shorter side, top-aligned and centred
    fx, fy = (fx, fy * h / w) if h >= w else (0.5 + (fx - 0.5) * w / h, fy)
    ox, oy = (min(max((0.5 - z * f) / (1 - z), 0), 1) * 100 for f in (fx, fy))
    cc = f'--cc:{c["color"]};' if "color" in c else ""
    return f'<span class="ava" style="{cc}--fo:{ox:.1f}% {oy:.1f}%" aria-hidden="true">{img(ph["src"], "ava-i", alt="")}</span>'


def initials(n):
    return {l: "".join(w[0] for w in n[l].replace("(", "").split()[:2]) for l in LANGS}


def rail_card(n, grp, grp_label):
    ph = n.get("photo")
    face = (img(ph["src"], "portrait", alt=n["name"]) if ph else
            f'<span class="mono" aria-hidden="true">{t(initials(n["name"]))}</span>')
    bio = f'<p class="rc-bio">{t(n["bio"])}</p>' if n.get("bio") else ""
    return (f'<li class="rc" data-grp="{grp}"><div class="rc-ph{" has-img" if ph else ""}">{face}</div>'
            f'<span class="rc-tag">{t(grp_label)}</span><h4 class="rc-n">{t(n["name"])}</h4>{bio}{coach_more(n, grp_label)}{coach_video(n)}</li>')


def coach_more(c, tag):
    if not c.get("about"):
        return ""
    pid = f'bio-{c["id"]}'
    paras = "".join(f"<p>{t(p)}</p>" for p in c["about"])
    appr = "".join(f"<p>{t(p)}</p>" for p in c.get("approach", []))
    if appr:
        q = "blockquote" if c.get("approach_own") else "div"
        appr = f'<h5 class="bio-h">{t(RAIL_UI["approach"])}</h5><{q} class="bio-appr">{appr}</{q}>'
    ph = c.get("photo")
    face = f'<figure class="dos-ph">{img(ph["src"], "portrait", alt=ph.get("alt", c["name"]))}</figure>' if ph else ""
    dan = c.get("dan_rank")
    dan = f'<span class="dos-dan">{t(dan)}</span>' if dan and not dan.get("placeholder") else ""
    return (f'<button type="button" class="bio-more" popovertarget="{pid}">{t(RAIL_UI["more"])}</button>'
            f'<div class="bio-pop" id="{pid}" popover><button type="button" class="bio-x" popovertarget="{pid}" popovertargetaction="hide" {attr("aria-label", RAIL_UI["close"])}>×</button>'
            f'<div class="dos">{face}<div class="dos-b"><span class="kj dos-kj" aria-hidden="true">師</span>'
            f'<span class="rc-tag">{t(tag)}</span><h4 class="bio-n">{t(c["name"])}</h4>{dan}'
            f'<p class="dos-lead">{t(c["bio"])}</p>{paras}{appr}</div></div></div>')


def coach_video(c):
    return yt(c["youtube"], "coach-vid", A11Y["coach_video"], "coach") if c.get("youtube") else ""


def coaches():
    co, hc = CO, HOME["coaches"]

    def grp(g):
        return [c for c in COACHES if c["group"] == g]

    def photo(c):
        ph = c["photo"]
        if isinstance(ph, dict) and ph.get("src"):
            return f'<div class="coach-ph">{img(ph["src"], "portrait", alt=ph["alt"])}</div>'
        return f'<div class="coach-ph"><span class="mono" aria-hidden="true">{t(initials(c["name"]))}</span></div>'
    cards = "".join(f'''
   <article class="coach rv">
    {photo(c)}
    <div class="coach-b"><p class="role">{t(c["role"])}</p><h3 class="h3 coach-n">{t(c["name"])}</h3>{coach_video(c)}
    <p class="bio">{t(c["bio"])}</p>{coach_more(c, c["role"])}<p class="dan">{t(c["dan_rank"])}</p></div></article>'''
                    for c in grp("main"))
    groups = [("lead", RAIL_UI["lead"], grp("lead"))] + [(r["group"], r["title"], grp(r["group"])) for r in co["roster"]]
    rail = "".join(rail_card(n, k, lab) for k, lab, ns in groups for n in ns)
    chips = (f'<button type="button" class="chip" data-grp="" aria-pressed="true">{t(RAIL_UI["all"])}</button>'
             + "".join(f'<button type="button" class="chip" data-grp="{k}" aria-pressed="false">{t(lab)}</button>' for k, lab, _ in groups))
    tp = co["team_photo"]
    faces = "".join(ava(c) for c in COACHES if c.get("photo", {}).get("src"))
    return f'''
<section class="sec bone" id="coaches">
 <div class="wrap">
  <div class="sq-top rv">
   <figure class="sq-ph shot">{img(tp["src"], "pic", alt=tp["alt"])}<p class="hw" aria-hidden="true">{t(hc["hand"])}</p></figure>
   <div class="sh">{stick(co["title"], "ink")}<h2 class="h2">{t(hc["title"])}</h2><p class="lead">{t(co["intro"])}</p><p class="founded">{t(co["founded_note"])}</p>
    <div class="avas">{faces}</div><p class="avas-n">{t(filled(hc["count"], n=len(COACHES)))}</p></div>
  </div>
  <div class="c-grid">{cards}</div>
  <div class="rail-wrap" id="team-rail">
   <div class="rail-top"><h3 class="h3 grp" id="rail-t">{t(RAIL_UI["title"])}</h3>
    <div class="rail-nav"><button type="button" class="rail-btn" data-dir="-1" {attr("aria-label", RAIL_UI["prev"])}>‹</button><button type="button" class="rail-btn" data-dir="1" {attr("aria-label", RAIL_UI["next"])}>›</button></div></div>
   <div class="chips" role="group" aria-labelledby="rail-t">{chips}</div>
   <ul class="rail" tabindex="0" aria-labelledby="rail-t">{rail}</ul>
  </div>
  <p class="sec-go"><a class="btn btn-dark" href="about/">{t(hc["all"])} {ARROW}</a></p>
 </div>
</section>'''


def achievements():
    a = C["achievements"]
    stats = "".join(f'<div class="stat rv"><span class="num">{num(s["value"])}</span><p>{t(s["label"])}</p></div>' for s in a["stats"])
    hls = ""
    for h in newest(a["highlights"])[:3]:
        sp = split_dash(h["title"])
        title = (f'<span class="hl-who">{t(sp[0])}</span><h3 class="h3 hl-t">{t(sp[1])}</h3>' if sp
                 else f'<h3 class="h3 hl-t">{t(h["title"])}</h3>')
        hls += f'<article class="hl hl-{h["kind"]} rv"><span class="hl-y">{ltr(h["year"])}</span>{title}<p>{t(h["detail"])}</p></article>'
    nav = nav_label("achievements")
    return f'''
<section class="sec ach" id="achievements">
 <div class="wrap">
  {head({l: nav[l] for l in LANGS}, a["title"], a["intro"])}
  <div class="stats">{stats}</div>
  <div class="hl-grid">{hls}</div>
  {more_link(a, "achievements/")}
 </div>
</section>'''


def history():
    hi = C["history"]
    items = "".join(f'<li class="tl-i rv"><span class="tl-y">{ltr(i["year"])}</span><h3 class="h3 tl-t">{t(i["title"])}</h3><p>{t(i["text"])}</p></li>' for i in hi["items"][:3])
    pics = "".join(f'<figure class="shot" style="{ratio(n)}">{img(n, "pic", sizes=HALF)}</figure>' for n in ("camp-group.jpg", "tour-north-hall.jpg"))
    return f'''
<section class="sec bone" id="history">
 <div class="wrap">
  {head(None, hi["title"], hi["intro"])}
  <p class="lineage">{t(hi["lineage_note"])}</p>
  <div class="hist">
   <div class="hist-pics">{pics}</div>
   <ol class="tl">{items}</ol>
  </div>
  {more_link(hi, "history/")}
 </div>
</section>'''


def tournaments():
    to = C["tournaments"]
    bg = {"north-2025": "tour-north-hall.jpg", "north-2022": "tour-kids-bout.jpg", "fight-sim-2026": "tour-kids-referee.jpg"}
    cards = ""
    for o in newest(to["organized"]):
        part = f'<span class="tour-num">{num(o["participants"])}</span>' if o["participants"] else ""
        cards += (f'<article class="tour rv">{img(bg[o["id"]], "tour-img")}<div class="tour-tags"><span class="tag">{ltr(o["year"])}</span>{part}</div>'
                  f'<h3 class="h3 tour-t">{t(o["name"])}</h3><p class="tour-pl">{t(o["place"])}</p><p>{t(o["text"])}</p></article>')
    return f'''
<section class="sec blue" id="tournaments">
 <div class="wrap">
  {head(None, to["title"], to["intro"])}
  <div class="t-grid">{cards}</div>
  <article class="sumo rv"><h3 class="h3 sumo-t">{t(to["sumo"]["title"])}</h3><p>{t(to["sumo"]["text"])}</p></article>
  {more_link(to, "tournaments/")}
 </div>
</section>'''


def news():
    n = nav_label("news")
    # src/pages/[lang]/index.astro puts the newest posts at the marker
    return f'''
<section class="sec" id="news">
 <div class="wrap">
  {head({l: n[l] for l in LANGS}, HOME["news_title"])}
  <!--NEWS-->
 </div>
</section>'''


def camps():
    ca = C["camps"]
    cards = ""
    for c in newest(ca["recent"], "when"):
        first, *rest = c["photos"]
        more = "".join(f'<figure class="shot" style="{ratio(p)}">{img(p, "pic", sizes=HALF)}</figure>' for p in rest)
        cards += (f'<article class="camp rv"><div class="camp-mo"><figure class="shot">{img(first, "pic")}</figure><div class="jrow">{more}</div></div>'
                  f'<div class="camp-b"><span class="tag">{t(c["when"])}</span><h3 class="h2">{t(c["title"])}</h3><p>{t(c["text"])}</p></div></article>')
    js = "".join(f'<li class="js-i rv"><span class="js-w">{t(h["when"])}</span><h4 class="h4">{t(h["place"])}</h4><p>{t(h["text"])}</p></li>' for h in newest(ca["history"], "when"))
    soon = t(ca["upcoming"])
    return f'''
<section class="camps" id="camps">
 <div class="sec">
  <div class="wrap camp-list">
   {head(None, ca["title"])}{cards}{f'<p class="more-ph">{soon}</p>' if soon else ""}
  </div>
 </div>
 <div class="jsport">
  <div class="sec yellow">
   <div class="wrap">
    <h3 class="h2">{t(ca["history_title"])}</h3>
    <p class="lead">{t(ca["history_intro"])}</p>
    <ol class="js-grid">{js}</ol>
   </div>
  </div>
 </div>
</section>'''


def life():
    """The blue band near the top; the camps themselves are told further down, at #camps."""
    ca, hc = C["camps"], HOME["camps"]
    pol = "".join(f'<li><figure>{img("gallery/" + p["photo"], sizes="360px")}<figcaption class="hw">{t(p["hand"])}</figcaption></figure></li>' for p in hc["polaroids"])
    chips = "".join(f'<li>{t({l: c["title"][l] + " · " + c["when"][l] for l in LANGS})}</li>' for c in newest(ca["recent"], "when"))
    return f'''
<section class="sec blue life" id="life">
 <div class="wrap sh-row">
  <div class="sh rv">{stick(ca["title"])}<h2 class="h2">{t(hc["title"])}</h2></div>
  <p class="lead">{t(ca["intro"])}</p>
 </div>
 <div class="pols" role="group" tabindex="0" {attr("aria-label", ca["title"])}><div class="pols-t"><ul>{pol}</ul><ul aria-hidden="true">{pol}</ul></div></div>
 <div class="wrap life-row"><ul class="life-chips">{chips}</ul><a class="btn btn-dark" href="#camps">{t(hc["all"])} {ARROW}</a>{still_btn()}</div>
</section>'''


SCHED_UI = C["ui"]["schedule"]
DAY_SHORT = {"he": ["א׳", "ב׳", "ג׳", "ד׳", "ה׳", "ו׳"], "ru": ["Вс", "Пн", "Вт", "Ср", "Чт", "Пт"], "en": ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri"]}
VENUE_COLOR = {"ein-hayam": "#5aa9e6", "ironi-alef": "#e0414a", "leo-baeck-hadar": "#4fbf7f", "dror-school": "#a47be0",
               "ben-gurion-haifa": "#e6a23c", "reali-ahuza": "#3cc8c8", "ramot-haifa": "#d65db1", "barkai": "#8bc34a",
               "leo-baeck-center": "#f06f3c", "carmel-netiv-eliezer": "#c9b458", "yizreelia": "#6d8cff", "tchernichovsky-haifa": "#5fd3a0",
               "beit-yehoshua-nesher": "#ff8fa3", "rabin-nesher": "#b388ff", "misholim-atlit": "#ffd166"}


def city(v):
    return {l: v["address"][l].rsplit(", ", 1)[-1] for l in LANGS}


def by_city():
    """[(city, [(key, venue)])] in content/venues.json order."""
    out = {}
    for k, v in VENUES.items():
        out.setdefault(v["address"]["en"].rsplit(", ", 1)[-1], (city(v), []))[1].append((k, v))
    return list(out.values())


def grade_range(s):
    # mirrors gradeRange() in src/lib/schedule-changes.mjs
    if s.get("audience") == "adults":
        return "18-18"
    g = s["grades"]
    return f'{g[0]}-{g[1] if g[1] is not None else 12}' if g else ""


def grade_label(g):
    a, b = g
    L = SC["grade_letters_he"]
    if a == 0 and b == 1:
        return {"he": "גנים + כיתה א׳", "ru": "Детский сад и 1 класс", "en": "Kindergarten + grade 1"}
    if a == 0 and b == 0:
        return {"he": "גן", "ru": "Детский сад", "en": "Kindergarten"}
    if b is None:
        return {"he": f"כיתות {L[a]} ומעלה", "ru": f"{a} класс и старше", "en": f"Grade {a}+"}
    return {"he": f"כיתות {L[a]}–{L[b]}", "ru": f"{a}–{b} класс", "en": f"Grades {a}–{b}"}


def venue_panel(k, coach_ids):
    """The card that heads the week when one hall is picked."""
    v = VENUES[k]
    who = "".join(f'<span class="vp-coach">{ava(c)}<span><small>{t(SCHED_UI["coach_q"])}</small>{t(c["name"])}</span></span>'
                  for c in COACHES if c["id"] in coach_ids)
    return (f'<div class="vp" data-vp="{k}" hidden><div class="vp-h"><div><h3 class="h3">{t({l: v[l] for l in LANGS})}</h3><p class="v-addr">{t(v["address"])}</p></div>{who}</div>'
            f'<div class="vp-act"><a class="btn btn-wa" href="#lead" data-hall="{k}">{t(HOME["schedule"]["want"])}</a>'
            f'<a class="btn btn-ghost" href="venues/{k}/">{t(HOME["schedule"]["map"])}</a>{cal(k, "btn btn-ghost")}</div></div>')


def schedule():
    sc, U = C["schedule"], SCHED_UI
    coaches = {c["id"]: c for c in COACHES if c["id"] in SCHEDS}
    first = {cid: {l: c["name"][l].split()[0] for l in LANGS} for cid, c in coaches.items()}
    order = list(SCHEDS)

    def row(cid, i, s):
        sd, c = SCHEDS[cid], coaches[cid]
        kind = sd["kinds"][s["kind"]]
        meta = f'<span class="ses-kind k-{s["kind"]}">{t(kind)}</span>' if kind["en"] else ""
        # Natanel's school-project subgroups differ only by time, so only the Olympic class shows its number
        if s.get("subgroup") and s["kind"] == "olympic-class":
            meta += f'<span class="ses-kind">{t({l: {"he": "קבוצה", "ru": "Группа", "en": "Group"}[l] + " " + str(s["subgroup"]) for l in LANGS})}</span>'
        aud = s.get("audience")
        if aud and aud != "adults":
            meta += f'<span class="ses-kind k-aud">{t(sd["audiences"][aud])}</span>'
        if s.get("note"):
            meta += f'<span class="ses-note">{t(s["note"])}</span>'
        grade = t(sd["audiences"]["adults"]) if aud == "adults" else t(grade_label(s["grades"])) if s["grades"] else ""
        # night.js adds the day and time on click; the hall is there even without JS
        href = attr("href", {l: f"{WA}?text={urllib.parse.quote(U['wa_msg'][l] + VENUES[s['venue']][l])}" for l in LANGS})
        # markers: the landing page slots dated changes (content/schedule-changes) in at build; key = sessionKey()
        return (f'<li class="ses" data-v="{html.escape(s["venue"])}" data-g="{grade_range(s)}" data-c="{cid}" style="--cc:{c["color"]}"><!--SES {cid}#{i}-->'
                f'{ava(c)}<span class="ses-time">{ltr(s["start"] + "–" + s["end"])}</span><span class="ses-grade">{grade}</span>'
                + (f'<span class="ses-meta">{meta}</span>' if meta else "") +
                f'<span class="ses-coach vh">{t(c["name"])}</span>'
                f'<a class="ses-wa" {href} target="_blank" rel="noopener" {attr("aria-label", U["join"])} {ga("whatsapp_click", placement="schedule", venue=html.escape(s["venue"]))}>{WA_SVG}</a></li>')

    at = {}
    for cid, sd in SCHEDS.items():
        for x in sd["sessions"]:
            at.setdefault(x["venue"], []).append(cid)
    halls = sorted(at, key=lambda k: -len(at[k]))
    pill = lambda k, label, n: f'<button type="button" class="vb" data-venue="{k}" aria-pressed="{str(not k).lower()}">{t(label)}<b>{n}</b></button>'
    pills = pill("", U["all"], sum(map(len, at.values()))) + "".join(pill(k, {l: VENUES[k][l] for l in LANGS}, len(at[k])) for k in halls)
    panels = "".join(venue_panel(k, set(at[k])) for k in halls)
    hs = HOME["schedule"]
    nav = nav_label("schedule")
    sticker = {l: f'{nav[l]} · {U["heading"][l]}' for l in LANGS}
    days = ""
    for d in range(6):
        groups = {}
        ses = [(cid, i, x) for cid, sd in SCHEDS.items() for i, x in enumerate(sd["sessions"]) if x["day"] == d]
        for cid, i, s in sorted(ses, key=lambda r: (r[2]["start"], order.index(r[0]))):
            groups.setdefault(s["venue"], []).append(row(cid, i, s))
        vgs = "".join(f'<section class="vg"><h4 class="vg-h">{t({l: VENUES[k][l] for l in LANGS})}<span class="vg-city">{t(city(VENUES[k]))}</span><a class="vg-go" href="#lead" data-hall="{k}">{t(BR_UI["form"])}</a><a class="vg-go" href="#v-{k}">{t(BR_UI["route"])}</a></h4>'
                      f'<ul class="ses-list">{"".join(rows)}</ul></section>' for k, rows in groups.items())
        name = {l: SC["days"][l][d] for l in LANGS}
        short = {l: DAY_SHORT[l][d] for l in LANGS}
        days += (f'<section class="day" data-day="{d}"><h3 class="day-h"><span class="day-abbr" aria-hidden="true">{t(short)}</span><span>{t(name)}</span><span class="day-today">{t(U["today"])}</span></h3>'
                 f'<div class="day-b"><ul class="ses-list ses-xl"><!--SES_X {d}--></ul><div class="vgs">{vgs}</div><p class="day-none">{t(U["none_day"])}</p></div></section>')
    tabs = "".join(f'<button type="button" class="tab" data-tab="{d}" aria-pressed="false">{t({l: DAY_SHORT[l][d] for l in LANGS})}</button>' for d in range(6))
    grades = [(-1, U["all"])] + [(0, {"he": "גן", "ru": "Сад", "en": "KG"})] + [
        (g, {"he": SC["grade_letters_he"][g] + ("+" if g == 8 else ""), "ru": f"{g}{'+' if g == 8 else ''}", "en": f"{g}{'+' if g == 8 else ''}"}) for g in range(1, 9)] + [
        (18, U["adults"])]
    gchips = "".join(f'<button type="button" class="chip" data-grade="{g}" {ga("schedule_filter", grade=g)} aria-pressed="{str(g == -1).lower()}">{t(lab)}</button>' for g, lab in grades)
    cchips = f'<button type="button" class="chip" data-coach="" {ga("schedule_filter", coach="all")} aria-pressed="true">{t(U["all"])}</button>' + "".join(
        f'<button type="button" class="chip cchip" data-coach="{cid}" {ga("schedule_filter", coach=cid)} aria-pressed="false">{ava(coaches[cid])}{t(first[cid])}</button>' for cid in order)
    # 15 venues don't fit a chip row on a phone; a native select grouped by city does
    vopts = f'<option value="" {attr("label", U["all"])}>{U["all"]["en"]}</option>' + "".join(
        f'<optgroup {attr("label", c)}>' + "".join(f'<option value="{k}" {attr("label", {l: v[l] for l in LANGS})}>{esc(v["en"])}</option>' for k, v in vs) + '</optgroup>'
        for c, vs in by_city())
    vals = "".join(f'<span data-l="{l}">{" · ".join(SC["values"][l])}</span>' for l in LANGS)
    msg = "".join(f'<span data-l="{l}" class="wa-msg" hidden>{esc(U["wa_msg"][l])}</span>' for l in LANGS)
    return f'''
<section class="sec sched-sec" id="schedule">
 <div class="wrap">
  <div class="sh-row">
   <div class="sh rv">{stick(sticker)}<h2 class="h2">{t(hs["title"])}</h2></div>
   <p class="lead">{t(filled(hs["lead"], n=len(halls)))}</p>
  </div>
  <p class="sc-slogan">{t(SC["slogan"])}</p>
  <div class="sc-filters">
   <div class="fl"><p class="fl-q" id="fl-grade">{t(U["grade_q"])}</p><div class="chips" role="group" aria-labelledby="fl-grade">{gchips}</div></div>
   <div class="fl"><p class="fl-q" id="fl-coach">{t(U["coach_q"])}</p><div class="chips" role="group" aria-labelledby="fl-coach">{cchips}</div></div>
  </div>
  <p class="sc-count vh" aria-live="polite">{t(U["count"])}<b></b></p>
  <!--SCHED_CHANGES-->
  <div class="finder">
   <div class="halls">
    <p class="fl-q" id="fl-venue">{t(U["venue_q"])}</p>
    <div class="vbs" role="group" aria-labelledby="fl-venue">{pills}</div>
    <select class="fl-sel" data-venue-sel aria-labelledby="fl-venue">{vopts}</select>
   </div>
   <div class="board">
    {panels}
    <div class="tabs" role="group" {attr("aria-label", U["days"])}>{tabs}</div>
    <div class="week" id="week">{days}</div>
    <div class="sc-none">{t(U["none_all"])}{wa(C["kids"]["first_class"]["cta"], "schedule_none")}</div>
   </div>
  </div>
  <p class="niv">{t(sc["nivheret_note"])}</p>
  <p class="sc-vals">{vals}</p>
  <p class="sc-others">{t(U["others"])}</p>
  {msg}
 </div>
</section>'''


def first_class():
    def step(i, s):
        h = t(s["title"])
        h = f'<a href="{s["href"]}">{h}</a>' if s.get("href") else h
        return f'<li class="fs"><span class="fs-n" aria-hidden="true">{i:02d}</span><h3 class="h4">{h}</h3><p>{t(s["text"])}</p></li>'
    steps = "".join(step(i, s) for i, s in enumerate(fc["steps"], 1))
    bring = "".join(f'<li>{t(x)}</li>' for x in fc["bring"])
    expect = "".join(f'<li>{t(x)}</li>' for x in fc["expect"])
    # price and judogi stay placeholders (t() drops them) until the owner confirms
    notes = "".join(f'<p class="fc-note">{n}</p>' for n in map(t, [fc["price"], fc["judogi"], *fc["open_questions"]]) if n)
    pics = "".join(f'<figure class="shot" style="{ratio(n)}">{img(n, "pic", sizes=HALF)}</figure>' for n in ("result-jfp-mascot.jpg", "result-kids-certificates.jpg"))
    return f'''
<section class="sec yellow join-sec" id="first-class">
 <div class="wrap">
  <div class="sh rv">{stick(fc["title"], "ink")}<h2 class="h2 giant">{t(HOME["join_title"])}</h2><p class="lead">{t(fc["who"])}</p></div>
  <ol class="fsteps rv">{steps}</ol>
  <div class="fc rv">
   <div class="fc-main">
    <div class="fc-cols">
     <div><h3 class="h4">{t(fc["bring_title"])}</h3><ul class="dl">{bring}</ul></div>
     <div><h3 class="h4">{t(fc["expect_title"])}</h3><ol class="nl">{expect}</ol></div>
    </div>
    {notes}
    {wa(fc["cta"], "first_class", msg=fc["cta"]["message"])}
   </div>
   <div class="jrow">{pics}</div>
  </div>
 </div>
</section>'''


BR_UI = {"days": {"he": "ימי אימון", "ru": "Дни тренировок", "en": "Training days"},
         "bus": {"he": "איך מגיעים באוטובוס", "ru": "Как доехать на автобусе", "en": "Bus directions"},
         "route": {"he": "איך מגיעים ←", "ru": "Как добраться →", "en": "Directions →"},
         "form": {"he": "השארת פרטים", "ru": "Оставить заявку", "en": "Sign up"},
         "cal": {"he": "הוספה ליומן", "ru": "В календарь", "en": "Add to calendar"},
         "group": {"he": "קבוצת הוואטסאפ של האולם", "ru": "Группа зала в WhatsApp", "en": "Venue WhatsApp group"}}

LEAD_UI = C["ui"]["lead"]


def lead_form():
    U, ep = LEAD_UI, C["contact"]["lead_endpoint"]
    opts = f'<option value="" {attr("label", U["any"])}>{esc(U["any"]["en"])}</option>' + "".join(
        f'<optgroup {attr("label", c)}>' + "".join(
            f'<option value="{k}" {attr("label", {l: v[l] for l in LANGS})}' + (f' data-group="{html.escape(v["whatsapp_group"])}"' if v.get("whatsapp_group") else "") + f'>{esc(v["en"])}</option>'
            for k, v in vs) + '</optgroup>'
        for c, vs in by_city())
    ok = "".join(f'<span data-l="{l}">{one(l, U["consent"][l])} <a href="%BASE%{l}/privacy/">{U["privacy"][l]}</a></span>' for l in LANGS)
    send, icon = (U["send"], "") if ep else (U["send_wa"], WA_SVG)
    radio = lambda v: f'<label class="lf-r"><input type="radio" name="who" value="{v}" required>{t(U[v])}</label>'
    # without an endpoint the form hands everything to WhatsApp, so it works with no backend
    return f'''
  <div class="lf rv" id="lead">
   <h3 class="h3">{t(U["title"])}</h3><p class="lead">{t(U["intro"])}</p>
   <form class="lf-f" id="lead-f" data-endpoint="{html.escape(ep)}" data-wa="{WA}" {attr("data-tpl", U["tpl"])} {attr("data-after", U["after"])} {attr("data-bad-phone", U["bad_phone"])}>
    <label>{t(U["name"])}<input name="name" required maxlength="80" autocomplete="name"></label>
    <label>{t(U["phone"])}<input name="phone" type="tel" required maxlength="20" autocomplete="tel" dir="ltr"></label>
    <fieldset class="lf-who"><legend>{t(U["who"])}</legend>{radio("child")}{radio("adult")}</fieldset>
    <label>{t(U["age"])}<input name="age" type="number" required min="3" max="99" inputmode="numeric"></label>
    <label class="lf-wide">{t(U["hall"])}<select name="hall">{opts}</select></label>
    <label class="lf-wide">{t(U["message"])}<textarea name="message" rows="3" maxlength="1000"></textarea></label>
    <label class="vh" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>
    <label class="lf-ok"><input type="checkbox" name="consent" value="yes" required>{ok}</label>
    <button class="btn btn-wa btn-lg" type="submit">{icon}{t(send)}</button>
   </form>
   <div class="lf-done" id="lead-done" tabindex="-1" hidden>
    <p class="lf-ok-msg">{t(U["done"])}</p><p class="lf-wa-msg">{t(U["done_wa"])}</p>
    <div class="wa-row"><a class="btn btn-wa" href="{WA}" target="_blank" rel="noopener" data-after-wa {ga("whatsapp_click", placement="lead_done")}>{WA_SVG}{t(C["contact"]["whatsapp_cta"]["label"])}</a>
    <a class="soc" href="" target="_blank" rel="noopener" data-after-group hidden {ga("whatsapp_click", placement="lead_group")}>{t(BR_UI["group"])}</a></div>
   </div>
  </div>'''


def hall_group(k, v):
    # the owner adds whatsapp_group to a venue once its group exists
    g = v.get("whatsapp_group")
    return f'<a href="{html.escape(g)}" target="_blank" rel="noopener" {ga("whatsapp_click", placement="venue_group", venue=k)}>{t(BR_UI["group"])}</a>' if g else ""


def cal(k, cls=""):
    # src/pages/[lang]/schedule/[venue].ics.ts: the venue's weekly classes
    c = f'class="{cls}" ' if cls else ""
    return f'<a {c}{attr("href", {l: f"{PFX}{l}/schedule/{k}.ics" for l in LANGS})}>{t(BR_UI["cal"])}</a>'


def branches():
    b = C["branches"]
    v = ""
    for c, vs in by_city():
        v += f'<h3 class="v-city">{t(c)}</h3><div class="venues v4">'
        for k, vn in vs:
            ds = sorted({s["day"] for sc in SCHEDS.values() for s in sc["sessions"] if s["venue"] == k})
            days = "".join(f'<span data-l="{l}">{" · ".join(DAY_SHORT[l][d] for d in ds)}</span>' for l in LANGS)
            v += (f'<article class="venue rv" id="v-{k}" style="--vc:{VENUE_COLOR[k]}">'
                  f'<h4 class="h3"><a href="venues/{k}/">{t({l: vn[l] for l in LANGS})}</a></h4><p class="v-addr">{t(vn["address"])}</p><p class="v-note">{t(BR_UI["days"])}: {days}</p>'
                  f'<div class="v-links"><a href="#lead" data-hall="{k}">{t(BR_UI["form"])}</a>{cal(k) if ds else ""}{hall_group(k, vn)}</div></article>')
        v += '</div>'
    nb = "".join(f'<li>{t(n["name"])}</li>' for n in b["neighbourhoods"])
    return f'''
<section class="sec" id="branches">
 <div class="wrap">
  {head(None, b["title"], b["intro"])}
  {v}
  <!--VENUE_MAP-->
  <ul class="hoods rv">{nb}</ul>
 </div>
</section>'''


def contact():
    co = C["contact"]
    # the WhatsApp row already shows the club number
    phones = "".join(f'<li><span>{t(p["name"])}</span><a href="tel:{p["tel"]}" {ga("phone_click", placement="contact")}>{ltr(p["phone"])}</a></li>' for p in co["phones"] if p["phone"] != WA_NUM)
    soc = ""
    for s in co["social"]:
        if s.get("placeholder"):
            soc += t(s)
        else:
            lab = esc(s["label"]) + (f' <bdi dir="ltr">{esc(s["handle"])}</bdi>' if s.get("handle") else "")
            soc += f'<a class="soc" href="{html.escape(s["url"])}" target="_blank" rel="noopener" {ga("social_click", network=s["id"])}>{lab} {ARROW}</a>'
    return f'''
<section class="sec contact" id="contact">
 <div class="wrap">
  {head(None, co["title"], co["text"])}
  <div class="ct-grid">
   <div class="ct-card rv">
    {wa(co["whatsapp_cta"]["label"], "contact", "wa-big")}
    {f'<ul class="phones">{phones}</ul>' if phones else ""}
    <p class="mail"><a href="mailto:{html.escape(co["email"]["value"])}">{ltr(co["email"]["value"])}</a></p>
    <div class="socs">{soc}</div>
   </div>
   <figure class="ct-pic shot rv">{slot("contact_pic", "pic")}</figure>
  </div>
  {lead_form()}
  {more_link(co, "contact/")}
 </div>
</section>'''


# ---------- success triangle embed ----------
src = (HERE / "success-triangle.html").read_text()
st_css = src[src.index("/* ---------- embeddable section ---------- */"):src.index("/* social-image renders")]
st_sec = src[src.index('<section class="success-triangle"'):src.index("</section>", src.index('<section class="success-triangle"')) + len("</section>")]
st_sec = st_sec.replace('<section class="success-triangle"',
                        '<section class="success-triangle rv" data-theme="night" style="--st-paper:var(--ink-2);--st-ink:var(--paper);--st-text:var(--paper-2);--st-accent:var(--red-3);--st-blossom:#e9a0a8;--st-card:var(--ink-3);--st-kanji:kj;--st-head:var(--body)"', 1)
# petals lie still on the site: endless motion would need a pause control (WCAG 2.2.2)
st_css, n = re.subn(r"\.st-fall\{animation:st-sway[^}]*\}\n?", "", st_css)
assert n == 1
# inside the site the section needs no brand label above or below it
st_sec = re.sub(r'\s*<p class="st-eyebrow">.*?</p>', "", st_sec, flags=re.S)
st_sec = re.sub(r'\s*<footer class="st-foot">.*?</footer>', "", st_sec, flags=re.S)
# the embedded base64 logo weighed ~90 KB in every page load; serve it as a cached file instead
m = re.search(r'src="data:image/png;base64,([^"]+)"', st_sec)
(PUB / "_img").mkdir(exist_ok=True)
Image.open(io.BytesIO(base64.b64decode(m[1]))).save(PUB / "_img/triangle-logo.webp", "WEBP", quality=85)
st_sec = st_sec.replace(m[0], 'src="%BASE%_img/triangle-logo.webp"')
TRIANGLE = kanji(st_sec, "brush")

CSS = (HERE / "night.css").read_text()
LEAD_JS = (HERE / "lead.js").read_text()
JS = (HERE / "night.js").read_text() + "\n" + LEAD_JS



def render(site):
    global SITE, PFX
    SITE, PFX = site, ("%BASE%" if site else "")  # the site build swaps in its base path
    body = kanji('<main id="main" class="kom">' + hero_sec() + stories() + life() + season() + coaches() + news() + schedule() + film() + first_class() + proverb() + parents() + camps() + achievements() + history() + tournaments() + branches() + contact() + "\n</main>", "mincho")
    return body + kanji_defs(body)


body = render(True)

(R / "src/generated").mkdir(parents=True, exist_ok=True)


def portrait(src):
    w, h = Image.open(PUB / src).size
    return {"src": src, "srcset": srcset(src, w, h), "w": w, "h": h}


# /about/ draws the same portraits, from the WebP copies made here
shots = {c["id"]: portrait(c["photo"]["src"]) for c in COACHES if c.get("photo", {}).get("src")}
(R / "src/generated/coach-img.json").write_text(json.dumps(shots | {"team": portrait(CO["team_photo"]["src"])}))
(R / "src/generated/landing.html").write_text(body)
# drop the in-place language switcher: on the site each language is its own URL
site_js, n = re.subn(r"  // the real site has one URL.*?\n  }\n", "", JS, count=1, flags=re.S)
assert n == 1 and "data-set-lang" not in site_js
(R / "src/generated/landing.js").write_text(site_js)
# /contact/ draws the same form and runs the same script
(R / "src/generated/lead.html").write_text(lead_form())
(R / "src/generated/lead.js").write_text(LEAD_JS)
(R / "src/styles/landing.css").write_text(CSS + "\n" + st_css)
print(len(body), "bytes body;", len(set(USED)), "images")

if PREVIEW:
    out = ('<title>Unifight Dojo Night</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
           # the site self-hosts these through Astro; this local file can only borrow them
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Unbounded:wght@900&amp;family=Onest:wght@400..800&amp;family=Caveat:wght@700&amp;family=Rubik:wght@400..900&amp;display=swap">\n'
           + "<style>\n" + (R / "src/styles/tokens.css").read_text() + (R / "src/styles/global.css").read_text() + CSS + "\n" + st_css + "</style>\n" + render(False) + "\n<script>\n" + JS + "</script>\n")
    PREVIEW.mkdir(parents=True, exist_ok=True)
    (PREVIEW / "night.html").write_text(out)
    print("preview:", PREVIEW / "night.html", "(images: publish with root=public/)")
