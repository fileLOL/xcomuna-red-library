#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genera l'SEO estàtic de XCOMUNA // RED LIBRARY.

Llegeix data/books.json i genera:
  - llibres/<id>/index.html      (una pàgina indexable per llibre)
  - sitemap.xml / robots.txt / 404.html
  - assets/og-image.png i assets/apple-touch-icon.png
  - injecta el catàleg prerenderitzat i l'ItemList JSON-LD a index.html

Ús:  python generate_seo.py
"""

import datetime
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
BASE = "https://xcomuna.vercel.app"
FONTS_HREF = (
    "https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600;700"
    "&family=Space+Grotesk:wght@400;500;600;700&display=swap"
)

STATUS_LABELS = {
    "llegible-reportat": "Lectura reportada*",
    "pendent": "Pendent de verificació",
    "text-pendent": "Text pendent d'extreure",
    "pagina-font": "Pàgina de la font",
    "sense-pdf": "Sense PDF directe",
    "duplicat": "Referència duplicada",
}
LANGS = {"ca": "Català", "es": "Castellà", "en": "Anglès"}
PENDING_STATUSES = ("pendent", "text-pendent")

E = html.escape


def load_books():
    with open(ROOT / "data" / "books.json", encoding="utf-8") as f:
        return json.load(f)


def status_label(b):
    s = b.get("status") or ""
    return STATUS_LABELS.get(s, s or "—")


def cover_hsl(bid):
    n = sum(ord(c) for c in bid)
    return f"hsl({105 + n % 45} 30% {13 + n % 10}%)"


def slug_title(t, limit=32):
    return t if len(t) <= limit else t[: limit - 2] + "…"


def meta_desc(text, limit=155):
    t = re.sub(r"\s+", " ", text or "").strip()
    if len(t) <= limit:
        return t
    return t[:limit].rsplit(" ", 1)[0] + "…"


def book_url(bid):
    return f"{BASE}/llibres/{bid}/"


def author_entity(author):
    a = (author or "").lower()
    if not a or "desconegut" in a or "desconocido" in a:
        return None
    if any(k in a for k in ("diversos", "projecte", "projecto", "equipo", "colectivo", "col·lectiu")):
        return {"@type": "Organization", "name": author}
    return {"@type": "Person", "name": author}


def jsonld(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------- pàgina llibre

def breadcrumb_ld(book):
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Catàleg", "item": BASE + "/"},
            {"@type": "ListItem", "position": 2, "name": book["title"], "item": book_url(book["id"])},
        ],
    }


def book_ld(book):
    ld = {
        "@context": "https://schema.org",
        "@type": "Book",
        "name": book["title"],
        "url": book_url(book["id"]),
        "description": book.get("summary", ""),
        "inLanguage": book.get("lang", "ca"),
        "about": [{"@type": "Thing", "name": t} for t in book.get("themes", [])],
    }
    author = author_entity(book.get("author"))
    if author:
        ld["author"] = author
    year = str(book.get("year", ""))
    if re.fullmatch(r"\d{4}", year):
        ld["datePublished"] = year
    if book.get("url"):
        ld["sameAs"] = book["url"]
    return ld


def actions_html(book):
    out = []
    if book.get("url"):
        out.append(
            f'<a class="action" href="{E(book["url"], quote=True)}" target="_blank" '
            'rel="noopener">OBRIR PDF / FONT ↗</a>'
        )
    if book.get("url2"):
        out.append(
            f'<a class="action secondary" href="{E(book["url2"], quote=True)}" target="_blank" '
            'rel="noopener">PDF PART II ↗</a>'
        )
    out.append('<a class="action secondary" href="/#catalog">TORNAR AL CATÀLEG</a>')
    return "".join(out)


def tags_html(book):
    parts = []
    for t in book.get("themes", []):
        parts.append(f'<a class="tag" href="/?tema={quote(t)}">{E(t)}</a>')
    return "".join(parts) or '<span class="muted">—</span>'


def connections_html(book, by_id):
    parts = []
    for cid in book.get("connections", []):
        other = by_id.get(cid)
        if other:
            parts.append(f'<a href="/llibres/{cid}/">{E(other["title"])} ↗</a>')
    if not parts:
        return '<span class="muted">Connexions pendents d\'edició.</span>'
    return "".join(parts)


def more_author_html(book, books):
    author = book.get("author") or ""
    if not author_entity(author):
        return ""
    others = [b for b in books if b.get("author") == author and b["id"] != book["id"]][:10]
    if not others:
        return ""
    items = "".join(
        f'<li><a href="/llibres/{b["id"]}/">{E(b["title"])}</a></li>' for b in others
    )
    return (
        '<section class="more-block"><h3>MÉS DE ' + E(author.upper()) + "</h3>"
        f'<ul class="more-list">{items}</ul></section>'
    )


def book_page_html(book, books, by_id):
    desc = meta_desc(book.get("summary", ""))
    lang = book.get("lang", "ca")
    status = status_label(book)
    chip_cls = " pending" if book.get("status") in PENDING_STATUSES else ""
    title_tag = f"{book['title']} — XCOMUNA // RED LIBRARY"
    year = str(book.get("year", "—") or "—")

    font_host = ""
    if book.get("url"):
        m = re.match(r"https?://([^/]+)", book["url"])
        font_host = m.group(1) if m else ""

    meta_rows = [
        ("<b>AUTOR</b>", book.get("author") or "—"),
        ("<b>ANY / EDICIÓ</b>", E(year)),
        ("<b>IDIOMA</b>", LANGS.get(lang, lang)),
        ("<b>ESTAT DOCUMENTAL</b>", status),
    ]
    if font_host:
        meta_rows.append(("<b>FONT ORIGINAL</b>", E(font_host)))
    meta_html = "".join(f"<p>{k}<br>{v}</p>" for k, v in meta_rows)

    ld_book = book_ld(book)
    ld_crumb = breadcrumb_ld(book)

    return f"""<!doctype html>
