// 2D cross-section at y=0 of one part, for tools/section.py.
include <../jar.scad>
part = "none";
which = "body";
module slab() translate([-100, -0.5, -1]) cube([200, 1, 100]);
projection(cut = true) rotate([90, 0, 0]) intersection() {
  if (which == "body") body(); else lid_on();
  slab();
}
