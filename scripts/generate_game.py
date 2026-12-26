"""Draw the profile as a game, from the pull requests merged into other
people's projects.

Writes the boss fight, assets/fight.svg, the world map with an island for each
project and a gem for each merged pull request, assets/world.svg, the trophies,
assets/trophies.svg, and the quest log in README.md. All numbers come from the
GitHub API. If a request fails, the script exits with an error and leaves the
files as they were.
"""

import base64
import json
import os
import re
import sys
import urllib.request
from collections import defaultdict
from html import escape
from pathlib import Path

from voxel import (COAT, INK, MINT, TRIM, beetle, cactus, cloud, cup, gem, hero, island, rocks, tone, tower, tree)

USER = os.environ.get("PROFILE_USER", "Anik-tB")
ROOT = Path(__file__).resolve().parent.parent
# Names to show for repositories whose own name says little
NAMES = {"radix-ui/primitives": "Radix UI", "react-hook-form/react-hook-form": "React Hook Form",
         "usememos/memos": "Memos", "google/go-github": "go-github"}

QUERY = """query($q: String!, $after: String) {
  search(type: ISSUE, first: 100, query: $q, after: $after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { number title url mergedAt repository { nameWithOwner url } } }
  }
}"""


def search(state):
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is not set")
    query, after, found = f"author:{USER} -user:{USER} is:pr is:public is:{state}", None, []
    while True:
        request = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": QUERY, "variables": {"q": query, "after": after}}).encode(),
            headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-game"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
        if "errors" in data:
            sys.exit(f"GraphQL errors: {data['errors']}")
        page = data["data"]["search"]
        found += [n for n in page["nodes"] if n]
        if not page["pageInfo"]["hasNextPage"]:
            return page["issueCount"], found
        after = page["pageInfo"]["endCursor"]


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