<html lang="ca">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101510">
<title>{E(title_tag)}</title>
<meta name="description" content="{E(desc, quote=True)}">
<link rel="canonical" href="{book_url(book['id'])}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="XCOMUNA // RED LIBRARY">
<meta property="og:locale" content="ca_ES">
<meta property="og:title" content="{E(title_tag, quote=True)}">
<meta property="og:description" content="{E(desc, quote=True)}">
<meta property="og:url" content="{book_url(book['id'])}">
<meta property="og:image" content="{BASE}/assets/og-image.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{E(title_tag, quote=True)}">
<meta name="twitter:description" content="{E(desc, quote=True)}">
<meta name="twitter:image" content="{BASE}/assets/og-image.png">
<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS_HREF}">
<link rel="stylesheet" href="/styles.css">
<script type="application/ld+json">{jsonld(ld_book)}</script>
<script type="application/ld+json">{jsonld(ld_crumb)}</script>
</head>
<body>
<div class="scanlines"></div>
<header class="topbar">
  <a class="brand" href="/" aria-label="Inici"><span class="brand-mark">X</span><span>XCOMUNA <i>//</i> RED LIBRARY</span></a>
  <nav><a href="/#catalog">CATÀLEG</a><a href="/#graph">XARXA</a><a href="/#about">PROJECTE</a></nav>
</header>
<main>
<nav class="breadcrumb" aria-label="Camí de navegació"><a href="/">INICI</a><span>/</span><a href="/#catalog">CATÀLEG</a><span>/</span><span aria-current="page">{E(slug_title(book['title'], 48))}</span></nav>
<article class="section book-page">
  <p class="eyebrow">FITXA WIKI · {E(LANGS.get(lang, lang).upper())} · {E(status.upper())}</p>
  <h1>{E(book['title'])}</h1>
  <p class="modal-byline">{E(book.get('author') or '—')} · {E(year)} · <span class="status-chip{chip_cls}">{E(status)}</span></p>
  <div class="modal-actions">{actions_html(book)}</div>
  <div class="modal-columns">
    <div>
      <h3>RESUM EXECUTIU</h3>
      <p>{E(book.get('summary', ''))}</p>
      <h3>ESTUDI I LECTURA CRÍTICA</h3>
      <p>{E(book.get('study', ''))}</p>
      <h3>CONCEPTES CLAU</h3>
      <div class="tag-list">{tags_html(book)}</div>
      <h3>INTERCONNEXIONS</h3>
      <div class="connection-list">{connections_html(book, by_id)}</div>
    </div>
    <aside class="meta-panel">
      <h3>METADADES</h3>
      {meta_html}
      <p><b>CÒPIES LOCALS</b><br>Les còpies de PDF s'afegeixen des de l'arxiu principal i s'emmagatzemen al teu dispositiu.</p>
    </aside>
  </div>
  {more_author_html(book, books)}
  <p class="warning"><b>NOTA EDITORIAL</b> Els estudis d'aquesta primera versió són síntesis orientatives basades en la bibliografia i el coneixement general de les obres. Les fitxes marcades com a lectura reportada no equivalen a una auditoria documental independent en aquesta construcció. Cal contrastar-les amb l'edició original abans d'utilitzar-les com a recerca acadèmica.</p>
  <p class="warning"><b>DRETS I PDF</b> Els enllaços condueixen a les fonts indicades. Llegibilitat i permís de redistribució són qüestions diferents. Aquesta distribució no inclou còpies de llibres de tercers. Pots afegir còpies pròpies a cada fitxa; s'emmagatzemen localment al teu dispositiu.</p>
