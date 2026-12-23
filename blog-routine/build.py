#!/usr/bin/env python3
"""Build upskillgrid.com.

Posts live in blog-routine/posts/<slug>.json. Every run rebuilds the whole site into public/:
home, blog index, static pages, every post, sitemap.xml and robots.txt.

Usage:  python3 blog-routine/build.py            (validate + build everything)
        python3 blog-routine/build.py --check    (validate posts only)

Exits non-zero when a post breaks a rule from blog-routine/seo (title/description length,
banned filler, dash characters, missing sections, broken internal links, unlinked sources).
"""
import datetime
import html
import json
import pathlib
import re
import sys

IMG_SIZES = {}
_isz = pathlib.Path(__file__).resolve().parent / "image_sizes.json"
if _isz.exists():
    IMG_SIZES = json.loads(_isz.read_text())

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
POSTS = ROOT / "blog-routine" / "posts"
TOOLS = ROOT / "blog-routine" / "tools"
SITE = "https://upskillgrid.com"
BRAND = "UpskillGrid"
PERSON_ID = SITE + "/about#person"
ORG_ID = SITE + "/#org"
CONTACT_EMAIL = "hello@upskillgrid.com"
LINKEDIN = "https://www.linkedin.com/in/syed-shahmikh-ali-6b962b201/"
PERSONAL_SITE = "https://shahmikh.com"

CATEGORIES = [
    ("ai-tools", "AI Tools", "Honest looks at AI tools: what they do, what they cost and who they suit.", "ic-green", "AI"),
    ("how-to", "How-To Guides", "Step-by-step tech guides you can follow on your own laptop or phone.", "ic-indigo", "1-2"),
    ("free-courses", "Free Courses & Certificates", "Which courses and certificates are really free, and which only look free.", "ic-amber", "✓"),
    ("career-skills", "Career Skills", "Which skills and certifications are worth your time for a tech job.", "ic-rose", "↗"),
]
CAT = {c[0]: c for c in CATEGORIES}

BANNED = [
    r"in today'?s fast[- ]paced", r"in the digital age", r"\bunlock", r"\bunleash", r"\belevate",
    r"game[- ]changer", r"\bdive in", r"navigate the landscape", r"it'?s important to note",
    r"in conclusion", r"whether you'?re", r"look no further", r"\bseamless", r"\brobust",
    r"\bleverag", r"supercharge",
]


def esc(s):
    return html.escape(s, quote=True)


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


# ---------------------------------------------------------------- layout

def header(active=""):
    def a(href, label, key):
        cls = ' class="is-active"' if key == active else ""
        return '<a href="%s"%s>%s</a>' % (href, cls, label)
    links = "".join([
        a("/", "Home", "home"),
        a("blog#ai-tools", "AI Tools", "ai-tools"),
        a("blog#how-to", "How-To", "how-to"),
        a("blog#free-courses", "Free Courses", "free-courses"),
        a("blog#career-skills", "Career Skills", "career-skills"),
        a("blog", "All Guides", "blog"),
        a("tools", "Free Tools", "tools"),
        a("about", "About", "about"),
    ])
    return """<a class="skip-link" href="#main">Skip to content</a>
<header class="site-header">
  <div class="container nav-row">
    <a href="/" class="brand"><img src="logo.svg" width="34" height="34" alt=""><span class="brand-text">Upskill<b>Grid</b></span></a>
    <nav class="nav-links" id="nav-links" aria-label="Primary">%s</nav>
    <button class="nav-toggle" aria-expanded="false" aria-controls="nav-links" aria-label="Open menu"><span></span></button>
  </div>
</header>
""" % links


FOOTER = """<footer class="site-footer">
  <div class="container">
    <div class="footer-grid">
      <div><h4>UpskillGrid</h4><p>Practical guides on AI tools, tech how-tos, free courses and career skills. Every guide lists its sources and shows when it was last updated.</p></div>
      <div><h4>Guides</h4><ul><li><a href="blog#ai-tools">AI Tools</a></li><li><a href="blog#how-to">How-To Guides</a></li><li><a href="blog#free-courses">Free Courses</a></li><li><a href="blog#career-skills">Career Skills</a></li><li><a href="tools">Free Tools</a></li></ul></div>
      <div><h4>Site</h4><ul><li><a href="about">About</a></li><li><a href="contact">Contact</a></li><li><a href="editorial-policy">Editorial policy</a></li></ul></div>
      <div><h4>Legal</h4><ul><li><a href="privacy">Privacy policy</a></li><li><a href="terms">Terms of use</a></li></ul></div>
    </div>
    <div class="footer-bottom"><span>&copy; {year} UpskillGrid. All rights reserved.</span><span>Run by <a href="about">Syed Shahmikh Ali</a></span></div>
  </div>
</footer>
<script src="main.js" defer></script>
""".replace("{year}", str(datetime.date.today().year))


