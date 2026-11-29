#!/usr/bin/env python3
"""
Static site generator for bennettbrendan.com.

Usage
-----
  python3 tools/build.py
      Rebuild every HTML page (plus sitemap.xml) from content/projects.json.
      Uses only the Python standard library.

  python3 tools/build.py image SOURCE DEST [--kind hero|thumb|png]
      Optimise a new image into the site (needs Pillow: pip install pillow).
        hero  -> DEST (max 2000px wide JPEG) + DEST-1400.jpg + DEST-800.jpg
        thumb -> DEST (max 900px wide JPEG)  + DEST-480.jpg
        png   -> DEST (max 1000px wide PNG, keeps transparency; laurels/logos)
      Example:
        python3 tools/build.py image ~/Desktop/still.png assets/img/my-film/hero.jpg --kind hero

Everything the site shows lives in content/projects.json. To add a project,
add an entry to "projects" (copy an existing one), put its images under
assets/img/<slug>/, then run this script. The generated HTML is committed, so
the live site never needs this script to run.
"""
import glob
import html
import json
import os
import re
import struct
import sys
import urllib.parse
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content", "projects.json")

FONTS = ("https://fonts.googleapis.com/css2?family=Alice"
         "&family=Work+Sans:ital,wght@0,400;0,600;1,400&display=swap")
ASSET_VERSION = "5"  # bump to bust browser caches after editing CSS/JS

e = html.escape


# --------------------------------------------------------------------------
# Images
# --------------------------------------------------------------------------
def image_size(path):
    """Return (width, height) of a JPEG or PNG without needing Pillow."""
    with open(path, "rb") as f:
        head = f.read(26)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        f.seek(2)
        while True:
            marker = f.read(2)
            if len(marker) < 2 or marker[0] != 0xFF:
                break
            code = marker[1]
            if code in (0xD8, 0x01) or 0xD0 <= code <= 0xD7:
                continue
            length = struct.unpack(">H", f.read(2))[0]
            if code in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                        0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                f.read(1)
                h, w = struct.unpack(">HH", f.read(4))
                return w, h
            f.seek(length - 2, 1)
    raise ValueError("Cannot read image size: " + path)


def disk(url_path):
    return os.path.join(ROOT, url_path.lstrip("/"))


def variants(src):
    """All responsive widths available for an image: [(url, width), ...]."""
    base, ext = os.path.splitext(src)
    out = [(src, image_size(disk(src))[0])]
    for p in glob.glob(disk(base) + "-*" + ext):
        m = re.search(r"-(\d+)" + re.escape(ext) + "$", p)
        if m:
            out.append((base + "-" + m.group(1) + ext, int(m.group(1))))
    return sorted(set(out), key=lambda t: t[1])


def position(image):
    """Optional "position" in JSON (e.g. "50% 80%") sets which part of a cropped image shows."""
    return 'style="object-position: %s"' % e(image["position"]) if image.get("position") else ""


def img(image, sizes="100vw", eager=False, cls="", extra=""):
    src = image["src"]
    w, h = image_size(disk(src))
    vs = variants(src)
    attrs = ['src="%s"' % e(vs[-1][0] if len(vs) == 1 else src)]
    if len(vs) > 1:
        attrs.append('srcset="%s"' % ", ".join("%s %dw" % (u, vw) for u, vw in vs))
        attrs.append('sizes="%s"' % sizes)
    attrs.append('width="%d" height="%d"' % (w, h))
    attrs.append('alt="%s"' % e(image.get("alt", "")))
    if eager:
        attrs.append('fetchpriority="high"')
    else:
        attrs.append('loading="lazy" decoding="async"')
    if cls:
        attrs.append('class="%s"' % cls)
    if extra:
        attrs.append(extra)
    return "<img " + " ".join(attrs) + ">"


def optimise_image(args):
    from PIL import Image  # only needed for this sub-command
    if len(args) < 2:
        sys.exit(__doc__)
    src, dest = args[0], args[1]
    kind = "hero"
    if "--kind" in args:
        i = args.index("--kind")
        kind = args[i + 1] if i + 1 < len(args) else ""
    if kind not in ("hero", "thumb", "png"):
        sys.exit("Error: --kind must be one of: hero, thumb, png (got %r)" % kind)
    if not os.path.isfile(src):
        sys.exit("Error: source image not found: %s" % src)
    dest_abs = dest if os.path.isabs(dest) else os.path.join(ROOT, dest)
    os.makedirs(os.path.dirname(dest_abs), exist_ok=True)
    im = Image.open(src)

    def resized(width):
        if im.width <= width:
            return im.copy()
        return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)

    if kind == "png":
        out = resized(1000).convert("RGBA")
        out = out.quantize(colors=256, method=Image.FASTOCTREE)
        out.save(dest_abs, optimize=True)
        print("wrote", dest_abs)
        return
    widths = {"hero": [2000, 1400, 800], "thumb": [900, 480]}[kind]
    base, _ = os.path.splitext(dest_abs)
    rgb = im.convert("RGB")
    for i, width in enumerate(widths):
        if i > 0 and width >= rgb.width:
            continue  # no point making a variant as large as the source
        r = rgb if rgb.width <= width else rgb.resize(
            (width, round(rgb.height * width / rgb.width)), Image.LANCZOS)
        path = dest_abs if i == 0 else "%s-%d.jpg" % (base, width)
        r.save(path, "JPEG", quality=80, optimize=True, progressive=True)
        print("wrote", path, r.size)


