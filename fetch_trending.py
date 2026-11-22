"""Baja el trending semanal de GitHub (general + varios lenguajes) y lo guarda como JSON.

Uso: python fetch_trending.py salida.json
Solo usa la biblioteca estándar. Los datos vienen de https://github.com/trending?since=weekly
(estrellas ganadas en la semana, calculadas por GitHub).
"""
import html
import json
import re
import sys
import urllib.request

PAGES = ["", "python", "typescript", "javascript", "go", "rust"]


def clean(text):
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(re.sub(r"\s+", " ", text)).strip()


def fetch(lang):
    url = "https://github.com/trending" + (f"/{lang}" if lang else "") + "?since=weekly"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf8", "replace")
    out = []
    for art in page.split('<article class="Box-row">')[1:]:
        name = re.search(r'<h2[^>]*>\s*<a[^>]*href="/([^"]+)"', art)
        if not name:
            continue
        desc = re.search(r'<p class="col-9[^>]*>(.*?)</p>', art, re.S)
        week = re.search(r"([\d,]+)\s+stars this week", art)
        total = re.search(r'href="/[^"]+/stargazers"[^>]*>(.*?)</a>', art, re.S)
        forks = re.search(r'href="/[^"]+/forks"[^>]*>(.*?)</a>', art, re.S)
        lng = re.search(r'itemprop="programmingLanguage">([^<]+)', art)
        to_int = lambda m: int(clean(m.group(1)).replace(",", "")) if m else 0
        out.append(
            {
                "repo": name.group(1).strip(),
                "stars_week": to_int(week),
                "stars_total": to_int(total),
                "forks": to_int(forks),
                "language": lng.group(1) if lng else None,
                "description": clean(desc.group(1)) if desc else "",
            }
        )
    return out


def main(path):
    seen = {}
    for lang in PAGES:
        try:
            for r in fetch(lang):
                seen.setdefault(r["repo"], r)
        except Exception as exc:  # una página caída no frena el resto
            print(f"aviso: {lang or 'general'} falló: {exc}", file=sys.stderr)
    repos = sorted(seen.values(), key=lambda r: r["stars_week"], reverse=True)
    with open(path, "w", encoding="utf8") as fh:
        json.dump(repos, fh, ensure_ascii=False, indent=1)
    print(f"{len(repos)} repos guardados en {path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "trending.json")