def head(title, desc, path, og_type="website", extra="", ld=None, noindex=False, image="og-image.png"):
    url = SITE + ("/" + path if path else "/")
    ld_html = ""
    if ld:
        ld_html = '<script type="application/ld+json">\n%s\n</script>\n' % json.dumps(
            {"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False, indent=2)
    robots = '<meta name="robots" content="noindex">\n' if noindex else ""
    return """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<meta name="theme-color" content="#0F172A">
<link rel="icon" href="logo.svg" type="image/svg+xml">
<link rel="icon" href="favicon.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="canonical" href="{url}">
<link rel="preload" href="fonts/plus-jakarta-sans-latin-800-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="style.css">
<meta property="og:site_name" content="UpskillGrid">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{site}/{image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{site}/{image}">
<meta name="google-adsense-account" content="ca-pub-3418475253510402">
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3418475253510402" crossorigin="anonymous"></script>
{extra}{ld}</head>
<body>
""".format(title=esc(title), desc=esc(desc), url=url, og_type=og_type, site=SITE, extra=extra, ld=ld_html,
           robots=robots, image=image)


def page(title, desc, path, body, active="", og_type="website", extra="", ld=None, noindex=False, image="og-image.png"):
    return head(title, desc, path, og_type, extra, ld, noindex, image) + header(active) + '<main id="main">\n' + body + \
        "\n</main>\n" + FOOTER + "</body>\n</html>\n"


PERSON = {
    "@type": "Person", "@id": PERSON_ID, "name": "Syed Shahmikh Ali", "url": SITE + "/about",
    "image": SITE + "/headshot.jpg", "jobTitle": "Computer science tutor and founder of UpskillGrid",
    "sameAs": [LINKEDIN, PERSONAL_SITE],
    "knowsAbout": ["Artificial intelligence tools", "Python", "Java", "IGCSE Computer Science", "GCSE Computer Science",
                   "Cambridge AS and A Level Computer Science", "IB Computer Science", "AP Computer Science A",
                   "AP Computer Science Principles"],
}
ORG = {
    "@type": "Organization", "@id": ORG_ID, "name": BRAND, "url": SITE + "/", "logo": SITE + "/logo.png",
    "email": CONTACT_EMAIL, "founder": {"@id": PERSON_ID},
}

AUTHOR_BOX = """<aside class="author-box">
  <img src="headshot.jpg" alt="Syed Shahmikh Ali" width="72" height="72" loading="lazy">
  <div>
    <p class="author-name">About the author</p>
    <p><a href="about">Syed Shahmikh Ali</a> is a Preply Super Tutor, in the top 10% of computer science tutors on Preply, and Oxford University Press trained, with a mechatronics engineering background and more than 5,000 hours of live one-to-one lessons. He teaches IGCSE, GCSE, Cambridge AS and A Level, IB (SL and HL) and AP (CSA and CSP) Computer Science, plus Python and Java, one to one, and started UpskillGrid to give learners straight answers about AI tools and free courses.</p>
    <p class="author-links"><a href="about">Full profile</a> · <a href="https://www.linkedin.com/in/syed-shahmikh-ali-6b962b201/" rel="noopener me" target="_blank">LinkedIn</a></p>
    <p class="post-note">Editorial note: this guide is based on the sources listed above. Prices and course terms change, so confirm on the official page before you pay. Spot a mistake? Tell us through the <a href="contact">contact page</a> and we will fix it.</p>
  </div>
</aside>"""


# ---------------------------------------------------------------- posts

def load(slug):
    return json.loads((POSTS / (slug + ".json")).read_text(encoding="utf-8"))


def all_posts():
    return sorted((load(p.stem) for p in POSTS.glob("*.json")), key=lambda x: (x.get("pin", 0), x["published"], x["slug"]),
                  reverse=True)


STATIC_PAGES = ["about", "contact", "privacy", "terms", "editorial-policy", "blog", "tools"]


def target_exists(href, slugs):
    f = href.split("#")[0]
    if f in ("", "/"):
        return True
    if f in STATIC_PAGES:
        return True
    if f.startswith("blog-") and f[5:] in slugs:
        return True
    if f in TOOL_SLUGS:
        return True
    return (PUB / f).exists()


def validate(p, slugs):
    errs, warns = [], []
    for key in ["slug", "title", "h1", "description", "category", "published", "modified", "read_min",
                "card_summary", "lead", "takeaways", "sections", "faq", "sources", "related"]:
        if key not in p:
            errs.append("missing field: " + key)
    if errs:
        return errs, warns, 0
    if p["category"] not in CAT:
        errs.append("unknown category: " + p["category"])
    if len(p["title"]) > 60:
        errs.append("title is %d chars (max 60)" % len(p["title"]))
    if not 140 <= len(p["description"]) <= 160:
        errs.append("description is %d chars (need 140-160)" % len(p["description"]))
    if not 3 <= len(p["takeaways"]) <= 5:
        errs.append("need 3-5 takeaways")
    if len(p["sections"]) < 4:
        errs.append("need at least 4 sections")
    if len(p["faq"]) != 3:
        errs.append("need exactly 3 FAQ items")
    if not 2 <= len(p["sources"]) <= 6:
        errs.append("need 2-6 sources")
    if len(p["related"]) < 2:
        errs.append("need at least 2 related links")
    body = " ".join([p["lead"]] + p["takeaways"] + [s["h2"] + " " + s["html"] for s in p["sections"]]
                    + [f["q"] + " " + f["a"] for f in p["faq"]])
    text = plain(body)
    for pat in BANNED:
        m = re.search(pat, text + " " + p["title"] + " " + p["description"], re.I)
        if m:
            errs.append("banned filler phrase: %r" % m.group(0))
    if re.search("[—–]", text + p["title"] + p["description"]):
        errs.append("dash characters found; use commas or periods")
    words = len(text.split())
    if words < 700:
        warns.append("only %d words" % words)
    if words > 2400:
        warns.append("%d words is long; check for padding" % words)
    for s in p["sources"]:
        if not s["url"].startswith("https://"):
            errs.append("source is not https: " + s["url"])
        if s["url"] not in body:
            errs.append("source not linked inline in the article: " + s["url"])
    for m in re.finditer(r'href="([^"]+)"', body):
        h = m.group(1)
        if h.startswith(("http", "#", "mailto:")):
            continue
        if not target_exists(h, slugs):
            errs.append("internal link target missing: " + h)
    for r in p["related"]:
        if not target_exists(r["href"], slugs):
            errs.append("related link target missing: " + r["href"])
    ids = [s["id"] for s in p["sections"]]
    if len(ids) != len(set(ids)):
        errs.append("duplicate section ids")
    return errs, warns, words


def has_img(slug):
    return (slug + "-cover") in IMG_SIZES and (PUB / "img" / (slug + "-cover.webp")).exists()


def img_tag(slug, kind, alt, cls, lazy=True):
    w, h = IMG_SIZES[slug + "-" + kind]
    return '<img src="img/%s-%s.webp" alt="%s" width="%d" height="%d" class="%s"%s decoding="async">' % (
        slug, kind, esc(alt), w, h, cls, ' loading="lazy"' if lazy else ' fetchpriority="high"')


def render_post(p):
    slug = p["slug"]
    path = "blog-" + slug
    url = SITE + "/" + path
    cat = CAT[p["category"]]
    toc = "".join('<li><a href="#%s">%s</a></li>' % (s["id"], esc(s["h2"])) for s in p["sections"])
    toc += '<li><a href="#faq">Frequently asked questions</a></li><li><a href="#sources">Sources</a></li>'
    parts = []
    for i, s in enumerate(p["sections"]):
        parts.append('\n    <h2 id="%s">%s</h2>\n    %s\n' % (s["id"], esc(s["h2"]), s["html"]))
        if i == 0 and p.get("tutor_tip"):
            parts.append('\n    <aside class="tutor-tip"><p class="tutor-tip-h"><img src="headshot.jpg" alt="" width="40" height="40" loading="lazy">Tutor\'s tip from Shahmikh</p><p>%s</p></aside>\n' % p["tutor_tip"])
        if i == 1 and has_img(slug):
            parts.append('\n    <figure class="post-figure">%s<figcaption>The key points of this guide in one image.</figcaption></figure>\n' % img_tag(
                slug, "glance", "At a glance: " + "; ".join(plain(t) for t in p["takeaways"]), "glance"))
    sections = "".join(parts)
    cover = ""
    if has_img(slug):
        cover = '<figure class="post-cover">%s</figure>' % img_tag(slug, "cover", "Cover image for the guide: " + p["h1"], "cover", lazy=False)
    faq = "".join('\n      <details class="faq-item"><summary>%s</summary><p>%s</p></details>' % (esc(f["q"]), f["a"])
                  for f in p["faq"])
    sources = "".join('<li><a href="%s" rel="noopener">%s</a></li>' % (esc(s["url"]), esc(s["title"])) for s in p["sources"])
    related = "".join('<li><a href="%s">%s</a></li>' % (esc(r["href"]), esc(r["title"])) for r in p["related"])
    takeaways = "".join("<li>%s</li>" % t for t in p["takeaways"])
    ld = [
        PERSON, ORG,
        {"@type": "BlogPosting", "headline": p["title"], "description": p["description"],
         "image": [SITE + ("/img/%s-cover.jpg" % slug if has_img(slug) else "/og-image.png")], "datePublished": p["published"], "dateModified": p["modified"],
         "author": {"@id": PERSON_ID}, "publisher": {"@id": ORG_ID}, "inLanguage": "en",
         "articleSection": cat[1], "mainEntityOfPage": {"@type": "WebPage", "@id": url},
         "citation": [s["url"] for s in p["sources"]]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Guides", "item": SITE + "/blog"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"],
                                             "acceptedAnswer": {"@type": "Answer", "text": plain(f["a"])}} for f in p["faq"]]},
    ]
    extra = '<meta property="article:published_time" content="%s">\n<meta property="article:modified_time" content="%s">\n' % (
        p["published"], p["modified"])
    body = """<section class="page-hero">
  <div class="container">
    <p class="crumbs"><a href="/">Home</a> / <a href="blog#{catid}">{catname}</a></p>
    <p class="eyebrow">{catname} · {mins} min read</p>
    <h1>{h1}</h1>
    <p class="post-byline">By <a href="about">Syed Shahmikh Ali</a> · Published {pubh} · Updated {modh}</p>
  </div>
</section>
<article class="container">
  <div class="prose">
    {cover}
    <p class="post-lead">{lead}</p>
    <div class="takeaways"><h2>Key takeaways</h2><ul>{takeaways}</ul></div>
    <nav class="toc" aria-label="Contents"><p class="toc-title">In this guide</p><ol>{toc}</ol></nav>
{sections}
    <h2 id="faq">Frequently asked questions</h2>
    <div class="faq-list">{faq}
    </div>
    <h2 id="sources">Sources</h2>
    <ul class="post-sources">{sources}</ul>
    <h2>Related reading</h2>
    <ul class="post-sources">{related}</ul>
    {author}
  </div>
</article>
<section class="cta-band">
  <div class="container">
    <p class="eyebrow">Keep going</p>
    <h2>More free, checked guides on AI tools and tech skills</h2>
    <a href="blog" class="btn btn--green">Browse all guides</a>
  </div>
</section>""".format(catid=cat[0], catname=esc(cat[1]), mins=p["read_min"], h1=esc(p["h1"]),
                     pubh=human_date(p["published"]), modh=human_date(p["modified"]), lead=p["lead"],
                     takeaways=takeaways, toc=toc, sections=sections, faq=faq, sources=sources, related=related,
                     author=AUTHOR_BOX, cover=cover)
    image = ("img/%s-cover.jpg" % slug) if has_img(slug) else "og-image.png"
    return page(p["title"], p["description"], path, body, active=p["category"], og_type="article", extra=extra, ld=ld,
                image=image)