def fight(level, open_count, worlds):
    a = 8
    ground = island(58, 40, "#6fdc5b", "#3fae4e", depth=16, patch="#8df072")
    gx, gy = 590, 292

    def on_ground(x, y):
        return gx + (x - y) * a, gy + (x + y) * a / 2
    decor = "".join(m.svg(a, *on_ground(x, y), line=4) for m, x, y in sorted([
        (tree(), 3, 3), (tree("#23a863"), 14, 1), (rocks(), 36, 2), (tree(), 2, 28)],
        key=lambda t: t[1] + t[2]))
    hx, hy = on_ground(15, 24)
    bx, by = on_ground(36, 9)
    bug = beetle().turned()
    # the sword points along the ground, to the lower right
    sword = (f'<g class="sword"><path d="M0 0L18 -8L118 -70L142 -76L132 -54L30 12L12 18Z" fill="#fff" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
             f'<path d="M12 18L30 12L132 -54L142 -76Z" fill="#7fe9ff"/><path d="M4 -18L32 24" stroke="{INK}" stroke-width="18" stroke-linecap="round"/>'
             f'<path d="M4 -18L32 24" stroke="{TRIM}" stroke-width="9" stroke-linecap="round"/></g>')
    bits = "".join(f'<g class="bit" style="--x:{x}px;--y:{y}px"><rect x="{bx - 40}" y="{by + 10}" width="{s}" height="{s}" fill="{c}" stroke="{INK}" stroke-width="4"/></g>'
                   for x, y, s, c in ((-150, -120, 24, "#7a3cff"), (-70, -190, 18, TRIM), (40, -200, 26, "#7a3cff"), (140, -150, 20, COAT),
                                      (180, -40, 24, "#4a3a80"), (-190, -20, 18, TRIM), (90, 60, 20, "#7a3cff"), (-90, 70, 22, MINT)))
    # What happens in the eight seconds of a fight, in percent
    css = f"""
.idle{{animation:idle 1s ease-in-out infinite alternate}}@keyframes idle{{to{{transform:translateY(-7px)}}}}
.hero{{animation:hero 8s infinite}}@keyframes hero{{0%,16%{{transform:none}}20%{{transform:translate(118px,-46px)}}24%,31%{{transform:none}}35%{{transform:translate(118px,-46px)}}39%,46%{{transform:none}}49%{{transform:translate(50px,-150px)}}52%{{transform:translate(128px,-46px)}}58%,72%{{transform:none}}75%{{transform:translateY(-46px)}}78%{{transform:none}}81%{{transform:translateY(-46px)}}84%,100%{{transform:none}}}}
.sword{{transform-origin:0% 100%;animation:sword 8s infinite}}@keyframes sword{{0%,15%{{transform:rotate(-46deg)}}18%{{transform:rotate(-80deg)}}21%{{transform:rotate(38deg)}}26%,30%{{transform:rotate(-46deg)}}33%{{transform:rotate(-80deg)}}36%{{transform:rotate(38deg)}}41%,45%{{transform:rotate(-46deg)}}49%{{transform:rotate(-110deg)}}53%{{transform:rotate(46deg)}}60%,100%{{transform:rotate(-46deg)}}}}
.boss{{animation:boss 8s infinite}}@keyframes boss{{0%,20%{{transform:none;opacity:1}}21%{{transform:translate(18px,-8px)}}23%{{transform:translate(-8px,3px)}}25%,35%{{transform:none}}36%{{transform:translate(18px,-8px)}}38%{{transform:translate(-8px,3px)}}40%,52%{{transform:none}}53%{{transform:translate(24px,-12px);opacity:1}}55%,88%{{transform:translate(24px,-12px);opacity:0}}88.1%{{transform:translateY(-420px);opacity:1}}93%{{transform:none;opacity:1}}94.5%{{transform:translateY(-22px)}}96%,100%{{transform:none;opacity:1}}}}
.flash{{opacity:0;animation:flash 8s infinite}}@keyframes flash{{0%,20%,23.5%,35%,38.5%,52%,56%,100%{{opacity:0}}20.5%,22.5%,35.5%,37.5%,52.5%,55%{{opacity:.92}}}}
.hp{{transform-origin:0 0;animation:hp 8s infinite}}@keyframes hp{{0%,20.5%{{transform:none}}22%,35.5%{{transform:scaleX(.66)}}37%,52.5%{{transform:scaleX(.33)}}54%,90%{{transform:scaleX(0)}}95%,100%{{transform:none}}}}
.hit{{opacity:0;animation:hit 8s infinite}}@keyframes hit{{0%{{opacity:0;transform:translateY(30px)}}1%{{opacity:1}}8%{{opacity:1;transform:translateY(-40px)}}10%,100%{{opacity:0;transform:translateY(-46px)}}}}
.bit{{opacity:0;animation:bit 8s infinite}}@keyframes bit{{0%,53.5%{{opacity:0;transform:none}}54%{{opacity:1;transform:none}}61%{{opacity:1;transform:translate(var(--x),var(--y)) rotate(160deg)}}66%,100%{{opacity:0;transform:translate(var(--x),calc(var(--y) + 170px)) rotate(300deg)}}}}
.won{{transform-origin:50% 50%;opacity:0;animation:won 8s infinite}}@keyframes won{{0%,55%{{opacity:0;transform:scale(.2) rotate(-14deg)}}59%{{opacity:1;transform:scale(1.18) rotate(-5deg)}}62%,83%{{opacity:1;transform:scale(1) rotate(-5deg)}}87%,100%{{opacity:0;transform:scale(.7) rotate(-5deg)}}}}
.drift{{animation:drift 26s ease-in-out infinite alternate}}@keyframes drift{{to{{transform:translateX(90px)}}}}
.next{{animation:idle .5s steps(2) infinite alternate}}
"""
    hits = "".join(f'<g class="hit" style="animation-delay:{t}s">{title(bx + dx, by - 110, n, 58, TRIM, "middle")}</g>'
                   for t, dx, n in ((1.65, -50, "FIX"), (2.85, 40, "TEST"), (4.2, -10, "MERGE")))
    shadow = lambda x, y, w: f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="{w * .48:.0f}" fill="{INK}" opacity=".28"/>'
    bar = 336
    alt = (f"A voxel game. Md Abu Sayum Anik, level {level}, fights a giant bug. {level} bugs defeated in {worlds} worlds, "
           f"{open_count} fights in progress. Software engineer in Dhaka.")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800" role="img" aria-label="{escape(alt)}">
