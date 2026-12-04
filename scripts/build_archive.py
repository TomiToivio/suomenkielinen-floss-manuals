#!/usr/bin/env python3
"""Build a static, historical archive without modifying the source export."""
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import urlsplit, unquote, quote
from lxml import html
import argparse
import json
import posixpath
import shutil

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://tomitoivio.github.io/suomenkielinen-floss-manuals/"
WARNING = "Historiallinen arkisto – ohjeet eivät välttämättä vastaa nykyisiä ohjelmistoversioita."
ASSETS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".svg", ".pdf", ".epub"}
CSS = """
:root {color-scheme:light dark; font-family:system-ui,sans-serif; line-height:1.6}
body {margin:0 auto; max-width:76rem; padding:1rem; overflow-wrap:anywhere}
header,footer {border-block-end:1px solid #888; padding:.7rem 0}
a {color:light-dark(#075985,#7dd3fc)} a:focus-visible {outline:3px solid orange}
main {max-width:76ch; margin:auto} nav ul {padding-inline-start:1.5rem}
.notice {border-inline-start:4px solid #b7791f; padding:.5rem 1rem}
img {max-width:100%;height:auto} pre {overflow:auto; padding:1rem; background:light-dark(#eee,#222)}
table {display:block;max-width:100%;overflow:auto;border-collapse:collapse}
td,th {border:1px solid #888;padding:.4rem} .pager {display:flex;flex-wrap:wrap;justify-content:space-between;gap:1rem}
.catalog {columns:2 18rem} .catalog li {break-inside:avoid;margin:.4rem 0}
"""

def read(path):
    return html.fromstring(path.read_text(encoding="utf-8"))

def main_content(doc):
    return doc.xpath('//*[@id="main-content"]')[0]

def heading(node, fallback):
    h = node.xpath(".//h1")
    return " ".join(h[0].text_content().split()) if h else fallback

def url(path):
    return BASE + quote(path, safe="/")

def link(path, label):
    return f'<a href="{escape(url(path), quote=True)}">{escape(label)}</a>'

def page(title, path, body, navigation=""):
    return f"""<!doctype html>
<html lang="fi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | Suomenkielinen FLOSS Manuals</title>
<link rel="canonical" href="{url(path)}"><link rel="stylesheet" href="{url('archive.css')}"></head>
<body><a href="#main">Siirry sisältöön</a><header>{link('', 'Suomenkielinen FLOSS Manuals')}</header>
<main id="main"><p class="notice">{WARNING}</p>{navigation}{body}</main>
<footer>{link('', 'Kaikki oppaat')} · <a href="https://github.com/TomiToivio/suomenkielinen-floss-manuals">Alkuperäinen arkisto</a></footer></body></html>"""

