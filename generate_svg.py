#!/usr/bin/env python3
"""Draws the container yard on the profile README.

  assets/hero.svg          five containers that spell ANDRA, under a crane in the rain
  assets/pipeline.svg      the deploy pipeline as a freight train
  assets/rack.svg          the tech stack as ship cargo
  assets/telemetry.svg     GitHub numbers, one stack of boxes per day
  assets/project-*.svg     one painted container per project

The four scenes have a narrower *-mobile.svg twin that README.md swaps in on phones.

Run with a token so the numbers are live:
  GITHUB_TOKEN=$(gh auth token) python3 generate_svg.py
.github/workflows/profile.yml reruns this daily. Without a token (or if the
API call fails) it reuses the last snapshot in assets/stats.json.

GitHub shows README images without scripts or web fonts, so lettering is drawn
from the outlines in fonts/glyphs.json (Big Shoulders Display and Barlow Semi
Condensed, SIL OFL 1.1). Logos in icons/ come from simple-icons (CC0).
"""
import datetime as dt
import html
import json
import os
import random
import re
import urllib.request
from pathlib import Path

# ─────────────────── CONFIG ────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
ICONS = ROOT / "icons"
FONTS = json.loads((ROOT / "fonts" / "glyphs.json").read_text(encoding="utf-8"))
USER = "SakamotoMrX"
BIRTH = dt.date(2011, 2, 20)  # drives the age on the Bogor container

W, W_MOBILE = 840, 400

INK, PAPER, LIME = "#12301f", "#fbfdf3", "#b7db35"
RED, BLUE, GREEN, BROWN, AMBER, BLACK, PLUM = (
    "#cb371c", "#0b5fb4", "#0c7550", "#3d2513", "#f5b93a", "#1b1b1b", "#6a3fa0")

PROJECTS = [
    # file, painted name, made with, what it does, colour, lettering
    ("kbn", ["PT. KBN"], "HTML · JavaScript",
     "Company profile for PT Karya Bersama Nugroho, Bogor: software, catering and laundry", BLUE, PAPER),
    ("nexotech", ["NexoTech", "Solutions"], "Astro · TypeScript",
     "Smart, secure digital transformation for growing businesses", PLUM, PAPER),
    ("docker", ["Docker", "Fundamental"], "Web",
     "Container course from zero: 16 modules, theory and hands-on labs", RED, PAPER),
    ("ascii", ["ASCII", "Studio"], "TypeScript",
     "ASCII art engine with GPU acceleration", BLACK, PAPER),
    ("quran", ["Nur Qur'an"], "TypeScript",
     "Digital Quran with tajweed", GREEN, PAPER),
    ("tkj", ["Materi TKJ"], "Web",
     "SMK Computer & Network Engineering curriculum: 6 modules, theory and labs", AMBER, INK),
    ("bash", ["Bash", "Scripting"], "Web",
     "Shell scripting course from zero: 12 modules, theory and hands-on labs", LIME, INK),
    ("hajibate", ["Gedung", "Haji Bate"], "TypeScript",
     "Event venue management and booking", BROWN, AMBER),
]

STAGES = [
    ("commit", "git", "git push", "pushing to main", RED),
    ("build", "githubactions", "GitHub Actions", "on ubuntu-latest", BLUE),
    ("test", "gnubash", "bash tests", "set -euo pipefail", GREEN),
    ("preview", "vercel", "Vercel deploy", "review the URL before prod", BLACK),
    ("package", "docker", "docker build", "andra/app:latest", PLUM),
    ("release", "kubernetes", "kubectl rollout", "deploy/app -n prod", BROWN),
]

STACK = {
    "Infra": [
        ("linux", "Linux", "sysadmin, hardening"), ("archlinux", "Arch Linux", "daily driver"),
        ("apple", "macOS", "MacBook Air M1"), ("gnubash", "Bash", "glue for everything"),
        ("yaml", "YAML", "configs, pipelines"), ("docker", "Docker", "containers"),
        ("kubernetes", "Kubernetes", "orchestration"), ("nginx", "NGINX", "reverse proxy"),
        ("cloudflare", "Cloudflare", "DNS, edge"), ("prometheus", "Prometheus", "metrics"),
        ("grafana", "Grafana", "dashboards"),
    ],
    "Dev": [
        ("git", "Git", "version control"), ("githubactions", "GitHub Actions", "CI/CD"),
        ("vercel", "Vercel", "preview deploys"), ("nextdotjs", "Next.js", "web apps"),
        ("react", "React", "UI"), ("typescript", "TypeScript", "typed JS"),
        ("tailwindcss", "Tailwind CSS", "styling"), ("php", "PHP", "company sites"),
        ("swift", "Swift", "macOS menu bar apps"), ("tauri", "Tauri", "desktop apps"),
        ("arduino", "Arduino", "hardware tinkering"),
    ],
}

# ─────────────────── DRAWING KIT ───────────────────────────────────────────


def esc(s):
    return html.escape(str(s), quote=True)


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def mix(color, other, k):
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (color, other))
    return "#" + "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(a, b))


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"{extra}/>'