def human_date(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return d.strftime("%-d %B %Y")


def card(p):
    cat = CAT[p["category"]]
    thumb = img_tag(p["slug"], "cover", "", "card-thumb") if has_img(p["slug"]) else ""
    return """<a href="blog-{slug}" class="card">{thumb}<span class="pill">{cat}</span><h3>{h1}</h3><p>{summary}</p><span class="meta">{mins} min read · {date}</span></a>""".format(
        slug=p["slug"], cat=esc(cat[1]), h1=esc(p["h1"]), summary=esc(p["card_summary"]), mins=p["read_min"],
        date=human_date(p["modified"]), thumb=thumb)


# ---------------------------------------------------------------- tools

TOOL_SLUGS = {p.stem for p in TOOLS.glob("*.json")} if TOOLS.exists() else set()

WIDGETS = {
    "ucascalc": """<div class="calc" id="ucascalc">
  <div class="calc-body">
    <div class="calc-inputs">
      <p class="calc-sub" style="margin-top:0">Your subjects <span class="calc-max">(choose the qualification, then the grade)</span></p>
      <div class="uc-rows"><noscript><p>Turn on JavaScript to use the calculator. The points tables are below.</p></noscript></div>
      <button type="button" class="uc-add">+ Add a subject</button>
    </div>
    <div class="calc-result" aria-live="polite">
      <p class="eyebrow">Your UCAS tariff points</p>
      <div class="calc-score uc-total">-</div>
      <p class="calc-split uc-break"></p>
      <p class="calc-note uc-warn" hidden>Same subject at AS and A Level? Count only the A Level.</p>
      <p class="calc-disclaim">Values from UCAS tariff tables. Always check each course's own entry requirements.</p>
    </div>
  </div>
</div>""",
    "gpacalc": """<div class="calc" id="gpacalc">
  <div class="calc-body">
    <div class="calc-inputs">
      <p class="calc-sub" style="margin-top:0">Your courses <span class="calc-max">(letter grade and credit hours)</span></p>
      <div class="gp-rows"><noscript><p>Turn on JavaScript to use the calculator. The scale is explained below.</p></noscript></div>
      <button type="button" class="uc-add gp-add">+ Add a course</button>
      <p class="calc-sub">Percentage to letter grade</p>
      <div class="calc-row"><label for="gp-pct">Your percentage</label><input type="number" id="gp-pct" min="0" max="100" value="88"> <strong class="gp-pct-out"></strong></div>
    </div>
    <div class="calc-result" aria-live="polite">
      <p class="eyebrow">Your GPA (4.0 scale)</p>
      <div class="calc-score gp-total">-</div>
      <p class="calc-split gp-break"></p>
      <p class="calc-disclaim">Unweighted plus and minus scale. Your school's scale may differ.</p>
    </div>
  </div>
</div>""",
    "ibcalc": """<div class="calc ibc" id="ibcalc">
  <div class="calc-body">
    <div class="calc-inputs">
      <div class="ib-head"><p class="calc-sub" style="margin-top:0">Your six subjects <span class="calc-max">(pick HL or SL, then the grade 1 to 7)</span></p><button type="button" class="ib-reset">Try a perfect 45</button></div>
      <div class="ib-subjects"><noscript><p>Turn on JavaScript to use the calculator. The rules are explained below.</p></noscript></div>
      <p class="calc-sub">The core</p>
      <div class="ib-core">
        <label>Theory of knowledge<select id="ib-tok"><option>A</option><option selected>B</option><option>C</option><option>D</option><option>E</option></select></label>
        <label>Extended essay<select id="ib-ee"><option>A</option><option selected>B</option><option>C</option><option>D</option><option>E</option></select></label>
        <label class="calc-check ib-cas"><input type="checkbox" id="ib-cas" checked> CAS completed</label>
      </div>
      <p class="ib-mix" hidden></p>
    </div>
    <div class="calc-result ib-result" aria-live="polite">
      <p class="eyebrow">Your IB total</p>
      <div><span class="calc-score ib-total">-</span><span class="ib-of">/ 45</span></div>
      <p class="calc-split ib-break"></p>
      <div class="calc-bar"><div class="calc-fill ib-fill"></div><span class="calc-mark" style="left:53.3%"><i>24</i></span></div>
      <p class="ib-status"></p>
      <ul class="ib-checks"></ul>
      <label class="ib-target">Target score <select id="ib-target"><option>24</option><option>30</option><option>32</option><option selected>35</option><option>38</option><option>40</option><option>42</option><option>45</option></select></label>
      <p class="calc-note ib-target-msg"></p>
    </div>
  </div>
</div>""",
    "apcalc": """<div class="calc" id="apcalc">
  <div class="calc-tabs" role="tablist" aria-label="Choose your exam">
    <button type="button" role="tab" data-exam="csa" aria-selected="true">AP CSA <span class="calc-tabfull">(Computer Science A)</span></button>
    <button type="button" role="tab" data-exam="csp" aria-selected="false">AP CSP <span class="calc-tabfull">(Principles)</span></button>
  </div>
  <div class="calc-body">
    <div class="calc-inputs"><noscript><p>Turn on JavaScript to use the calculator. The scoring method is explained below.</p></noscript></div>
    <div class="calc-result" aria-live="polite">
      <p class="eyebrow">Estimated AP score</p>
      <div class="calc-score">-</div>
      <div class="calc-label"></div>
      <div class="calc-comp"></div>
      <p class="calc-split"></p>
      <div class="calc-bar"><div class="calc-fill"></div><div class="calc-marks"></div></div>
      <p class="calc-note"></p>
      <p class="calc-next"></p>
      <p class="calc-disclaim">Estimate only. Weights are official; 1 to 5 cut points are our estimates.</p>
    </div>
  </div>
</div>""",
}


def load_tool(slug):
    return json.loads((TOOLS / (slug + ".json")).read_text(encoding="utf-8"))


def all_tools():
    return sorted((load_tool(s) for s in TOOL_SLUGS), key=lambda x: (x["published"], x["slug"]), reverse=True)


def validate_tool(t, slugs):
    errs, warns, words = validate(dict(t, category="how-to"), slugs)
    if t.get("widget") not in WIDGETS:
        errs.append("unknown widget: %s" % t.get("widget"))
    if not (PUB / t.get("script", "")).is_file():
        errs.append("script file missing: %s" % t.get("script"))
    return errs, warns, words


def render_tool(t):
    path = t["slug"]
    url = SITE + "/" + path
    toc = "".join('<li><a href="#%s">%s</a></li>' % (s["id"], esc(s["h2"])) for s in t["sections"])
    toc += '<li><a href="#faq">Frequently asked questions</a></li><li><a href="#sources">Sources</a></li>'
    sections = "".join('\n    <h2 id="%s">%s</h2>\n    %s\n' % (s["id"], esc(s["h2"]), s["html"]) for s in t["sections"])
    faq = "".join('\n      <details class="faq-item"><summary>%s</summary><p>%s</p></details>' % (esc(f["q"]), f["a"])
                  for f in t["faq"])
    sources = "".join('<li><a href="%s" rel="noopener">%s</a></li>' % (esc(s["url"]), esc(s["title"])) for s in t["sources"])
    related = "".join('<li><a href="%s">%s</a></li>' % (esc(r["href"]), esc(r["title"])) for r in t["related"])
    takeaways = "".join("<li>%s</li>" % x for x in t["takeaways"])
    ld = [
        PERSON, ORG,
        {"@type": "WebApplication", "name": t["h1"], "url": url, "description": t["description"],
         "applicationCategory": "EducationalApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript",
         "isAccessibleForFree": True, "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "author": {"@id": PERSON_ID}, "publisher": {"@id": ORG_ID}, "datePublished": t["published"],
         "dateModified": t["modified"], "inLanguage": "en"},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Free Tools", "item": SITE + "/tools"},
            {"@type": "ListItem", "position": 3, "name": t["h1"], "item": url}]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": f["q"],
                                             "acceptedAnswer": {"@type": "Answer", "text": plain(f["a"])}} for f in t["faq"]]},
    ]
    body = """<section class="page-hero">
  <div class="container">
    <p class="crumbs"><a href="/">Home</a> / <a href="tools">Free Tools</a></p>
    <p class="eyebrow">Free tool · Updated {modh}</p>
    <h1>{h1}</h1>
    <p class="post-byline">Built by <a href="about">Syed Shahmikh Ali</a>, {role} · Published {pubh}</p>
  </div>
</section>
<div class="container"><div class="calc-wrap">{widget}</div></div>
<article class="container">
  <div class="prose" style="padding-top:8px">
    <p class="post-lead">{lead}</p>
    <div class="takeaways"><h2>Key takeaways</h2><ul>{takeaways}</ul></div>
    <nav class="toc" aria-label="Contents"><p class="toc-title">On this page</p><ol>{toc}</ol></nav>
{sections}
    <h2 id="faq">Frequently asked questions</h2>
    <div class="faq-list">{faq}
    </div>
    <h2 id="sources">Sources</h2>
    <ul class="post-sources">{sources}</ul>
    <h2>Related</h2>
    <ul class="post-sources">{related}</ul>
    {author}
  </div>
</article>
<script src="{script}" defer></script>""".format(
        modh=human_date(t["modified"]), pubh=human_date(t["published"]), h1=esc(t["h1"]), widget=WIDGETS[t["widget"]],
        lead=t["lead"], takeaways=takeaways, toc=toc, sections=sections, faq=faq, sources=sources, related=related,
        author=AUTHOR_BOX, script=t["script"], role=esc(t.get("byline_role", "Computer Science tutor")))
    return page(t["title"], t["description"], path, body, active="tools", ld=ld)