# --------------------------------------------------------------------------
# Shared chrome
# --------------------------------------------------------------------------
ICONS = {
    "instagram": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="4.2" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="17.4" cy="6.6" r="1.2" fill="currentColor"/></svg>',
    "vimeo": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="currentColor" d="M23.98 6.42c-.1 2.34-1.74 5.54-4.9 9.61-3.26 4.25-6.02 6.37-8.29 6.37-1.4 0-2.58-1.3-3.55-3.88l-1.92-7.12C4.6 8.82 3.83 7.52 3 7.52c-.18 0-.8.38-1.88 1.14L0 7.2c1.18-1.04 2.35-2.08 3.5-3.13C5.08 2.7 6.27 1.99 7.06 1.91c1.87-.18 3.02 1.1 3.45 3.84.46 2.95.79 4.79.97 5.5.54 2.46 1.13 3.68 1.78 3.68.5 0 1.25-.8 2.26-2.39 1.01-1.59 1.54-2.8 1.61-3.63.15-1.37-.4-2.06-1.61-2.06-.57 0-1.17.13-1.78.39 1.19-3.87 3.43-5.76 6.76-5.64 2.47.07 3.63 1.67 3.49 4.8z"/></svg>',
    "imdb": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="1" y="5" width="22" height="14" rx="3" fill="none" stroke="currentColor" stroke-width="1.8"/><path fill="currentColor" d="M5 9h1.6v6H5zM7.6 9h1.9l.5 3 .5-3h1.9v6h-1.4v-3.6l-.6 3.6h-.8l-.6-3.6V15H7.6zM13.3 9h2c1.1 0 1.6.5 1.6 1.5v3c0 1-.5 1.5-1.6 1.5h-2zm1.5 1.1v3.8c.4 0 .6-.1.6-.5v-2.8c0-.4-.2-.5-.6-.5zM17.6 9H19v1.9c.2-.3.5-.4.9-.4.6 0 1 .4 1 1.1v2.3c0 .8-.4 1.2-1 1.2-.4 0-.7-.2-.9-.5l-.1.4h-1.3zm1.9 2.5c-.3 0-.5.1-.5.4v1.7c0 .3.2.4.5.4s.4-.1.4-.4v-1.7c0-.3-.1-.4-.4-.4z"/></svg>',
    "mail": '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><rect x="2.5" y="5" width="19" height="14" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M3 6.5l9 6.5 9-6.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>',
    "play": '<svg viewBox="0 0 68 68" aria-hidden="true" focusable="false"><circle cx="34" cy="34" r="33" fill="rgba(11,11,12,.72)" stroke="currentColor" stroke-width="2"/><path d="M27 21.5v25l20-12.5z" fill="currentColor"/></svg>',
    "prev": '<svg viewBox="0 0 14 32" aria-hidden="true" focusable="false" class="i-chev"><path d="M12 2L2 16l10 14" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "next": '<svg viewBox="0 0 14 32" aria-hidden="true" focusable="false" class="i-chev"><path d="M2 2l10 14L2 30" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}

NAV = [("Home", "/"), ("Producing", "/producing/"), ("Writing", "/writing/"),
       ("About", "/about/"), ("Contact", "/contact/")]


def socials(site, cls="socials"):
    items = []
    for s in site["socials"]:
        ext = "" if s["url"].startswith("mailto:") else ' target="_blank" rel="noopener"'
        label = s["name"] if s["icon"] == "mail" else "%s (opens in a new tab)" % s["name"]
        if s["icon"] == "mail":
            label = "Email " + site["email"]
        items.append('<li><a href="%s" aria-label="%s"%s>%s</a></li>'
                     % (e(s["url"]), e(label), ext, ICONS[s["icon"]]))
    return '<ul class="%s">%s</ul>' % (cls, "".join(items))


def nav_links(active, cls):
    links = []
    for label, href in NAV:
        cur = ' aria-current="page"' if active == href else ""
        links.append('<li><a href="%s"%s>%s</a></li>' % (href, cur, label))
    return '<ul class="%s">%s</ul>' % (cls, "".join(links))