def build(out):
    manuals = sorted(p for p in ROOT.iterdir() if (p / "contents.html").is_file())
    docs, assets, issues, catalog, sitemap = {}, set(), [], [], []
    for manual in manuals:
        for p in sorted(manual.glob("*.html")):
            docs[p.relative_to(ROOT).as_posix()] = read(p)
        for p in manual.rglob("*"):
            if p.is_file() and (p.suffix.lower() in ASSETS or
                    (p.parent.name == "static" and not p.suffix and
                     p.read_bytes()[:8].startswith((b"\x89PNG", b"\xff\xd8", b"GIF")))):
                assets.add(p.relative_to(ROOT).as_posix())
    paths = set(docs) | assets
    def resolve(value, source):
        parts = urlsplit(value)
        if parts.scheme and parts.scheme not in ("http", "https", "mailto"):
            return None
        if parts.scheme == "mailto" or value.startswith("#") or not parts.path:
            return value
        old = parts.netloc.lower() in ("fi.flossmanuals.net", "www.fi.flossmanuals.net")
        if parts.netloc and not old:
            return value
        p = unquote(parts.path)
        m = source.split("/")[0]
        candidates = []
        if "/static/" in p or p.startswith("static/"):
            tail = p.split("/static/", 1)[-1] if "/static/" in p else p[7:]
            # Old URLs occasionally contain duplicate static/ segments.
            book = next((x.name for x in manuals if x.name in p.split("/")), m)
            for name in (book, m):
                candidates += [f"{name}/static/{tail}", f"{name}/static/{tail.removeprefix('static/')}"]
        if "_booki/" in p:
            candidates.append(p.split("_booki/", 1)[1])
        if old or p.startswith("/kirjoita/"):
            p = p.removeprefix("/kirjoita/")
        candidates += [p.lstrip("/"), posixpath.normpath(posixpath.join(m, p))]
        for candidate in candidates[:]:
            if not candidate.endswith(".html"):
                candidates += [candidate + ".html", candidate.rstrip("/") + "/index.html"]
        # Match unambiguous old chapter slugs within the named manual.
        slug = p.rstrip("/").rsplit("/", 1)[-1].removesuffix(".html")
        book = p.strip("/").split("/")[0] if "/" in p.strip("/") else m
        if book not in {x.name for x in manuals}:
            book = m
        if (not parts.netloc or old) and slug:
            matches = [x for x in docs if x.startswith(book+"/ch") and
                       Path(x).stem.partition("_")[2] == slug]
            if len(matches) == 1:
                candidates += matches
        for candidate in candidates:
            if candidate in paths:
                target = candidate
                return url(target) + ("?" + parts.query if parts.query else "") + ("#" + quote(unquote(parts.fragment), safe="") if parts.fragment else "")
        issues.append({"file": source, "url": value, "kind": "unresolved legacy/local link"})
        return value if old else None

    def clean(node, source):
        for e in list(node.iter()):
            if not isinstance(e.tag, str):
                continue
            if e.tag.lower() in {"script","iframe","object","embed","form","input","button","meta","link","base","style","audio","video"}:
                if e.getparent() is not None:
                    e.drop_tree()
                issues.append({"file":source,"kind":"removed active or metadata element","tag":e.tag})
                continue
            for key in list(e.attrib):
                if key.lower().startswith("on") or key.lower() in {"style","srcset","background","ping","action","formaction"}:
                    del e.attrib[key]
            for key in ("href","src"):
                if key not in e.attrib:
                    continue
                new = resolve(e.get(key), source)
                if new is None:
                    del e.attrib[key]
                elif key == "src" and not new.startswith(BASE):
                    issues.append({"file":source,"kind":"external image omitted","url":new})
                    del e.attrib[key]
                else:
                    e.set(key,new)
            if e.tag == "img" and "src" not in e.attrib:
                e.tag = "span"
                e.text = "[Kuva ei ole saatavilla arkistossa: " + (e.get("alt") or e.get("title") or "ei kuvausta") + "]"
                e.attrib.clear()
            if e.tag == "img":
                e.set("loading","lazy")
                if "alt" not in e.attrib:
                    e.set("alt",e.get("title",""))
        return html.tostring(node, encoding="unicode", method="html")

    def write(path, content):
        dest = out / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")

    for manual in manuals:
        m = manual.name
        toc = f"{m}/contents.html"
        contents = main_content(docs[toc])
        title = heading(contents, m)
        chapters = [p for p in docs if p.startswith(m+"/") and p != toc]
        ordered = []
        for a in contents.xpath(".//a[@href]"):
            resolved = resolve(a.get("href"), toc)
            if resolved and resolved.startswith(BASE):
                p = unquote(urlsplit(resolved).path.removeprefix(urlsplit(BASE).path))
                if p in chapters and p not in ordered:
                    ordered.append(p)
        unlisted = sorted(set(chapters)-set(ordered))
        for p in unlisted:
            issues.append({"file":p,"kind":"chapter not listed in original contents; appended"})
        ordered += unlisted
        catalog.append({"name":title,"path":toc,"chapters":len(ordered)})
        nav = f'<nav aria-label="Oppaan navigaatio">{link(toc, title + " – sisällys")}</nav>'
        for i,p in enumerate(ordered):
            main = main_content(docs[p])
            name = heading(main,p)
            pager = '<nav class="pager" aria-label="Lukunavigaatio">' + (link(ordered[i-1],"← Edellinen luku") if i else "") + (link(ordered[i+1],"Seuraava luku →") if i+1<len(ordered) else "") + '</nav>'
            write(p,page(name+" – "+title,p,clean(main,p)+pager,nav))
            sitemap.append(p)
        listing = clean(contents,toc)
        if unlisted:
            listing += "<h2>Muut arkistoidut luvut</h2><ul>"+"".join("<li>"+link(p,heading(main_content(docs[p]),p))+"</li>" for p in unlisted)+"</ul>"
        downloads = sorted(p for p in assets if p.startswith(m+"/") and p.endswith((".pdf",".epub")))
        if downloads:
            listing += "<h2>Alkuperäiset tiedostot</h2><ul>"+"".join("<li>"+link(p,Path(p).name)+"</li>" for p in downloads)+"</ul>"
        write(toc,page(title,toc,listing))
        sitemap.append(toc)
    for p in sorted(assets):
        dest = out / p
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/p,dest)
    listing = '<h1>Suomenkielinen FLOSS Manuals</h1><p>Vanhan FLOSS Manuals -projektin suomenkieliset oppaat. Alkuperäinen asiasisältö on säilytetty.</p><h2>Oppaat</h2><ul class="catalog">'+''.join(f'<li>{link(x["path"],x["name"])} ({x["chapters"]} lukua)</li>' for x in catalog)+'</ul>'
    write("index.html", page("Opasarkisto","",listing))
    write("archive.css", CSS)
    write("robots.txt",f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
    write("sitemap.xml",'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+"".join(f"<url><loc>{escape(url(p))}</loc></url>" for p in [""]+sitemap)+"</urlset>")
    write(".nojekyll","")
    report={"manuals":len(manuals),"source_html":len(docs),"generated_manual_html":len(sitemap),"assets":len(assets),"catalog":catalog,"exceptions":issues}
    assert len(docs)==len(sitemap)
    # Verify every generated site-local link and image points to a file.
    for p in ["index.html"] + sitemap:
        doc = read(out/p)
        for e in doc.xpath("//*[@href or @src]"):
            for k in ("href","src"):
                v = e.get(k,"")
                if v.startswith(BASE):
                    dest = unquote(urlsplit(v).path.removeprefix(urlsplit(BASE).path))
                    assert (out/(dest or "index.html")).is_file(), (p,v)
    assert len(set(sitemap)) == len(sitemap)
    return report

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,default=ROOT/"_site")
    parser.add_argument("--report",type=Path,default=ROOT/"archive-report.json")
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    report=build(args.out)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print({k:v for k,v in report.items() if isinstance(v,int)})
    print(Counter(x["kind"] for x in report["exceptions"]))