ICONS = {
    "calc": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2"/><path d="M8 6h8M8 10h.01M12 10h.01M16 10h.01M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h4"/></svg>',
    "cap": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 10 12 5 2 10l10 5 10-5Z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/></svg>',
    "swap": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 4 3 8l4 4"/><path d="M3 8h14"/><path d="m17 20 4-4-4-4"/><path d="M21 16H7"/></svg>',
    "cal": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/></svg>',
    "code": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/></svg>',
    "bits": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="6" height="16" rx="3"/><path d="M15 4h3v16M15 20h6"/></svg>',
    "timer": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2 2M9 2h6"/></svg>',
    "sum": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 7V4H6l6 8-6 8h12v-3"/></svg>',
}

TOOL_GROUPS = [
    ("exam", "Exam Calculators", "Practice points to a final score", "g-indigo", "calc", "AP CS Score Calculator"),
    ("grades", "Grade Converters", "Grades and points between systems", "g-green", "swap", "UCAS Points"),
    ("study", "Study Planners", "Plans built around your exam date", "g-amber", "cal", "Exam Countdown"),
    ("cs", "Computer Science", "Quick helpers for CS students", "g-rose", "code", "Binary Converter"),
]
GROUP = {g[0]: g for g in TOOL_GROUPS}
COMING_SOON = []  # unfinished tools are not listed on the site; drafts live in blog-routine/drafts


def tool_tile(t):
    g = GROUP[t.get("group", "exam")]
    tags = "".join('<span class="tc-tag">%s</span>' % esc(x) for x in t.get("tags", []))
    return """<a href="{slug}" class="th-card" data-cat="{cat}" data-catname="{catname}" data-name="{name}" data-search="{search}"><span class="tc-top"><span class="tc-icon {gc}">{icon}</span><span class="tc-badge">Live</span></span><span class="tc-name">{name}</span><span class="tc-cat {gc}-t">{catname}</span><span class="tc-desc">{desc}</span><span class="tc-tags">{tags}</span><span class="tc-go">Open tool <span aria-hidden="true">&rarr;</span></span></a>""".format(
        slug=t["slug"], cat=g[0], catname=esc(g[1]), gc=g[3], icon=ICONS.get(t.get("icon_svg", g[4]), ""),
        name=esc(t.get("name", t["h1"])), desc=esc(t.get("tagline", t["card_summary"])), tags=tags,
        search=esc((t.get("name", "") + " " + " ".join(t.get("tags", [])) + " " + t["h1"] + " " + g[1]).lower()))