def header(site, active):
    # DOM order: logo, menu button, nav, socials. On wide screens CSS places the
    # nav on the left, the logo in the middle and the social icons on the right.
    return (
        '<header class="site-header">\n'
        '  <div class="header-inner">\n'
        '    <a class="brand" href="/"><span class="brand-mark" aria-hidden="true"></span>'
        '<span class="sr-only">Brendan Bennett, home</span></a>\n'
        '    <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">'
        '<span class="nav-toggle-bars" aria-hidden="true"></span><span class="sr-only">Menu</span></button>\n'
        '    <nav class="site-nav" id="site-nav" aria-label="Main">\n'
        '      %s\n'
        '      %s\n'
        '    </nav>\n'
        '    %s\n'
        '  </div>\n'
        '</header>\n' % (nav_links(active, "nav-links"), socials(site, "socials nav-socials"),
                         socials(site, "socials header-socials")))


def footer(site, active):
    return (
        '<footer class="site-footer">\n'
        '  <p class="footer-name"><span>Brendan Bennett</span></p>\n'
        '  <nav aria-label="Footer">%s</nav>\n'
        '  %s\n'
        '  <p class="footer-copy">&copy; %d Brendan Bennett</p>\n'
        '</footer>\n'
        % (nav_links(active, "footer-nav"), socials(site, "socials footer-socials"),
           date.today().year))


def page(site, path, title, description, body, active="", og_image=None,
         body_class="", scripts=(), noindex=False, canonical=True, show_header=True):
    url = site["url"] + path
    og = site["url"] + (og_image or site["og_image"])
    full_title = title if title.startswith("Brendan Bennett") else "%s | Brendan Bennett" % title
    head = [
        '<!doctype html>',
        '<html lang="en">',
        '<head>',
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<title>%s</title>' % e(full_title),
        '<meta name="description" content="%s">' % e(description),
    ]
    if noindex:
        head.append('<meta name="robots" content="noindex">')
    if canonical:
        head.append('<link rel="canonical" href="%s">' % e(url))
    head += [
        '<meta name="theme-color" content="#f4f3e8">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Brendan Bennett">',
        '<meta property="og:title" content="%s">' % e(full_title),
        '<meta property="og:description" content="%s">' % e(description),
        '<meta property="og:url" content="%s">' % e(url),
        '<meta property="og:image" content="%s">' % e(og),
        '<meta name="twitter:card" content="summary_large_image">',
        '<meta name="twitter:title" content="%s">' % e(full_title),
        '<meta name="twitter:description" content="%s">' % e(description),
        '<meta name="twitter:image" content="%s">' % e(og),
        '<link rel="icon" href="/favicon.ico" sizes="32x32">',
        '<link rel="apple-touch-icon" href="/assets/img/site/apple-touch-icon.png">',
        '<link rel="preconnect" href="https://fonts.googleapis.com">',
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>',
        '<link rel="stylesheet" href="%s" media="print" onload="this.media=\'all\'">' % e(FONTS),
        '<noscript><link rel="stylesheet" href="%s"></noscript>' % e(FONTS),
        '<link rel="stylesheet" href="/assets/css/site.css?v=%s">' % ASSET_VERSION,
        '<script>document.documentElement.classList.add("js")</script>',
        '<script src="/assets/js/site.js?v=%s" defer></script>' % ASSET_VERSION,
    ]
    for s in scripts:
        head.append('<script src="%s?v=%s" defer></script>' % (s, ASSET_VERSION))
    head.append('</head>')
    cls = ' class="%s"' % body_class if body_class else ""
    chrome = '<a class="skip-link" href="#main">Skip to content</a>\n'
    if show_header:
        chrome += header(site, active)
    return ("\n".join(head) + "\n<body%s>\n" % cls + chrome
            + '<main id="main">\n' + body + '\n</main>\n' + footer(site, active)
            + "</body>\n</html>\n")


PENDING = {}  # every page is rendered into memory first, then written in one go


def write(path, content):
    """path is the URL path, e.g. '/producing/kodama/' or '/404.html'."""
    target = disk(path + "index.html") if path.endswith("/") else disk(path)
    PENDING[target] = content


def flush():
    for target, content in PENDING.items():
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            f.write(content)


# --------------------------------------------------------------------------
# Components
# --------------------------------------------------------------------------
TILE_SIZES = "(min-width: 1180px) 560px, (min-width: 700px) 48vw, 92vw"


def tile(href, image, title, tag_text="", heading="h2"):
    """Image-only grid tile. The title shows as an overlay on hover/focus
    (and as a caption on touch screens); it is always the link's text."""
    tag_html = '<span class="tile-tag">%s</span>' % e(tag_text) if tag_text else ""
    return (
        '<li class="tile">\n'
        '  <a href="%s">\n'
        '    %s\n'
        '    <span class="tile-overlay"><%s class="tile-title">%s</%s>%s</span>\n'
        '  </a>\n'
        '</li>\n' % (href, img(image, TILE_SIZES), heading, e(title), heading, tag_html))


