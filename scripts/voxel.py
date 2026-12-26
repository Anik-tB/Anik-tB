"""Small voxel models, drawn as SVG.

A model is a set of coloured cubes seen from one corner. In that view every
visible face is two triangles of one regular grid, so for each triangle only
the nearest cube is kept, and neighbouring triangles of one colour are joined
into a single path. That keeps the images small enough for a README.
"""

INK = "#1b1035"


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def tone(h, k):
    """Lighter for k above 0, towards ink for k below 0"""
    goal = (255, 255, 255) if k > 0 else rgb(INK)
    return "#%02x%02x%02x" % tuple(round(c + (g - c) * abs(k)) for c, g in zip(rgb(h), goal))


def blend(a, b, t):
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def outline(triangles):
    """The edge loops around triangles, each three points in the same direction"""
    edges = set()
    for tri in triangles:
        for a, b in zip(tri, tri[1:] + tri[:1]):
            if (b, a) in edges:
                edges.remove((b, a))
            else:
                edges.add((a, b))
    after = {}
    for a, b in edges:
        after.setdefault(a, []).append(b)
    loops = []
    while after:
        start = at = next(iter(after))
        loop = []
        while True:
            loop.append(at)
            nexts = after[at]
            to = nexts.pop()
            if not nexts:
                del after[at]
            at = to
            if at == start:
                break
        # leave out the points inside straight lines
        loops.append([p for q, p, n in zip(loop[-1:] + loop[:-1], loop, loop[1:] + loop[:1])
                      if (p[0] - q[0]) * (n[1] - p[1]) != (p[1] - q[1]) * (n[0] - p[0])])
    return loops


class Model:
    def __init__(self):
        self.cubes = {}

    def box(self, x, y, z, w, d, h, colour):
        for i in range(x, x + w):
            for j in range(y, y + d):
                for k in range(z, z + h):
                    self.cubes[i, j, k] = colour
        return self

    def ball(self, cx, cy, cz, rx, ry, rz, colour, keep=lambda x, y, z: True):
        for i in range(int(cx - rx) - 1, int(cx + rx) + 2):
            for j in range(int(cy - ry) - 1, int(cy + ry) + 2):
                for k in range(int(cz - rz) - 1, int(cz + rz) + 2):
                    if (((i + .5 - cx) / rx) ** 2 + ((j + .5 - cy) / ry) ** 2 + ((k + .5 - cz) / rz) ** 2 <= 1
                            and keep(i, j, k)):
                        self.cubes[i, j, k] = colour(i, j, k) if callable(colour) else colour
        return self

    def add(self, other, dx=0, dy=0, dz=0):
        for (x, y, z), c in other.cubes.items():
            self.cubes[x + dx, y + dy, z + dz] = c
        return self

    def turned(self):
        """The model facing the other visible side"""
        out = Model()
        out.cubes = {(y, x, z): c for (x, y, z), c in self.cubes.items()}
        return out

    def svg(self, a, ox=0, oy=0, line=5, flat=None, tint=None):
        """The model with cubes a wide, its point 0, 0, 0 at ox, oy. A tint is a
        colour and how much of it to mix in, for the night and for things far away."""
        near = {}
        for (x, y, z), colour in self.cubes.items():
            depth = x + y + z

            def p(i, j, k):
                return (x + i - y - j, x + i + y + j - 2 * (z + k))
            for side, blocked, tris in (
                (0.0, (x, y, z + 1), ((p(0, 0, 1), p(1, 0, 1), p(1, 1, 1)), (p(0, 0, 1), p(1, 1, 1), p(0, 1, 1)))),
                (-0.13, (x, y + 1, z), ((p(0, 1, 0), p(0, 1, 1), p(1, 1, 1)), (p(0, 1, 0), p(1, 1, 1), p(1, 1, 0)))),
                (-0.3, (x + 1, y, z), ((p(1, 0, 0), p(1, 1, 0), p(1, 1, 1)), (p(1, 0, 0), p(1, 1, 1), p(1, 0, 1)))),
            ):
                if blocked in self.cubes:
                    continue
                for tri in tris:
                    key = tuple(sorted(tri))
                    if key not in near or near[key][0] < depth:
                        (ax, ay), (bx, by), (cx, cy) = tri
                        turn = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                        near[key] = depth, tone(colour, side) if side else colour, tri if turn > 0 else tri[::-1]

        def path(tris):
            return "".join("M" + "L".join(f"{ox + u * a:g},{oy + v * a / 2:g}" for u, v in loop) + "Z"
                           for loop in outline(tris))
        shape = path([t for _, _, t in near.values()])
        if flat:
            return f'<path d="{shape}" fill="{flat}"/>'
        by_colour = {}
        for _, colour, tri in near.values():
            by_colour.setdefault(blend(colour, *tint) if tint else colour, []).append(tri)
        ink = blend(INK, *tint) if tint else INK
        edge = f'<path d="{shape}" fill="{ink}" stroke="{ink}" stroke-width="{line * 2}" stroke-linejoin="round"/>' if line else ""
        return edge + "".join(f'<path d="{path(t)}" fill="{c}" stroke="{c}" stroke-width=".6"/>' for c, t in by_colour.items())


