"""Build a 3MF of fit-test variants: one named object per neck/lid, laid out in a grid.

Each variant is a matched neck + lid pair with the same clearance (flank and
radial). Ridge overlap (th_engage) is held at the .scad's value, so looser
variants get a coarser pitch and fewer turns rather than a weaker grip.

    python3 tools/make_3mf.py                                  # jar.scad sweep
    python3 tools/make_3mf.py --scad toy.scad --clear 0.3 0.4 --out stl/toy_fit_tests.3mf
"""
import argparse
import cmath
import math
import re
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"


def export(scad: Path, part: str, clear: float) -> tuple[Path, float, float]:
    """Returns the STL path and the thread lead and pitch OpenSCAD echoed."""
    stl = BUILD / f"{scad.stem}_{part}_c{clear}.stl"
    res = subprocess.run(
        ["openscad", "-o", stl, "-D", f'part="{part}"', "-D", f"th_clear_z={clear}",
         "-D", f"th_clear_r={clear}", scad],
        check=True, capture_output=True, text=True,
    )
    echoed = lambda key: float(re.search(rf"{key} = ([\d.]+)", res.stderr).group(1))
    return stl, echoed("lead"), echoed("pitch")


def helix_coherence(verts, lead: float, pitch: float, sign: int) -> float:
    """1.0 if the points lie on helices of this handedness, ~0 if not.
    Phase is taken mod pitch so the starts of a multi-start thread line up."""
    acc = sum(cmath.exp(2j * math.pi * (
        (z - sign * lead * math.atan2(y, x) / (2 * math.pi)) % pitch) / pitch)
        for x, y, z in verts)
    return abs(acc) / len(verts)


def assert_right_handed(name: str, verts, lead: float, pitch: float, inward: bool):
    """Thread crests: innermost lid / outermost neck points, above the plate and lid label."""
    pts = [p for p in (tuple(map(float, v)) for v in verts) if p[2] > 2.5]
    radius = lambda p: math.hypot(p[0], p[1])
    extreme = (min if inward else max)(map(radius, pts))
    crest = [p for p in pts if abs(radius(p) - extreme) < 0.05]
    right, left = (helix_coherence(crest, lead, pitch, s) for s in (+1, -1))
    assert right > 0.7 > left, f"{name}: not right-handed (right={right:.2f}, left={left:.2f})"


def read_ascii_stl(path: Path):
    verts, index, tris = [], {}, []
    tri = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if line.startswith("vertex"):
            v = tuple(line.split()[1:4])
            if v not in index:
                index[v] = len(verts)
                verts.append(v)
            tri.append(index[v])
            if len(tri) == 3:
                tris.append(tri)
                tri = []
    return verts, tris


def object_xml(oid: int, name: str, verts, tris) -> str:
    vs = "".join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x, y, z in verts)
    ts = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in tris)
    return (f'<object id="{oid}" name="{name}" type="model"><mesh>'
            f"<vertices>{vs}</vertices><triangles>{ts}</triangles></mesh></object>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scad", type=Path, default=ROOT / "jar.scad")
    ap.add_argument("--clear", type=float, nargs="+", default=[0.25, 0.3, 0.4, 0.5])
    ap.add_argument("--out", type=Path, default=ROOT / "stl" / "fit_tests.3mf")
    ap.add_argument("--spacing", type=float, default=62, help="grid spacing, mm")
    args = ap.parse_args()

    BUILD.mkdir(exist_ok=True)
    scad = args.scad.resolve()
    jobs = [(part, c) for c in args.clear for part in ("fit_neck", "fit_lid")]
    with ThreadPoolExecutor() as ex:
        exports = list(ex.map(lambda j: export(scad, *j), jobs))

    objects, items = [], []
    for oid, ((part, clear), (stl, lead, pitch)) in enumerate(zip(jobs, exports), start=1):
        col = (oid - 1) // 2
        row = (oid - 1) % 2
        name = f"{scad.stem} {'neck' if part == 'fit_neck' else 'lid'} {clear}"
        verts, tris = read_ascii_stl(stl)
        assert_right_handed(name, verts, lead, pitch, inward=part == "fit_lid")
        objects.append(object_xml(oid, name, verts, tris))
        x, y = col * args.spacing, row * args.spacing
        items.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')

    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objects)}</resources><build>{"".join(items)}</build></model>')
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
                   "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
                   'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
                   "</Relationships>")
        z.writestr("3D/3dmodel.model", model)
    print(args.out)


if __name__ == "__main__":
    main()