def path(d, fill="none", extra=""):
    return f'<path d="{d}" fill="{fill}"{extra}/>'


def stroke(d, color, w, extra=""):
    return path(d, extra=f' stroke="{color}" stroke-width="{n(w)}"{extra}')


def layout(s, font):
    """Glyph positions in font units, and the total width."""
    f, x, out = FONTS[font], 0, []
    for i, ch in enumerate(s):
        x += f["kern"].get(s[i - 1] + ch, 0) if i else 0
        out.append((ch, x))
        x += f["glyphs"][ch][0]
    return out, x


def width(s, size, font="text"):
    return layout(s, font)[1] * size / FONTS[font]["em"]


def T(x, y, s, size, fill, font="text", anchor="start", fit=None):
    """Lettering as outlines. `fit` shrinks the size until the line is that wide."""
    if font == "display":
        s = s.upper()
    if fit and width(s, size, font) > fit:
        size *= fit / width(s, size, font)
    x -= width(s, size, font) * {"start": 0, "middle": .5, "end": 1}[anchor]
    k = size / FONTS[font]["em"]
    uses = "".join(
        f'<use href="#{font[0]}{ord(ch)}"' + (f' x="{round(gx)}"' if gx else "") + "/>"
        for ch, gx in layout(s, font)[0] if FONTS[font]["glyphs"][ch][1])
    return f'<g transform="translate({n(x)} {n(y)}) scale({k:.5f} {-k:.5f})" fill="{fill}">{uses}</g>'


def wrap(s, size, w, font="text"):
    rows, cur = [], ""
    for word in s.split():
        cand = f"{cur} {word}".strip()
        if cur and width(cand, size, font) > w:
            rows.append(cur)
            cur = word
        else:
            cur = cand
    return rows + [cur]


def lines(x, y, s, size, lh, fill, w, font="text", anchor="start"):
    return "".join(T(x, y + i * lh, row, size, fill, font, anchor)
                   for i, row in enumerate(wrap(s.upper() if font == "display" else s, size, w, font)))


def icon(slug, x, y, size, color):
    d = re.search(r'<path d="([^"]+)"', (ICONS / f"{slug}.svg").read_text()).group(1)
    return f'<path transform="translate({n(x)} {n(y)}) scale({size / 24:.4f})" fill="{color}" d="{d}"/>'


def chips(x, y, w, h, color, seed, count):
    """Knocked-off paint along the edges."""
    rng, d = random.Random(seed), ""
    for _ in range(count):
        cx = x + rng.uniform(4, w - 12)
        cy = y + (rng.uniform(1, 5) if rng.random() < .5 else h - rng.uniform(4, 8))
        a, b = rng.uniform(3, 8), rng.uniform(1.2, 3)
        d += f"M{n(cx)} {n(cy)}l{n(a * .4)} {n(-b)} {n(a * .6)} {n(b * .5)} {n(-a * .3)} {n(b)}z"
    return path(d, color, ' opacity=".55"')


def side(x, y, w, h, color, seed=0, rib=10):
    """Long side of a container: ribs, rails, corner castings."""
    dark, light = mix(color, "#000000", .22), mix(color, "#ffffff", .13)
    rail = max(3, h * .055)
    count = int((w - 12) // rib)
    x0 = x + (w - count * rib) / 2 + rib / 2
    ribs = "".join(f"M{n(x0 + i * rib)} {n(y + rail)}v{n(h - 2 * rail)}" for i in range(count))
    lit = "".join(f"M{n(x0 + i * rib + rib * .27)} {n(y + rail)}v{n(h - 2 * rail)}" for i in range(count))
    edge = mix(color, "#000000", .38)
    cast = "".join(rect(cx, cy, 7, rail + 2, mix(color, "#000000", .6))
                   for cx in (x, x + w - 7) for cy in (y, y + h - rail - 2))
    return (rect(x, y, w, h, color) + stroke(ribs, dark, rib * .3) + stroke(lit, light, rib * .12)
            + rect(x, y, w, rail, edge) + rect(x, y + h - rail, w, rail, edge) + cast
            + chips(x, y, w, h, light, f"{x}{y}{seed}", int(w / 45)))


def door(x, y, w, h, color, letter, paint, seed=0):
    """Door end of a container, one big letter painted across both leaves."""
    dark, edge = mix(color, "#000000", .24), mix(color, "#000000", .42)
    f = max(3, w * .045)
    cap = h * .72
    size = cap / FONTS["display"]["cap"] * FONTS["display"]["em"]
    size = min(size, size * (w * .74) / width(letter, size, "display"))
    cap = size * FONTS["display"]["cap"] / FONTS["display"]["em"]
    out = rect(x, y, w, h, edge) + rect(x + f, y + f, w - 2 * f, h - 2 * f, color)
    out += stroke("".join(f"M{n(x + f)} {n(y + f + (h - 2 * f) * i / 6)}h{n(w - 2 * f)}" for i in range(1, 6)), dark, h * .012)
    out += T(x + w / 2, y + (h + cap) / 2, letter, size, paint, "display", "middle")
    out += stroke(f"M{n(x + w / 2)} {n(y + f)}V{n(y + h - f)}", edge, w * .02)
    rods, grips = "", ""
    for k in (.14, .36, .64, .86):
        rx = x + w * k
        rods += f"M{n(rx)} {n(y + f)}V{n(y + h - f)}"
        grips += f"M{n(rx)} {n(y + h * .66)}h{n(w * (.1 if k < .5 else -.1))}"
    out += stroke(rods, mix(color, "#ffffff", .55), w * .016) + stroke(grips, mix(color, "#ffffff", .7), w * .026)
    out += "".join(rect(cx, cy, f * 1.7, f * 1.7, mix(color, "#000000", .62))
                   for cx in (x, x + w - f * 1.7) for cy in (y, y + h - f * 1.7))
    return out + chips(x + f, y + f, w - 2 * f, h - 2 * f, dark, seed, 5)


def svg(w, h, title, body, css=""):
    used = sorted(set(re.findall(r'href="#([dt])(\d+)"', body)), key=lambda u: (u[0], int(u[1])))
    face = {"d": "display", "t": "text"}
    defs = "".join(f'<path id="{f}{c}" d="{FONTS[face[f]]["glyphs"][chr(int(c))][1]}"/>' for f, c in used)
    style = f"<style>{css}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>\n" if css else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{n(w)}" height="{n(h)}" viewBox="0 0 {n(w)} {n(h)}" '
            f'role="img" aria-label="{esc(title)}">\n<title>{esc(title)}</title>\n{style}<defs>{defs}</defs>\n{body}\n</svg>\n')