def text_link(link):
    return ('<a href="%s" target="_blank" rel="noopener">%s'
            '<span class="sr-only"> (opens in a new tab)</span></a>'
            % (e(link["url"]), e(link["label"])))


def button_link(link):
    return ('<a class="btn btn--outline" href="%s" target="_blank" rel="noopener">%s'
            '<span class="sr-only"> (opens in a new tab)</span></a>'
            % (e(link["url"]), e(link["label"])))


def video(v, title):
    vid = v["id"]
    start = v.get("start")
    if v["provider"] == "youtube":
        watch = "https://www.youtube.com/watch?v=%s%s" % (vid, "&t=%ds" % start if start else "")
        embed = "https://www.youtube-nocookie.com/embed/%s?autoplay=1&rel=0%s" % (
            vid, "&start=%d" % start if start else "")
    else:
        watch = "https://vimeo.com/%s" % vid
        embed = "https://player.vimeo.com/video/%s?autoplay=1&dnt=1%s" % (
            vid, "#t=%ds" % start if start else "")
    label = "%s: %s" % (title, v["label"])
    poster_html = img({"src": v["poster"], "alt": ""}, "(min-width: 1100px) 1010px, 92vw") if v.get("poster") else ""
    return (
        '<div class="video">\n'
        '  <a class="video-facade" href="%s" data-embed="%s" data-title="%s" target="_blank" rel="noopener">\n'
        '    %s\n'
        '    <span class="video-play">%s<span class="sr-only">Play %s</span></span>\n'
        '  </a>\n'
        '</div>\n'
        % (e(watch), e(embed), e(label), poster_html, ICONS["play"], e(label)))


def credit_lines(credits, sep=" - "):
    """Credits as lines like "<b>Writer / Director</b> - Brian M. Tang"."""
    return "".join('<p class="credit"><strong>%s</strong>%s%s</p>' % (e(r), sep, e(n))
                   for r, n in credits or [])


def pager(items, i, base, label_key="title"):
    """Previous / next project. Like the original site it stops at the ends of the list."""
    parts = []
    if i > 0:
        p = items[i - 1]
        parts.append('<a class="pager-prev" href="%s%s/" rel="prev">%s<span class="sr-only">Previous: </span>'
                     '<span class="pager-title">%s</span></a>'
                     % (base, p["slug"], ICONS["prev"], e(p[label_key])))
    if i < len(items) - 1:
        p = items[i + 1]
        parts.append('<a class="pager-next" href="%s%s/" rel="next"><span class="sr-only">Next: </span>'
                     '<span class="pager-title">%s</span>%s</a>'
                     % (base, p["slug"], e(p[label_key]), ICONS["next"]))
    return '<nav class="pager" aria-label="More work">\n  %s\n</nav>\n' % "\n  ".join(parts)


def banner(image, title):
    return (
        '<section class="banner">\n'
        '  <div class="banner-media">%s</div>\n'
        '  <div class="banner-text"><h1>%s</h1></div>\n'
        '</section>\n' % (img(image, eager=True, extra=position(image)), e(title)))


def press_item(p, with_extra=True):
    extra = ""
    if with_extra and p.get("extra"):
        extra = (' <span aria-hidden="true">&middot;</span> <a class="press-extra" href="%s" target="_blank" rel="noopener">%s'
                 '<span class="sr-only"> (opens in a new tab)</span></a>'
                 % (e(p["extra"]["url"]), e(p["extra"]["label"])))
    return ('<li><a href="%s" target="_blank" rel="noopener">%s - <em>%s</em>'
            '<span class="sr-only"> (opens in a new tab)</span></a>%s</li>'
            % (e(p["url"]), e(p["outlet"]), e(p["project"]), extra))


