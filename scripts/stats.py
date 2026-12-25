"""Draws the header and the two stat cards in assets/ from public GitHub data."""
import json
import os
import urllib.request
from collections import Counter
from html import escape
from pathlib import Path

LOGIN = os.environ.get("LOGIN", "suiddlc")
ASSETS = Path(__file__).resolve().parent.parent / "assets"
QUERY = """query($u:String!){user(login:$u){
  contributionsCollection{totalCommitContributions totalPullRequestContributions
    contributionCalendar{totalContributions}}
  followers{totalCount}
  repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){
    nodes{name stargazerCount primaryLanguage{name color}}}}}"""
MONO = "ui-monospace,SFMono-Regular,Consolas,monospace"
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if not body.get("data", {}).get("user"):
        raise SystemExit(body)
    return body["data"]["user"]


def save(name, width, height, label, style, body):
    (ASSETS / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
        f'height="{height}" role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{style}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>"
        f"{body}</svg>\n",
        encoding="utf-8",
    )


def header():
    lines = ["hey, I'm Leo.", "I build small tools in Rust and Python.", "generalist dev in progress."]
    size, char, total = 30, 16.5, 4 * len(lines)
    share = 100 / len(lines)
    style = f"text{{font:700 {size}px {MONO};fill:#ff6a4a}}"
    body = '<rect width="846" height="90" rx="10" fill="#0d1117"/>'
    for i, line in enumerate(lines):
        w = len(line) * char
        x = (846 - w) / 2
        a = i * share
        # type, hold, erase; each line owns one slice of the loop
        style += (
            f"@keyframes t{i}{{0%,{a:.2f}%{{width:0;animation-timing-function:steps({len(line)})}}"
            f"{a + share * .4:.2f}%,{a + share * .8:.2f}%{{width:{w:.0f}px;animation-timing-function:steps({len(line)})}}"
            f"{a + share * .98:.2f}%,100%{{width:0}}}}"
            f"#c{i} rect{{animation:t{i} {total}s infinite}}"
        )
        first = f' width="{w:.0f}"' if i == 0 else ' width="0"'
        body += (
            f'<clipPath id="c{i}"><rect x="{x:.0f}" y="0" height="90"{first}/></clipPath>'
            f'<text x="{x:.0f}" y="55" textLength="{w:.0f}" clip-path="url(#c{i})">{escape(line)}</text>'
        )
    save("header.svg", 846, 90, " ".join(lines), style, body)


def card(name, heading, label, rows):
    style = (
        f"text{{font-family:{SANS};fill:#c9d1d9;font-size:15px}}"
        ".h{font-size:19px;font-weight:700;fill:#ff6a4a}.v{font-weight:700;fill:#fff;text-anchor:end}"
        ".r{animation:r .6s ease-out both}@keyframes r{from{opacity:0;transform:translateX(-14px)}}"
    )
    body = (
        '<rect x="1.5" y="1.5" width="412" height="217" rx="10" fill="#0d1117" stroke="#ff5a3c" stroke-width="3"/>'
        f'<text class="h" x="26" y="42">{escape(heading)}</text>'
    )
    for i, row in enumerate(rows):
        body += f'<g class="r" style="animation-delay:{.15 + i * .12:.2f}s">{row(75 + i * 30)}</g>'
    save(name, 415, 220, label, style, body)


def stat_row(title, value):
    return lambda y: f'<text x="26" y="{y}">{title}</text><text class="v" x="389" y="{y}">{value:,}</text>'


def lang_row(lang, color, count, top):
    return lambda y: (
        f'<text x="26" y="{y}">{escape(lang)}</text>'
        f'<rect x="165" y="{y - 12}" width="190" height="14" rx="3" fill="#1c2129"/>'
        f'<rect x="165" y="{y - 12}" width="{count / top * 190:.0f}" height="14" rx="3" fill="{color}"/>'
        f'<text class="v" x="389" y="{y}">{count}</text>'
    )


def main():
    user = fetch()
    ASSETS.mkdir(exist_ok=True)
    activity = user["contributionsCollection"]
    repos = [r for r in user["repositories"]["nodes"] if r["name"] != LOGIN]

    stats = [
        ("Contributions, past year", activity["contributionCalendar"]["totalContributions"]),
        ("Public commits, past year", activity["totalCommitContributions"]),
        ("Pull requests, past year", activity["totalPullRequestContributions"]),
        ("Public repos", len(repos)),
        ("Stars", sum(r["stargazerCount"] for r in repos)),
    ]
    card("overview.svg", "GitHub stats", "; ".join(f"{t} {v}" for t, v in stats),
         [stat_row(t, v) for t, v in stats])

    langs = [r["primaryLanguage"] for r in repos if r["primaryLanguage"]]
    colors = {l["name"]: l["color"] or "#8b949e" for l in langs}
    top = Counter(l["name"] for l in langs).most_common(5)
    card("langs.svg", "Languages by repo", ", ".join(f"{n} {c}" for n, c in top),
         [lang_row(n, colors[n], c, top[0][1]) for n, c in top])
    header()


if __name__ == "__main__":
    main()