<style>{STYLE}{css}{STILL}</style>
<defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#38c6ff"/><stop offset=".62" stop-color="#a5f0ff"/><stop offset="1" stop-color="#fff3b8"/></linearGradient><clipPath id="c"><rect width="1200" height="800" rx="26"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="1200" height="800" fill="url(#sky)"/><circle cx="905" cy="330" r="150" fill="#fff6c9"/>
<g class="drift">{cloud().svg(7, 90, 250, 0)}{cloud().svg(5, 1010, 215, 0)}</g><g class="drift" style="animation-duration:19s">{cloud().svg(9, 1090, 560, 0)}{cloud().svg(8, 60, 640, 0)}</g>
{ground.svg(a, gx, gy, 6)}{decor}
<g class="boss">{shadow(bx, by + 58, 130)}<g class="idle">{bug.svg(a, bx, by, 6)}<g class="flash">{bug.svg(a, bx, by, 0, "#fff")}</g></g></g>
<g class="hero">{shadow(hx, hy + 40, 58)}<g class="idle" style="animation-duration:.7s">{hero().svg(a, hx, hy, 6)}<g transform="translate({hx + 26} {hy - 26})">{sword}</g></g></g>
{bits}{hits}
{title(34, 92, "MD ABU SAYUM ANIK", 72)}
{panel(36, 122, 172, 58, TRIM)}<text x="122" y="163" font-size="38" text-anchor="middle" fill="{INK}">LEVEL {level}</text>
{panel(228, 122, 262, 58)}<text class="b" x="359" y="160" font-size="25" text-anchor="middle" fill="{INK}">{level} bugs defeated</text>
{panel(510, 122, 280, 58)}<text class="b" x="650" y="160" font-size="25" text-anchor="middle" fill="{INK}">{open_count} fights going on</text>
{title(1166, 74, "WILD BUG", 42, "#fff", "end")}
{panel(1166 - bar, 92, bar, 32, "#4a3a80", 12)}<rect class="hp" x="{1166 - bar + 4}" y="96" width="{bar - 8}" height="24" rx="8" fill="{COAT}"/>
<g class="won">{title(830, 385, "MERGED!", 124, MINT, "middle")}</g>
{panel(36, 668, 1128, 98)}<text class="b" x="66" y="711" font-size="29" fill="{INK}">Software engineer in Dhaka. I build full-stack and mobile apps,</text><text class="b" x="66" y="747" font-size="29" fill="{INK}">and hunt bugs in open source.</text><path class="next" d="M1112 728h28l-14 18z" fill="{COAT}"/>
</g></svg>'''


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
            parts.append(tower().svg(a, *at(9, 1), 4))
        shown = min(n, 9)
        # gems stand in rows of three, the front ones drawn last
        spots = sorted([(5 + (k % 3) * 5, 13 - (k // 3) * 5) for k in range(shown)], key=sum)
        parts += [f'<g class="gem" style="animation-delay:-{k * .23:.2f}s">{gem().svg(a, *at(u - 1, v - 1), 4)}</g>' for k, (u, v) in enumerate(spots)]
        if i == 0:
            parts.append(f'<g class="gem" style="animation-duration:.8s">{hero().svg(3.4, *at(16, 6), 3)}</g>')
        label = max(150, 34 + 15.5 * len(project["name"]) + 62)
        parts.append(panel(round(x - label / 2), y + 146, round(label), 46, "#fff", 14, 4)
                     + f'<text x="{x - label / 2 + 16:.0f}" y="{y + 178}" font-size="27" fill="{INK}">{escape(project["name"])}</text>'
                     + f'<text x="{x + label / 2 - 16:.0f}" y="{y + 178}" font-size="27" text-anchor="end" fill="#0fa878">x{n}</text>')
        out.append(f'<g class="float" style="animation-delay:-{i * .7:.1f}s">{"".join(parts)}</g>')
    waves = "".join(f'<path d="M{(i * 211) % 1180} {150 + (i * 97) % (height - 170)}h34m10 9h22" stroke="#7ff0f0" stroke-width="7" stroke-linecap="round"/>' for i in range(26))
    alt = f"World map with an island for each of the {len(found)} open source projects and a gem for each of the {merged_count} merged pull requests"
    css = ".float{animation:f 3s ease-in-out infinite alternate}@keyframes f{to{transform:translateY(-10px)}}.gem{animation:g 1.1s ease-in-out infinite alternate}@keyframes g{to{transform:translateY(-6px)}}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" role="img" aria-label="{escape(alt)}">
<style>{STYLE}{css}{STILL}</style><defs><clipPath id="c"><rect width="1200" height="{height}" rx="26"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="1200" height="{height}" fill="#19c3d6"/>{waves}
{title(34, 92, "WORLD MAP", 72)}<text class="b" x="1166" y="84" font-size="25" text-anchor="end" fill="{INK}">1 island = 1 open source project, 1 gem = 1 merged pull request</text>
{"".join(out)}</g></svg>'''