# --------------------------------------------------------------------------
# Pages
# --------------------------------------------------------------------------
def build_home(c):
    site, home = c["site"], c["home"]
    by_slug = {p["slug"]: p for p in c["projects"]}
    now_cards = []
    for n in home["now"]:
        p = by_slug[n["slug"]]
        now_cards.append(
            '<li class="feature">\n'
            '  <a href="/producing/%s/">\n'
            '    <span class="feature-media">%s</span>\n'
            '    <h3>%s (%s)</h3>\n'
            '  </a>\n'
            '  <p>%s</p>\n'
            '</li>\n' % (p["slug"], img(p["thumb"], "(min-width: 900px) 560px, 92vw"),
                         e(p["title"]), e(p["year"]), e(n["blurb"])))
    featured = "".join(
        tile("/producing/%s/" % s, by_slug[s]["thumb"], by_slug[s]["title"],
             by_slug[s].get("tag", ""), heading="h3")
        for s in home["featured"])
    press = "".join(press_item(p, with_extra=False) for p in c["press"])
    body = (
        '<section class="splash">\n'
        '  <div class="splash-media">%s</div>\n'
        '  <div class="splash-text">\n'
        '    <h1>Brendan Bennett</h1>\n'
        '    <p class="splash-role">%s</p>\n'
        '    <p class="splash-actions"><a class="btn btn--cream" href="/producing/">Producing</a>'
        '<a class="btn btn--cream" href="/writing/">Writing</a></p>\n'
        '  </div>\n'
        '</section>\n'
        '<section class="section" aria-labelledby="now-h">\n'
        '  <div class="wrap">\n'
        '    <h2 id="now-h" class="section-title">Now</h2>\n'
        '    <p class="section-lead">%s</p>\n'
        '    <ul class="features">%s</ul>\n'
        '  </div>\n'
        '</section>\n'
        '<section class="section" aria-labelledby="sel-h">\n'
        '  <div class="wrap">\n'
        '    <h2 id="sel-h" class="section-title">Selected work</h2>\n'
        '    <ul class="tiles">%s</ul>\n'
        '    <p class="section-more"><a href="/producing/">All producing work</a></p>\n'
        '  </div>\n'
        '</section>\n'
        '<section class="section" aria-labelledby="press-h">\n'
        '  <div class="wrap">\n'
        '    <h2 id="press-h" class="section-title">Press</h2>\n'
        '    <ul class="press-list">%s</ul>\n'
        '  </div>\n'
        '</section>\n'
        '<section class="section cta" aria-labelledby="cta-h">\n'
        '  <div class="wrap">\n'
        '    <h2 id="cta-h" class="section-title">Get in touch</h2>\n'
        '    <p>For projects, scripts and collaborations.</p>\n'
        '    <p class="cta-actions"><a class="btn btn--solid" href="/contact/">Contact Brendan</a></p>\n'
        '    <p><a href="mailto:%s">%s</a></p>\n'
        '  </div>\n'
        '</section>\n'
        % (img(home["hero"], eager=True, extra=position(home["hero"])),
           e(site.get("tagline") or site["roles"]),
           e(home["now_heading"]), "".join(now_cards), featured, press,
           e(site["email"]), e(site["email"])))
    write("/", page(site, "/", "Brendan Bennett — Producer · Writer", site["description"],
                    body, active="/", body_class="home", show_header=False))


def project_side(logline, buttons, links, extras=""):
    side = []
    if logline:
        side.append('<p class="logline">%s</p>' % e(logline))
    if buttons:
        side.append('<p class="project-buttons">%s</p>' % "".join(buttons))
    if links:
        side.append('<ul class="project-links">%s</ul>' % "".join("<li>%s</li>" % l for l in links))
    return "".join(side) + extras


def build_producing(c):
    site = c["site"]
    tiles = "".join(tile("/producing/%s/" % p["slug"], p["thumb"], p["title"], p.get("tag", ""))
                    for p in c["projects"])
    body = (banner(c["producing_banner"], "Producing")
            + '<section class="tiles-section"><ul class="tiles">%s</ul></section>\n' % tiles)
    write("/producing/", page(site, "/producing/", "Producing",
                              "Films, shorts and keynotes produced by Brendan Bennett, "
                              "including Dog Years, Nadhi, Kodama and Milk Teeth.",
                              body, active="/producing/"))

    projects = c["projects"]
    for i, p in enumerate(projects):
        title = p.get("page_title", p["title"])
        info = ['<h1>%s (%s)</h1>' % (e(title), e(p["year"]))]
        if p.get("status"):
            info.append('<p class="status">%s</p>' % e(p["status"]))
        info.append(credit_lines(p.get("credits")))
        info += ['<p class="note">%s</p>' % e(n) for n in p.get("notes") or []]
        # A "Watch ..." link is the main call to action (outlined pill); the rest are text links.
        buttons = [button_link(l) for l in p.get("links") or [] if l["label"].lower().startswith("watch")]
        links = [text_link(l) for l in p.get("links") or [] if not l["label"].lower().startswith("watch")]
        extras = ""
        if p.get("laurels"):
            ls = "".join('<li class="laurel%s">%s</li>'
                         % (" laurel--small" if l.get("small") else "",
                            img(l, "(min-width: 900px) 420px, 90vw")) for l in p["laurels"])
            extras += '<ul class="laurels" aria-label="Festivals and recognition">%s</ul>' % ls
        if p.get("partners"):
            pt = p["partners"]
            extras += ('<div class="partners"><h2 class="label">%s</h2>%s</div>'
                       % (e(pt["label"]), img(pt, "(min-width: 900px) 420px, 90vw")))
        videos = "".join(
            '<section class="project-video" aria-labelledby="%s-v%d">'
            '<h2 class="video-heading" id="%s-v%d">%s</h2>%s</section>\n'
            % (p["slug"], n, p["slug"], n, e(v["label"]), video(v, title))
            for n, v in enumerate(p.get("videos") or []))
        body = (
            '<article class="project">\n'
            '  <div class="project-hero">%s</div>\n'
            '  %s'
            '  <div class="wrap project-body">\n'
            '    <div class="project-info">%s</div>\n'
            '    <div class="project-side">%s</div>\n'
            '  </div>\n'
            '</article>\n' % (img(p["hero"], eager=True, extra=position(p["hero"])), videos,
                              "".join(info), project_side(p.get("logline"), buttons, links, extras))
            + pager(projects, i, "/producing/"))
        desc = "%s (%s). %s" % (title, p["year"], p.get("logline") or
                                "Produced by Brendan Bennett.")
        if len(desc) > 200:
            desc = desc[:197].rsplit(" ", 1)[0] + "…"
        og = os.path.splitext(p["hero"]["src"])[0] + "-1400.jpg"
        if not os.path.exists(disk(og)):
            og = p["hero"]["src"]
        write("/producing/%s/" % p["slug"],
              page(site, "/producing/%s/" % p["slug"], "%s (%s)" % (title, p["year"]),
                   desc, body, active="/producing/", og_image=og))