def soon_tile(gid, name, desc, icon):
    g = GROUP[gid]
    return """<div class="th-card is-soon" data-cat="{cat}" data-catname="{catname}" data-name="{name}" data-search="{search}"><span class="tc-top"><span class="tc-icon {gc}">{icon}</span><span class="tc-badge tc-badge--soon">Coming soon</span></span><span class="tc-name">{name}</span><span class="tc-cat {gc}-t">{catname}</span><span class="tc-desc">{desc}</span><a class="tc-go tc-go--soon" href="contact">Want this sooner? Tell us</a></div>""".format(
        cat=gid, catname=esc(g[1]), gc=g[3], icon=ICONS[icon], name=esc(name), desc=esc(desc),
        search=esc((name + " " + g[1]).lower()))


def tool_card(t):
    return tool_tile(t)


QUICK_AP = """<section class="section th-try"><div class="container"><div class="qa" id="quick-ap" data-score="3">
  <div class="qa-text">
    <p class="eyebrow">Try it right here</p>
    <h2>How close are you to a 5 in AP Computer Science?</h2>
    <p>Drag the sliders to your practice test percentages for a quick estimate. For an exact breakdown with every free-response question, open the full calculator.</p>
    <div class="qa-switch" role="group" aria-label="Exam"><button type="button" data-qa-exam="csa" aria-pressed="true">AP CSA</button><button type="button" data-qa-exam="csp" aria-pressed="false">AP CSP</button></div>
    <label class="qa-row"><span>Multiple choice <b id="qa-mc-out">70%</b></span><input type="range" id="qa-mc" min="0" max="100" value="70"></label>
    <label class="qa-row"><span><span class="qa-part">Free response</span> <b id="qa-fr-out">60%</b></span><input type="range" id="qa-fr" min="0" max="100" value="60"></label>
    <a class="btn btn--green" href="ap-computer-science-score-calculator">Open the full calculator</a>
  </div>
  <div class="qa-dial" aria-live="polite">
    <svg viewBox="0 0 120 120" class="qa-ring"><circle cx="60" cy="60" r="48" class="qa-ring-bg"/><circle cx="60" cy="60" r="48" class="qa-ring-fg"/></svg>
    <div class="qa-center"><span class="qa-small">Estimated</span><span class="qa-score">3</span><span class="qa-comp"></span></div>
  </div>
</div></div></section>"""


def build_tools(tools):
    live_n = len(tools)
    soon_n = len(COMING_SOON)
    cat_cards = []
    for gid, gname, gblurb, gc, icon, featured in TOOL_GROUPS:
        n_live = sum(1 for t in tools if t.get("group") == gid)
        if not n_live:
            continue
        n_all = n_live + sum(1 for c in COMING_SOON if c[0] == gid)
        cat_cards.append("""<a href="#all-tools" class="th-cat {gc}-bg" data-jump-cat="{gid}"><span class="thc-icon">{icon}</span><span class="thc-count">{n} tool{pl}</span><span class="thc-name">{name}</span><span class="thc-blurb">{blurb}</span><span class="thc-feat"><span>{fl}</span><b>{feat}</b></span></a>""".format(
            gc=gc, gid=gid, icon=ICONS[icon], n=n_all, pl="" if n_all == 1 else "s", name=esc(gname), blurb=esc(gblurb), feat=esc(featured),
            fl="Featured" if n_live else "Next up"))
    tabs = '<button type="button" class="th-tab" data-cat="all" aria-pressed="true">All tools</button>' + "".join(
        '<button type="button" class="th-tab" data-cat="%s" aria-pressed="false"><span class="th-tab-ic">%s</span>%s</button>' % (g[0], ICONS[g[4]], esc(g[1])) for g in TOOL_GROUPS
        if any(t.get("group") == g[0] for t in tools))
    grid = "".join(tool_tile(t) for t in tools) + "".join(soon_tile(*c) for c in COMING_SOON)
    body = """<section class="th-hero">
  <span class="th-shape s1"></span><span class="th-shape s2"></span><span class="th-shape s3"></span><span class="th-shape s4"></span><span class="th-shape s5"></span>
  <div class="container th-hero-in">
    <p class="eyebrow">Free tools · No sign-up</p>
    <h1>Free tools that make studying <mark>simpler</mark></h1>
    <p class="th-sub">Exam score calculators for AP and IB students, built by a computer science tutor. Every tool shows its working.</p>
    <form class="th-search" id="th-search" role="search" autocomplete="off">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
      <input type="search" id="th-q" placeholder="Search tools: AP score, IB points..." aria-label="Search tools" role="combobox" aria-controls="th-suggest" aria-expanded="false">
      <button type="submit" class="btn btn--primary">Search</button>
      <ul id="th-suggest" class="th-suggest" role="listbox" hidden></ul>
    </form>
    <p class="th-try-chips">Popular: <button type="button" data-fill="AP">AP score</button><button type="button" data-fill="IB">IB points</button></p>
    <div class="th-cats">{cats}</div>
  </div>
</section>
{quick}
<section class="section th-all" id="all-tools"><div class="container">
  <div class="th-head"><h2>All tools</h2><p>{live} live</p></div>
  <div class="th-tabs" role="group" aria-label="Filter tools">{tabs}</div>
  <div class="th-grid">{grid}</div>
  <p class="th-empty" hidden>No tool matches that yet. <a href="contact">Ask us to build it</a>.</p>
</div></section>
<section class="cta-band"><div class="container"><p class="eyebrow">Your idea</p><h2>Need a tool for your exam or course?</h2><a href="contact" class="btn btn--green">Request a tool</a></div></section>
<script src="tools-hub.js" defer></script>""".format(cats="".join(cat_cards), quick=QUICK_AP if tools else "", live=live_n, soon=soon_n, tabs=tabs, grid=grid)
    ld = [ORG, {"@type": "CollectionPage", "name": "UpskillGrid free tools", "url": SITE + "/tools",
                "mainEntity": {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "url": SITE + "/" + t["slug"]} for i, t in enumerate(tools)]}}]
    return page("Free Tools for Students: Calculators and Planners",
                "Free tools for students from UpskillGrid, including an AP Computer Science score calculator. Each tool explains its method and links to official sources.",
                "tools", body, active="tools", ld=ld)


# ---------------------------------------------------------------- static pages

