#!/usr/bin/env python3
"""Add new English blog posts to a SOMIN Group static site, using the site's own article as template.

usage: group_add_posts.py <site_dir> <posts.json>
posts.json: [{slug,title,description,ogdesc,section,keywords,date,read,img,src,alt,answer,body,faqs:[[q,a]],related:[slug,slug,slug]}]
  date     YYYY-MM-DD, one weekday per article
  img      name of the new cover without extension (c01...), made first by group_images.py from "src"
  answer   the direct answer that opens the article (HTML allowed), body = the rest as HTML (h2, h3, p, ul, ol, strong, a)
  related  three slugs: new ones or articles already on the blog
Links to other pages of the site are root-relative: /blog/<slug>/
Afterwards: tools/fix_404.py, tools/i18n.py extract / todo / merge / build, tools/check_site.py (0 errors).
"""
import datetime, html, json, os, re, sys
from email.utils import format_datetime

site, spec = sys.argv[1], sys.argv[2]
posts = json.load(open(spec, encoding="utf-8"))
for p in posts:
    datetime.date.fromisoformat(p["date"])  # every post needs its own date, YYYY-MM-DD
posts.sort(key=lambda p: p["date"], reverse=True)  # newest first, as on the blog page
DATE = posts[0]["date"]
def disp(p):
    d = datetime.date.fromisoformat(p["date"])
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)
P = {p["slug"]: p for p in posts}
R = lambda *a: os.path.join(site, *a)
rd = lambda p: open(p, encoding="utf-8").read()
def wr(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(s)
E = lambda s: html.escape(s, quote=True).replace("&#x27;", "&#x27;")
HOST = rd(R("CNAME")).strip().split()[0]
SITE = "https://" + HOST

old_slugs = sorted(x for x in os.listdir(R("blog")) if os.path.isfile(R("blog", x, "index.html")) and x not in P)
tpl = rd(R("blog", old_slugs[0], "index.html"))
BLOG = rd(R("blog", "index.html"))
BRAND = re.search(r'<meta property="og:site_name" content="([^"]*)">', tpl).group(1)
BRAND_T = html.unescape(BRAND)

def sub1(pat, rep, s, flags=0):
    s2, n = re.subn(pat, lambda m: rep(m) if callable(rep) else rep, s, count=1, flags=flags)
    if not n:
        raise SystemExit("pattern not found: " + pat[:80])
    return s2

def textlen(h):
    return len(re.sub(r"<[^>]+>", " ", h).split())

def card_from(tmpl_card, p):
    c = tmpl_card
    c = sub1(r'href="/blog/[^"/]+/"', 'href="/blog/%s/"' % p["slug"], c)
    c = sub1(r'<img src="/assets/img/[^"]+?-640\.webp" alt="[^"]*"', '<img src="/assets/img/%s-640.webp" alt="%s"' % (p["img"], E(p["alt"])), c)
    c = re.sub(r'<span class="tag">.*?</span>', '<span class="tag">%s</span>' % E(p["section"]), c, count=1)
    c = re.sub(r'<h3>.*?</h3>', '<h3>%s</h3>' % E(p["title"]), c, count=1)
    c = re.sub(r'<p>.*?</p>', '<p>%s</p>' % E(p["description"]), c, count=1)
    c = re.sub(r'(<div class="meta"[^>]*>).*?(</div>)', lambda m: m.group(1) + "%s · %d min read" % (disp(p), p["read"]) + m.group(2), c, count=1)
    return c

CARD_RE = r'<a class="post-card" href="[^"]*">.*?</a>'

def card_for(tc, slug):
    """Card for a new post, or the site's own card for an article that is already live."""
    if slug in P:
        return card_from(tc, P[slug])
    m = re.search(r'<a class="post-card" href="/blog/%s/">.*?</a>' % re.escape(slug), BLOG, re.S)
    if not m:
        raise SystemExit("related article not found on the blog page: " + slug)
    return m.group(0)

def build_page(p):
    s = tpl
    t, desc = p["title"], p["description"]
    url = "%s/blog/%s/" % (SITE, p["slug"])
    og = "%s/assets/img/og/%s.jpg" % (SITE, p["slug"])
    s = sub1(r"<title>.*?</title>", "<title>%s</title>" % E(t), s)
    s = sub1(r'<meta name="description" content="[^"]*">', '<meta name="description" content="%s">' % E(desc), s)
    s = sub1(r'<link rel="canonical" href="[^"]*">', '<link rel="canonical" href="%s">' % url, s)
    s = re.sub(r'\n<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", s)
    s = re.sub(r'\n<meta property="og:locale:alternate" content="[^"]*">', "", s)
    for k, v in [("og:title", t), ("og:description", p["ogdesc"]), ("og:url", url), ("og:image", og),
                 ("og:image:alt", "%s, %s" % (t, BRAND_T))]:
        s = sub1(r'<meta property="%s" content="[^"]*">' % re.escape(k), '<meta property="%s" content="%s">' % (k, E(v)), s)
    for k, v in [("twitter:title", t), ("twitter:description", p["ogdesc"]), ("twitter:image", og),
                 ("twitter:image:alt", "%s, %s" % (t, BRAND_T))]:
        s = sub1(r'<meta name="%s" content="[^"]*">' % re.escape(k), '<meta name="%s" content="%s">' % (k, E(v)), s)
    s = sub1(r'<meta property="article:published_time" content="[^"]*">', '<meta property="article:published_time" content="%s">' % p["date"], s)
    s = sub1(r'<meta property="article:section" content="[^"]*">', '<meta property="article:section" content="%s">' % E(p["section"]), s)
    s = sub1(r'<meta name="keywords" content="[^"]*">', '<meta name="keywords" content="%s">' % E(p["keywords"]), s)
    # JSON-LD
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
    ld = json.loads(m.group(1))
    body_html = '<p class="answer">%s</p>\n%s' % (p["answer"], p["body"])
    for node in ld["@graph"]:
        ty = node.get("@type")
        if ty == "BlogPosting":
            node.update(headline=t, description=desc, datePublished=p["date"], dateModified=p["date"],
                        image=[og, "%s/assets/img/%s.webp" % (SITE, p["img"])], url=url, mainEntityOfPage=url,
                        keywords=p["keywords"], articleSection=p["section"], wordCount=textlen(body_html))
        elif ty == "BreadcrumbList":
            it = node["itemListElement"]
            it[-1]["name"] = t
            it[-1]["item"] = url
        elif ty == "FAQPage":
            node["mainEntity"] = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faqs"]]
    s = s[:m.start(1)] + json.dumps(ld, ensure_ascii=False) + s[m.end(1):]
    # article body
    art = re.search(r'<article class="post">.*?</article>', s, re.S).group(0)
    crumbs = re.search(r'<nav class="crumbs".*?</nav>', art, re.S).group(0)
    crumbs = re.sub(r'(</a>\s*/\s*)([^<]*)(</nav>)$', lambda m: m.group(1) + E(p["section"]) + m.group(3), crumbs)
    h1 = re.search(r'<h1[^>]*>', art).group(0)
    meta = re.search(r'<p class="meta">(.*?)</p>', art, re.S).group(1)
    meta = re.sub(r'^.*?min read', "%s · %d min read" % (disp(p), p["read"]), meta, count=1)
    head_open = art[:art.index('<nav class="crumbs"')]
    fig = re.search(r'<div class="wrap"[^>]*><figure class="cover".*?</figure></div>', art, re.S).group(0)
    fig = re.sub(r'assets/img/[^"]+?\.webp', "assets/img/%s.webp" % p["img"], fig, count=1)
    fig = re.sub(r'(<img [^>]*?alt=")[^"]*(")', lambda m: m.group(1) + E(p["alt"]) + m.group(2), fig, count=1)
    prose_open = re.search(r'<div class="wrap narrow prose">', art).group(0)
    faq_open = re.search(r'<section id="faq"[^>]*><h2>[^<]*</h2>', art).group(0)
    faqs = "".join("<details><summary>%s</summary><p>%s</p></details>" % (E(q), E(a)) for q, a in p["faqs"])
    cta0 = re.search(r'<div class="cta-box">.*?</div>', art, re.S).group(0)
    after_cta = art[art.index(cta0) + len(cta0):]
    cta = re.sub(r'%20%28re%3A%20[^"]*?%29', lambda m: "%20%28re%3A%20" + __import__("urllib.parse").parse.quote(t, safe="") + "%29", cta0)
    new_art = (head_open + crumbs + "\n" + h1 + E(t) + "</h1>" + '<p class="meta">' + meta + "</p></div>\n" + fig + "\n" + prose_open +
               body_html + "\n" + faq_open + faqs + "</section>\n" + cta + after_cta)
    s = s.replace(art, new_art)
    # keep reading
    kr = re.search(r'(<h2>Keep reading</h2><div class="grid g3"[^>]*>)(.*?)(</div></div></section>)', s, re.S)
    if kr:
        tc = re.search(CARD_RE, kr.group(2), re.S).group(0)
        cards = "".join(card_for(tc, x) for x in p["related"])
        s = s[:kr.start(2)] + cards + s[kr.end(2):]
    s = re.sub(r"<!--i18n:langsw-->.*?<!--/i18n:langsw-->", "<!--i18n:langsw--><!--/i18n:langsw-->", s, flags=re.S)
    return s

for p in posts:
    wr(R("blog", p["slug"], "index.html"), build_page(p))

# blog index: new cards first
bi = rd(R("blog", "index.html"))
grid = re.search(r'(<div class="grid g3"[^>]*>)(<a class="post-card".*?)(</div>\s*</div>\s*</section>)', bi, re.S)
tc = re.search(CARD_RE, grid.group(2), re.S).group(0)
new_cards = "".join(card_from(tc, p) for p in posts)
bi = bi[:grid.start(2)] + new_cards + bi[grid.start(2):]
wr(R("blog", "index.html"), bi)

# home: latest three
hi = rd(R("index.html"))
cards = list(re.finditer(CARD_RE, hi, re.S))
if len(cards) >= 3:
    tc = cards[0].group(0)
    rep = "".join(card_from(tc, p) for p in posts[:3])
    hi = hi[:cards[0].start()] + rep + hi[cards[2].end():]
    wr(R("index.html"), hi)

# feed.xml
fx = rd(R("feed.xml"))
def pub(p):
    d = datetime.date.fromisoformat(p["date"])
    return format_datetime(datetime.datetime(d.year, d.month, d.day, 9, 0, tzinfo=datetime.timezone(datetime.timedelta(hours=8))))
items = "".join("<item><title>%s</title><link>%s/blog/%s/</link><guid>%s/blog/%s/</guid><pubDate>%s</pubDate><description>%s</description></item>\n"
                % (E(p["title"]), SITE, p["slug"], SITE, p["slug"], pub(p), E(p["description"])) for p in posts)
i = fx.index("<item>")
wr(R("feed.xml"), fx[:i] + items + fx[i:])

# sitemap-en.xml (build rewrites the alternates)
sx = rd(R("sitemap-en.xml"))
rows = "".join("<url><loc>%s/blog/%s/</loc><lastmod>%s</lastmod><priority>0.7</priority></url>\n" % (SITE, p["slug"], p["date"]) for p in posts)
m = re.search(r"<url><loc>%s/blog/[^<]+/</loc>" % re.escape(SITE), sx)
sx = sx[:m.start()] + rows + sx[m.start():]
sx = re.sub(r"(<url><loc>%s/blog/</loc>.*?<lastmod>)[^<]*" % re.escape(SITE), lambda m: m.group(1) + DATE, sx, count=1, flags=re.S)
sx = re.sub(r"(<url><loc>%s/</loc>.*?<lastmod>)[^<]*" % re.escape(SITE), lambda m: m.group(1) + DATE, sx, count=1, flags=re.S)
wr(R("sitemap-en.xml"), sx)

def md(h):
    h = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', lambda m: "[%s](%s)" % (m.group(2), m.group(1) if m.group(1).startswith("http") else SITE + m.group(1)), h)
    h = re.sub(r"<h2>(.*?)</h2>", r"\n## \1\n", h)
    h = re.sub(r"<h3>(.*?)</h3>", r"\n### \1\n", h)
    h = re.sub(r"<li>(.*?)</li>", r"\n- \1\n", h, flags=re.S)
    h = re.sub(r"</?(strong|b)>", "**", h)
    h = re.sub(r"<blockquote>(.*?)</blockquote>", r"\n> \1\n", h, flags=re.S)
    h = re.sub(r"<[^>]+>", "\n", h)
    h = html.unescape(h)
    return re.sub(r"\n{3,}", "\n\n", h).strip()

# article counts in copy
N = len(old_slugs) + len(posts)
WORDS = "Ten|Twenty|Thirty|Forty|Fifty"
for f in [R("index.html"), R("blog", "index.html")]:
    t = rd(f)
    t = re.sub(r"All \d+ articles →", "All %d articles →" % N, t)
    t = re.sub(r"\b(%s|\d+) (essays|pieces)\b" % WORDS, lambda m: "%d %s" % (N, m.group(2)), t)
    wr(f, t)

# llms.txt + llms-full.txt
for name in ["llms.txt", "llms-full.txt"]:
    if not os.path.exists(R(name)):
        continue
    t = rd(R(name))
    lines = "".join("- [%s](%s/blog/%s/): %s\n" % (p["title"], SITE, p["slug"], p["description"]) for p in posts)
    t = t.replace("## Articles\n", "## Articles\n" + lines, 1)
    t = re.sub(r"\): (\w+) articles\n", "): %d articles\n" % N, t)
    if name == "llms-full.txt" and "# Full articles" in t:
        full = "".join("\n\n# %s\nURL: %s/blog/%s/ · Published %s\n\n%s\n" % (p["title"], SITE, p["slug"], p["date"],
                       md('<p>%s</p>%s' % (p["answer"], p["body"])) + "\n\n## FAQ\n" + "".join("\n- **%s** %s" % (q, a) for q, a in p["faqs"]))
                       for p in posts)
        t = t.replace("# Full articles\n", "# Full articles\n" + full, 1)
    wr(R(name), t)
print("added %d posts to %s" % (len(posts), HOST))