def build_writing(c):
    site = c["site"]
    items = c["writing"]
    tiles = "".join(tile("/writing/%s/" % w["slug"], w["image"], w["title"]) for w in items)
    body = (banner(c["writing_banner"], "Writing")
            + '<section class="tiles-section"><ul class="tiles">%s</ul></section>\n' % tiles)
    write("/writing/", page(site, "/writing/", "Writing",
                            "Screenplays, pilots and essays by Brendan Bennett.",
                            body, active="/writing/"))
    for i, w in enumerate(items):
        title = w.get("page_title", w["title"])
        info = ['<h1>%s (%s)</h1>' % (e(title), e(w["year"]))]
        if w.get("subtitle"):
            info.append('<p class="subtitle">%s</p>' % e(w["subtitle"]))
        if w.get("length"):
            info.append('<p class="note">%s</p>' % e(w["length"]))
        info.append(credit_lines(w.get("credits"), " "))
        if w.get("accolades"):
            info.append('<h2 class="label">Accolades</h2><ul class="accolades">%s</ul>'
                        % "".join("<li>%s</li>" % e(a) for a in w["accolades"]))
        buttons = [button_link(l) for l in w.get("links") or []]
        extras = ""
        if w.get("availability"):
            subject = "Script request: %s" % w["title"]
            extras = ('<p class="status">%s</p><p class="project-buttons"><a class="btn btn--outline" '
                      'href="/contact/?subject=%s">Request the script</a></p>'
                      % (e(w["availability"]), urllib.parse.quote(subject)))
        body = (
            '<article class="project project--writing">\n'
            '  <div class="project-hero project-hero--short">%s</div>\n'
            '  <div class="wrap project-body">\n'
            '    <div class="project-info">%s</div>\n'
            '    <div class="project-side">%s</div>\n'
            '  </div>\n'
            '</article>\n' % (img(w["image"], eager=True, extra=position(w["image"])), "".join(info),
                              project_side(w.get("logline"), buttons, [], extras))
            + pager(items, i, "/writing/"))
        desc = "%s (%s), written by Brendan Bennett." % (title.title() if title.isupper() else title, w["year"])
        if w.get("logline"):
            desc += " " + w["logline"]
        if len(desc) > 200:
            desc = desc[:197].rsplit(" ", 1)[0] + "…"
        write("/writing/%s/" % w["slug"],
              page(site, "/writing/%s/" % w["slug"], "%s (%s)" % (title, w["year"]), desc,
                   body, active="/writing/", og_image=w["image"]["src"]))


def build_about(c):
    site, about = c["site"], c["about"]
    bio = "".join("<p>%s</p>" % para for para in about["bio_html"])  # trusted HTML
    press = "".join(press_item(p) for p in c["press"])
    body = (
        banner(about["banner"], "About")
        + '<section class="about-section"><div class="wrap">\n'
          '  <div class="about">\n'
          '    <div class="about-bio">%s</div>\n'
          '    <div class="about-photo">%s</div>\n'
          '  </div>\n'
          '  <div class="about-meta">\n'
          '    <div class="about-contact"><h2 class="label">Contact</h2>'
          '<p><a href="mailto:%s">%s</a></p><p><a href="/contact/">Send a message</a></p></div>\n'
          '    <div class="about-press"><h2 class="label">Press</h2><ul class="press-links">%s</ul></div>\n'
          '  </div>\n'
          '</div></section>\n'
        % (bio, img(about["headshot"], "(min-width: 900px) 400px, 80vw"),
           e(site["email"]), e(site["email"]), press))
    write("/about/", page(site, "/about/", "About",
                          "Brendan Bennett is a producer and writer originally from Bainbridge "
                          "Island, Washington, and a graduate of the USC School of Cinematic Arts.",
                          body, active="/about/", og_image=about["headshot"]["src"]))


