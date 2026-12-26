"""A low-poly morpho butterfly in 3D, projected into an animated SVG group.

GitHub shows README images without running scripts, so the 3D is worked out
here: every polygon is projected for every frame and the positions are played
back with SMIL.
"""

from math import cos, pi, radians, sin, sqrt

FORE_ROOT, HIND_ROOT = (0.03, 0.2), (0.03, 0.0)
# Outlines of a right wing, x away from the body and y towards the head
FORE = [(0.05, 0.33), (0.5, 0.74), (1.0, 1.02), (1.42, 1.14), (1.55, 1.0), (1.44, 0.66),
        (1.3, 0.34), (1.16, 0.08), (0.8, -0.02), (0.05, 0.02)]
HIND = [(0.05, 0.12), (0.6, 0.12), (1.04, 0.04), (1.2, -0.22), (1.16, -0.54), (0.96, -0.84),
        (0.66, -1.02), (0.4, -0.98), (0.18, -0.6), (0.05, -0.18)]


def smooth(points, n):
    """n + 1 points along the Catmull-Rom curve through the points"""
    out = []
    for i in range(n + 1):
        u = i / n * (len(points) - 1)
        k = min(int(u), len(points) - 2)
        t = u - k
        p = [points[max(0, min(len(points) - 1, k + d))] for d in (-1, 0, 1, 2)]
        out.append(tuple(
            0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            for a, b, c, d in zip(*p)))
    return out


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def hexa(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)


DEEP, BLUE, CYAN, PALE = map(rgb, ("#1420a8", "#1a56f5", "#33b6ff", "#c4f3ff"))
EDGE, EDGE_LIT, UNDER, UNDER_LIT, SPOT = map(rgb, ("#1c1526", "#4a3d66", "#33241f", "#8a6a50", "#f3f6ff"))


def unit(v):
    n = sqrt(sum(c * c for c in v)) or 1
    return tuple(c / n for c in v)


def normal(p):
    a, b, c = p[0], p[1], p[2]
    if len(p) > 3 and sum((x - y) ** 2 for x, y in zip(a, b)) < 1e-6:
        b, c = p[2], p[3]
    u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    return unit((u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]))


class Pose:
    """Where the butterfly is in one frame of the loop, at the time t from 0 to 1"""

    def __init__(self, t, heading, tilt, flaps=3):
        # Quick wing beats for the first part of the loop, then a slow glide
        beat = 0.62
        if t < beat:
            wave = 0.5 - 0.5 * cos(2 * pi * flaps * t / beat)
            self.angles = [radians(8 + 66 * wave)] * 2
            lag = max(0, t - 0.018)
            self.angles[1] = radians(8 + 62 * (0.5 - 0.5 * cos(2 * pi * flaps * lag / beat)))
        else:
            g = (t - beat) / (1 - beat)
            self.angles = [radians(8 + 13 * sin(pi * g) ** 2)] * 2
        self.lift = sin(2 * pi * t) * 0.07
        self.heading = radians(heading + 7 * sin(2 * pi * t))
        self.tilt = radians(tilt + 6 * sin(2 * pi * t + 1))
        self.roll = radians(9 * sin(2 * pi * t + 0.4))

    def place(self, p):
        x, y, z = p
        x, z = x * cos(self.roll) + z * sin(self.roll), -x * sin(self.roll) + z * cos(self.roll)
        x, y = x * cos(self.heading) - y * sin(self.heading), x * sin(self.heading) + y * cos(self.heading)
        y, z = y * cos(self.tilt) + z * sin(self.tilt), -y * sin(self.tilt) + z * cos(self.tilt)
        return x, y + self.lift, z

    def wing(self, x, y, side, hind):
        a = self.angles[hind]
        droop = 0.07 * x * x
        px, pz = x * cos(a) + droop * sin(a), x * sin(a) - droop * cos(a) + (-0.02 if hind else 0.02)
        return self.place((side * px, y, pz))


LIGHT = unit((-0.35, 0.75, 0.75))


def shade(points, kind, t, side, spot, grain):
    """The colour of a face of a wing. The blue of a morpho comes from the
    angle it is seen at, so a band of light crosses the wings as they turn."""
    n = normal(points)
    if side < 0:
        n = tuple(-c for c in n)
    lit = sum(a * b for a, b in zip(n, LIGHT))
    if n[2] < 0:
        return hexa(mix(UNDER, UNDER_LIT, 0.25 + 0.75 * -lit * (0.6 + 0.4 * t)))
    if kind == "edge":
        return hexa(mix(EDGE, EDGE_LIT, lit * 0.8 + grain * 0.5))
    where = spot[0] * 0.75 + spot[1] * 0.35
    sheen = 2.718 ** -(((where - (lit * 2.2 - 0.95)) / 0.34) ** 2)
    c = mix(DEEP, BLUE, 0.45 + lit * 0.45 + grain - t * 0.3)
    c = mix(c, CYAN, sheen * 0.9 + grain * 0.6)
    return hexa(mix(c, PALE, sheen * 1.5 - 0.95 + grain))


