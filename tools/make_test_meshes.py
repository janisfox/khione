"""Writes fixtures/meshes: one pyramid in each mesh format Khione reads.

    python3 tools/make_test_meshes.py

The pyramid has a 2x2 base at y = 0 and its apex at y = 2, so its bounding
box is 2 x 2 x 2 around (0, 1, 0). engine/_test_mesh.nyk checks that every
file decodes to that.
"""
import os
import struct

OUT = os.path.join(os.path.dirname(__file__), "..", "fixtures", "meshes")

APEX = (0.0, 2.0, 0.0)
BASE = [(-1.0, 0.0, -1.0), (1.0, 0.0, -1.0), (1.0, 0.0, 1.0), (-1.0, 0.0, 1.0)]


def triangles():
    tris = []
    for i in range(4):
        a, b = BASE[i], BASE[(i + 1) % 4]
        tris.append((a, APEX, b))
    tris.append((BASE[0], BASE[1], BASE[2]))
    tris.append((BASE[0], BASE[2], BASE[3]))
    return tris


def normal(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    length = sum(x * x for x in n) ** 0.5
    return tuple(x / length for x in n)


def flat():
    verts, faces = [], []
    for tri in triangles():
        n = normal(*tri)
        base = len(verts)
        for p in tri:
            verts.append((p, n))
        faces.append((base, base + 1, base + 2))
    return verts, faces


def write(name, data, mode="wb"):
    with open(os.path.join(OUT, name), mode) as f:
        f.write(data)


def v1(scale, version):
    out = [version, str(len(triangles()))]
    body = ""
    for tri in triangles():
        n = normal(*tri)
        for p in tri:
            q = tuple(x / scale for x in p)
            body += "[%g,%g,%g][%g,%g,%g][0,0,0]" % (q + n)
    out.append(body)
    return ("\n".join(out) + "\n").encode()


def vertex36(p, n):
    return struct.pack("<9f", *p, *n, 0.0, 0.0, 0.0)


def vertex40(p, n):
    return struct.pack("<8f", *p, *n, 0.0, 0.0) + bytes([0, 0, 127, 127]) + bytes([255, 255, 255, 255])


def faces_bytes(faces):
    return b"".join(struct.pack("<3I", *f) for f in faces)


def v2():
    verts, faces = flat()
    header = struct.pack("<HBBII", 12, 36, 12, len(verts), len(faces))
    return b"version 2.00\n" + header + b"".join(vertex36(p, n) for p, n in verts) + faces_bytes(faces)


def v3():
    verts, faces = flat()
    # Two levels of detail: the first is every face, the second empty.
    header = struct.pack("<HBBHHII", 16, 40, 12, 4, 3, len(verts), len(faces))
    lods = struct.pack("<3I", 0, len(faces), len(faces))
    return b"version 3.00\n" + header + b"".join(vertex40(p, n) for p, n in verts) + faces_bytes(faces) + lods


def v4(version):
    verts, faces = flat()
    lods = struct.pack("<2I", 0, len(faces))
    if version == "5.00":
        header = struct.pack("<HHIIHHIHBBII", 32, 0, len(verts), len(faces), 2, 0, 0, 0, 0, 0, 0, 0)
    else:
        header = struct.pack("<HHIIHHIHBB", 24, 0, len(verts), len(faces), 2, 0, 0, 0, 0, 0)
    return ("version %s\n" % version).encode() + header + b"".join(vertex40(p, n) for p, n in verts) \
        + faces_bytes(faces) + lods


def obj():
    lines = ["# a pyramid", "v 0 2 0"] + ["v %g %g %g" % p for p in BASE]
    lines += ["f 2 1 3", "f 3 1 4", "f 4 1 5", "f 5 1 2", "f 2 3 4 5"]
    return ("\n".join(lines) + "\n").encode()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write("pyramid-v1.00.mesh", v1(0.5, "version 1.00"))
    write("pyramid-v1.01.mesh", v1(1.0, "version 1.01"))
    write("pyramid-v2.00.mesh", v2())
    write("pyramid-v3.00.mesh", v3())
    write("pyramid-v4.00.mesh", v4("4.00"))
    write("pyramid-v5.00.mesh", v4("5.00"))
    write("pyramid.obj", obj())
    print("wrote", OUT)
