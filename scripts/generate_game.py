"""Draw the profile as a game.

Writes README.md and the images in assets/ from profile.json, which holds
everything written by hand, and from the GitHub API: the pull requests merged
into other people's projects and the user's own public repositories. If a
request fails or its answer is not complete, the script exits with an error
and leaves the files as they were.
"""

import base64
import json
import os
import re
import sys
import urllib.request
from collections import defaultdict
from html import escape
from math import cos, pi, sin
from pathlib import Path

from voxel import (COAT, INK, MINT, SKIN, TRIM, Model, beetle, blend, cactus, cloud, cup, hero, island, rocks, ship, tone,
                   tower, tree)

ROOT = Path(__file__).resolve().parent.parent
PROFILE = json.loads((ROOT / "profile.json").read_text())
USER, NAMES = PROFILE["user"], PROFILE["names"]

QUERY = """query($q: String!, $after: String) {
  search(type: ISSUE, first: 100, query: $q, after: $after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { number title url mergedAt repository { nameWithOwner url } } }
  }
}"""


REPOS = """query($user: String!, $after: String) {
  user(login: $user) {
    repositories(first: 100, after: $after, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false,
                 orderBy: {field: CREATED_AT, direction: DESC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { name url description homepageUrl isArchived }
    }
  }
}"""


def ask(query, pick, **variables):
    """All pages of a query, whose list pick finds in the answer"""
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is not set")
    after, found = None, []
    while True:
        request = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": query, "variables": {**variables, "after": after}}).encode(),
            headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-game"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
        if "errors" in data:
            sys.exit(f"GraphQL errors: {data['errors']}")
        page = pick(data["data"])
        found += [n for n in page["nodes"] if n]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    total = page.get("issueCount", page.get("totalCount"))
    if len(found) != total:
        sys.exit(f"GitHub sent {len(found)} of {total} results")
    return found


def search(state):
    return ask(QUERY, lambda d: d["search"], q=f"author:{USER} -user:{USER} is:pr is:public is:{state}")


def projects(merged):
    by_repo = defaultdict(list)
    for pr in merged:
        by_repo[pr["repository"]["nameWithOwner"]].append(pr)
    out = []
    for repo, prs in by_repo.items():
        prs.sort(key=lambda pr: pr["mergedAt"], reverse=True)
        out.append({"repo": repo, "name": NAMES.get(repo, repo.split("/")[1]), "prs": prs})
    return sorted(out, key=lambda p: (-len(p["prs"]), p["name"].lower()))


# Drawing

