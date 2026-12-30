#!/usr/bin/env python3
"""Cover and share images for new posts on a SOMIN Group site. Free: no image tool and no credits.

usage: group_images.py <site_dir> <posts.json>      (run before group_add_posts.py)
Each post needs "img" (new name: the next free c01, c02...) and "src" (an existing cover, such as a03 or b07;
use a different one for each article and not the one used last week). The new cover is a crop, mirror and hue
variant of the site's own artwork; share cards follow the site's existing layout. Look at the results before publishing.
Needs: pip install pillow cairosvg fonttools brotli, and npm for the two open-source fonts.
"""
import glob, json, os, re, subprocess, sys, html, tarfile, tempfile
import cairosvg, io
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageEnhance, ImageFilter

site, spec = sys.argv[1], sys.argv[2]
posts = json.load(open(spec, encoding="utf-8"))
R = lambda *a: os.path.join(site, *a)
css = open(R("assets/site.css"), encoding="utf-8").read()
var = lambda k: re.search(r"--%s:([^;}]+)" % k, css).group(1).strip()
HERO, ACC = var("hero"), var("aondark")
FH = re.search(r"--fh:'([^']+)'", css).group(1)
FONTS = os.path.expanduser("~/.fonts")
fh_file = os.path.join(FONTS, FH.lower().replace(" ", "-") + "-700.ttf")
fb_file = os.path.join(FONTS, "Inter-500.ttf")

def get_font(family, weight, target):
    """Fetch an open-source font from npm (@fontsource) and convert it to TTF."""
    if os.path.exists(target):
        return
    from fontTools.ttLib import TTFont
    name = family.lower().replace(" ", "-")
    os.makedirs(FONTS, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["npm", "pack", "--silent", "@fontsource/" + name], cwd=t, check=True, stdout=subprocess.DEVNULL)
        with tarfile.open(glob.glob(t + "/*.tgz")[0]) as z:
            z.extractall(t, filter="data")
        f = TTFont("%s/package/files/%s-latin-%d-normal.woff2" % (t, name, weight))
        f.flavor = None
        f.save(target)

get_font(FH, 700, fh_file)
get_font("Inter", 500, fb_file)
home = open(R("index.html"), encoding="utf-8").read()
foot = home[home.index('<footer'):]
logo_svg = re.search(r"<svg.*?</svg>", foot, re.S).group(0)  # light-on-dark footer variant
host = open(R("CNAME")).read().strip()
hexrgb = lambda h: tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))

def variant(im, k):
    w, h = im.size
    z = [1.18, 1.3, 1.22, 1.35, 1.25][k % 5]
    cw, ch = int(w / z), int(h / z)
    ax = [0.0, 1.0, 0.5, 0.15, 0.85][k % 5]
    ay = [0.5, 0.2, 0.9, 0.1, 0.6][(k * 2) % 5]
    x, y = int((w - cw) * ax), int((h - ch) * ay)
    im = im.crop((x, y, x + cw, y + ch)).resize((w, h), Image.LANCZOS)
    if k % 2 == 0:
        im = ImageOps.mirror(im)
    hsv = im.convert("HSV")
    hch, s, v = hsv.split()
    shift = [10, -12, 18, -6, 6][k % 5]
    hch = hch.point(lambda p: (p + shift) % 256)
    im = Image.merge("HSV", (hch, s, v)).convert("RGB")
    return ImageEnhance.Contrast(im).enhance(1.05)

def wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            lines.append(cur); cur = wd
    lines.append(cur)
    return lines

for p in posts:
    if os.path.exists(R("assets/img", p["img"] + ".webp")) and "--force" not in sys.argv:
        raise SystemExit("cover name already used: " + p["img"])
for k, p in enumerate(posts):
    src = Image.open(R("assets/img", p["src"] + ".webp")).convert("RGB")
    cov = variant(src, k)
    cov.save(R("assets/img", p["img"] + ".webp"), "WEBP", quality=82)
    cov.resize((640, 427), Image.LANCZOS).save(R("assets/img", p["img"] + "-640.webp"), "WEBP", quality=80)
    # OG 1200x630
    W, H = 1200, 630
    base = Image.new("RGB", (W, H), hexrgb(HERO))
    art = cov.resize((int(H * 1.5), H), Image.LANCZOS)
    base.paste(art, (W - art.width, 0))
    grad = Image.new("L", (W, 1))
    for x in range(W):
        a = 255 if x < 380 else max(0, int(255 * (1 - (x - 380) / 520)))
        grad.putpixel((x, 0), max(a, 70))
    grad = grad.resize((W, H))
    base = Image.composite(Image.new("RGB", (W, H), hexrgb(HERO)), base, grad)
    dr = ImageDraw.Draw(base)
    lg = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=logo_svg.encode(), output_height=56))).convert("RGBA")
    base.paste(lg, (56, 50), lg)
    eb = ImageFont.truetype(fb_file, 22)
    sec = " ".join(html.unescape(p["section"]).upper())
    tf_size = 62
    tf = ImageFont.truetype(fh_file, tf_size)
    lines = wrap(dr, p["title"], tf, 700)
    while len(lines) > 3 and tf_size > 40:
        tf_size -= 4; tf = ImageFont.truetype(fh_file, tf_size); lines = wrap(dr, p["title"], tf, 700)
    lh = int(tf_size * 1.15)
    ty = 470 - lh * len(lines)
    dr.text((58, ty - 50), sec, font=eb, fill=hexrgb(ACC))
    for i, ln in enumerate(lines):
        dr.text((56, ty + i * lh), ln, font=tf, fill=(255, 255, 255))
    sf = ImageFont.truetype(fb_file, 24)
    dr.text((58, 538), host, font=sf, fill=(225, 230, 240))
    tp = "Technology partner "
    x0 = 520
    dr.text((x0, 538), tp, font=sf, fill=(225, 230, 240))
    bf = ImageFont.truetype(fh_file, 24)
    dr.text((x0 + dr.textlength(tp, font=sf), 538), "SOMIN", font=bf, fill=hexrgb(ACC))
    dr.rectangle((0, H - 8, W, H), fill=hexrgb(ACC))
    os.makedirs(R("assets/img/og"), exist_ok=True)
    base.save(R("assets/img/og", p["slug"] + ".jpg"), "JPEG", quality=86)
print("images:", len(posts))