# ─────────────────── DATA ──────────────────────────────────────────────────

QUERY = """query($login:String!){user(login:$login){
  createdAt followers{totalCount}
  repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){
    totalCount nodes{stargazerCount languages(first:10){edges{size node{name color}}}}}
  contributionsCollection{totalCommitContributions
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch_stats():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("no GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    u = payload["data"]["user"]
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            name = e["node"]["name"]
            langs.setdefault(name, [0, e["node"]["color"] or "#8b949e"])[0] += e["size"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return dict(
        created=u["createdAt"][:10],
        followers=u["followers"]["totalCount"],
        repos=u["repositories"]["totalCount"],
        stars=sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        commits=u["contributionsCollection"]["totalCommitContributions"],
        contributions=cal["totalContributions"],
        days=days,
        languages=sorted(([n_, s, c] for n_, (s, c) in langs.items()), key=lambda l: -l[1]),
        updated=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    )


def load_stats():
    cache = ASSETS / "stats.json"
    try:
        st = fetch_stats()
        cache.write_text(json.dumps(st, indent=1))
    except Exception as e:  # keep drawing from the last good snapshot
        print(f"warning: GitHub API unavailable ({e}); using {cache.name}")
        st = json.loads(cache.read_text())
    counts = [c for _, c in st["days"]]
    longest = cur = 0
    for c in counts:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    current = 0
    for c in reversed(counts[:-1] if counts and not counts[-1] else counts):
        if not c:
            break
        current += 1
    st["longest"], st["current"] = longest, current
    return st


def age(today=None):
    today = today or dt.date.today()
    months = (today.year - BIRTH.year) * 12 + today.month - BIRTH.month - (today.day < BIRTH.day)
    return f"{months // 12} years, {months % 12} months"


# ─────────────────── HERO ──────────────────────────────────────────────────


def rain(w, h, seed, count):
    rng, d = random.Random(seed), ""
    for _ in range(count):
        x, y, l = rng.uniform(0, w + h * .28), rng.uniform(0, h), rng.uniform(12, 30)
        d += "".join(f"M{n(x - off * .28)} {n(y + off)}l{n(-l * .28)} {n(l)}" for off in (0, -h))
    return '<g class="rain">' + stroke(d, mix(LIME, INK, .3), 1.6, ' stroke-linecap="round"') + "</g>"


def person(x, y, k):
    """Someone waiting under an umbrella; (x, y) is where the boots stand."""
    p = lambda dx, dy: f"{n(x + dx * k)} {n(y + dy * k)}"
    s = lambda v: n(v * k)
    return (stroke(f"M{p(-5, 0)}V{n(y - 24 * k)}M{p(5, 0)}V{n(y - 24 * k)}", INK, 6 * k)
            + path(f"M{p(-10, -20)}L{p(-9, -48)}Q{p(0, -56)} {p(9, -48)}L{p(10, -20)}z", RED)
            + rect(x - 9.6 * k, y - 35 * k, 19.2 * k, 4 * k, PAPER)
            + f'<circle cx="{n(x)}" cy="{n(y - 60 * k)}" r="{s(7)}" fill="{BROWN}"/>'
            + path(f"M{p(-8, -61)}Q{p(-8, -70)} {p(0, -70)}T{p(8, -61)}z", AMBER)
            + stroke(f"M{p(8, -44)}L{p(17, -46)}M{p(17, -40)}V{n(y - 92 * k)}", INK, 2.6 * k)
            + path(f"M{p(-17, -80)}Q{p(-13, -108)} {p(17, -110)}Q{p(47, -108)} {p(51, -80)}"
                   f"Q{p(42.5, -87)} {p(34, -80)}Q{p(25.5, -87)} {p(17, -80)}Q{p(8.5, -87)} {p(0, -80)}Q{p(-8.5, -87)} {p(-17, -80)}z", BLUE))


def hero(st, w=W):
    m = w < 600
    paints = [(RED, PAPER), (BLUE, PAPER), (AMBER, INK), (GREEN, PAPER), (RED, PAPER)]
    if m:
        H, quay, dw, dh, gap, low, beam = 560, 404, 68, 104, 5, 118, 26
    else:
        H, quay, dw, dh, gap, low, beam = 560, 424, 132, 158, 6, 84, 34
    row = 5 * dw + 4 * gap
    x0 = (w - row) / 2 - (0 if m else 14)
    top = quay - low - dh
    far, near = mix(LIME, INK, .13), mix(LIME, INK, .22)
    sx = w / 840
    hill = lambda pts, c: path("M" + "L".join(f"{n(a * sx)} {n(quay - b)}" for a, b in pts) + "z", c)
    out = [rect(0, 0, w, H, LIME)]
    # the mountain behind Bogor
    out.append(hill([(0, 0), (0, 150), (90, 196), (170, 262), (214, 298), (236, 290), (262, 310), (300, 276), (372, 214),
                     (470, 172), (560, 196), (640, 158), (760, 120), (840, 134), (840, 0)], far))
    out.append(hill([(0, 0), (0, 92), (130, 128), (300, 96), (470, 122), (650, 84), (840, 104), (840, 0)], near))
    out.append(rain(w, quay, 5, 60 if m else 130))
    # crane
    lx, rx, t = (10, w - 10, 9) if m else (30, w - 26, 14)
    out.append(rect(0, beam, w, t + 6, INK))
    truss = "".join(f"M{n(i * 26)} {beam}l13 {-(t + 2)} 13 {t + 2}" for i in range(int(w / 26) + 1))
    out.append(stroke(truss + f"M0 {beam - t - 2}H{w}", INK, 2.5 if m else 3.5))
    for x in (lx, rx):
        out.append(stroke(f"M{x} {beam}V{quay}", INK, t))
    # letters: four landed, the fifth still on the hook
    for i, (ch, (c, p)) in enumerate(zip("ANDRA", paints)):
        x = x0 + i * (dw + gap)
        if i < 4:
            out.append(door(x, top, dw, dh, c, ch, p, i))
            continue
        x += 6 if m else 12
        y, cx, tr = top - (34 if m else 46), x + dw / 2, 18 if m else 34
        sp = y - (12 if m else 20)
        out.append(rect(cx - tr, beam - 5, tr * 2, t + 18, RED) + rect(cx - tr, beam + t + 6, tr * 2, 5, INK))
        out.append(f'<g class="hang" style="transform-origin:{n(cx)}px {beam + t}px"><g transform="rotate(3 {n(cx)} {beam + t})">'
                   + stroke(f"M{n(cx - tr * .7)} {beam + t + 8}L{n(cx - dw * .36)} {n(sp)}M{n(cx + tr * .7)} {beam + t + 8}L{n(cx + dw * .36)} {n(sp)}", INK, 1.8 if m else 2.6)
                   + rect(cx - dw * .46, sp, dw * .92, 7 if m else 11, AMBER) + rect(cx - dw * .43, sp, 5, y - sp + 2, INK) + rect(cx + dw * .43 - 5, sp, 5, y - sp + 2, INK)
                   + door(x, y, dw, dh, c, ch, p, 4) + "</g></g>")
    # who, where
    y = quay - low
    if m:
        h = 57
        out.append(side(x0, y, row, h, INK, 1) + T(x0 + 14, y + 25, "Junior DevOps &", 21, LIME, "display") + T(x0 + 14, y + 46, "Infrastructure Automation", 21, LIME, "display"))
        out.append(side(x0, y + h + 4, row, h, PAPER, 2) + T(x0 + 14, y + h + 38, "Bogor, Indonesia", 25, INK, "display")
                   + T(x0 + row - 14, y + h + 27, f"since {BIRTH.year}", 13, INK, anchor="end") + T(x0 + row - 14, y + h + 44, age(), 13, INK, anchor="end"))
    else:
        wa = 3 * dw + 2 * gap + 50
        wb = row - wa - gap
        out.append(side(x0, y, wa, low - 4, INK, 1, 12) + T(x0 + 20, y + 35, "Junior DevOps &", 28, LIME, "display")
                   + T(x0 + 20, y + 65, "Infrastructure Automation", 28, LIME, "display"))
        x = x0 + wa + gap
        out.append(side(x, y, wb, low - 4, PAPER, 2, 12) + T(x + 18, y + 42, "Bogor, Indonesia", 30, INK, "display", fit=wb - 36)
                   + T(x + 18, y + 64, f"since {BIRTH.year} · {age()}", 14, INK))
    # quay
    out.append(rect(0, quay, w, H - quay, INK))
    out.append(stroke(f"M0 {quay + 5}H{w}", AMBER, 5, ' stroke-dasharray="22 14"'))
    if not m:
        out.append(person(782, quay, .78))
        out.append(T(38, quay + 56, "I automate the boring parts", 37, LIME, "display") + T(38, quay + 94, "so the servers stay boring", 37, LIME, "display"))
        out.append(T(38, quay + 118, "The way infrastructure should be.", 15, PAPER))
        out.append(stroke(f"M548 {quay + 30}V{quay + 116}", mix(INK, LIME, .4), 2))
        out.append(T(572, quay + 58, "Linux first. Automation always.", 17, PAPER) + T(572, quay + 86, "Ship it, then automate it.", 17, PAPER))
    else:
        out.append(T(20, quay + 46, "I automate the boring parts", 29, LIME, "display") + T(20, quay + 76, "so the servers stay boring", 29, LIME, "display"))
        out.append(T(20, quay + 97, "The way infrastructure should be.", 14, PAPER))
        out.append(T(20, quay + 124, "Linux first. Automation always.", 14, PAPER) + T(20, quay + 142, "Ship it, then automate it.", 14, PAPER))
        out.append(person(340, H - 8, .72).replace(INK, PAPER))
    css = (f".rain{{animation:rain 1.8s linear infinite}}@keyframes rain{{from{{transform:translate(0,0)}}to{{transform:translate({n(-quay * .28)}px,{quay}px)}}}}"
           ".hang{animation:hang 5s ease-in-out infinite alternate}@keyframes hang{from{transform:rotate(-1.4deg)}to{transform:rotate(1.4deg)}}")
    return svg(w, H, "Andra, Junior DevOps & Infrastructure Automation, Bogor, Indonesia", "".join(out), css)


# ─────────────────── PIPELINE ──────────────────────────────────────────────


def wheels(xs, y, r):
    return "".join(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{INK}"/><circle cx="{n(x)}" cy="{n(y)}" r="{n(r * .4)}" fill="{AMBER}"/>' for x in xs)


def track(y, w):
    ties = "".join(rect(x, y + 4, 12, 6, BROWN) for x in range(4, w, 24))
    return ties + rect(0, y, w, 4, INK)


def wagon(x, rail, w, h, stage, big, small):
    name, slug, cmd, _, color = stage
    y = rail - h - 22
    pad = 10
    return (side(x, y, w, h, color, name, 9) + icon(slug, x + pad, y + 14, big * .82, PAPER)
            + T(x + pad + big * .82 + 7, y + 14 + big * .76, name, big, PAPER, "display", fit=w - 2 * pad - big * .82 - 7)
            + T(x + pad, y + h - 13, cmd, small, PAPER, fit=w - 2 * pad)
            + rect(x - 3, rail - 22, w + 6, 8, INK) + wheels((x + 16, x + 34, x + w - 34, x + w - 16), rail - 7, 7))


def loco(x, rail, k):
    q = lambda dx, dy: f"{n(x + dx * k)} {n(rail - dy * k)}"
    r = lambda dx, dy, a, b, c: rect(x + dx * k, rail - dy * k, a * k, b * k, c)
    return (path(f"M{q(0, 16)}V{n(rail - 104 * k)}H{n(x + 58 * k)}L{q(74, 74)}H{n(x + 96 * k)}Q{q(112, 72)} {q(114, 44)}V{n(rail - 16 * k)}z", RED)
            + r(-3, 110, 66, 8, INK) + path(f"M{q(34, 96)}H{n(x + 55 * k)}L{q(65, 74)}H{n(x + 34 * k)}z", PAPER) + r(8, 96, 19, 22, PAPER)
            + r(0, 40, 114, 7, AMBER) + r(0, 22, 118, 8, INK) + T(x + 9 * k, rail - 47 * k, "Prod", 25 * k, PAPER, "display")
            + f'<circle cx="{n(x + 106 * k)}" cy="{n(rail - 54 * k)}" r="{n(5 * k)}" fill="{AMBER}"/>'
            + wheels((x + 18 * k, x + 42 * k, x + 76 * k, x + 100 * k), rail - 9 * k, 9 * k))


def pipeline(st, w=W):
    m = w < 600
    sky, field, near = "#f7c757", "#e9a92f", "#d98f1f"
    out = []
    if m:
        rows, gap_y, first = 3, 156, 118
        H = first + gap_y * (rows - 1) + 110
        out.append(rect(0, 0, w, H, sky))
        for r in range(rows):
            rail = first + r * gap_y
            out.append(path(f"M0 {rail + 10}V{rail - 46}Q{w * .3} {rail - 84} {w * .62} {rail - 40}T{w} {rail - 56}V{rail + 10}z", field))
            out.append(rect(0, rail + 10, w, 44, near) + track(rail, w))
            last = r == 2
            ww = 134 if last else 172
            for c in range(2):
                stage = STAGES[r * 2 + c]
                x = 14 + c * (ww + (8 if last else 12)) + (0 if last else 8)
                out.append(wagon(x, rail, ww, 76, stage, 24, 14))
                out.append(T(x + 4, rail + 32, stage[3], 13, INK, fit=ww))
            if last:
                out.append(loco(14 + 2 * 142, rail, .82))
            else:
                out.append(stroke(f"M0 {rail - 18}H{w}", INK, 3))
        out.append(rect(0, H - 56, w, 56, INK) + T(20, H - 33, "Released to prod, nothing broke.", 15, LIME) + T(20, H - 14, "The servers stay boring.", 15, LIME))
    else:
        H, rail = 282, 178
        out.append(rect(0, 0, w, H, sky))
        out.append(f'<circle cx="694" cy="58" r="34" fill="{PAPER}"/>')
        out.append(path(f"M0 {rail}V96Q120 40 250 92T500 70T700 96T840 66V{rail}z", field))
        out.append(path(f"M0 {rail}V140Q160 108 330 138T640 126T840 140V{rail}z", near))
        out.append(rect(0, rail + 10, w, H - rail - 10, field) + track(rail, w))
        ww, g, x0 = 108, 9, 14
        out.append(stroke(f"M0 {rail - 18}H{w - 60}", INK, 3))
        for i, stage in enumerate(STAGES):
            x = x0 + i * (ww + g)
            out.append(wagon(x, rail, ww, 78, stage, 24, 13.5))
            out.append(lines(x + 2, rail + 30, stage[3], 13, 16, INK, ww - 2))
        out.append(loco(x0 + 6 * (ww + g) - 1, rail, 1))
        out.append(rect(0, H - 44, w, 44, INK) + T(18, H - 16, "Released to prod, nothing broke. The servers stay boring.", 17, LIME))
    return svg(w, H, "Deploy pipeline drawn as a freight train", "".join(out))


# ─────────────────── STACK ─────────────────────────────────────────────────

CARGO = {"Infra": [(LIME, INK), (GREEN, PAPER), (PAPER, INK), (INK, LIME)],
         "Dev": [(AMBER, INK), (RED, PAPER), (BROWN, AMBER), (PAPER, INK)]}


def bay(role, x, deck, cw, ch, gap):
    """Eleven boxes, three across, the odd ones left on top."""
    out = []
    for i, (slug, name, note) in enumerate(STACK[role]):
        c, r = i % 3, i // 3
        color, paint = CARGO[role][(c + r * 2 + r // 2) % 4]
        bx, by = x + c * (cw + gap), deck - (r + 1) * (ch + gap)
        out.append(side(bx, by, cw, ch, color, i, 8) + icon(slug, bx + 9, by + 9, 17, paint)
                   + T(bx + 32, by + 24, name, 19, paint, "display", fit=cw - 40)
                   + T(bx + 10, by + ch - 9, note, 13, paint, fit=cw - 18))
    return "".join(out)


def waves(y, w, H, color, seed):
    d, x, up = f"M0 {n(y)}", 0, True
    while x < w:
        d += f"q14 {-9 if up else 9} 28 0"
        x, up = x + 28, not up
    return path(d + f"V{H}H0z", color)


def rack(st, w=W):
    m = w < 600
    sky, sea = "#1673cc", "#0b4c92"
    out = []
    if m:
        cw, ch, g, deck1 = 119, 54, 3, 262
        step = 344
        H = step * 2 + 6
        out.append(rect(0, 0, w, H, sky))
        for i, role in enumerate(STACK):
            deck = deck1 + i * step
            out.append(rect(0, deck + 40, w, H - deck, sea) + bay(role, 18, deck, cw, ch, g))
            out.append(path(f"M6 {deck}H394L372 {deck + 58}H26z", INK) + path(f"M17 {deck + 34}H381L372 {deck + 64}H26z", RED)
                       + T(28, deck + 28, role, 28, LIME, "display"))
            out.append(waves(deck + 52, w, deck + 84, "#0f5aa9", 1))
            if i == 0:
                out.append(rect(0, deck + 84, w, step - 44, sky))
    else:
        cw, ch, g, deck = 113, 56, 3, 292
        H = 398
        out.append(rect(0, 0, w, H, sky))
        out.append("".join(stroke(f"M{x} {y}q9 -9 18 0q9 -9 18 0", PAPER, 2.6) for x, y in ((300, 34), (352, 50), (640, 26))))
        # bridge and funnel
        out.append(rect(20, deck - 176, 66, 176, PAPER) + rect(12, deck - 190, 82, 16, INK) + rect(34, deck - 226, 26, 38, RED) + rect(34, deck - 214, 26, 8, PAPER))
        out.append("".join(rect(28 + c * 18, deck - 160 + r * 32, 12, 14, "#0b4c92") for r in range(5) for c in range(3)))
        out.append(bay("Infra", 102, deck, cw, ch, g) + bay("Dev", 102 + 3 * (cw + g) + 10, deck, cw, ch, g))
        out.append(path(f"M4 {deck}H838L800 {deck + 92}H30Q10 {deck + 60} 4 {deck}z", INK)
                   + path(f"M14 {deck + 52}H816L800 {deck + 96}H30Q18 {deck + 74} 14 {deck + 52}z", RED))
        out.append(T(102, deck + 38, "Infra", 36, LIME, "display") + T(102 + 3 * (cw + g) + 10, deck + 38, "Dev", 36, AMBER, "display"))
        out.append(waves(deck + 72, w, H, "#0f5aa9", 1) + waves(deck + 88, w, H, sea, 2))
    return svg(w, H, "Tech stack drawn as ship cargo", "".join(out))


# ─────────────────── TELEMETRY ─────────────────────────────────────────────


def telemetry(st, w=W):
    m = w < 600
    mute = mix(INK, PAPER, .68)
    pad = 20 if m else 32
    out = []
    stats = [
        (f"{st['contributions']:,}", "contributions", "last 365 days"),
        (f"{st['commits']:,}", "commits", f"{st['commits'] / 52:.1f} a week"),
        (f"{st['longest']}", "day longest streak", f"current: {st['current']} days"),
        (f"{st['repos']}", "public repos", f"{st['stars']} stars, {st['followers']} followers"),
    ]
    if m:
        for i, (v, a, b) in enumerate(stats):
            x, y = pad + i % 2 * 186, 64 + i // 2 * 110
            out.append(T(x, y, v, 60, LIME, "display") + T(x, y + 26, a, 16, PAPER) + T(x, y + 44, b, 14, mute))
        top, base = 296, 446
    else:
        x = pad
        for (v, a, b), adv in zip(stats, (232, 180, 176, 0)):
            out.append(T(x, 94, v, 88 if x == pad else 62, LIME, "display") + T(x, 124, a, 17, PAPER) + T(x, 143, b, 14, mute))
            x += adv
        top, base = 200, 352
    # one stack of boxes a day, for sixty days
    days = st["days"][-60:]
    vals = [c for _, c in days]
    peak = max(vals) or 1
    per = next(s for s in (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000) if peak / s <= 13)
    levels = -(-peak // per)
    bh = (base - top) / max(levels, 6)
    slot = (w - 2 * pad) / len(vals)
    out.append(T(pad, top - 24, "Contributions a day, last 60 days", 16, PAPER))
    if not m:
        out.append(T(w - pad, top - 24, f"one box = up to {per}", 14, mute, anchor="end"))
    else:
        out.append(T(pad, top - 6, f"one box = up to {per}", 13, mute))
    gap = 1 if m else 2
    boxes = ""
    for i, v in enumerate(vals):
        for k in range(-(-v // per)):
            boxes += f"M{n(pad + i * slot)} {n(base - (k + 1) * bh)}h{n(slot - gap)}v{n(bh - gap)}h{n(-(slot - gap))}z"
    out.append(path(boxes, LIME) + rect(0, base, w, 3, AMBER))
    pi = max(range(len(vals)), key=vals.__getitem__)
    px = pad + pi * slot
    right = px < w * .7
    out.append(T(px + (slot + 5 if right else -6), base - levels * bh + 12, f"peak {vals[pi]}", 14, PAPER, anchor="start" if right else "end"))
    fmt = lambda s: dt.date.fromisoformat(s).strftime("%b ") + str(int(s[8:]))
    for j, a in ((0, "start"), (20, "start"), (40, "start"), (len(vals) - 1, "end")):
        out.append(T(w - pad if a == "end" else pad + j * slot, base + 22, fmt(days[j][0]), 13, mute, anchor=a))
    # languages, loaded by weight
    total = sum(s for _, s, _ in st["languages"]) or 1
    langs = [(name, s / total) for name, s, _ in st["languages"][:5]]
    cols = [(BLUE, PAPER), (AMBER, INK), (RED, PAPER), (PAPER, INK), (PLUM, PAPER)]
    y = base + 62
    out.append(T(pad, y, "Languages, by bytes in public repos", 16, PAPER))
    if m:
        for i, ((name, k), (c, _)) in enumerate(zip(langs, cols)):
            yy = y + 14 + i * 32
            out.append(T(pad, yy + 17, name, 15, PAPER) + T(w - pad, yy + 17, f"{k:.1%}", 15, PAPER, anchor="end")
                       + side(pad + 84, yy, max(8, k / langs[0][1] * 220), 22, c, i, 7))
        end = y + 14 + 5 * 32
    else:
        x, full = pad, w - 2 * pad
        rest = 1 - sum(k for _, k in langs)
        for i, ((name, k), (c, p)) in enumerate(zip(langs + ([("Other", rest)] if rest > .002 else []), cols + [(mix(INK, PAPER, .3), PAPER)])):
            bw = k * full
            out.append(side(x, y + 16, max(bw - 3, 2), 58, c, i, 9))
            if bw > 66:
                out.append(T(x + 11, y + 43, name, 21, p, "display", fit=bw - 22) + T(x + 11, y + 62, f"{k:.1%}", 14, p))
            else:
                out.append(T(x, y + 92, name, 13, PAPER, fit=bw + 4) + T(x, y + 107, f"{k:.1%}", 13, mute, fit=bw + 4))
            x += bw
        end = y + 108
    note = f"Updated {st['updated']}, daily by GitHub Actions"
    H = end + 34
    out.append(T(pad, H - 14, note, 13, mute))
    return svg(w, H, "GitHub activity: contributions, commits, streak, repos and languages", rect(0, 0, w, H, INK) + "".join(out))


# ─────────────────── PROJECTS ──────────────────────────────────────────────


def motif(slug, x, y, c):
    """Painted emblem, drawn in a 100 x 100 box at (x, y)."""
    line = lambda d, sw=6: stroke(d, c, sw, ' stroke-linecap="round" stroke-linejoin="round"')
    dot = lambda a, b, r: f'<circle cx="{a}" cy="{b}" r="{r}" fill="{c}"/>'
    if slug == "kbn":  # a shirt on the line, a steaming bowl
        art = line("M4 12Q50 22 96 12", 4) + path("M22 16L38 20Q46 28 54 20L70 16 86 32 74 42 68 37V62H24V37L18 42 6 32z", c) + rect(14, 70, 72, 6, c) + path("M20 80H80Q76 100 50 100T20 80z", c)
    elif slug == "nexotech":  # shield with a rising line
        art = path("M50 4L90 18V50Q88 82 50 98Q12 82 10 50V18z", c) + '<path d="M28 62L44 46 54 56 74 34" fill="none" stroke="#6a3fa0" stroke-width="8"/>'
    elif slug == "docker":  # stacked crates
        art = "".join(rect(a, b, 28, 24, c) for a, b in ((36, 8), (20, 38), (52, 38), (4, 68), (36, 68), (68, 68)))
    elif slug == "ascii":  # a sphere out of dots
        art = ""
        for i in range(9):
            for j in range(9):
                a, b = 10 + i * 10, 10 + j * 10
                d2 = ((a - 50) ** 2 + (b - 50) ** 2) / 46 ** 2
                if d2 <= 1:
                    lit = max(0, 1 - ((a - 34) ** 2 + (b - 32) ** 2) ** .5 / 72)
                    art += dot(a, b, n(1 + 4.2 * lit))
    elif slug == "quran":  # open book under a crescent
        art = path("M56 6A24 24 0 1 0 72 44 20 20 0 1 1 56 6z", c) + path("M50 66Q30 54 4 60V92Q30 86 50 97Q70 86 96 92V60Q70 54 50 66z", c) + '<path d="M50 67V96" stroke="#0c7550" stroke-width="4"/>'
    elif slug == "tkj":  # a small network
        art = line("M50 20V48M50 48L16 78M50 48V80M50 48L84 78", 5) + rect(34, 4, 32, 24, c) + "".join(rect(a, 72, 26, 22, c) for a in (3, 37, 71)) + dot(50, 48, 8)
    elif slug == "bash":  # shebang
        art = T(50, 88, "#!", 104, c, "display", "middle")
    else:  # hall with a wide roof
        art = path("M50 4L98 38H2z", c) + rect(8, 86, 84, 9, c) + "".join(rect(a, 44, 10, 38, c) for a in (12, 34, 56, 78))
    return f'<g transform="translate({x} {y})">{art}</g>'


def project(slug, name, made, what, color, paint):
    w, h, pad = 410, 214, 22
    size = 47 if len(name) > 1 else 58
    ground = mix(color, "#000000", .1)
    out = [side(0, 0, w, h, color, slug, 13)]
    out.append(motif(slug, w - 126, 26, mix(paint, color, .12)))
    rows = wrap(what, 15.5, w - 2 * pad)
    y = h - 24 - (len(rows) - 1) * 19
    # a flat plate keeps the small print readable over the ribs
    out.append(rect(10, y - 24, w - 20, h - y + 12, ground))
    out += [T(pad, y + i * 19 - 2, r, 15.5, paint) for i, r in enumerate(rows)]
    base = y - 38
    out += [T(pad, base - (len(name) - 1 - i) * size * .88, r, size, paint, "display", fit=w - 166) for i, r in enumerate(name)]
    out.append(T(pad, 34, made, 15, paint))
    ax = pad + width(made, 15) + 9
    out.append(stroke(f"M{n(ax)} 33L{n(ax + 9)} 24M{n(ax + 2)} 24H{n(ax + 9)}V31", paint, 2))
    return svg(w, h, f"{' '.join(name)}: {what}", "".join(out))


# ─────────────────── MAIN ──────────────────────────────────────────────────

if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    st = load_stats()
    art = {f"{fn.__name__}{suffix}": fn(st, w) for fn in (hero, pipeline, rack, telemetry)
           for suffix, w in (("", W), ("-mobile", W_MOBILE))}
    art.update({f"project-{p[0]}": project(*p) for p in PROJECTS})
    for name, out in art.items():
        (ASSETS / f"{name}.svg").write_text(out, encoding="utf-8")
        print(f"assets/{name}.svg  {len(out) / 1024:.1f} KB")