def font(name, file):
    data = base64.b64encode((ROOT / "scripts" / "fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{data}) format('woff2');font-weight:400 700}}"


STYLE = (font("Lilita", "lilita.woff2") + font("Figtree", "figtree.woff2")
         + "text{font-family:Lilita,'Arial Black',Impact,sans-serif}"
         f".o{{fill:#fff;stroke:{INK};stroke-linejoin:round;paint-order:stroke}}"
         ".b{font-family:Figtree,'Segoe UI',Helvetica,Arial,sans-serif;font-weight:700}"
         "g,rect,path{transform-box:fill-box}")
STILL = "@media(prefers-reduced-motion:reduce){*{animation:none!important}}"


def title(x, y, text, size, colour="#fff", anchor="start"):
    """Chunky letters with an outline and a hard shadow"""
    text, width = escape(text), size * 0.2
    base = f'x="{x}" font-size="{size}" text-anchor="{anchor}" stroke-width="{width:.1f}"'
    return (f'<text class="o" {base} y="{y + size * 0.09:.1f}" style="fill:{INK}">{text}</text>'
            f'<text class="o" {base} y="{y}" style="fill:{colour}">{text}</text>')


def panel(x, y, w, h, fill="#fff", r=18, edge=5):
    return (f'<rect x="{x}" y="{y + 7}" width="{w}" height="{h}" rx="{r}" fill="{INK}" stroke="{INK}" stroke-width="{edge}"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{INK}" stroke-width="{edge}"/>')


def clean(text):
    """The title of a pull request without an emoji before it"""
    return re.sub(r"^[^\w\[(]+", "", text)


def cut(text, most):
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0].rstrip(" ,:;") + "\u2026"


def keyframes(name, steps):
    """CSS keyframes from pairs of percentages and declarations"""
    return f"@keyframes {name}{{" + "".join(f"{at}{{{how}}}" for at, how in steps) + "}"


BUGS = (("#7a3cff", TRIM, None), ("#ff4f7b", "#ffffff", "horn"), ("#12b886", "#0b5d4a", "spikes"))
FIGHT = 8  # seconds


def fight(level, open_count, found, night):
    a = 8
    tint = ("#1c2a78", 0.42) if night else None
    glow = ("#1c2a78", 0.12) if night else None
    ground = island(60, 42, "#6fdc5b", "#3fae4e", depth=16, patch="#8df072")
    gx, gy = 588, 282

    def spot(x, y, z=0):
        return gx + (x - y) * a, gy + (x + y) * a / 2 - z * a
    # a path between the fighters, a pond that falls off the island, and flowers
    for (x, y, z) in list(ground.cubes):
        if z != -1:
            continue
        if abs(y - (31 - x * 0.45 + (x // 3 % 2))) < 2.6 and (x * 5 + y * 3) % 7:
            ground.cubes[x, y, z] = "#f3d59a"
        if 6 <= x <= 14 and y >= 34 - (x in (6, 14)) * -2 and (x - 10) ** 2 / 20 + (y - 40) ** 2 / 34 <= 1.15:
            ground.cubes[x, y, z] = "#5fd6ff"
    for k, (x, y) in enumerate(((21, 36), (26, 38), (30, 35), (4, 20), (9, 14), (44, 27), (50, 24), (54, 30), (40, 34), (24, 5), (55, 12), (33, 38))):
        ground.cubes[x, y, 0] = (COAT, TRIM, "#ffffff", "#ff9ec7")[k % 4]
    things = [(tree(), 3, 4), (tree("#23a863"), 12, 1), (tree("#35c97c"), 1, 24), (tree("#23a863"), 22, 0), (rocks(), 34, 1),
              (tree("#ff8fc0"), 48, 1), (rocks("#c9b8f0"), 53, 33), (tree("#35c97c"), 45, 36)]
    decor = "".join(m.svg(a, *spot(x, y), line=4, tint=tint) for m, x, y in sorted(things, key=lambda t: t[1] + t[2]))
    (fx, fy), (tx, ty) = spot(8, 42), spot(13, 42)
    fall = (f'<path d="M{fx} {fy}L{tx} {ty}V{ty + 330}H{fx}Z" fill="{blend("#5fd6ff", *tint) if tint else "#5fd6ff"}" stroke="{INK}" stroke-width="5"/>'
            + "".join(f'<path class="fall" style="animation-delay:-{k * .31:.2f}s" d="M{fx + 7 + k * 9} {fy + 6 + k * 5}v330" stroke="#fff" stroke-width="4" stroke-dasharray="26 44" opacity=".8"/>' for k in range(4)))
    hx, hy = spot(15, 24)
    bx, by = spot(36, 9)
    sword = (f'<g class="sword"><path d="M0 0L18 -8L118 -70L142 -76L132 -54L30 12L12 18Z" fill="#fff" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
             f'<path d="M12 18L30 12L132 -54L142 -76Z" fill="#7fe9ff"/><path d="M4 -18L32 24" stroke="{INK}" stroke-width="18" stroke-linecap="round"/>'
             f'<path d="M4 -18L32 24" stroke="{TRIM}" stroke-width="9" stroke-linecap="round"/>{Model().box(0, 0, 0, 2, 2, 2, SKIN).svg(8, 6, 8, 4)}</g>')

    # The bugs last fixed, each of another project, take turns
    last = sorted(found, key=lambda p: p["prs"][0]["mergedAt"], reverse=True)[:len(BUGS)]
    turns, plates, talk = [], [], []
    for i, project in enumerate(last):
        shell, dots, kind = BUGS[i]
        bug = beetle(shell, dots, kind).turned()
        wait = f'style="animation-delay:{(i - len(last)) * FIGHT}s"' if i else ""
        first = " first" if not i else ""
        bits = "".join(f'<g class="bit" style="--x:{x}px;--y:{y}px"><rect x="{bx - 40}" y="{by + 10}" width="{s}" height="{s}" fill="{c}" stroke="{INK}" stroke-width="4"/></g>'
                       for x, y, s, c in ((-150, -120, 26, shell), (-70, -190, 18, dots), (40, -200, 28, shell), (140, -150, 20, COAT), (200, -70, 24, "#4a3a80"),
                                          (-190, -20, 18, dots), (90, 60, 22, shell), (-90, 70, 22, MINT), (0, -120, 30, shell), (170, 40, 16, TRIM)))
        turns.append(f'<g class="turn{first}" {wait}><g class="boss"><ellipse cx="{bx}" cy="{by + 58}" rx="130" ry="62" fill="{INK}" opacity=".28"/><g class="idle">{bug.svg(a, bx, by, 6, tint=glow)}'
                     f'<g class="flash">{bug.svg(a, bx, by, 0, "#fff")}</g></g></g>{bits}</g>')
        pr, name = project["prs"][0], project["name"]
        plates.append(f'<g class="turn{first}" {wait}>{title(1166, 74, "BUG IN " + name.upper(), 40 if len(name) < 11 else 32, "#fff", "end")}</g>')
        talk.append(f'<g class="turn" {wait}><g class="after"><text x="66" y="712" font-size="30" fill="#0fa878">Bug fixed in {escape(name)}!</text>'
                    f'<text class="b" x="66" y="747" font-size="25" fill="{INK}">{escape(cut(clean(pr["title"]), 78))}</text></g></g>')
    share = 100 / len(last)
    calm, low = "transform:none", "transform:translate(118px,-46px)"
    css = "".join((
        f".turn{{animation:turn {FIGHT * len(last)}s infinite}}.turn:not(.first){{opacity:0}}" if len(last) > 1 else "",
        keyframes("turn", ((f"0%,{share - .02:.2f}%", "opacity:1"), (f"{share:.2f}%,99.98%", "opacity:0"), ("100%", "opacity:1"))) if len(last) > 1 else "",
        ".idle{animation:idle 1s ease-in-out infinite alternate}@keyframes idle{to{transform:translateY(-7px)}}",
        "".join(f".{n}{{animation:{n} {FIGHT}s infinite}}" for n in ("hero", "sword", "boss", "flash", "hp", "bit", "won", "cam", "dust", "before", "after")),
        ".flash,.hit,.bit,.won,.dust,.after,.slash{opacity:0}.sword{transform-origin:0% 100%;transform:rotate(-46deg)}.hp{transform-origin:0 0}.won{transform-origin:50% 50%}.dust{transform-origin:50% 50%}",
        keyframes("hero", (("0%,23%", calm), ("27%", low), ("31%,38%", calm), ("42%", low), ("46%,53%", calm), ("56%", "transform:translate(60px,-92px)"),
                           ("59%", "transform:translate(128px,-46px)"), ("65%,74%", calm), ("77%", "transform:translateY(-46px)"), ("80%", calm), ("83%", "transform:translateY(-46px)"), ("86%,100%", calm))),
        keyframes("sword", (("0%,22%", "transform:rotate(-46deg)"), ("25%", "transform:rotate(-80deg)"), ("28%", "transform:rotate(38deg)"), ("33%,37%", "transform:rotate(-46deg)"),
                            ("40%", "transform:rotate(-80deg)"), ("43%", "transform:rotate(38deg)"), ("48%,52%", "transform:rotate(-46deg)"), ("56%", "transform:rotate(-110deg)"),
                            ("60%", "transform:rotate(46deg)"), ("67%,100%", "transform:rotate(-46deg)"))),
        keyframes("boss", (("0%", "transform:translateY(-560px);opacity:1"), ("4.5%", calm), ("6%", "transform:translateY(-24px)"), ("7.5%,27%", calm), ("28%", "transform:translate(18px,-8px)"),
                           ("30%", "transform:translate(-8px,3px)"), ("32%,42%", calm), ("43%", "transform:translate(18px,-8px)"), ("45%", "transform:translate(-8px,3px)"), ("47%,59%", calm),
                           ("60%", "transform:translate(24px,-12px);opacity:1"), ("61.5%,100%", "transform:translate(24px,-12px);opacity:0"))),
        keyframes("flash", (("0%,27%,30.5%,42%,45.5%,59%,63%,100%", "opacity:0"), ("27.5%,29.5%,42.5%,44.5%,59.5%,62%", "opacity:.92"))),
        keyframes("cam", (("0%,4.5%,6.5%,27.4%,29.6%,42.4%,44.6%,59.4%,63%,100%", calm), ("5%", "transform:translateY(9px)"), ("5.8%", "transform:translateY(-4px)"),
                          ("28%,43%", "transform:translate(8px,-5px)"), ("28.8%,43.8%", "transform:translate(-6px,4px)"), ("60%", "transform:translate(15px,-10px)"),
                          ("61%", "transform:translate(-12px,8px)"), ("62%", "transform:translate(7px,-4px)"))),
        keyframes("dust", (("0%,4.3%", "opacity:0;transform:scale(.4)"), ("5%", "opacity:.9;transform:scale(.7)"), ("10%,100%", "opacity:0;transform:scale(1.5)"))),
        keyframes("hp", (("0%", "transform:scaleX(0)"), ("6%,27.5%", calm), ("29%,42.5%", "transform:scaleX(.66)"), ("44%,59.5%", "transform:scaleX(.33)"), ("61%,100%", "transform:scaleX(0)"))),
        ".hit{animation:hit 8s infinite both}",
        keyframes("hit", (("0%", "opacity:0;transform:translateY(30px)"), ("1%", "opacity:1"), ("8%", "opacity:1;transform:translateY(-40px)"), ("10%,100%", "opacity:0;transform:translateY(-46px)"))),
        ".slash{animation:slash 8s infinite both;stroke-dasharray:420}",
        keyframes("slash", (("0%", "opacity:1;stroke-dashoffset:420"), ("2.2%", "opacity:1;stroke-dashoffset:0"), ("4.5%,100%", "opacity:0;stroke-dashoffset:-420"))),
        keyframes("bit", (("0%,60.5%", "opacity:0;transform:none"), ("61%", "opacity:1;transform:none"), ("68%", "opacity:1;transform:translate(var(--x),var(--y)) rotate(160deg)"),
                          ("74%,100%", "opacity:0;transform:translate(var(--x),calc(var(--y) + 190px)) rotate(300deg)"))),
        keyframes("won", (("0%,62%", "opacity:0;transform:scale(.2) rotate(-14deg)"), ("66%", "opacity:1;transform:scale(1.18) rotate(-5deg)"), ("69%,92%", "opacity:1;transform:scale(1) rotate(-5deg)"),
                          ("96%,100%", "opacity:0;transform:scale(.7) rotate(-5deg)"))),
        keyframes("before", (("0%,62%", "opacity:1"), ("63%,99%", "opacity:0"), ("100%", "opacity:1"))), keyframes("after", (("0%,62%", "opacity:0"), ("63%,99%", "opacity:1"), ("100%", "opacity:0"))),
        ".drift{animation:drift 26s ease-in-out infinite alternate}@keyframes drift{to{transform:translateX(90px)}}.far{animation:idle 4s ease-in-out infinite alternate}",
        ".next{animation:idle .5s steps(2) infinite alternate}.fall{animation:fall .9s linear infinite}@keyframes fall{from{stroke-dashoffset:70}}",
        ".star{animation:star 2.4s ease-in-out infinite alternate}@keyframes star{to{opacity:.25}}.fly{animation:fly 6s ease-in-out infinite alternate}@keyframes fly{33%{transform:translate(26px,-34px);opacity:.3}66%{transform:translate(-14px,-52px);opacity:1}to{transform:translate(34px,-80px);opacity:.2}}",
    ))
    hits = "".join(f'<g class="hit" style="animation-delay:{t}s">{title(bx + dx, by - 110, n, 58, TRIM, "middle")}</g>'
                   f'<path class="slash" style="animation-delay:{t - .08:.2f}s" d="{d}" fill="none" stroke="#fff" stroke-width="{w}" stroke-linecap="round"/>'
                   for t, dx, n, d, w in ((2.2, -50, "FIX", f"M{bx - 150} {by - 90}Q{bx + 60} {by - 80} {bx + 110} {by + 70}", 14),
                                          (3.4, 40, "TEST", f"M{bx + 130} {by - 110}Q{bx + 20} {by + 20} {bx - 150} {by + 40}", 14),
                                          (4.75, -10, "PUSH", f"M{bx - 170} {by - 120}Q{bx + 20} {by - 60} {bx + 150} {by + 90}", 24)))
    far = ("#a5e6ff", 0.45) if not night else ("#24318a", 0.62)
    away = "".join(f'<g class="far" style="animation-delay:-{k}s">{island(16, 16, "#6fdc5b", "#3fae4e", depth=7).svg(s, x, y, 3, tint=far)}{m.svg(s, x, y + 5 * s, 2, tint=far)}</g>'
                   for k, (m, x, y, s) in enumerate(((tower(), 118, 356, 4), (tree(), 1070, 372, 5), (cactus(), 880, 232, 3))))
    if night:
        sky, light = ("#0f1550", "#2b3aa0", "#7a5fd0"), f'<circle cx="905" cy="318" r="118" fill="#f4f1ff"/><circle cx="870" cy="290" r="20" fill="#dcd6f5"/><circle cx="940" cy="350" r="28" fill="#dcd6f5"/><circle cx="930" cy="268" r="12" fill="#dcd6f5"/>'
        light = "".join(f'<rect class="star" style="animation-delay:-{k * .37 % 2.4:.2f}s" x="{(k * 197 + 40) % 1180}" y="{200 + (k * 83) % 330}" width="{4 + k % 3 * 2}" height="{4 + k % 3 * 2}" fill="#fff"/>' for k in range(42)) + light
        flies = "".join(f'<circle class="fly" style="animation-delay:-{k * 1.3 % 6:.1f}s" cx="{300 + (k * 137) % 640}" cy="{400 + (k * 61) % 200}" r="5" fill="#f9ff8a"/>' for k in range(12))
    else:
        sky, light, flies = ("#38c6ff", "#a5f0ff", "#fff3b8"), '<circle cx="905" cy="330" r="150" fill="#fff6c9"/>', ""
    clouds = ("#1c2a78", 0.45) if night else None
    bar = 336
    fixes = "; ".join(f'{p["name"]}: {clean(p["prs"][0]["title"])}' for p in last)
    alt = (f"A voxel game. {PROFILE['name']}, level {level}, fights giant bugs. {level} bugs defeated in {len(found)} worlds, "
           f"{open_count} fights going on. {' '.join(PROFILE['about'])} Last fixes: {fixes}")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800" role="img" aria-label="{escape(alt)}">
<style>{STYLE}{css}{STILL}</style>
<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="{sky[0]}"/><stop offset=".62" stop-color="{sky[1]}"/><stop offset="1" stop-color="{sky[2]}"/></linearGradient><clipPath id="c"><rect width="1200" height="800" rx="26"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="1200" height="800" fill="url(#sky)"/>{light}{away}
<g class="drift">{cloud().svg(7, 90, 250, 0, tint=clouds)}{cloud().svg(5, 1010, 215, 0, tint=clouds)}</g>
<g class="cam">{ground.svg(a, gx, gy, 6, tint=tint)}{fall}{decor}
<ellipse class="dust" cx="{bx}" cy="{by + 60}" rx="190" ry="84" fill="none" stroke="#fff" stroke-width="16"/>
{"".join(turns)}
<g class="hero"><ellipse cx="{hx}" cy="{hy + 40}" rx="58" ry="28" fill="{INK}" opacity=".28"/><g class="idle" style="animation-duration:.7s">{hero().svg(a, hx, hy, 6, tint=glow)}<g transform="translate({hx + 26} {hy - 26})">{sword}</g></g></g>
{hits}{flies}</g>
<g class="drift" style="animation-duration:19s">{cloud().svg(9, 1090, 560, 0, tint=clouds)}{cloud().svg(8, 60, 640, 0, tint=clouds)}</g>
{title(34, 92, PROFILE["name"].upper(), 72)}
{panel(36, 122, 172, 58, TRIM)}<text x="122" y="163" font-size="38" text-anchor="middle" fill="{INK}">LEVEL {level}</text>
{panel(228, 122, 262, 58)}<text class="b" x="359" y="160" font-size="25" text-anchor="middle" fill="{INK}">{level} bugs defeated</text>
{panel(510, 122, 280, 58)}<text class="b" x="650" y="160" font-size="25" text-anchor="middle" fill="{INK}">{open_count} fights going on</text>
{"".join(plates)}
{panel(1166 - bar, 92, bar, 32, "#4a3a80", 12)}<rect class="hp" x="{1166 - bar + 4}" y="96" width="{bar - 8}" height="24" rx="8" fill="{COAT}"/>
<g class="won">{title(830, 385, "MERGED!", 124, MINT, "middle")}</g>
{panel(36, 668, 1128, 98)}<g class="before">{"".join(f'<text class="b" x="66" y="{711 + k * 36}" font-size="29" fill="{INK}">{escape(line)}</text>' for k, line in enumerate(PROFILE["about"]))}</g>
{"".join(talk)}<path class="next" d="M1112 728h28l-14 18z" fill="{COAT}"/>
</g></svg>'''


def crystal(x, y, s=1.0):
    """A cut gem that stands at x, y"""
    p = lambda *pts: "M" + "L".join(f"{x + u * s:.1f} {y + v * s:.1f}" for u, v in pts) + "Z"
    return (f'<ellipse cx="{x}" cy="{y}" rx="{15 * s:.1f}" ry="{7 * s:.1f}" fill="{INK}" opacity=".3"/>'
            f'<path d="{p((0, 0), (-17, -22), (-9, -38), (9, -38), (17, -22))}" fill="#14c48d" stroke="{INK}" stroke-width="{7 * s:.1f}" stroke-linejoin="round"/>'
            f'<path d="{p((0, 0), (-17, -22), (-6, -22))}" fill="#2ce5a7"/><path d="{p((0, 0), (6, -22), (17, -22))}" fill="#0c9c70"/>'
            f'<path d="{p((-17, -22), (-9, -38), (-6, -22))}" fill="#8dffd8"/><path d="{p((-9, -38), (9, -38), (6, -22), (-6, -22))}" fill="#d3fff0"/>'
            f'<path d="{p((9, -38), (17, -22), (6, -22))}" fill="#4eefb9"/>')


BIOMES = (("#6fdc5b", "#3fae4e", "#8df072", tree), ("#ffe08a", "#e8a94f", "#fff0b5", cactus),
          ("#f4fbff", "#a8d8f5", "#dff2ff", lambda: tree("#eaf7ff")), ("#ff9ec7", "#e0609a", "#ffb9d7", lambda: tree("#ff6fae")),
          ("#b79bff", "#7d5ce0", "#cbb6ff", rocks), ("#ff8a5c", "#c94b3a", "#ffa67f", lambda: rocks("#5b3a4e")))


def world(found, merged_count):
    per_row, a, size = 4, 6, 19
    rows = [found[i:i + per_row] for i in range(0, len(found), per_row)]
    height = 190 + len(rows) * 290
    places = []
    for r, row in enumerate(rows):
        for i, project in enumerate(row):
            # the path goes back and forth
            col = i if r % 2 == 0 else per_row - 1 - i
            places.append((project, 160 + col * 293, 240 + r * 290 + (34 if col % 2 else 0)))
    line = " ".join(f"{'M' if not i else 'L'}{x} {y + 58}" for i, (_, x, y) in enumerate(places))
    out = [f'<path d="{line}" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="2 27"/>']
    for i, (project, x, y) in enumerate(places):
        top, side, patch, decor = BIOMES[i % len(BIOMES)]
        n = len(project["prs"])
        at = lambda u, v: (x + (u - v) * a, y + (u + v) * a / 2)
        parts = [island(size, size, top, side, depth=8, patch=patch).svg(a, x, y, 5), decor().svg(a, *at(2, 1), 4)]
        if i == 0:
            parts[1] = tower().svg(a, *at(3, 2), 4)
        shown = min(n, 9)
        # gems stand in rows of three, the front ones drawn last
        spots = sorted([(6 + (k % 3) * 4.6, 15.5 - (k // 3) * 4.6) for k in range(shown)], key=sum)
        parts += [f'<g class="gem" style="animation-delay:-{k * .23:.2f}s">{crystal(*at(u, v))}</g>' for k, (u, v) in enumerate(spots)]
        if i == 0:
            parts.append(f'<g class="gem" style="animation-duration:.8s">{hero().svg(3.6, *at(15.5, 2.5), 3)}</g>')
        label = max(150, 34 + 15.5 * len(project["name"]) + 62)
        parts.append(panel(round(x - label / 2), y + 146, round(label), 46, "#fff", 14, 4)
                     + f'<text x="{x - label / 2 + 16:.0f}" y="{y + 178}" font-size="27" fill="{INK}">{escape(project["name"])}</text>'
                     + f'<text x="{x + label / 2 - 16:.0f}" y="{y + 178}" font-size="27" text-anchor="end" fill="#0fa878">x{n}</text>')
        out.append(f'<g class="float" style="animation-delay:-{i * .7:.1f}s">{"".join(parts)}</g>')
    waves = "".join(f'<path d="M{(i * 211) % 1180} {150 + (i * 97) % (height - 170)}h34m10 9h22" stroke="#7ff0f0" stroke-width="7" stroke-linecap="round"/>' for i in range(26))
    # the ship sails the path and back, behind the islands
    route = line + "".join(f"L{x} {y + 58}" for _, x, y in reversed(places[:-1]))
    sail = (f'<g class="sail">{ship().svg(4, 0, -34, 4)}<animateMotion dur="{len(places) * 7}s" repeatCount="indefinite" path="{route}"/></g>'
            if len(places) > 1 else "")
    out.insert(1, sail)
    alt = f"World map with an island for each of the {len(found)} open source projects and a gem for each of the {merged_count} merged pull requests"
    css = ".float{animation:f 3s ease-in-out infinite alternate}@keyframes f{to{transform:translateY(-10px)}}.gem{animation:g 1.1s ease-in-out infinite alternate}@keyframes g{to{transform:translateY(-6px)}}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" role="img" aria-label="{escape(alt)}">
<style>{STYLE}{css}{STILL}</style><defs><clipPath id="c"><rect width="1200" height="{height}" rx="26"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="1200" height="{height}" fill="#19c3d6"/>{waves}
{title(34, 92, "WORLD MAP", 72)}<text class="b" x="1166" y="84" font-size="25" text-anchor="end" fill="{INK}">1 island = 1 open source project, 1 gem = 1 merged pull request</text>
{"".join(out)}</g></svg>'''


def trophies():
    metals = {"gold": TRIM, "silver": "#dfe6f5", "bronze": "#ff9d5c"}
    won = [(metals[a["metal"]], a["place"], a["name"], a["where"]) for a in PROFILE["awards"]]
    height = 130 + -(-len(won) // 4) * 358 + 12
    out = []
    for i, (metal, place, name, where) in enumerate(won):
        x, y = 34 + i % 4 * 287, i // 4 * 358
        rays = "".join(f'<path d="M{x + 135} 232L{x + 135 + 300 * cos(k * pi / 6 - .12):.0f} {232 + 300 * sin(k * pi / 6 - .12):.0f}L{x + 135 + 300 * cos(k * pi / 6 + .12):.0f} {232 + 300 * sin(k * pi / 6 + .12):.0f}Z"/>' for k in range(12))
        shine = "".join(f'<path class="shine" style="animation-delay:-{(k * .8 + i * .5) % 2.4:.1f}s" d="M{x + u} {v - 15}l4 11l11 4l-11 4l-4 11l-4 -11l-11 -4l11 -4z" fill="#fff" stroke="{INK}" stroke-width="3"/>' for k, (u, v) in enumerate(((58, 182), (212, 200), (196, 286))))
        out.append(f'<g transform="translate(0 {y})">{panel(x, 130, 271, 330, "#fff")}<clipPath id="t{i}"><rect x="{x + 14}" y="144" width="243" height="170" rx="10"/></clipPath>'
                   f'<g clip-path="url(#t{i})"><rect x="{x + 14}" y="144" width="243" height="170" fill="#ffe28a"/><g fill="#fff0bd">{rays}</g></g>'
                   f'<g class="up" style="animation-delay:-{i * .6}s">{cup(metal).svg(6, x + 135, 250, 5)}</g>{shine}<text x="{x + 135}" y="356" font-size="31" text-anchor="middle" fill="{COAT}">{escape(place)}</text>'
                   f'<text x="{x + 135}" y="392" font-size="27" text-anchor="middle" fill="{INK}">{escape(name)}</text>'
                   f'<text class="b" x="{x + 135}" y="426" font-size="18" text-anchor="middle" fill="#4a3a80">{escape(where)}</text></g>')
    css = ".up{animation:u 1.6s ease-in-out infinite alternate}@keyframes u{to{transform:translateY(-7px)}}.shine{transform-origin:50% 50%;animation:s 2.4s infinite}@keyframes s{0%,60%,100%{transform:scale(0)}75%{transform:scale(1) rotate(20deg)}}"
    alt = "Achievements: " + "; ".join(f"{p}, {n}, {w}" for _, p, n, w in won)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" role="img" aria-label="{escape(alt)}">
<style>{STYLE}{css}{STILL}</style><rect width="1200" height="{height}" rx="26" fill="{TRIM}"/>{title(34, 92, "ACHIEVEMENTS", 72)}{"".join(out)}</svg>'''


def inventory():
    out, y = [], 116
    for kind, items in PROFILE["inventory"].items():
        out.append(f'<text x="36" y="{y + 26}" font-size="34" fill="{TRIM}">{escape(kind)}</text>')
        for i, (short, name, colour) in enumerate(items):
            x, top = 34 + i % 4 * 285, y + 44 + i // 4 * 92
            dark = sum(v * w for v, w in zip((int(colour[k:k + 2], 16) for k in (1, 3, 5)), (.3, .59, .11))) > 165
            out.append(f'{panel(x, top, 273, 74, "#6d52c4", 16)}<rect x="{x + 11}" y="{top + 11}" width="66" height="52" rx="12" fill="{colour}" stroke="{INK}" stroke-width="4"/>'
                       f'<text x="{x + 44}" y="{top + 47}" font-size="28" text-anchor="middle" fill="{INK if dark else "#fff"}">{escape(short)}</text>'
                       f'<text class="b" x="{x + 91}" y="{top + 47}" font-size="29" fill="#fff">{escape(name)}</text>')
        y += 62 + -(-len(items) // 4) * 92
    alt = "Inventory. " + ". ".join(f"{kind}: " + ", ".join(n for _, n, _ in items) for kind, items in PROFILE["inventory"].items())
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {y + 8}" role="img" aria-label="{escape(alt)}">
<style>{STYLE}</style><rect width="1200" height="{y + 8}" rx="26" fill="#4b349c"/>{title(34, 84, "INVENTORY", 66)}{"".join(out)}</svg>'''


def button(text, colour):
    width = round(56 + len(text) * 21)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="76" viewBox="0 0 {width} 76" role="img" aria-label="{text}">
<style>{font("Lilita", "lilita.woff2")}text{{font-family:Lilita,'Arial Black',sans-serif}}</style>{panel(3, 3, width - 6, 60, colour, 18)}<rect x="14" y="10" width="{width - 28}" height="8" rx="4" fill="#fff" opacity=".45"/>
<text x="{width / 2}" y="45" font-size="33" text-anchor="middle" fill="{INK}">{text}</text></svg>'''


def banner(text, colour):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 130" role="img" aria-label="{text.capitalize()}">
<style>{STYLE}</style><rect width="1200" height="130" rx="26" fill="{colour}"/>{title(34, 92, text, 72)}</svg>'''


def cell(text):
    return escape(text, quote=False).replace("|", "\\|")


def table(found):
    rows = ["| World | Bugs defeated | Latest |", "| :-- | :-- | :-- |"]
    for p in found:
        repo, pr = p["repo"], p["prs"][0]
        query = f"https://github.com/{repo}/pulls?q=is%3Apr+author%3A{USER}+is%3Amerged"
        rows.append(f"| [**{p['name']}**](https://github.com/{repo}) | [{len(p['prs'])}]({query}) | [{cell(clean(pr['title']))}]({pr['url']}) |")
    return "\n".join(rows)


def library(repos):
    """The projects with a cover, two in a row"""
    cells = []
    for c in PROFILE["covers"]:
        repo = repos.get(c["repo"])
        if not repo:
            continue
        about = (repo["description"] or "").removeprefix(c["name"] + ": ")
        links = [("Live", repo["homepageUrl"]), ("Demo", c.get("demo")), ("Code", repo["url"])]
        cells.append(f"""<td width="50%" valign="top">
<a href="{repo["url"]}"><img src="assets/{c["image"]}" width="100%" alt="{escape(c["name"])}"></a>
<br>
{escape(about[:1].upper() + about[1:], quote=False)}
<br><br>
<sub>{escape(c["tech"], quote=False)}</sub>
<br><br>
{" · ".join(f'<a href="{escape(url)}">{text}</a>' for text, url in links if url)}
</td>""")
    rows = ["<tr>\n" + "\n".join(cells[i:i + 2]) + "\n</tr>" for i in range(0, len(cells), 2)]
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def side_quests(repos):
    """The user's other repositories that have a description, the newest first"""
    skip = {c["repo"] for c in PROFILE["covers"]} | set(PROFILE["hide"])
    rows = ["| Side quests | |", "| :-- | :-- |"]
    for name, repo in repos.items():
        if name in skip or repo["isArchived"] or not repo["description"]:
            continue
        shown = NAMES.get(name, name)
        live = f" · [live]({repo['homepageUrl']})" if repo["homepageUrl"] else ""
        about = repo["description"].removeprefix(shown + ": ")
        rows.append(f"| [**{cell(shown)}**]({repo['url']}){live} | {cell(about[:1].upper() + about[1:])} |")
    return "\n".join(rows)


def readme(found, repos):
    about = escape(" ".join(PROFILE["about"]))
    buttons = "\n".join(f'  <a href="{escape(b["url"])}"><img src="assets/button-{b["text"].lower()}.svg" height="46" alt="{escape(b["text"])}"></a>' for b in PROFILE["links"])
    awards = escape("; ".join(f'{a["place"]}, {a["name"]}, {a["where"]}' for a in PROFILE["awards"]))
    items = escape(". ".join(f"{kind}: " + ", ".join(i[1] for i in items) for kind, items in PROFILE["inventory"].items()))
    return f"""<!-- Made by scripts/generate_game.py. Do not edit this file, edit profile.json. -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/fight-night.svg">
  <img src="assets/fight-day.svg" width="100%" alt="A voxel game: {escape(PROFILE["name"])} fights giant bugs. {about}">
</picture>

<p align="center">
{buttons}
</p>

<a href="https://github.com/search?q=author%3A{USER}+-user%3A{USER}+is%3Apr+is%3Amerged&type=pullrequests"><img src="assets/world.svg" width="100%" alt="World map: an island for each open source project I contributed to, and a gem for each merged pull request"></a>

<details open>
<summary><b>Quest log: what I fixed</b></summary>
<br>

{table(found)}

</details>

<details>
<summary><b>Inspect the bug in 3D</b></summary>
<br>

Drag to turn it, scroll to zoom.

```stl
{(ROOT / "assets" / "bug.stl").read_text().strip()}
```

</details>

<img src="assets/library.svg" width="100%" alt="Game library: projects I built">

{library(repos)}

{side_quests(repos)}

<img src="assets/trophies.svg" width="100%" alt="Achievements: {awards}">

<img src="assets/inventory.svg" width="100%" alt="Inventory. {items}">

{PROFILE["footer"]}
"""


if __name__ == "__main__":
    merged, open_count = search("merged"), len(search("open"))
    repos = {r["name"]: r for r in ask(REPOS, lambda d: d["user"]["repositories"], user=USER)}
    found = projects(merged)
    if not found:
        sys.exit("No merged pull requests found")
    files = {f"assets/{name}.svg": svg for name, svg in (
        ("fight-day", fight(len(merged), open_count, found, False)), ("fight-night", fight(len(merged), open_count, found, True)),
        ("world", world(found, len(merged))), ("trophies", trophies()), ("inventory", inventory()), ("library", banner("GAME LIBRARY", COAT)),
        *((f"button-{b['text'].lower()}", button(b["text"].upper(), b["colour"])) for b in PROFILE["links"]))}
    files["README.md"] = readme(found, repos)
    for name, text in files.items():
        (ROOT / name).write_text(text)
    print(len(merged), "merged,", open_count, "open,", len(found), "projects,", len(repos), "own repositories")
