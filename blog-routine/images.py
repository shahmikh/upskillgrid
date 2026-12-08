#!/usr/bin/env python3
"""Make original images for every post: a cover (1200x630) and an "at a glance" card.

Images are drawn from each post's own title, summary and takeaways, so they are original.
Output: public/img/<slug>-cover.webp, public/img/<slug>-cover.jpg (for social previews),
        public/img/<slug>-glance.webp
Usage:  python3 blog-routine/images.py            (only posts that have no images yet)
        python3 blog-routine/images.py --force    (redo all)
"""
import html
import io
import json
import pathlib
import re
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / "public"
IMG = PUB / "img"
POSTS = ROOT / "blog-routine" / "posts"
import base64
FONTS = "data:font/woff2;base64,"


def _f(name):
    return FONTS + base64.b64encode((PUB / "fonts" / name).read_bytes()).decode()

CAT = {
    "ai-tools": ("AI Tools", "#10B981", "#D1FAE5", "ai"),
    "how-to": ("How-To Guide", "#6366F1", "#E0E7FF", "steps"),
    "free-courses": ("Free Courses", "#F59E0B", "#FEF3C7", "cert"),
    "career-skills": ("Career Skills", "#F43F5E", "#FFE4E6", "career"),
}

ICONS = {
    "ai": '<svg viewBox="0 0 120 120"><rect x="22" y="22" width="76" height="76" rx="18" fill="none" stroke="currentColor" stroke-width="7"/><path d="M42 78 L55 42 L68 78 M47 66 H63" fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M80 44 V78" stroke="currentColor" stroke-width="7" stroke-linecap="round"/><path d="M40 10 V22 M60 10 V22 M80 10 V22 M40 98 V110 M60 98 V110 M80 98 V110 M10 40 H22 M10 60 H22 M10 80 H22 M98 40 H110 M98 60 H110 M98 80 H110" stroke="currentColor" stroke-width="6" stroke-linecap="round"/></svg>',
    "steps": '<svg viewBox="0 0 120 120"><circle cx="30" cy="30" r="14" fill="currentColor"/><circle cx="30" cy="90" r="14" fill="none" stroke="currentColor" stroke-width="7"/><circle cx="90" cy="60" r="14" fill="none" stroke="currentColor" stroke-width="7"/><path d="M44 30 H70 Q90 30 90 46 M90 74 Q90 90 70 90 H44" fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round"/></svg>',
    "cert": '<svg viewBox="0 0 120 120"><rect x="14" y="18" width="92" height="64" rx="10" fill="none" stroke="currentColor" stroke-width="7"/><path d="M30 40 H74 M30 56 H60" stroke="currentColor" stroke-width="7" stroke-linecap="round"/><circle cx="84" cy="82" r="16" fill="currentColor"/><path d="M76 96 L72 112 L84 105 L96 112 L92 96" fill="currentColor"/></svg>',
    "career": '<svg viewBox="0 0 120 120"><path d="M14 100 H106" stroke="currentColor" stroke-width="7" stroke-linecap="round"/><rect x="22" y="70" width="18" height="30" rx="4" fill="currentColor" opacity=".45"/><rect x="51" y="52" width="18" height="48" rx="4" fill="currentColor" opacity=".7"/><rect x="80" y="30" width="18" height="70" rx="4" fill="currentColor"/><path d="M24 50 L52 30 L66 40 L96 14 M80 14 H96 V30" fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}

BASE_CSS = """
@font-face{font-family:J;font-weight:800;src:url(%(j8)s)}
@font-face{font-family:J;font-weight:700;src:url(%(j7)s)}
@font-face{font-family:D;font-weight:400;src:url(%(d4)s)}
@font-face{font-family:D;font-weight:600;src:url(%(d6)s)}
*{box-sizing:border-box;margin:0;padding:0}
body{width:1200px;font-family:D,"DejaVu Sans",sans-serif;-webkit-font-smoothing:antialiased}
.brand{display:flex;align-items:center;gap:14px;font-family:J;font-weight:800;font-size:28px;letter-spacing:-.02em}
.brand i{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;font-style:normal;font-size:20px;color:#0F172A}
""" % {"j8": _f("plus-jakarta-sans-latin-800-normal.woff2"), "j7": _f("plus-jakarta-sans-latin-700-normal.woff2"),
       "d4": _f("dm-sans-latin-400-normal.woff2"), "d6": _f("dm-sans-latin-600-normal.woff2")}

COVER = """<html><head><style>%(base)s
body{height:630px;background:#0F172A;color:#fff;position:relative;overflow:hidden}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.055) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.055) 1px,transparent 1px);background-size:48px 48px}
.glow{position:absolute;width:640px;height:640px;border-radius:50%%;right:-160px;top:-180px;background:radial-gradient(circle,%(acc)s55,transparent 65%%)}
.wrap{position:absolute;inset:0;padding:64px 70px;display:flex;flex-direction:column}
.pill{align-self:flex-start;background:%(acc)s;color:#0F172A;font-family:J;font-weight:800;font-size:22px;padding:10px 22px;border-radius:999px;letter-spacing:.02em;text-transform:uppercase}
h1{font-family:J;font-weight:800;font-size:%(fs)spx;line-height:1.08;letter-spacing:-.025em;margin-top:34px;max-width:820px}
p{font-size:25px;line-height:1.45;color:#CBD5E1;margin-top:22px;max-width:780px}
.foot{margin-top:auto;display:flex;align-items:center;justify-content:space-between}
.foot span{font-size:22px;color:#94A3B8}
.brand i{background:%(acc)s}
.icon{position:absolute;right:76px;top:150px;width:230px;height:230px;border-radius:44px;background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.12);display:grid;place-items:center;color:%(acc)s}
.icon svg{width:150px;height:150px}
</style></head><body><div class="grid"></div><div class="glow"></div><div class="icon">%(icon)s</div>
<div class="wrap"><span class="pill">%(cat)s</span><h1>%(title)s</h1><p>%(sub)s</p>
<div class="foot"><div class="brand"><i>U</i>UpskillGrid</div><span>upskillgrid.com</span></div></div></body></html>"""

GLANCE = """<html><head><style>%(base)s
body{background:#F8FAFC;padding:56px 64px 50px;color:#0F172A}
.top{display:flex;align-items:center;justify-content:space-between;margin-bottom:26px}
.tag{background:%(soft)s;color:#0F172A;font-family:J;font-weight:800;font-size:20px;padding:9px 20px;border-radius:999px;text-transform:uppercase;letter-spacing:.04em}
.brand{font-size:24px}.brand i{background:%(acc)s;width:34px;height:34px;font-size:17px}
h2{font-family:J;font-weight:800;font-size:44px;line-height:1.12;letter-spacing:-.02em;margin-bottom:34px}
ol{list-style:none;display:grid;gap:18px}
li{display:flex;gap:22px;align-items:flex-start;background:#fff;border:2px solid #E2E8F0;border-radius:22px;padding:24px 28px;font-size:25px;line-height:1.45;color:#1E293B}
li b{flex:none;width:46px;height:46px;border-radius:50%%;background:%(acc)s;color:#0F172A;display:grid;place-items:center;font-family:J;font-weight:800;font-size:22px;margin-top:-2px}
.src{margin-top:26px;font-size:19px;color:#64748B}
</style></head><body><div class="top"><span class="tag">At a glance</span><div class="brand"><i>U</i>UpskillGrid</div></div>
<h2>%(title)s</h2><ol>%(items)s</ol><p class="src">Checked against official sources · full guide at upskillgrid.com</p></body></html>"""


def plain(s):
    return html.escape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip())


