"""Génère assets/{stats,langs}-{light,dark}.svg depuis l'API GitHub (dépôts publics hors forks)."""
import json
import os
import urllib.request
from html import escape

USER = "Myogamevideo"
THEMES = {
    "light": {"bg": "#ffffff", "fg": "#1f2328", "mut": "#656d76", "bd": "#d0d7de", "acc": "#2563eb"},
    "dark": {"bg": "#0d1117", "fg": "#e6edf3", "mut": "#8d96a0", "bd": "#30363d", "acc": "#58a6ff"},
}
PALETTE = ["#2563eb", "#7c3aed", "#db2777", "#ea580c", "#16a34a", "#0891b2"]


def api(path):
    request = urllib.request.Request(f"https://api.github.com{path}")
    request.add_header("Accept", "application/vnd.github+json")
    if token := os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def collect():
    repos, page = [], 1
    while batch := api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner"):
        repos += [r for r in batch if not r["fork"] and not r["private"]]
        page += 1
    languages = {}
    for repo in repos:
        for name, size in api(f"/repos/{repo['full_name']}/languages").items():
            languages[name] = languages.get(name, 0) + size
    return {
        "repos": len(repos),
        "stars": sum(r["stargazers_count"] for r in repos),
        "followers": api(f"/users/{USER}")["followers"],
        "languages": sorted(languages.items(), key=lambda item: -item[1]),
    }


def card(theme, width, height, title, body):
    c = THEMES[theme]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">'
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="10" fill="{c["bg"]}" stroke="{c["bd"]}"/>'
        f'<text x="24" y="38" font-size="16" font-weight="600" fill="{c["acc"]}">{escape(title)}</text>{body}</svg>'
    )


def stats_svg(theme, data):
    c = THEMES[theme]
    rows = [("Dépôts publics", data["repos"]), ("Étoiles reçues", data["stars"]),
            ("Abonnés", data["followers"]), ("Langages", len(data["languages"]))]
    body = "".join(
        f'<text x="24" y="{75 + 30 * i}" font-size="14" fill="{c["mut"]}">{escape(label)}</text>'
        f'<text x="271" y="{75 + 30 * i}" font-size="14" font-weight="600" text-anchor="end" fill="{c["fg"]}">{value}</text>'
        for i, (label, value) in enumerate(rows)
    )
    return card(theme, 295, 195, "Statistiques GitHub", body)


def langs_svg(theme, data):
    c = THEMES[theme]
    top = data["languages"][:6]
    total = sum(size for _, size in data["languages"]) or 1
    bar, x = "", 24.0
    for i, (_, size) in enumerate(top):
        w = 247 * size / total
        bar += f'<rect x="{x:.1f}" y="52" width="{w:.1f}" height="8" fill="{PALETTE[i]}"/>'
        x += w
    bar = f'<clipPath id="r"><rect x="24" y="52" width="247" height="8" rx="4"/></clipPath><g clip-path="url(#r)">{bar}</g>'
    rows = "".join(
        f'<circle cx="{32 + 125 * (i % 2)}" cy="{88 + 26 * (i // 2)}" r="5" fill="{PALETTE[i]}"/>'
        f'<text x="{44 + 125 * (i % 2)}" y="{93 + 26 * (i // 2)}" font-size="13" fill="{c["fg"]}">{escape(name)} '
        f'<tspan fill="{c["mut"]}">{100 * size / total:.1f} %</tspan></text>'
        for i, (name, size) in enumerate(top)
    )
    return card(theme, 295, 195, "Langages les plus utilisés", bar + rows)


if __name__ == "__main__":
    data = collect()
    assert data["repos"] > 0 and data["languages"], "aucune donnée récupérée"
    for theme in THEMES:
        for name, render in (("stats", stats_svg), ("langs", langs_svg)):
            with open(f"assets/{name}-{theme}.svg", "w", encoding="utf-8") as out:
                out.write(render(theme, data))
