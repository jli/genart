"""Render body+lid y=0 cross-sections as one colored PNG.

    python3 tools/section.py [model.scad] [xmin xmax zmin zmax]
"""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch

HERE = Path(__file__).parent
OUT = HERE.parent / "renders"

def export(model: Path, which: str) -> Path:
    # section.scad cuts whatever model it includes; include must be literal, so template it
    src = HERE.parent / "build" / f"section_{model.stem}.scad"
    src.parent.mkdir(exist_ok=True)
    src.write_text((HERE / "section.scad").read_text().replace("../jar.scad", str(model)))
    svg = OUT / f"section_{model.stem}_{which}.svg"
    subprocess.run(["openscad", "-o", svg, "-D", f'which="{which}"', src],
                   check=True, capture_output=True)
    return svg

def svg_path(svg: Path) -> MPath:
    d = " ".join(re.findall(r'd="([^"]*)"', svg.read_text()))
    verts, codes = [], []
    for cmd, x, y in re.findall(r"([MLz])?\s*(-?[\d.e-]+),(-?[\d.e-]+)", d):
        verts.append((float(x), float(y)))
        codes.append(MPath.MOVETO if cmd == "M" else MPath.LINETO)
    return MPath(verts, codes)

def main(argv):
    model = HERE.parent / "jar.scad"
    if argv and argv[0].endswith(".scad"):
        model, argv = Path(argv[0]).resolve(), argv[1:]
    with ThreadPoolExecutor() as ex:
        svgs = dict(zip(["body", "lid"], ex.map(lambda w: export(model, w), ["body", "lid"])))
    fig, axes = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw={"width_ratios": [2, 1]})
    for ax, zoom in zip(axes, [False, True]):
        for which, color in [("body", "#d9c6a8"), ("lid", "#c98f6a")]:
            ax.add_patch(PathPatch(svg_path(svgs[which]), fc=color, ec="#333", lw=0.4))
        ax.set_aspect("equal"); ax.autoscale_view()
        if zoom:
            ax.set_title("neck thread (right side)")
            ax.set_xlim(*map(float, argv[0:2]) if argv else (20, 30))
            ax.set_ylim(*map(float, argv[2:4]) if argv else (26, 40))
            ax.grid(True, lw=0.3)
        else:
            ax.set_title("section y=0")
    fig.tight_layout()
    fig.savefig(OUT / f"section_{model.stem}.png", dpi=110)

if __name__ == "__main__":
    main(sys.argv[1:])