def trophies():
    won = (("#ffd23f", "1st place", "Beyond The Galaxy", "AOOP showcase, 50+ teams"), ("#dfe6f5", "1st runner-up", "GenoNexus", "UIU Software Engineering"),
           ("#dfe6f5", "1st runner-up", "Brainwave", "Microcontroller Hackathon"), ("#ff9d5c", "Scholarship", "Academic merit", "United International University"))
    out = []
    for i, (metal, place, name, where) in enumerate(won):
        x = 34 + i * 287
        out.append(f'{panel(x, 130, 271, 330, "#fff")}<rect x="{x + 14}" y="144" width="243" height="170" rx="10" fill="#ffe9a8"/>'
                   f'{cup(metal).svg(8, x + 135, 246, 5)}<text x="{x + 135}" y="356" font-size="31" text-anchor="middle" fill="{COAT}">{place}</text>'
                   f'<text x="{x + 135}" y="392" font-size="27" text-anchor="middle" fill="{INK}">{name}</text>'
                   f'<text class="b" x="{x + 135}" y="425" font-size="17" text-anchor="middle" fill="#4a3a80">{where}</text>')
    alt = "Achievements: " + "; ".join(f"{p}, {n}, {w}" for _, p, n, w in won)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 500" role="img" aria-label="{escape(alt)}">
<style>{STYLE}</style><rect width="1200" height="500" rx="26" fill="{TRIM}"/>{title(34, 92, "ACHIEVEMENTS", 72)}{"".join(out)}</svg>'''


def table(found):
    def clean(text):
        return escape(re.sub(r"^[^\w\[(]+", "", text), quote=False).replace("|", "\\|")
    rows = ["| World | Bugs defeated | Latest |", "| :-- | :-- | :-- |"]
    for p in found:
        repo, pr = p["repo"], p["prs"][0]
        query = f"https://github.com/{repo}/pulls?q=is%3Apr+author%3A{USER}+is%3Amerged"
        rows.append(f"| [**{p['name']}**](https://github.com/{repo}) | [{len(p['prs'])}]({query}) | [{clean(pr['title'])}]({pr['url']}) |")
    return "\n".join(rows)


if __name__ == "__main__":
    merged_count, merged = search("merged")
    open_count, _ = search("open")
    found = projects(merged)
    if not found:
        sys.exit("No merged pull requests found")
    path = ROOT / "README.md"
    section = re.compile("(<!-- merged -->\n).*?(\n<!-- /merged -->)", re.S)
    readme = path.read_text()
    if not section.search(readme):
        sys.exit("README.md has no merged section")
    path.write_text(section.sub(lambda m: m[1] + table(found) + m[2], readme))
    for name, svg in (("fight", fight(merged_count, open_count, len(found))), ("world", world(found, merged_count)), ("trophies", trophies())):
        (ROOT / "assets" / f"{name}.svg").write_text(svg)
        print(name, len(svg) // 1024, "KB")
    print(merged_count, "merged,", open_count, "open,", len(found), "projects")
