"""Build the profile's skills radar and weekly activity line graph as flat SVGs.

Run locally or from .github/workflows/graphs.yml (daily). Standard library only.
Needs GITHUB_TOKEN (any token that can read public profile data).
"""

import datetime as dt
import json
import math
import os
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USER = os.environ.get("GH_USER", "asmithprabhav-commits")
ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONT = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
BG, INK, MUTED, GRID = "#E0E0E0", "#1A1A1A", "#555555", "#C4C4C4"

# Which projects use each skill (from each repo's languages and libraries).
SKILLS = {
    "Python": ["brute-force-detector-basic-model", "LINK-ANALYZER", "securevault", "notification-reminder",
               "avishkar-reel-automation"],
    "Security": ["brute-force-detector-basic-model", "LINK-ANALYZER", "securevault", "PASSWORD-MAKER"],
    "Cryptography": ["PASSWORD-MAKER", "securevault"],  # shift cipher; bcrypt hashing
    "C++": ["PASSWORD-MAKER"],
    "Databases": ["securevault", "avishkar-reel-automation"],  # SQLite
    "Web": ["my-portfolio", "brute-force-detector-basic-model", "securevault", "avishkar-reel-automation"],
}
TOTAL_PROJECTS = 7


def radar() -> str:
    w, h, cx, cy, R = 540, 470, 270, 260, 140
    names = list(SKILLS)
    vals = [len(SKILLS[n]) for n in names]
    top = max(5, max(vals))
    n = len(names)

    def pt(i, r):
        a = -math.pi / 2 + 2 * math.pi * i / n
        return cx + r * math.cos(a), cy + r * math.sin(a)

    rings = []
    for k in range(1, top + 1):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, R * k / top) for i in range(n)))
        rings.append(f'<polygon points="{pts}" fill="none" stroke="{GRID}" stroke-width="1"/>')
    spokes = "".join(f'<line x1="{cx}" y1="{cy}" x2="{pt(i, R)[0]:.1f}" y2="{pt(i, R)[1]:.1f}" stroke="{GRID}"/>'
                     for i in range(n))
    shape = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, R * v / top) for i, v in enumerate(vals)))
    dots = "".join(f'<circle cx="{pt(i, R * v / top)[0]:.1f}" cy="{pt(i, R * v / top)[1]:.1f}" r="4.5" fill="{INK}"/>'
                   for i, v in enumerate(vals))
    labels = []
    for i, (name, v) in enumerate(zip(names, vals, strict=True)):
        x, y = pt(i, R + 26)
        anchor = "middle" if abs(x - cx) < 10 else ("start" if x > cx else "end")
        labels.append(f'<text x="{x:.1f}" y="{y + 4:.1f}" text-anchor="{anchor}" font-family="{FONT}" font-size="14" '
                      f'font-weight="700" fill="{INK}">{escape(name)} <tspan font-weight="400" fill="{MUTED}">{v}</tspan></text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Skills radar">
<title>Skills: {escape(", ".join(f"{a} {b}" for a, b in zip(names, vals, strict=True)))} (projects using each, of {TOTAL_PROJECTS})</title>
<rect width="{w}" height="{h}" rx="6" fill="{BG}"/>
<text x="24" y="38" font-family="{FONT}" font-size="19" font-weight="700" fill="{INK}">Skills</text>
<text x="24" y="60" font-family="{FONT}" font-size="12.5" fill="{MUTED}">Projects using each skill, out of {TOTAL_PROJECTS}</text>
{"".join(rings)}{spokes}
<polygon points="{shape}" fill="{INK}" fill-opacity="0.14" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>
{dots}{"".join(labels)}
</svg>'''


def fetch_weeks() -> tuple[int, list[tuple[str, int]]]:
    token = os.environ["GITHUB_TOKEN"]
    q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions '
         'weeks{contributionDays{date contributionCount}}}}}}')
    req = urllib.request.Request("https://api.github.com/graphql", method="POST",
                                 data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        cal = json.load(r)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(wk["contributionDays"][0]["date"], sum(d["contributionCount"] for d in wk["contributionDays"]))
             for wk in cal["weeks"]]
    return cal["totalContributions"], weeks


def activity(total: int, weeks: list[tuple[str, int]]) -> str:
    w, h = 900, 320
    x0, x1, y0, y1 = 56, 872, 104, 262
    top = max(4, max(c for _, c in weeks))
    step = 1 if top <= 8 else (5 if top <= 40 else 10)
    top = math.ceil(top / step) * step
    n = len(weeks)

    def X(i):
        return x0 + (x1 - x0) * i / max(1, n - 1)

    def Y(v):
        return y1 - (y1 - y0) * v / top

    grid = []
    for v in range(0, top + 1, step):
        grid.append(f'<line x1="{x0}" y1="{Y(v):.1f}" x2="{x1}" y2="{Y(v):.1f}" stroke="{GRID}"/>'
                    f'<text x="{x0 - 10}" y="{Y(v) + 4:.1f}" text-anchor="end" font-family="{FONT}" font-size="11.5" fill="{MUTED}">{v}</text>')
    months, last = [], None
    for i, (d, _) in enumerate(weeks):
        m = dt.date.fromisoformat(d).strftime("%b")
        if m != last and 0 < i < n - 2:
            months.append(f'<text x="{X(i):.1f}" y="{y1 + 22}" text-anchor="middle" font-family="{FONT}" font-size="11.5" fill="{MUTED}">{m}</text>')
        last = m
    line = " ".join(f"{X(i):.1f},{Y(c):.1f}" for i, (_, c) in enumerate(weeks))
    area = f"{x0},{y1} {line} {x1},{y1}"
    dots = "".join(f'<circle cx="{X(i):.1f}" cy="{Y(c):.1f}" r="3.5" fill="{INK}"/>' for i, (_, c) in enumerate(weeks) if c)
    best = max(range(n), key=lambda i: weeks[i][1])
    bx, by = X(best), Y(weeks[best][1])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Weekly contributions">
<title>{total} contributions in the last year, by week</title>
<rect width="{w}" height="{h}" rx="6" fill="{BG}"/>
<text x="24" y="38" font-family="{FONT}" font-size="19" font-weight="700" fill="{INK}">Activity</text>
<text x="24" y="60" font-family="{FONT}" font-size="12.5" fill="{MUTED}">Contributions per week, last 12 months</text>
<text x="{w - 24}" y="44" text-anchor="end" font-family="{FONT}" font-size="26" font-weight="800" fill="{INK}">{total}</text>
<text x="{w - 24}" y="62" text-anchor="end" font-family="{FONT}" font-size="12.5" fill="{MUTED}">contributions in the last year</text>
{"".join(grid)}{"".join(months)}
<polygon points="{area}" fill="{INK}" fill-opacity="0.08"/>
<polyline points="{line}" fill="none" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>
{dots}
<text x="{bx - 8:.1f}" y="{by - 10:.1f}" text-anchor="end" font-family="{FONT}" font-size="12" font-weight="700" fill="{INK}">{weeks[best][1]} in a week</text>
<text x="{w - 24}" y="{h - 12}" text-anchor="end" font-family="{FONT}" font-size="10.5" fill="{MUTED}">updated {dt.date.today().isoformat()}</text>
</svg>'''


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "skills-radar.svg").write_text(radar(), encoding="utf-8")
    total, weeks = fetch_weeks()
    (ASSETS / "activity.svg").write_text(activity(total, weeks), encoding="utf-8")
    print(f"skills-radar.svg, activity.svg ({total} contributions, {len(weeks)} weeks)")