PRACTICE = """<section class="section section--alt" id="exam-practice"><div class="container">
  <div class="section-head"><p class="eyebrow">Computer science exam practice</p><h2>Try a question, then check your answer</h2><p>Original questions with worked answers and the mistakes to look for. Every answer was run or worked through before we published it.</p></div>
  <div class="tiles">
    <a class="tile" href="blog-ap-computer-science-a-frq-guide#java-practice"><h3>AP CSA: 2D arrays</h3><p>Find the row that changed most. Java, 12 minutes.</p></a>
    <a class="tile" href="blog-igcse-computer-science-paper-2-pseudocode-guide#dry-run"><h3>IGCSE 0478: trace table</h3><p>Spot the first wrong row in a student's dry run.</p></a>
    <a class="tile" href="blog-ap-csp-create-task-guide#checklist"><h3>AP CSP: Create task</h3><p>A checklist to use before you submit.</p></a>
    <a class="tile" href="blog-free-sql-courses-with-certificates#challenge"><h3>SQL: joins</h3><p>Count passes without losing any students.</p></a>
  </div>
  <p style="margin-top:20px">Scored a practice paper? Use the <a href="ap-computer-science-score-calculator">AP score calculator</a> or the <a href="ib-points-calculator">IB points calculator</a>.</p>
</div></section>
"""


def build_home(posts, tools=()):
    tiles = "".join("""<a class="tile" href="blog#{id}"><div class="tile-icon {ic}">{icon}</div><h3>{name}</h3><p>{blurb}</p></a>""".format(
        id=c[0], name=esc(c[1]), blurb=esc(c[2]), ic=c[3], icon=c[4]) for c in CATEGORIES)
    toolsec = ""
    if tools:
        toolsec = """<section class="section">
  <div class="container">
    <div class="section-head"><p class="eyebrow">Free tools</p><h2>Calculators that show their working</h2></div>
    <div class="th-grid">%s</div>
    <p style="margin-top:20px"><a href="tools">See all free tools</a></p>
  </div>
</section>
""" % "".join(tool_card(t) for t in tools[:3])
    latest = "".join(card(p) for p in posts[:6]) or '<p class="empty-note">The first guides are on their way.</p>'
    body = """<section class="hero">
  <div class="container">
    <p class="eyebrow">AI tools · How-tos · Free courses</p>
    <h1>Learn the tech skills that matter, <em>without paying for hype</em></h1>
    <p class="lead">Plain-English guides to AI tools, step-by-step tech how-tos, and free courses and certificates. Every guide lists its sources and says what is really free.</p>
    <div class="hero-actions"><a class="btn btn--green" href="blog">Read the guides</a><a class="btn btn--ghost" href="about">Who writes this</a></div>
  </div>
</section>
<section class="section">
  <div class="container">
    <div class="section-head"><p class="eyebrow">What we cover</p><h2>Four topics, one goal: useful skills</h2></div>
    <div class="tiles">{tiles}</div>
  </div>
</section>
{practice}<section class="section">
  <div class="container">
    <div class="section-head"><p class="eyebrow">Latest guides</p><h2>New on UpskillGrid</h2></div>
    <div class="cards">{latest}</div>
  </div>
</section>
{toolsec}<section class="section">
  <div class="container">
    <div class="section-head"><p class="eyebrow">How we work</p><h2>Checked, dated and honest about cost</h2>
    <p>Each guide links to the sources it relies on, shows when it was last updated, and separates “free to learn” from “free certificate”. If something costs money, we say so up front. Read our <a href="editorial-policy">editorial policy</a>.</p></div>
  </div>
</section>""".format(tiles=tiles, latest=latest, toolsec=toolsec, practice=PRACTICE)
    ld = [ORG, PERSON, {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": BRAND,
                        "publisher": {"@id": ORG_ID}, "inLanguage": "en"}]
    return page("UpskillGrid: AI Tools, Tech How-Tos and Free Courses",
                "Plain-English guides to AI tools, tech how-tos and free courses with certificates. Every guide lists its sources, shows its date and says what is really free.",
                "", body, active="home", ld=ld,
                extra='<meta name="msvalidate.01" content="74529FF230CC0899F13C13FE522F66E1">\n')


def build_blog(posts):
    blocks = []
    for c in CATEGORIES:
        items = [p for p in posts if p["category"] == c[0]]
        inner = "".join(card(p) for p in items) if items else '<p class="empty-note">First guides in this topic are coming soon.</p>'
        blocks.append("""<div class="cat-block" id="{id}"><h2><span class="tile-icon {ic}" style="width:36px;height:36px;font-size:.9rem;display:inline-grid;place-items:center;border-radius:10px">{icon}</span>{name}</h2><p>{blurb}</p><div class="cards">{inner}</div></div>""".format(
            id=c[0], name=esc(c[1]), blurb=esc(c[2]), ic=c[3], icon=c[4], inner=inner))
    body = """<section class="page-hero"><div class="container"><p class="eyebrow">All guides</p><h1>Guides on AI tools, tech skills and free courses</h1><p>Every guide answers one question properly, links to its sources and shows when it was last updated.</p></div></section>
%s<section class="section"><div class="container">%s</div></section>""" % (PRACTICE, "".join(blocks))
    ld = [ORG, {"@type": "CollectionPage", "name": "UpskillGrid guides", "url": SITE + "/blog",
                "mainEntity": {"@type": "ItemList", "itemListElement": [
                    {"@type": "ListItem", "position": i + 1, "url": SITE + "/blog-" + p["slug"]} for i, p in enumerate(posts)]}}]
    return page("All Guides: AI Tools, How-Tos and Free Courses",
                "Browse every UpskillGrid guide on AI tools, tech how-tos, free courses with certificates and career skills, each with its sources and date shown.",
                "blog", body, active="blog", ld=ld)


def simple(title, desc, path, h1, intro, inner, ld=None, eyebrow=""):
    eb = '<p class="eyebrow">%s</p>' % eyebrow if eyebrow else ""
    body = """<section class="page-hero"><div class="container">%s<h1>%s</h1><p>%s</p></div></section>
<div class="container"><div class="prose">%s</div></div>""" % (eb, esc(h1), intro, inner)
    return page(title, desc, path, body, active=path, ld=ld)


def build_about():
    inner = """<img src="headshot.jpg" alt="Syed Shahmikh Ali" width="160" height="160" style="border-radius:50%;margin-bottom:20px">
<h2>Who runs UpskillGrid</h2>
<p>UpskillGrid is run by <strong>Syed Shahmikh Ali</strong>. I studied mechatronics engineering and now teach computer science one to one. On Preply I am a Super Tutor and in the top 10% of computer science tutors, and I am Oxford University Press trained. I have taught more than 5,000 hours of live one-to-one lessons since 2020. I teach IGCSE, GCSE, Cambridge AS and A Level, IB (SL and HL) and AP (CSA and CSP) Computer Science, plus Python and Java.</p>
<p>Students ask me the same questions every week: which AI tool should I use, is this course really free, will this certificate help me get a job. UpskillGrid is where I answer those questions properly, once, with sources.</p>
<h2>What you will find here</h2>
<ul>
<li><strong>AI tools:</strong> what a tool does, what it costs and who it suits.</li>
<li><strong>How-to guides:</strong> numbered steps you can follow.</li>
<li><strong>Free courses and certificates:</strong> what is free to learn, what has a free certificate, and what needs payment.</li>
<li><strong>Career skills:</strong> which skills and certifications are worth the time.</li>
</ul>
<h2>How guides are made</h2>
<p>Every guide links to the sources it relies on, and shows a published and updated date. Guides are researched and drafted with help from AI tools, as the editorial policy explains. Prices, free trials and course rules change often, so always confirm on the official page before you pay. Our full approach is in the <a href="editorial-policy">editorial policy</a>.</p>
<h2>Elsewhere</h2>
<ul><li><a href="https://shahmikh.com" rel="noopener">shahmikh.com</a>, my tutoring site</li><li><a href="{LI}" rel="noopener">LinkedIn</a></li></ul>
<h2>See how a topic is taught here</h2>
<p>Try the <a href="blog-ap-computer-science-a-frq-guide#java-practice">12-minute Java question</a>: a short task, a worked answer, and the mistake behind each wrong result.</p>
<p>Questions or corrections: <a href="contact">contact page</a>.</p>""".replace("{LI}", LINKEDIN)
    ld = [PERSON, ORG, {"@type": "ProfilePage", "url": SITE + "/about", "mainEntity": {"@id": PERSON_ID}}]
    return simple("About UpskillGrid and Syed Shahmikh Ali",
                  "UpskillGrid is run by Syed Shahmikh Ali, a Preply Super Tutor who teaches computer science and IT. Learn who writes the guides and how they are checked.",
                  "about", "About UpskillGrid", "Who writes these guides, and how they are checked.", inner, ld, "About")