def build_contact(c):
    site = c["site"]
    body = (
        banner(c.get("contact_banner") or c["about"]["banner"], "Contact")
        + '<section class="contact-section"><div class="wrap contact">\n'
        '  <div class="contact-intro">\n'
        '    <h2>Get in touch</h2>\n'
        '    <p>For projects, scripts and collaborations, send a message or email directly.</p>\n'
        '    <p><a class="contact-email" href="mailto:%s">%s</a></p>\n'
        '    %s\n'
        '  </div>\n'
        '  <form class="contact-form" id="contact-form" action="mailto:%s" method="post" enctype="text/plain">\n'
        '    <div class="field"><label for="cf-name">Name <span aria-hidden="true">*</span></label>'
        '<input id="cf-name" name="name" type="text" autocomplete="name" required></div>\n'
        '    <div class="field"><label for="cf-email">Email <span aria-hidden="true">*</span></label>'
        '<input id="cf-email" name="email" type="email" autocomplete="email" required></div>\n'
        '    <div class="field"><label for="cf-subject">Subject</label>'
        '<input id="cf-subject" name="subject" type="text"></div>\n'
        '    <div class="field"><label for="cf-message">Message <span aria-hidden="true">*</span></label>'
        '<textarea id="cf-message" name="message" rows="7" required></textarea></div>\n'
        '    <div class="hp" aria-hidden="true"><label for="cf-website">Leave this field empty</label>'
        '<input id="cf-website" name="_gotcha" type="text" tabindex="-1" autocomplete="off"></div>\n'
        '    <p class="form-note">* Required</p>\n'
        '    <button class="btn btn--solid" type="submit">Send message</button>\n'
        '    <p class="form-status" id="form-status" role="status" aria-live="polite"></p>\n'
        '  </form>\n'
        '</div></section>\n'
        % (e(site["email"]), e(site["email"]), socials(site, "socials socials--olive"), e(site["email"])))
    write("/contact/", page(site, "/contact/", "Contact",
                            "Contact Brendan Bennett, producer and writer.",
                            body, active="/contact/", scripts=["/assets/js/contact.js"]))


def build_404(c):
    site = c["site"]
    body = (
        '<section class="notfound"><div class="wrap">\n'
        '  <h1>This page isn’t here.</h1>\n'
        '  <p>The page you were looking for has moved or doesn’t exist.</p>\n'
        '  <p class="cta-actions"><a class="btn btn--solid" href="/">Back to home</a>'
        '<a class="btn btn--outline" href="/producing/">See the work</a></p>\n'
        '</div></section>\n')
    write("/404.html", page(site, "/404.html", "Page not found",
                            "This page could not be found.", body, noindex=True, canonical=False,
                            body_class="solid-header"))


def build_redirects(c):
    site = c["site"]
    for old, new in c["legacy_redirects"].items():
        target = site["url"] + new
        doc = (
            '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<title>Redirecting…</title>\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<link rel="canonical" href="%s">\n'
            '<meta http-equiv="refresh" content="0; url=%s">\n'
            '<style>body{background:#f4f3e8;color:#4c5938;font:16px/1.5 system-ui,sans-serif;'
            'padding:3rem 1rem;text-align:center}a{color:#25261c}</style>\n'
            '</head>\n<body>\n<p>This page has moved to <a href="%s">%s</a>.</p>\n'
            '</body>\n</html>\n' % (e(target), e(new), e(new), e(target)))
        write("/%s/" % old, doc)


def build_sitemap(c):
    site = c["site"]
    paths = ["/", "/producing/", "/writing/", "/about/", "/contact/"]
    paths += ["/producing/%s/" % p["slug"] for p in c["projects"]]
    paths += ["/writing/%s/" % w["slug"] for w in c["writing"]]
    today = date.today().isoformat()
    urls = "".join("  <url><loc>%s%s</loc><lastmod>%s</lastmod></url>\n" % (site["url"], p, today)
                   for p in paths)
    PENDING[os.path.join(ROOT, "sitemap.xml")] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n' % urls)
    PENDING[os.path.join(ROOT, "robots.txt")] = (
        "User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n" % site["url"])


