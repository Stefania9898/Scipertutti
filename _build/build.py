#!/usr/bin/env python3
"""Genera una pagina vera per ogni comprensorio (es. /pila) a partire da index.html.

La fonte unica è _build/src.html: si modifica solo quella, poi si rilancia
    python3 _build/build.py
che rigenera index.html (home leggera), assets/app.js, assets/fonts.css, assets/osm/*.json, le pagine
<slug>.html, sitemap.xml e robots.txt.
"""
import hashlib, html, json, os, re, subprocess, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.scipertutti.it/"
# nomi di file più leggibili per gli id brevi della Valle d'Aosta
NICE = {"gsj": "gressoney-saint-jean", "lathuile": "la-thuile"}

def P(*a): return os.path.join(ROOT, *a)
def h8(b): return hashlib.sha1(b.encode()).hexdigest()[:10]
def esc(x): return html.escape(str(x), quote=True)

SRC = P("_build", "src.html")
src = open(SRC, encoding="utf-8").read()
subprocess.run(["node", P("_build", "extract.js"), SRC, "/tmp/spt_list.json"], check=True)
LIST = json.load(open("/tmp/spt_list.json", encoding="utf-8"))

os.makedirs(P("assets", "osm"), exist_ok=True)

# 1) codice principale -> assets/app.js
m = re.search(r"<script>(\s*const T = null.*?)</script>", src, re.S)
app = m.group(1)
open(P("assets", "app.js"), "w", encoding="utf-8").write(app)
AV = h8(app)
page = src[:m.start()] + "%%APP%%" + src[m.end():]

# 2) caratteri (base64) -> assets/fonts.css
fonts = re.findall(r"@font-face\{[^{}]*\}", page)
fcss = "\n".join(fonts)
open(P("assets", "fonts.css"), "w", encoding="utf-8").write(fcss)
FV = h8(fcss)
for f in fonts:
    page = page.replace(f, "", 1)

# 3) dati OSM per regione -> assets/osm/<r>.json (scaricati solo quando servono)
for mm in re.finditer(r'<script type="application/json" id="osmd-([a-z]+)">(.*?)</script>', src, re.S):
    open(P("assets", "osm", mm.group(1) + ".json"), "w", encoding="utf-8").write(mm.group(2))
page = re.sub(r'<script type="application/json" id="osmd-[a-z]+">.*?</script>', "", page, flags=re.S)

BGH = json.loads(re.search(r"/\*BGH\*/(\{.*?\})/\*BGH\*/", src, re.S).group(1))
HEAD = re.search(r'<title>Sci per Tutti</title>\n<meta name="description"[^>]*>\n<link rel="canonical"[^>]*>', page).group(0)
BANNER_END = page.index("</div>", page.index('class="wip-banner"')) + len("</div>")

def kmtxt(km):
    if not km: return ""
    k = ("%.1f" % km).rstrip("0").rstrip(".").replace(".", ",")
    return k + " km di piste"

# home: stessa pagina, ma codice e dati in file separati (in cache tra le pagine)
home = page.replace("</head>", f"<link rel=\"stylesheet\" href=\"assets/fonts.css?v={FV}\">\n</head>", 1)
home = home.replace("%%APP%%", f"<script>window.__AV={json.dumps(AV)};</script><script src=\"assets/app.js?v={AV}\"></script>", 1)
open(P("index.html"), "w", encoding="utf-8").write(home)

done = []
for c in LIST:
    slug = c["s"]; fn = NICE.get(slug, slug)
    if not re.fullmatch(r"[a-z0-9-]+", fn): raise SystemExit("nome file non valido: " + fn)
    n, reg = c["n"], c["reg"]
    title = f"{n} ({reg}) – piste, impianti e scuole di sci | Sci per Tutti"
    parts = ["mappa interattiva di piste e impianti"]
    if c.get("km"): parts.append(kmtxt(c["km"]))
    if c["sc"]: parts.append("scuole di sci con maestri o ausili per persone con disabilità")
    parts.append("partenze e rifugi")
    desc = f"{n} ({reg}): " + ", ".join(parts) + ". Sci per Tutti, il portale per sciare con disabilità."
    url = SITE + fn
    ld = {"@context": "https://schema.org", "@type": "SkiResort", "name": n, "url": url,
          "address": {"@type": "PostalAddress", "addressRegion": reg, "addressCountry": "IT"}}
    PRE = (f"<link rel=\"preload\" as=\"image\" fetchpriority=\"high\" href=\"https://stefania9898.github.io/Scipertutti-3d-{BGH[slug]}/bg/{slug}/bg1k.jpg\">\n" if slug in BGH else "")
    head = (f"<title>{esc(title)}</title>\n<meta name=\"description\" content=\"{esc(desc)}\">\n"
            f"<link rel=\"canonical\" href=\"{url}\">\n"
            f"<meta property=\"og:type\" content=\"website\"><meta property=\"og:site_name\" content=\"Sci per Tutti\">"
            f"<meta property=\"og:title\" content=\"{esc(n)} – Sci per Tutti\"><meta property=\"og:description\" content=\"{esc(desc)}\">"
            f"<meta property=\"og:url\" content=\"{url}\"><meta property=\"og:locale\" content=\"it_IT\">\n"
            f"<link rel=\"stylesheet\" href=\"assets/fonts.css?v={FV}\">\n"
            f"{PRE}"
            f"<script type=\"application/ld+json\">{json.dumps(ld, ensure_ascii=False)}</script>")
    sc = "".join(f"<li>{esc(x)}</li>" for x in c["sc"])
    nos = (f"<noscript><main style=\"max-width:760px;margin:24px auto;padding:0 16px\"><h1>{esc(n)}</h1>"
           f"<p>{esc(reg)}{' · ' + esc(kmtxt(c['km'])) if c.get('km') else ''}</p>"
           f"<p>Mappa interattiva di piste, impianti, partenze e rifugi: per vederla attiva JavaScript.</p>"
           + (f"<h2>Scuole di sci</h2><ul>{sc}</ul>" if sc else "")
           + "<p><a href=\"./\">Tutti i comprensori</a></p></main></noscript>")
    boot = (f"<script>window.__START={json.dumps(slug)};window.__TITLE={json.dumps(title, ensure_ascii=False)};"
            f"window.__AV={json.dumps(AV)};</script><script src=\"assets/app.js?v={AV}\"></script>")
    out = page.replace(HEAD, "", 1)
    out = out.replace("</head>", head + "</head>", 1)
    be = out.index("</div>", out.index('class="wip-banner"')) + len("</div>")
    out = out[:be] + nos + out[be:]
    out = out.replace("%%APP%%", boot, 1)
    open(P(fn + ".html"), "w", encoding="utf-8").write(out)
    done.append(fn)

# pagine di comprensori non più presenti
old = P("assets", "pages.json")
if os.path.exists(old):
    for fn in set(json.load(open(old))) - set(done):
        try: os.remove(P(fn + ".html"))
        except FileNotFoundError: pass
json.dump(sorted(done), open(old, "w"))

today = datetime.date.today().isoformat()
urls = [SITE, SITE + "percorsi"] + [SITE + fn for fn in sorted(done)]
open(P("sitemap.xml"), "w").write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n")
open(P("robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /_build/\n\nSitemap: {SITE}sitemap.xml\n")
print("pagine:", len(done), "· app.js", AV, "· fonts", FV)