def faces(rays, rings):
    """The faces of a pair of wings: side, hind, corners in the wing, kind, distance from the body"""
    ts = {4: (0.0, 0.42, 0.7, 0.87, 1.0), 3: (0.0, 0.5, 0.84, 1.0)}[rings]
    out = []
    for hind, (root, outline, n) in enumerate(((FORE_ROOT, FORE, rays), (HIND_ROOT, HIND, rays))):
        edge = smooth(outline, n)
        at = lambda i, t: (root[0] + (edge[i][0] - root[0]) * t, root[1] + (edge[i][1] - root[1]) * t)
        for i in range(n):
            for a, b in zip(ts, ts[1:]):
                kind = "edge" if b == 1 or (not hind and i >= n * 0.3 and i < n * 0.52 and b > 0.8) else "blue"
                corners = [at(i, b), at(i + 1, b), at(i + 1, a)] + ([at(i, a)] if a else [])
                out.append((hind, corners, kind, (a + b) / 2))
            if rings == 4 and (n * 0.4 <= i <= n * 0.78 if not hind else n * 0.3 <= i <= n * 0.8):
                mid = [(edge[i][k] + edge[i + 1][k]) / 2 for k in (0, 1)]
                cx, cy = (root[k] + (mid[k] - root[k]) * 0.94 for k in (0, 1))
                r = 0.026
                out.append((hind, [(cx + r, cy), (cx, cy + r), (cx - r, cy), (cx, cy - r)], "spot", 1))
    return out


def track(name, values, seconds):
    if len(set(values)) == 1:
        return ""
    return f'<animate attributeName="{name}" dur="{seconds}s" repeatCount="indefinite" values="{";".join(values)}"/>'


def butterfly(cx, cy, scale, *, frames=36, seconds=7, rays=8, rings=4, heading=28, tilt=-38, still=0.8, delay=0.0):
    """SVG for a flying butterfly, with a still one for people who prefer no motion"""
    poses = [Pose(i / frames, heading, tilt) for i in range(frames)] + [Pose(0, heading, tilt)]
    rest = Pose(still, heading, tilt)

    def flat(p):
        k = scale * 6 / (6 - p[2])
        return f"{cx + p[0] * k:.1f},{cy - p[1] * k:.1f}".replace(".0,", ",").removesuffix(".0")

    shapes = []

    def add(points_in, colour_in, depth, extra=""):
        pts = [" ".join(flat(p) for p in points_in(pose)) for pose in poses]
        cols = [colour_in(pose) for pose in poses]
        shapes.append((depth, pts, cols, " ".join(flat(p) for p in points_in(rest)), colour_in(rest), extra))

    mesh = faces(rays, rings)
    for side in (-1, 1):
        for order, (hind, corners, kind, t) in enumerate(mesh):
            spot = [sum(c[k] for c in corners) / len(corners) for k in (0, 1)]
            grain = ((order * 37 + hind * 11) % 17 / 17 - 0.5) * 0.34

            def points_in(pose, side=side, hind=hind, corners=corners):
                return [pose.wing(x, y, side, hind) for x, y in corners]

            def colour_in(pose, side=side, kind=kind, t=t, points_in=points_in, spot=spot, grain=grain):
                if kind == "spot":
                    n = normal(points_in(pose))
                    # corners of spots go the other way round
                    return hexa(SPOT if n[2] * side > 0 else UNDER_LIT)
                return shade(points_in(pose), kind, t, -side, spot, grain)
            depth = (0 if side * sin(radians(heading)) < 0 else 2, 0 if hind else 1, order)
            add(points_in, colour_in, depth)

    # The body is a tapered tube, seen from above, and two feelers
    tube = [(0.62, 0.015), (0.56, 0.055), (0.46, 0.06), (0.4, 0.045), (0.3, 0.085), (0.1, 0.09), (-0.02, 0.055),
            (-0.3, 0.06), (-0.62, 0.035), (-0.72, 0.01)]
    for grow, colour, up in ((1, "#15101c", 0.05), (0.42, "#5a4d70", 0.1)):
        def body(pose, grow=grow, up=up):
            return ([pose.place((w * grow, y, up)) for y, w in tube]
                    + [pose.place((-w * grow, y, up)) for y, w in reversed(tube)])
        add(body, lambda _, colour=colour: colour, (1, grow < 1, 0))
    for side in (-1, 1):
        def feeler(pose, side=side):
            line = [(side * (0.02 + 0.3 * u ** 1.4), 0.58 + 0.52 * u, 0.05 + 0.22 * u) for u in (0, 0.25, 0.5, 0.75, 1)]
            return [pose.place(p) for p in line]
        add(feeler, lambda _: "#6d5f86", (1, 0, -1), "line")

    shapes.sort(key=lambda s: s[0])
    moving, resting = [], []
    for _, pts, cols, rest_pts, rest_col, extra in shapes:
        tag = "polyline" if extra else "polygon"
        cls = ' class="feeler"' if extra else ""
        moving.append(f'<{tag}{cls} points="{pts[0]}" color="{cols[0]}">{track("points", pts, seconds)}'
                      f'{track("color", cols, seconds)}</{tag}>')
        resting.append(f'<{tag}{cls} points="{rest_pts}" color="{rest_col}"/>')
    return f'<g class="fly moving">{"".join(moving)}</g><g class="fly resting">{"".join(resting)}</g>'


CSS = (".fly{fill:currentColor;stroke:currentColor;stroke-width:.7;stroke-linejoin:round}"
       ".fly .feeler{fill:none;stroke-width:2.4;stroke-linecap:round}"
       ".resting{display:none}"
       "@media(prefers-reduced-motion:reduce){.moving{display:none}.resting{display:inline}}")