# Models

SKIN, HAIR, COAT, TRIM, DARK, MINT = "#ffcf9f", "#f7f4ff", "#ff5a4f", "#ffd23f", "#33265c", "#2ce5a7"


def hero():
    """A hunter in a red coat, facing right"""
    m = Model()
    m.box(3, 2, 0, 3, 3, 2, "#4a3a80").box(3, 7, 0, 3, 3, 2, "#4a3a80")  # boots
    m.box(3, 2, 2, 3, 3, 3, DARK).box(3, 7, 2, 3, 3, 3, DARK)
    m.box(2, 2, 5, 5, 8, 7, COAT).box(2, 2, 5, 5, 8, 1, TRIM).box(6, 5, 6, 1, 2, 6, HAIR)
    m.box(3, 0, 6, 3, 2, 5, COAT).box(3, 0, 5, 3, 2, 1, SKIN)
    m.box(3, 10, 6, 3, 2, 5, COAT).box(3, 10, 5, 3, 2, 1, SKIN)
    m.box(1, 3, 6, 1, 6, 5, MINT)  # backpack
    m.box(1, 1, 12, 8, 10, 8, SKIN)
    m.box(1, 1, 18, 8, 10, 3, HAIR).box(1, 1, 13, 3, 10, 6, HAIR).box(2, 2, 21, 6, 8, 1, HAIR).box(3, 5, 22, 4, 3, 1, HAIR)
    m.box(8, 1, 17, 1, 2, 1, HAIR).box(8, 5, 17, 1, 2, 1, HAIR).box(8, 9, 17, 1, 2, 1, HAIR)
    m.box(8, 3, 14, 1, 1, 2, INK).box(8, 8, 14, 1, 1, 2, INK)
    m.box(4, 11, 14, 3, 1, 4, MINT).box(4, 0, 14, 3, 1, 4, MINT)  # headphones
    return m


def beetle(shell="#7a3cff", spot="#ffd23f", kind=None):
    """A big bug, facing right. Turn it to make it face the hero."""
    m = Model()
    for i, x in enumerate((6, 12, 18)):
        for y, out in ((1, -1), (18, 1)):
            m.box(x, y, 2, 2, 2, 5, INK).box(x, y + out * 2, 0, 2, 2, 4, "#4a3a80")

    def colour(x, y, z):
        if y in (9, 10):
            return INK
        for cx, cy, r in ((7, 5, 5), (7, 14, 5), (14, 5, 6), (14, 14, 6)):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r:
                return spot
        return shell
    m.ball(11, 10, 5, 11, 9.4, 11, colour, lambda x, y, z: z >= 4)
    m.box(3, 3, 3, 17, 14, 2, "#4a3a80")
    m.ball(22, 10, 7, 5.4, 6.6, 6, "#4a3a80", lambda x, y, z: z >= 2)
    m.box(26, 5, 7, 2, 3, 4, "#ffffff").box(26, 12, 7, 2, 3, 4, "#ffffff")
    m.box(28, 6, 7, 1, 2, 2, COAT).box(28, 12, 7, 1, 2, 2, COAT)
    m.box(27, 7, 3, 3, 2, 2, HAIR).box(27, 11, 3, 3, 2, 2, HAIR)
    for y in (6, 13):
        m.box(24, y, 12, 1, 1, 4, INK).box(25, y, 15, 3, 1, 1, INK).box(27, y, 15, 2, 1, 2, COAT)
    if kind == "horn":
        m.box(24, 9, 11, 3, 3, 4, HAIR).box(26, 9, 14, 3, 3, 3, HAIR).box(28, 10, 16, 2, 1, 4, HAIR)
    if kind == "spikes":
        for x, z in ((3, 14), (8, 16), (13, 16), (18, 13)):
            m.box(x, 8, z - 1, 3, 4, 2, HAIR).box(x + 1, 9, z + 1, 1, 2, 3, HAIR)
    return m


