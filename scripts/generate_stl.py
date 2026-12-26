"""Print the bug as an STL model. GitHub shows one in a viewer that can be turned."""

from voxel import beetle

cubes = beetle().cubes
FACES = (((0, 0, 1), 0, 1), ((0, 0, -1), 0, 1), ((0, 1, 0), 0, 2), ((0, -1, 0), 0, 2), ((1, 0, 0), 1, 2), ((-1, 0, 0), 1, 2))
print("solid bug")
for n, u, v in FACES:
    axis = 3 - u - v
    open_faces = {c for c in cubes if tuple(a + b for a, b in zip(c, n)) not in cubes}
    while open_faces:
        # grow each face to the largest rectangle, to need fewer triangles
        start = min(open_faces)
        step = lambda c, i, j: tuple(c[k] + (i if k == u else j if k == v else 0) for k in range(3))
        w = h = 1
        while step(start, w, 0) in open_faces:
            w += 1
        while all(step(start, i, h) in open_faces for i in range(w)):
            h += 1
        open_faces -= {step(start, i, j) for i in range(w) for j in range(h)}
        corners = []
        for i, j in ((0, 0), (w, 0), (w, h), (0, h)):
            p = list(step(start, i, j))
            p[axis] += n[axis] > 0
            corners.append(" ".join(map(str, p)))
        if (n[axis] > 0) == (axis == 1):
            corners.reverse()
        for tri in ((0, 1, 2), (0, 2, 3)):
            print("facet normal", *n)
            print("outer loop\n" + "\n".join(f"vertex {corners[i]}" for i in tri) + "\nendloop\nendfacet")
print("endsolid bug")