</article>
</main>
<footer><span>XCOMUNA <i>//</i> RED LIBRARY</span><span>READ · THINK · RESIST</span><span>ARXIU DE LECTURA CRÍTICA / 2026</span></footer>
</body></html>
"""


# ------------------------------------------------------------ targetes home

def card_html(book, pos):
    b_id = book["id"]
    year = str(book.get("year", "—") or "—")
    lang = (book.get("lang") or "").upper()
    meta = f"{year} · {lang} · {status_label(book)}"
    tags = "".join(
        f'<span class="tag">{E(t)}</span>' for t in (book.get("themes") or [])[:3]
    )
    href = f"llibres/{b_id}/"
    return f"""<article class="book-card"><div class="cover" style="background:linear-gradient(135deg,{cover_hsl(b_id)},#101711 70%)"><div class="cover-grid"></div><span class="cover-kicker">XCOMUNA / ARCHIVE</span><div class="cover-title">{E(slug_title(book['title']))}</div><div class="cover-author">{E(book.get('author') or '')}</div><span class="cover-no">{pos:02d}</span></div><div class="card-body"><div class="card-meta">{E(meta)}</div><h3><a class="title-link" href="{href}">{E(book['title'])}</a></h3><p class="card-summary">{E(book.get('summary', ''))}</p><div class="tag-list">{tags}</div><a class="read-more" href="{href}">OBRIR FITXA <span>↗</span></a></div></article>"""


def itemlist_ld(books):
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Catàleg XCOMUNA // RED LIBRARY",
        "url": BASE + "/",
        "numberOfItems": len(books),
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": i + 1,
                "name": b["title"],
                "url": book_url(b["id"]),
            }
            for i, b in enumerate(books)
        ],
    }


def inject(path, start, end, content):
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pattern.search(text):
        raise SystemExit(f"[ERROR] Marcador {start} no trobat a {path.name}")
    replacement = start + content + end
    path.write_text(pattern.sub(lambda _m: replacement, text, count=1), encoding="utf-8")


# ------------------------------------------------------------------- sitemap

def write_sitemap(books, today):
    urls = [
        "  <url><loc>{0}/</loc><lastmod>{1}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>".format(
            BASE, today
        )
    ]
    for b in books:
        urls.append(
            "  <url><loc>{0}</loc><lastmod>{1}</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>".format(
                book_url(b["id"]), today
            )
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8")


def write_robots():
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: "
        + BASE
        + "/sitemap.xml\n",
        encoding="utf-8",
    )


# ------------------------------------------------------------------- 404

def write_404():
    page = f"""<!doctype html>
<html lang="ca">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#101510">
<title>Pàgina no trobada — XCOMUNA // RED LIBRARY</title>
<meta name="description" content="Aquesta pàgina no existeix. Torna al catàleg de lectures de XCOMUNA // RED LIBRARY.">
<meta name="robots" content="noindex">
<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS_HREF}">
<link rel="stylesheet" href="/styles.css">
</head>
<body>
<div class="scanlines"></div>
<header class="topbar">
  <a class="brand" href="/" aria-label="Inici"><span class="brand-mark">X</span><span>XCOMUNA <i>//</i> RED LIBRARY</span></a>
  <nav><a href="/#catalog">CATÀLEG</a><a href="/#graph">XARXA</a><a href="/#about">PROJECTE</a></nav>
</header>
<main>
<section class="section" style="min-height:55vh">
  <p class="eyebrow">ERROR 404 / PÀGINA NO TROBADA</p>
  <h1 style="font-size:clamp(40px,6vw,80px);letter-spacing:-.06em;line-height:1;margin:0 0 18px">Aquesta pàgina<br><em style="font-style:normal;color:var(--green)">no existeix</em></h1>
  <p style="color:#b1beb2;max-width:520px;line-height:1.6">L'adreça buscada no forma part de l'arxiu. Explora el catàleg complet de lectures o torna a l'inici.</p>
  <div class="hero-actions" style="display:flex;gap:12px;flex-wrap:wrap;margin-top:26px"><a class="btn primary" href="/">TORNAR A L'ARXIU <span>↘</span></a><a class="btn ghost" href="/#catalog">EXPLORAR CATÀLEG</a></div>