def island(w, d, top, side, rock="#6b4a8c", depth=9, patch=None):
    """A floating piece of ground whose top is at height 0"""
    m = Model()
    for z in range(1, depth + 1):
        s = 0 if z < 3 else (z - 2) * 0.42 + ((x * 3 + y * 5) % 4) * 0.3
        for x in range(w):
            for y in range(d):
                ex, ey = min(x, w - 1 - x) - s, min(y, d - 1 - y) - s
                if ex < 0 or ey < 0 or ex + ey < 2:
                    continue
                c = top if z == 1 else side if z == 2 or z == 3 and (x * 5 + y * 3) % 4 else rock
                if z == 1 and patch and ((x // 2) * 73 ^ (y // 2) * 151) % 7 == 0:
                    c = patch
                m.cubes[x, y, -z] = c
    return m


def tree(leaf="#2fbf71", trunk="#8a5a3c"):
    m = Model().box(2, 2, 0, 2, 2, 4, trunk)
    m.box(0, 0, 4, 6, 6, 3, leaf).box(1, 1, 7, 4, 4, 2, tone(leaf, 0.15)).box(2, 2, 9, 2, 2, 2, tone(leaf, 0.3))
    return m


def cactus():
    m = Model().box(2, 2, 0, 2, 2, 9, "#2fae66")
    return m.box(2, 4, 4, 2, 2, 2, "#2fae66").box(2, 5, 6, 2, 1, 2, "#2fae66").box(2, 2, 9, 1, 1, 1, COAT)


def rocks(colour="#a9a0c8"):
    return Model().box(0, 0, 0, 4, 4, 3, colour).box(1, 1, 3, 2, 2, 1, tone(colour, 0.2)).box(4, 1, 0, 2, 3, 2, colour)


def tower(wall="#f7f4ff", roof=COAT):
    m = Model().box(0, 0, 0, 5, 5, 9, wall).box(5, 2, 0, 1, 1, 3, INK).box(1, 5, 4, 1, 1, 2, INK).box(3, 5, 4, 1, 1, 2, INK)
    for i in range(3):
        m.box(-1 + i, -1 + i, 9 + i * 2, 7 - 2 * i, 7 - 2 * i, 2, roof)
    return m


def cup(metal):
    """A trophy"""
    m = Model().box(1, 1, 0, 9, 9, 2, "#4a3a80").box(3, 3, 2, 5, 5, 1, metal).box(4, 4, 3, 3, 3, 3, metal)
    for z, r in ((6, 2), (7, 3), (8, 4), (9, 4), (10, 4), (11, 4), (12, 4), (13, 4)):
        for x in range(-r, r + 1):
            for y in range(-r, r + 1):
                if abs(x) + abs(y) < 2 * r and not (z == 13 and max(abs(x), abs(y)) < r):
                    m.cubes[5 + x, 5 + y, z] = tone(metal, -0.35) if z == 12 and max(abs(x), abs(y)) < r else metal
    # the handles, to the left and right as seen on the screen
    for s in (1, -1):
        for out, z in ((4, 12), (5, 12), (6, 12), (6, 11), (6, 10), (6, 9), (5, 8), (4, 8)):
            m.cubes[5 + s * out, 5 - s * out, z] = metal
    return m


def cloud():
    m = Model().box(0, 2, 0, 16, 6, 3, "#ffffff").box(3, 1, 0, 9, 8, 3, "#ffffff").box(4, 3, 3, 7, 4, 2, "#ffffff")
    return m


def ship():
    m = Model().box(1, 1, 0, 12, 5, 2, "#8a5a3c").box(0, 0, 2, 15, 7, 2, "#b87842").box(2, 1, 3, 11, 5, 1, "#e0a868")
    m.box(7, 3, 4, 1, 1, 13, "#6b4630").box(8, 0, 7, 1, 7, 8, "#ffffff").box(8, 2, 9, 1, 3, 3, COAT)
    return m.box(5, 3, 16, 2, 1, 2, TRIM)