# --------------------------------------------------------------------------
# Validation: runs before anything is rendered or written
# --------------------------------------------------------------------------
def validate(c):
    errors = []

    def err(where, msg):
        errors.append("%s: %s" % (where, msg))

    def need_str(obj, key, where):
        v = obj.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            obj[key] = v = str(v)  # e.g. "year": 2026 -> "2026"
        if not isinstance(v, str) or not v.strip():
            err(where, 'missing required field "%s"' % key)
            return False
        return True

    def check_image(obj, key, where, required=True):
        im = obj.get(key) if key else obj
        label = '"%s"' % key if key else "image"
        if im is None:
            if required:
                err(where, 'missing required field %s' % label)
            return
        if isinstance(im, str):
            err(where, '%s must be an object like {"src": "/assets/img/...", "alt": "..."}' % label)
            return
        if not need_str(im, "src", "%s %s" % (where, label)):
            return
        path = disk(im["src"])
        if not os.path.isfile(path):
            err(where, '%s file not found: %s' % (label, im["src"]))
            return
        try:
            image_size(path)
        except Exception:
            err(where, '%s is not a readable JPEG/PNG: %s' % (label, im["src"]))
        if "alt" not in im:
            err(where, '%s needs an "alt" description' % label)

    def check_list_of_pairs(obj, key, where):
        v = obj.get(key)
        if v is None:
            return
        if not isinstance(v, list) or not all(
                isinstance(r, list) and len(r) == 2 and all(isinstance(x, str) for x in r) for r in v):
            err(where, '"%s" must be a list of ["Role", "Names"] pairs' % key)

    def check_links(obj, where):
        for n, l in enumerate(obj.get("links") or []):
            if not isinstance(l, dict) or not l.get("label") or not l.get("url"):
                err(where, 'links[%d] needs "label" and "url"' % n)

    for top in ("site", "home", "projects", "writing", "about"):
        if top not in c:
            err("projects.json", 'missing top-level section "%s"' % top)
    if errors:
        return errors

    seen = set()
    for kind, items in (("project", c["projects"]), ("writing", c["writing"])):
        for n, p in enumerate(items):
            where = '%s #%d (%s)' % (kind, n + 1, p.get("slug") or p.get("title") or "no slug")
            if need_str(p, "slug", where):
                if not re.match(r"^[a-z0-9][a-z0-9-]*$", p["slug"]):
                    err(where, 'slug must be lowercase letters, numbers and dashes')
                if p["slug"] in seen:
                    err(where, 'duplicate slug "%s"' % p["slug"])
                seen.add(p["slug"])
            need_str(p, "title", where)
            need_str(p, "year", where)
            for opt in ("page_title", "logline", "status", "tag", "subtitle"):
                if opt in p and not isinstance(p[opt], str):
                    err(where, '"%s" must be text' % opt)
            check_list_of_pairs(p, "credits", where)
            check_links(p, where)
            if kind == "project":
                check_image(p, "thumb", where)
                check_image(p, "hero", where)
                for m, l in enumerate(p.get("laurels") or []):
                    check_image(l, None, "%s laurels[%d]" % (where, m))
                if p.get("partners"):
                    check_image(p, "partners", where)
                for m, v in enumerate(p.get("videos") or []):
                    vw = "%s videos[%d]" % (where, m)
                    if v.get("provider") not in ("youtube", "vimeo"):
                        err(vw, '"provider" must be "youtube" or "vimeo"')
                    need_str(v, "id", vw)
                    if not v.get("label"):
                        v["label"] = "Video"
                    if "start" in v and not isinstance(v["start"], int):
                        err(vw, '"start" must be a whole number of seconds')
                    if v.get("poster"):
                        if not os.path.isfile(disk(v["poster"])):
                            err(vw, 'poster file not found: %s' % v["poster"])
                    elif p.get("thumb"):
                        v["poster"] = p["thumb"].get("src")  # default poster = grid image
            else:
                check_image(p, "image", where)

    slugs = {p.get("slug") for p in c["projects"]}
    for s in c["home"].get("featured", []):
        if s not in slugs:
            err('home "featured"', 'no project with slug "%s"' % s)
    for n in c["home"].get("now", []):
        if n.get("slug") not in slugs:
            err('home "now"', 'no project with slug "%s"' % n.get("slug"))
    check_image(c["home"], "hero", "home")
    check_image(c, "producing_banner", "producing_banner")
    check_image(c, "writing_banner", "writing_banner")
    check_image(c, "contact_banner", "contact_banner", required=False)
    check_image(c["about"], "headshot", "about")
    check_image(c["about"], "banner", "about")
    return errors


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "image":
        optimise_image(sys.argv[2:])
        return
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    try:
        with open(CONTENT, encoding="utf-8") as f:
            c = json.load(f)
    except json.JSONDecodeError as ex:
        sys.exit("Error: content/projects.json is not valid JSON (line %d, column %d): %s\n"
                 "Check for a missing comma or quote near that spot." % (ex.lineno, ex.colno, ex.msg))
    errors = validate(c)
    if errors:
        sys.exit("Nothing was written. Please fix content/projects.json:\n  - " + "\n  - ".join(errors))
    build_home(c)
    build_producing(c)
    build_writing(c)
    build_about(c)
    build_contact(c)
    build_404(c)
    build_redirects(c)
    build_sitemap(c)
    flush()
    print("Built %d projects, %d writing pages." % (len(c["projects"]), len(c["writing"])))


if __name__ == "__main__":
    main()