</section>
</main>
<footer><span>XCOMUNA <i>//</i> RED LIBRARY</span><span>READ · THINK · RESIST</span><span>ARXIU DE LECTURA CRÍTICA / 2026</span></footer>
</body></html>
"""
    (ROOT / "404.html").write_text(page, encoding="utf-8")


# ------------------------------------------------------------------- imatges

def make_images():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("[AVÍS] Pillow no instal·lat: es generaran i apple-touch-icon.png")
        return

    BG = (11, 16, 13)
    GREEN = (166, 255, 107)
    RED = (255, 78, 62)
    INK = (231, 240, 229)
    MUTED = (145, 160, 147)
    LINE = (30, 44, 34)

    font_paths = [
        "C:/Windows/Fonts/consolab.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]
    regular_paths = [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]

    def font_for(paths, size):
        for p in paths:
            if Path(p).exists():
                try:
                    return ImageFont.truetype(p, size)
                except OSError:
                    pass
        return ImageFont.load_default()

    bold = font_for(font_paths, 40)
    bold_big = font_for(font_paths, 96)
    regular = font_for(regular_paths, 26)
    small = font_for(regular_paths, 20)

    # --- og-image.png 1200x630
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=LINE)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=LINE)
    d.rectangle([24, 24, W - 25, H - 25], outline=GREEN, width=2)
    d.rectangle([24, 24, 340, 30], fill=RED)

    d.text((70, 78), "ARXIU OBERT · CONEIXEMENT EN XARXA", font=small, fill=GREEN)
    d.text((66, 130), "XCOMUNA", font=bold_big, fill=INK)
    d.text((70, 250), "// RED LIBRARY", font=bold, fill=GREEN)
    d.text((70, 340), "Biblioteca crítica, wiki de coneixement", font=regular, fill=INK)
    d.text((70, 380), "i xarxa de lectures.", font=regular, fill=INK)
    d.text((70, 540), "READ · THINK · RESIST", font=small, fill=RED)
    d.text((W - 330, 540), "xcomuna.vercel.app", font=small, fill=MUTED)
    d.ellipse([W - 360, 90, W - 90, 360], outline=LINE, width=2)
    d.ellipse([W - 320, 130, W - 130, 320], outline=GREEN, width=1)
    img.save(ROOT / "assets" / "og-image.png", optimize=True)

    # --- apple-touch-icon.png 180x180
    S = 180
    ic = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(ic)
    d.rectangle([0, 0, S - 1, S - 1], outline=GREEN, width=4)
    f_x = font_for(font_paths, 110)
    bbox = d.textbbox((0, 0), "X", font=f_x)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((S - tw) / 2 - bbox[0], (S - th) / 2 - 14 - bbox[1]), "X", font=f_x, fill=GREEN)
    f_s = font_for(regular_paths, 15)
    bbox = d.textbbox((0, 0), "RED LIBRARY", font=f_s)
    tw = bbox[2] - bbox[0]
    d.text(((S - tw) / 2, S - 40), "RED LIBRARY", font=f_s, fill=RED)
    ic.save(ROOT / "assets" / "apple-touch-icon.png", optimize=True)


# ------------------------------------------------------------------- main

def main():
    books = load_books()
    books_sorted = sorted(books, key=lambda b: (b.get("title") or "").lower())
    by_id = {b["id"]: b for b in books}
    today = datetime.date.today().isoformat()

    out_dir = ROOT / "llibres"
    out_dir.mkdir(exist_ok=True)
    for d in out_dir.iterdir():
        if d.is_dir() and d.name not in by_id:
            shutil.rmtree(d)

    for b in books_sorted:
        sub = out_dir / b["id"]
        sub.mkdir(exist_ok=True)
        (sub / "index.html").write_text(book_page_html(b, books_sorted, by_id), encoding="utf-8")

    write_sitemap(books_sorted, today)
    write_robots()
    write_404()
    make_images()

    cards = "\n".join(card_html(b, i + 1) for i, b in enumerate(books_sorted))
    inject(ROOT / "index.html", "<!--BOOKS:START-->", "<!--BOOKS:END-->", "\n" + cards + "\n")
    ld = (
        '\n<script type="application/ld+json">'
        + jsonld(itemlist_ld(books_sorted))
        + "</script>\n"
    )
    inject(ROOT / "index.html", "<!--LD:START-->", "<!--LD:END-->", ld)

    print(f"[OK] {len(books_sorted)} pàgines de llibre a llibres/")
    print("[OK] sitemap.xml, robots.txt, 404.html")
    print("[OK] assets/og-image.png, assets/apple-touch-icon.png")
    print("[OK] index.html: catàleg prerenderitzat + ItemList JSON-LD")


if __name__ == "__main__":
    main()