def build_contact():
    inner = """<h2>Email</h2>
<p>The fastest way to reach us is email: <a href="mailto:{e}">{e}</a>. We read every message and usually reply within two working days.</p>
<h2>What to write to us about</h2>
<ul>
<li><strong>Corrections:</strong> if a price, link or course rule in a guide is wrong or out of date, send the page link and what changed. For exam pages, include the exam and the year. Please do not send student names, marks or other private records. We fix confirmed errors and update the date on the page.</li>
<li><strong>Guide requests:</strong> tell us which AI tool, course or skill you want explained.</li>
<li><strong>Everything else:</strong> partnerships and general questions.</li>
</ul>
<p>We do not accept payment to change what a guide says about a product.</p>""".format(e=CONTACT_EMAIL)
    return simple("Contact UpskillGrid",
                  "Contact UpskillGrid by email to report a correction, request a guide on an AI tool or free course, or ask a general question. We reply within two working days.",
                  "contact", "Contact us", "Corrections, guide requests and questions are all welcome.", inner, [ORG], "Contact")


def build_editorial():
    inner = """<h2>Our standards</h2>
<ul>
<li><strong>Sources first.</strong> For prices, exam rules, certificates and course terms, we look for the official page of the company, exam board or university. Some guides also use independent reviews or training sites. Each guide lists its sources and links them where the claim is made, so you can see which is which.</li>
<li><strong>Tested exercises.</strong> When a page says we ran some code, we ran it, and the date is on the page.</li>
<li><strong>Dated.</strong> Every guide shows when it was published and when it was last updated. We only change the updated date when the content really changes.</li>
<li><strong>Clear about cost.</strong> We separate “free to learn”, “free badge”, “free certificate” and “paid”. If we could not confirm whether something is free, we say so or leave it out.</li>
<li><strong>No invented numbers.</strong> We do not make up statistics, reviews or success stories. Example numbers are labelled as examples.</li>
<li><strong>Independent.</strong> No company pays to appear in a guide or to change what we say. If we ever use affiliate links, the guide will say so clearly.</li>
</ul>
<h2>How we use AI</h2>
<p>Guides are researched and drafted with help from AI tools, including Claude. AI can be wrong, which is why guides link to their sources and why we publish corrections. Syed Shahmikh Ali runs UpskillGrid and is responsible for what appears here.</p>
<h2>Recent corrections</h2>
<ul>
<li><strong>23 December 2026, Coursera financial aid:</strong> several guides said aid could make a course free. Coursera now says aid can lower the cost but can't cover all of it, so we rewrote the Coursera guide and corrected every other mention.</li>
<li><strong>23 December 2026, free courses:</strong> Cisco's Introduction to Cybersecurity is listed at 6 hours, not 15. The Python guide now says you must register with edX for the free CS50P certificate.</li>
<li><strong>23 December 2026, AP Computer Science A:</strong> two guides said students write code on paper. The exam is fully digital in Bluebook. We also updated the 2026 score percentages to College Board's published figures.</li>
<li><strong>23 December 2026, calculators:</strong> the GPA calculator accepted negative credits, and the AP calculator rounded the composite it displayed. The UCAS and IB calculator answers on AS Levels, IB subjects and Standard Level points were also corrected.</li>
<li><strong>23 December 2026, AI tools:</strong> the free chatbot and study mode guides now cite each provider's own help pages. Message counts we could not confirm were removed.</li>
<li><strong>23 December 2026, Security+:</strong> the SY0-801 guide now shows the launch date and exam weights published by CompTIA.</li>
</ul>
<h2>Reporting a mistake</h2>
<p>Found something wrong? Send the page link to <a href="mailto:{e}">{e}</a>. We check it against the official source and update the guide if it needs fixing.</p>
<h2>Advertising</h2>
<p>UpskillGrid may show ads, for example through Google AdSense, to keep the guides free. Ads are kept separate from guide content and never decide what we recommend.</p>""".format(e=CONTACT_EMAIL)
    return simple("Editorial Policy: How UpskillGrid Guides Are Made",
                  "How UpskillGrid researches, checks, dates and corrects its guides on AI tools and free courses, and how we keep advertising separate from what we recommend.",
                  "editorial-policy", "Editorial policy", "How guides are researched, checked and corrected.", inner, [ORG], "Standards")


def static_date(name):
    """Date shown on a static page: the same value the sitemap uses, never the build date."""
    f = ROOT / "blog-routine" / "static_lastmod.json"
    return human_date(json.loads(f.read_text())[name])


def build_privacy():
    today = static_date("privacy")
    inner = """<p><em>Last updated: {d}</em></p>
<p>This policy explains what information upskillgrid.com (“UpskillGrid”, “we”) collects and how it is used. If you have questions, email <a href="mailto:{e}">{e}</a>.</p>
<h2>Information we collect</h2>
<ul>
<li><strong>Email you send us.</strong> If you email us, we receive your email address and message and use them only to reply.</li>
<li><strong>Server and security logs.</strong> The site is hosted on Cloudflare. Like most hosts, Cloudflare processes technical data such as IP address, browser type and pages requested to deliver and protect the site.</li>
</ul>
<p>We do not ask you to create an account and we do not sell personal information.</p>
<h2>Cookies and advertising</h2>
<p>We may use Google AdSense to show ads. Third-party vendors, including Google, use cookies to serve ads based on a user’s prior visits to this website or other websites. Google’s use of advertising cookies enables it and its partners to serve ads to you based on your visit to this site and/or other sites on the Internet.</p>
<p>You can opt out of personalized advertising by visiting Google’s <a href="https://adssettings.google.com" rel="noopener">Ads Settings</a>. You can also opt out of some third-party vendors’ use of cookies for personalized advertising at <a href="https://www.aboutads.info/choices/" rel="noopener">aboutads.info</a>. To learn how Google uses information from sites that use its services, see <a href="https://policies.google.com/technologies/partner-sites" rel="noopener">How Google uses information from sites or apps that use our services</a>.</p>
<p>Where the law requires it, for example in the EEA and the UK, you will be asked for consent before personalized ads or non-essential cookies are used.</p>
<h2>Analytics</h2>
<p>We use <a href="https://www.cloudflare.com/web-analytics/" rel="noopener">Cloudflare Web Analytics</a> to count visits and see which guides are useful. It does not use cookies, does not track you across other websites, and does not build a profile of you. It records basic page-view data such as the page visited, the referring site, browser type, country, and page load speed. Cloudflare’s handling of this data is described in its <a href="https://www.cloudflare.com/privacypolicy/" rel="noopener">privacy policy</a>.</p>
<h2>Links to other sites</h2>
<p>Guides link to official course and product pages. Those sites have their own privacy policies, which we do not control.</p>
<h2>Children</h2>
<p>This site is meant for a general audience and is not directed at children under 13. We do not knowingly collect personal information from children.</p>
<h2>Your choices and rights</h2>
<p>You can ask us to delete any email correspondence with you. Depending on where you live, you may have other rights over your personal data. Contact us to use them.</p>
<h2>Changes</h2>
<p>We will post any changes to this policy on this page and update the date at the top.</p>""".format(d=today, e=CONTACT_EMAIL)
    return simple("Privacy Policy | UpskillGrid",
                  "Read how UpskillGrid handles your data, including emails you send us, hosting logs, and cookies used by Google AdSense, plus how to opt out of personalized ads.",
                  "privacy", "Privacy policy", "What we collect, why, and the choices you have.", inner, [ORG])


