"""Build a 3MF of fit-test variants: one named object per neck/lid, laid out in a grid.

Each variant is a matched neck + lid pair with the same clearance (cz = flank,
cr = radial). Ridge overlap is held constant, so looser variants get a coarser
pitch and fewer turns rather than a weaker grip.

    uv run python tools/make_3mf.py
"""
import cmath
import math
import re
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "stl" / "fit_tests.3mf"
BUILD = ROOT / "build"

ENGAGE = 0.55  # matches jar.scad th_engage default
# (flank clearance, radial clearance)
VARIANTS = [(0.25, 0.25), (0.3, 0.3), (0.4, 0.4), (0.5, 0.5)]
PITCH = 48  # grid spacing, mm


def export(part: str, cz: float, cr: float) -> tuple[Path, float]:
    """Returns the STL path and the thread lead OpenSCAD echoed."""
    stl = BUILD / f"{part}_cz{cz}_cr{cr}.stl"
    res = subprocess.run(
        ["openscad", "-o", stl, "-D", f'part="{part}"', "-D", f"th_clear_z={cz}",
         "-D", f"th_clear_r={cr}", "-D", f"th_engage={ENGAGE}", ROOT / "jar.scad"],
        check=True, capture_output=True, text=True,
    )
    return stl, float(re.search(r"lead = ([\d.]+)", res.stderr).group(1))


def helix_coherence(verts, lead: float, sign: int) -> float:
    """1.0 if the points lie on one helix of this handedness, ~0 if not."""
    acc = sum(cmath.exp(2j * math.pi * (
        (z - sign * lead * math.atan2(y, x) / (2 * math.pi)) % lead) / lead)
        for x, y, z in verts)
    return abs(acc) / len(verts)


def assert_right_handed(name: str, verts, lead: float, inward: bool):
    """Thread crests: innermost lid / outermost neck points, above the plate and lid label."""
    pts = [p for p in (tuple(map(float, v)) for v in verts) if p[2] > 2.5]
    radius = lambda p: math.hypot(p[0], p[1])
    extreme = (min if inward else max)(map(radius, pts))
    crest = [p for p in pts if abs(radius(p) - extreme) < 0.05]
    right, left = helix_coherence(crest, lead, +1), helix_coherence(crest, lead, -1)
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
    BUILD.mkdir(exist_ok=True)
    jobs = [(part, cz, cr) for cz, cr in VARIANTS for part in ("fit_neck", "fit_lid")]
    with ThreadPoolExecutor() as ex:
        exports = list(ex.map(lambda j: export(*j), jobs))

    objects, items = [], []
    for oid, ((part, cz, cr), (stl, lead)) in enumerate(zip(jobs, exports), start=1):
        col = (oid - 1) // 2
        row = (oid - 1) % 2
        name = f"{'neck' if part == 'fit_neck' else 'lid'} {cz}"
        verts, tris = read_ascii_stl(stl)
        assert_right_handed(name, verts, lead, inward=part == "fit_lid")
        objects.append(object_xml(oid, name, verts, tris))
        x, y = col * PITCH, row * PITCH
        items.append(f'<item objectid="{oid}" transform="1 0 0 0 1 0 0 0 1 {x} {y} 0"/>')

    model = ('<?xml version="1.0" encoding="UTF-8"?>'
             '<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<resources>{"".join(objects)}</resources><build>{"".join(items)}</build></model>')
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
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
    print(OUT)


if __name__ == "__main__":
    main()
