"""Draw the pull requests merged into other people's projects as a 3D city.

Every tower is a project and every floor of it a merged pull request. Writes
assets/upstream-dark.svg and assets/upstream-light.svg, and the list and the 3D
model in README.md. All numbers come from the GitHub API. If a request fails,
the script exits with an error and leaves the files as they were.
"""

import json
import os
import re
import sys
import urllib.request
from collections import defaultdict
from html import escape
from math import cos, radians, sin
from pathlib import Path

from generate_hero import FONTS
from morpho import CSS, butterfly, hexa, mix, rgb

USER = os.environ.get("PROFILE_USER", "Anik-tB")
ROOT = Path(__file__).resolve().parent.parent
# Names to show for repositories whose own name says little
NAMES = {"radix-ui/primitives": "Radix UI", "react-hook-form/react-hook-form": "React Hook Form",
         "usememos/memos": "Memos", "google/go-github": "go-github"}
MOST_TOWERS = 14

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
            headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-city"},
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


# The city

YAW, PITCH = radians(-17), radians(27)
FLOOR, GAP, HALF, BASE = 0.44, 0.07, 0.56, 0.12


def layout(towers):
    """Towers with their x and y, in two rows, the tallest in the middle of the back one"""
    back = towers[:(len(towers) + 1) // 2]
    front = towers[len(back):]

    def spread(row):
        line = []
        for i, tower in enumerate(row):
            line.insert(0 if i % 2 else len(line), tower)
        return line
    step = 2.3
    out = []
    for y, row, shift in ((1.15, spread(back), 0), (-1.15, spread(front), 0.35)):
        out += [(t, (i - (len(row) - 1) / 2) * step + shift, y) for i, t in enumerate(row)]
    return out


def project(x, y, z):
    u, v = x * cos(YAW) - y * sin(YAW), x * sin(YAW) + y * cos(YAW)
    return u, v * sin(PITCH) + z * cos(PITCH)


def boxes(placed):
    """The slabs of the city, from the back to the front: x, y, bottom, top, half width"""
    order = sorted(placed, key=lambda p: -(p[1] * sin(YAW) + p[2] * cos(YAW)))
    for tower, x, y in order:
        for i in range(len(tower["prs"])):
            z = BASE + i * (FLOOR + GAP) + GAP
            yield tower, i, (x, y, z, z + FLOOR, HALF)


def draw(placed, open_count, merged_count, theme):
    ink, soft, ground, ground_side, line = theme
    xs = [p[1] for p in placed]
    west, east, south, north = min(xs) - 1.35, max(xs) + 1.35, -2.3, 2.3
    top = max(len(p[0]["prs"]) for p in placed) * (FLOOR + GAP)
    corners = [project(x, y, z) for x in (west, east) for y in (south, north) for z in (0, BASE)]
    left, right = min(c[0] for c in corners), max(c[0] for c in corners)
    size = min(1160 / (right - left), 112)
    ox = 600 - (left + right) / 2 * size
    roof = max(project(p[1], p[2], BASE + len(p[0]["prs"]) * (FLOOR + GAP))[1] for p in placed)
    oy = 290 + roof * size

    def at(x, y, z):
        u, v = project(x, y, z)
        return f"{ox + u * size:.1f},{oy - v * size:.1f}"

    def box(x0, x1, y0, y1, z0, z1, colours, extra=""):
        lid = [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        front = [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]
        # the end that is seen depends on the way the city is turned
        x = x1 if YAW < 0 else x0
        end = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
        return "".join(f'<polygon points="{" ".join(at(*p) for p in face)}" fill="{c}"{extra}/>'
                       for face, c in zip((end, front, lid), colours))

    out = [box(west, east, south, north, 0, BASE, (ground_side, ground_side, ground),
               f' stroke="{line}" stroke-linejoin="round"')]
    deep, blue, cyan, pale = map(rgb, ("#1a2bc4", "#1f5cf7", "#38b9ff", "#c9f4ff"))
    for tower, i, (x, y, z0, z1, h) in boxes(placed):
        # brighter with every floor, as the light comes from above
        t = i / 5
        colours = (hexa(mix(rgb("#111a80"), deep, t)), hexa(mix(deep, blue, 0.35 + t)), hexa(mix(cyan, pale, t * 0.6)))
        out.append(f'<g>{box(x - h, x + h, y - h, y + h, z0, z1, colours)}</g>')

    font = 25 if len(placed) <= 8 else 20
    for tower, x, y in placed:
        n = len(tower["prs"])
        if y > 0:
            roof_z = BASE + n * (FLOOR + GAP)
            u = float(at(x, y, roof_z).split(",")[0])
            v = float(at(x - HALF, y + HALF, roof_z).split(",")[1]) - font - 12
        else:
            u, v = at(x, south, 0).split(",")
            u, v = float(u), float(v) + 34
        out.append(f'<text class="p" x="{u:.0f}" y="{v:.0f}">{escape(tower["name"])}'
                   f'<tspan class="m" x="{u:.0f}" dy="{font}">{n} merged</tspan></text>')

    low = max(oy - project(x, south, 0)[1] * size for x in (west, east))
    height = round(low + 74)
    count = len({t["repo"] for t, *_ in placed})
    alt = f"{merged_count} pull requests merged into {count} open source projects, drawn as a city with a floor for each"
    fly = butterfly(1085, 92, 54, frames=30, seconds=6, rays=5, rings=3, heading=40)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {height}" role="img" aria-label="{escape(alt)}">
<style>{FONTS}{CSS}.h{{font:400 66px Gloock,Georgia,serif;fill:{ink}}}.s,.m{{font:500 25px Figtree,'Segoe UI',Helvetica,Arial,sans-serif;fill:{soft}}}.p{{font:700 {font}px Figtree,'Segoe UI',Helvetica,Arial,sans-serif;fill:{ink};text-anchor:middle}}.m{{font-size:{font - 4}px}}</style>
<text class="h" x="12" y="72">{merged_count} pull requests merged</text>
<text class="s" x="16" y="116">Each tower is an open source project, each floor one merge. {open_count} more are in review.</text>
{"".join(out)}{fly}</svg>'''


THEMES = {
    "dark": ("#f2f0fa", "#a9a5bd", "#1b1a29", "#12111c", "#2e2c42"),
    "light": ("#17121f", "#565066", "#eeecf6", "#d5d1e4", "#c6c1d8"),
}


# README.md

def model(placed):
    """The city as an STL model, which GitHub shows in a viewer that can be turned"""
    xs = [p[1] for p in placed]
    solid = [(min(xs) - 1.35, max(xs) + 1.35, -2.3, 2.3, 0, BASE)]
    solid += [(x - h, x + h, y - h, y + h, z0, z1) for _, _, (x, y, z0, z1, h) in boxes(placed)]
    lines = ["solid city"]
    quads = (((0, 2, 4), (0, 3, 4), (1, 3, 4), (1, 2, 4)), ((0, 2, 5), (1, 2, 5), (1, 3, 5), (0, 3, 5)),
             ((0, 2, 4), (1, 2, 4), (1, 2, 5), (0, 2, 5)), ((1, 3, 4), (0, 3, 4), (0, 3, 5), (1, 3, 5)),
             ((0, 3, 4), (0, 2, 4), (0, 2, 5), (0, 3, 5)), ((1, 2, 4), (1, 3, 4), (1, 3, 5), (1, 2, 5)))
    normals = ("0 0 -1", "0 0 1", "0 -1 0", "0 1 0", "-1 0 0", "1 0 0")
    for b in solid:
        for quad, n in zip(quads, normals):
            p = [" ".join(f"{b[i]:.2f}".rstrip("0").rstrip(".") for i in c) for c in quad]
            for tri in ((0, 1, 2), (0, 2, 3)):
                lines += [f"facet normal {n}", "outer loop", *(f"vertex {p[i]}" for i in tri), "endloop", "endfacet"]
    return "\n".join([*lines, "endsolid city"])


def table(found):
    def clean(title):
        title = re.sub(r"^[^\w\[(]+", "", title)
        return escape(title, quote=False).replace("|", "\\|")
    rows = ["| Project | Merged | Latest |", "| :-- | :-- | :-- |"]
    for p in found:
        repo, pr = p["repo"], p["prs"][0]
        query = f"https://github.com/{repo}/pulls?q=is%3Apr+author%3A{USER}+is%3Amerged"
        rows.append(f"| [**{p['name']}**](https://github.com/{repo}) | [{len(p['prs'])}]({query}) "
                    f"| [{clean(pr['title'])}]({pr['url']}) |")
    return "\n".join(rows)


def fill(readme, name, text):
    pattern = re.compile(f"(<!-- {name} -->\n).*?(\n<!-- /{name} -->)", re.S)
    if not pattern.search(readme):
        sys.exit(f"README.md has no {name} section")
    return pattern.sub(lambda m: m[1] + text + m[2], readme)


if __name__ == "__main__":
    merged_count, merged = search("merged")
    open_count, _ = search("open")
    found = projects(merged)
    if not found:
        sys.exit("No merged pull requests found")
    placed = layout(found[:MOST_TOWERS])
    for theme, colours in THEMES.items():
        (ROOT / "assets" / f"upstream-{theme}.svg").write_text(draw(placed, open_count, merged_count, colours))
    path = ROOT / "README.md"
    readme = fill(path.read_text(), "merged", table(found))
    readme = fill(readme, "city", f"```stl\n{model(placed)}\n```")
    path.write_text(readme)
    print(merged_count, "merged,", open_count, "open,", len(found), "projects")