def build_terms():
    today = static_date("terms")
    inner = """<p><em>Last updated: {d}</em></p>
<h2>Using this site</h2>
<p>UpskillGrid provides general information about AI tools, technology skills, online courses and certificates. By using the site you agree to these terms.</p>
<h2>No guarantees</h2>
<p>We link guides to their sources, but prices, free trials, course content and certificate rules are set by other companies and change often. Always confirm details on the official page before you sign up or pay. Information here is not professional, legal or financial advice.</p>
<p>Calculators give unofficial estimates. AP score bands are our own estimates, and universities and exam boards make the final decision on grades, credit and offers. UpskillGrid is not affiliated with College Board, the IB, UCAS, Cambridge or CompTIA.</p>
<h2>Third-party links</h2>
<p>We link to other websites for reference. We are not responsible for their content, prices or policies.</p>
<h2>Content</h2>
<p>Guides and images on this site belong to UpskillGrid unless stated otherwise. You may link to any page and quote short parts with a link back. Please do not copy whole guides.</p>
<h2>Contact</h2>
<p>Questions about these terms: <a href="mailto:{e}">{e}</a>.</p>""".format(d=today, e=CONTACT_EMAIL)
    return simple("Terms of Use | UpskillGrid",
                  "The terms for using UpskillGrid: guides are general information, course prices and rules change, so confirm details on official pages before you pay.",
                  "terms", "Terms of use", "The short version: guides are general information, so check official pages before you pay.", inner, [ORG])


def build_404():
    body = """<section class="page-hero"><div class="container"><p class="eyebrow">Error 404</p><h1>That page is not here</h1><p>The link may be old or mistyped. Try the guides instead.</p><a class="btn btn--primary" href="/blog">Browse all guides</a></div></section>"""
    return page("Page not found | UpskillGrid",
                "The page you were looking for does not exist on UpskillGrid. Browse our guides on AI tools, tech how-tos, free courses and career skills instead of this missing one.",
                "404", body, noindex=True)


# ---------------------------------------------------------------- outputs

def clean_links(s):
    s = re.sub(r'href="index\.html((?:#[^"]*)?)"', lambda m: 'href="/%s"' % m.group(1), s)
    return re.sub(r'href="(?!https?:|mailto:|#|/)([^"#?]+)\.html((?:[#?][^"]*)?)"', r'href="\1\2"', s)


def write(name, s):
    (PUB / name).write_text(clean_links(s), encoding="utf-8")


def build_sitemap(posts, tools=()):
    today = datetime.date.today().isoformat()
    newest = max([p["modified"][:10] for p in posts], default=today)
    urls = [("", newest), ("blog", newest), ("about", None), ("contact", None), ("editorial-policy", None),
            ("privacy", None), ("terms", None)]
    urls += [("blog-" + p["slug"], p["modified"][:10]) for p in posts]
    if tools:
        urls += [("tools", max(t["modified"][:10] for t in tools))]
        urls += [(t["slug"], t["modified"][:10]) for t in tools]
    lm_file = ROOT / "blog-routine" / "static_lastmod.json"
    static_lm = json.loads(lm_file.read_text()) if lm_file.exists() else {}
    rows = []
    for path, lm in urls:
        lm = lm or static_lm.setdefault(path or "home", today)
        loc = SITE + ("/" + path if path else "/")
        rows.append("  <url><loc>%s</loc><lastmod>%s</lastmod></url>" % (loc, lm))
    lm_file.write_text(json.dumps(static_lm, indent=2) + "\n")
    (PUB / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     + "\n".join(rows) + "\n</urlset>\n", encoding="utf-8")


ROBOTS = """# Search engines and AI search/user agents are welcome.
User-agent: *
Allow: /

Sitemap: https://upskillgrid.com/sitemap.xml
"""


# AdSense seller declaration, served at /ads.txt
ADS_TXT = "google.com, pub-3418475253510402, DIRECT, f08c47fec0942fa0\n"


def main():
    check_only = "--check" in sys.argv
    posts = all_posts()
    slugs = {p["slug"] for p in posts}
    failed = False
    for p in posts:
        errs, warns, words = validate(p, slugs)
        for w in warns:
            print("[warn] %s: %s" % (p["slug"], w))
        for e in errs:
            print("[ERROR] %s: %s" % (p.get("slug", "?"), e))
        if errs:
            failed = True
        else:
            print("[ok] %s: %d words" % (p["slug"], words))
    tools = all_tools()
    for t in tools:
        errs, warns, words = validate_tool(t, slugs)
        for w in warns:
            print("[warn] tool %s: %s" % (t["slug"], w))
        for e in errs:
            print("[ERROR] tool %s: %s" % (t["slug"], e))
        if errs:
            failed = True
        else:
            print("[ok] tool %s: %d words" % (t["slug"], words))
    if failed:
        sys.exit(1)
    if check_only:
        return
    for p in posts:
        write("blog-%s.html" % p["slug"], render_post(p))
    for t in tools:
        write("%s.html" % t["slug"], render_tool(t))
    write("tools.html", build_tools(tools))
    write("index.html", build_home(posts, tools))
    write("blog.html", build_blog(posts))
    write("about.html", build_about())
    write("contact.html", build_contact())
    write("editorial-policy.html", build_editorial())
    write("privacy.html", build_privacy())
    write("terms.html", build_terms())
    write("404.html", build_404())
    build_sitemap(posts, tools)
    (PUB / "robots.txt").write_text(ROBOTS, encoding="utf-8")
    (PUB / "ads.txt").write_text(ADS_TXT, encoding="utf-8")
    print("[ok] site built: %d posts, %d tools, sitemap and robots.txt written" % (len(posts), len(tools)))


if __name__ == "__main__":
    main()