def save(png, stem, jpg=False):
    im = Image.open(io.BytesIO(png)).convert("RGB")
    im.save(IMG / (stem + ".webp"), "WEBP", quality=82, method=6)
    if jpg:
        im.save(IMG / (stem + ".jpg"), "JPEG", quality=86, optimize=True, progressive=True)
    return im.size


def main():
    force = "--force" in sys.argv
    IMG.mkdir(exist_ok=True)
    sizes = {}
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1200, "height": 630})
        for f in sorted(POSTS.glob("*.json")):
            p = json.loads(f.read_text(encoding="utf-8"))
            slug = p["slug"]
            cat, acc, soft, icon = CAT[p["category"]]
            done = (IMG / (slug + "-cover.webp")).exists() and (IMG / (slug + "-glance.webp")).exists()
            if done and not force:
                for k in ("cover", "glance"):
                    sizes[slug + "-" + k] = Image.open(IMG / (slug + "-" + k + ".webp")).size
                continue
            title = p["h1"]
            fs = 62 if len(title) <= 55 else 54 if len(title) <= 75 else 46
            pg.set_viewport_size({"width": 1200, "height": 630})
            pg.set_content(COVER % dict(base=BASE_CSS, acc=acc, fs=fs, cat=cat, title=html.escape(title),
                                        sub=html.escape(p["card_summary"]), icon=ICONS[icon]))
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(120)
            sizes[slug + "-cover"] = save(pg.screenshot(), slug + "-cover", jpg=True)
            items = "".join("<li><b>%d</b><span>%s</span></li>" % (i + 1, plain(t)) for i, t in enumerate(p["takeaways"]))
            pg.set_content(GLANCE % dict(base=BASE_CSS, acc=acc, soft=soft, title=html.escape(title), items=items))
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(120)
            sizes[slug + "-glance"] = save(pg.screenshot(full_page=True), slug + "-glance")
            print("[img]", slug)
        br.close()
    (ROOT / "blog-routine" / "image_sizes.json").write_text(json.dumps(sizes, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
