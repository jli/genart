// Ursula's jar: oval body, round screw lid, easy-print threads.
//
// Thread design:
//   - 45° trapezoid flanks -> prints support-free in both parts
//   - you choose turns-to-close and starts; pitch and depth are derived
//     from the lid height so the profile always fits (no illegal combos)
//   - mouth chamfers trim the thread starts into a lead-in
//
// Print: body upright, lid upside down (top on the bed). No supports.

/* [Which part] */
part = "assembly"; // [assembly, exploded, section, body, lid, fit_test, fit_neck, fit_lid]
fit_label = ""; // engraved on fit-test parts; defaults to th_clear_z
style = "ellipse"; // [ellipse, squircle, boxy]

/* [Print] */
line_w   = 0.68;  // extrusion width for a 0.6mm nozzle
perims   = 2;     // wall = perims * line_w, so the slicer lays exactly N clean loops

/* [Body] */
body_len = 52.5;  // long axis (x)
body_wid = 42;    // short axis (y)
body_h   = 22.5;  // to the flat shoulder, excluding neck
c_bottom = 1.5;   // outside bottom edge 45° chamfer (no first-layer overhang, no elephant foot)
r_top    = 4.5;   // outside shoulder rounding
r_inner  = 2.25;  // inside floor rounding (scoopability)

/* [Thread] */
// Threads don't scale with the jar: below ~3mm pitch the clearances eat the
// engagement. So turns are set by what fits in the lid height.
th_turns   = 1.5;  // rotations from first catch to closed (used only if th_engage = 0)
th_engage  = 0.55; // >0 overrides th_turns: fix ridge overlap, let turns follow
th_starts  = 1;    // 2 = finds the thread every 180°, but halves the pitch
th_clear_r = 0.3;  // radial clearance at crest/root (0.3 fit-tested in PLA+PETG)
th_clear_z = 0.3;  // axial clearance per flank (0.25 works but stiff; 0.7 sloppy)

/* [Lid] */
lid_h       = 7;
lid_d       = 42;    // outer diameter; = body_wid makes it flush on the sides
grip_n      = 24;    // scallops around the rim (0 = smooth)
grip_r      = 1.1;
lid_lobes   = 0;     // >0: lobed knob instead of scallops (whole-hand grip)
lobe_d      = 14;    // lobe diameter; centers sit on the lid rim
lid_flare   = 0.5;   // 45° chamfer inside the lid mouth (self-centering)
neck_taper  = 0;     // 45° chamfer on the neck tip; thread starts below it

/* [Render] */
$fn = 96;
seg_per_turn = 96;

// ---------- derived ----------
wall        = perims * line_w;
floor_t     = 1.2;
lid_top     = 1.2;
th_crest    = 0.6;  // flat on the tip of each ridge
lid_wall    = wall;            // skirt wall behind the thread
neck_wall   = wall;
skirt_h     = lid_h - lid_top;
neck_h      = skirt_h - 0.4;   // lid bottoms out on the shoulder, not the rim
lead        = th_engage > 0
  ? th_starts * (2 * (th_clear_r + th_engage) + 2 * th_crest + 2 * th_clear_z)
  : skirt_h / th_turns;
th_pitch    = lead / th_starts;
// neck ridge + lid ridge + flank gaps fill one pitch; both ridges have the same crest
th_depth    = (th_pitch - 2 * th_crest - 2 * th_clear_z) / 2;
th_base     = th_crest + 2 * th_depth;            // 45° flanks
lid_wall_r  = lid_d / 2 - lid_wall;               // inner skirt radius (lid thread root)
neck_root_r = lid_wall_r - th_depth - th_clear_r; // neck core radius
bore_r      = neck_root_r - neck_wall;
lid_th_base  = th_pitch - th_crest - 2 * th_clear_z; // fits the groove
lid_th_crest = lid_th_base - 2 * th_depth;
exponent    = style == "ellipse" ? 2 : style == "squircle" ? 3 : 5;

echo(turns = skirt_h / lead, starts = th_starts, lead = lead, pitch = th_pitch, depth = th_depth, engagement = th_depth - th_clear_r);
assert(th_depth - th_clear_r >= 0.4, "thread engagement too shallow; fewer turns/starts or taller lid");
assert(bore_r > 5, "neck too small");

// ---------- 2D ----------
function sgnpow(v, p) = sign(v) * pow(abs(v), p);

module superellipse(a, b, n, steps = 180)
  polygon([for (i = [0 : steps - 1]) let (t = 360 * i / steps)
    [a * sgnpow(cos(t), 2 / n), b * sgnpow(sin(t), 2 / n)]]);

module footprint(inset = 0)
  offset(delta = -inset) superellipse(body_len / 2, body_wid / 2, exponent);

// ---------- solids ----------
// Vertical extrusion of footprint() with quarter-round bottom and top edges,
// built as a hull of thin slices (footprint is convex).
// chamfer_bottom: 45° bottom edge instead of a quarter-round.
module rounded_extrude(h, rb, rt, inset = 0, steps = 8, chamfer_bottom = false) {
  function round_inset(r, d) = r - sqrt(max(0, r * r - (r - d) * (r - d)));
  hull() {
    for (i = [0 : steps]) let (z = rb * i / steps)
      translate([0, 0, z]) linear_extrude(0.01)
        footprint(inset + (chamfer_bottom ? rb - z : round_inset(rb, z)));
    for (i = [0 : steps]) let (d = rt * i / steps)
      translate([0, 0, h - d - 0.01]) linear_extrude(0.01)
        footprint(inset + round_inset(rt, d));
  }
}

// One helical ridge per start, trapezoid profile swept along a helix.
// r: radius of the ridge base; dir: +1 points outward, -1 inward.
module helix_ridges(r, dir, base, crest, depth, z0, z1) {
  turns = (z1 - z0) / lead + 1;
  n = ceil(turns * seg_per_turn);
  prof = [[-0.05, -base / 2], [depth, -crest / 2], [depth, crest / 2], [-0.05, base / 2]];
  for (s = [0 : th_starts - 1]) rotate(360 * s / th_starts) {
    pts = [for (i = [0 : n]) let (a = 360 * i / seg_per_turn, z = z0 - lead / 2 + lead * i / seg_per_turn)
             for (p = prof) let (rr = r + dir * p[0]) [rr * cos(a), rr * sin(a), z + p[1]]];
    sides = [for (i = [0 : n - 1]) for (k = [0 : 3])
               let (a = 4 * i + k, b = 4 * i + (k + 1) % 4)
               for (t = dir > 0 ? [[a, b, b + 4], [a, b + 4, a + 4]]
                                : [[a, b + 4, b], [a, a + 4, b + 4]]) t];
    caps = dir > 0 ? [[3, 2, 1, 0], [for (k = [0 : 3]) 4 * n + k]]
                   : [[0, 1, 2, 3], [for (k = [3 : -1 : 0]) 4 * n + k]];
    polyhedron(pts, concat(sides, caps), convexity = 10);
  }
}

module body() {
  difference() {
    union() {
      rounded_extrude(body_h, c_bottom, r_top, chamfer_bottom = true);
      // neck core + external thread, clipped to the neck and chamfered at the mouth
      // starts below the shoulder so it never hangs over the top rounding
      difference() {
        translate([0, 0, body_h - r_top]) cylinder(r = neck_root_r, h = neck_h + r_top);
        if (neck_taper > 0) translate([0, 0, body_h + neck_h - neck_taper]) difference() {
          cylinder(r = neck_root_r + 1, h = neck_taper + 1);
          translate([0, 0, -0.01]) cylinder(r1 = neck_root_r, r2 = neck_root_r - neck_taper - 1.01, h = neck_taper + 1.02);
        }
      }
      intersection() {
        helix_ridges(neck_root_r, +1, th_base, th_crest, th_depth, body_h, body_h + neck_h);
        // lead-in: cone that shaves the top of the thread
        union() {
          translate([0, 0, body_h + neck_h - th_depth - 0.7 - neck_taper])
            cylinder(r1 = neck_root_r + th_depth + 0.6, r2 = neck_root_r - 0.4, h = th_depth + 1);
          translate([0, 0, body_h]) cylinder(r = neck_root_r + th_depth + 1, h = neck_h - th_depth - 0.7 - neck_taper);
        }
      }
    }
    cavity();
  }
}

// Interior: rounded-floor tub that slopes in at 45° to the round bore,
// so the shoulder ceiling prints without supports.
module cavity() {
  in_a = body_len / 2 - wall;
  in_b = body_wid / 2 - wall;
  overhang = max(in_a, in_b) - bore_r;
  tub_top = body_h - wall - overhang;
  assert(tub_top > floor_t + r_inner, "body too short for 45° shoulder; raise body_h or lid_d");
  hull() {
    translate([0, 0, floor_t])
      rounded_extrude(tub_top - floor_t, r_inner, 0.01, inset = wall);
    translate([0, 0, body_h - wall]) cylinder(r = bore_r, h = 0.01);
  }
  translate([0, 0, body_h - wall - 0.01]) cylinder(r = bore_r, h = wall + neck_h + 1);
}

module lid_lobed_2d()
  offset(r = -3) offset(r = 3) union() {   // closing: fillets the valleys between lobes
    circle(d = lid_d);
    for (i = [0 : lid_lobes - 1]) rotate(360 * i / lid_lobes)
      translate([lid_d / 2, 0]) circle(d = lobe_d);
  }

module lid_blank() {
  if (lid_lobes > 0) {
    linear_extrude(lid_h - 0.8) lid_lobed_2d();
    for (k = [1 : 4]) translate([0, 0, lid_h - 0.8 + 0.2 * (k - 1)])
      linear_extrude(0.2) offset(delta = -0.2 * k) lid_lobed_2d();
  } else cylinder(d = lid_d, h = lid_h);
}

module lid(label = "") {
  difference() {
    lid_blank();
    // skirt bore with mouth chamfer (top of lid is z = lid_h)
    translate([0, 0, -0.01]) cylinder(r = lid_wall_r, h = skirt_h + 0.01);
    // small lead-in at the mouth; leaves a flat lip rather than a knife edge
    translate([0, 0, -0.01]) cylinder(r1 = lid_wall_r + lid_flare, r2 = lid_wall_r - 0.1, h = lid_flare + 0.1);
    // grip scallops
    if (lid_lobes == 0 && grip_n > 0) for (i = [0 : grip_n - 1]) rotate(360 * i / grip_n)
      translate([lid_d / 2 + grip_r * 0.45, 0, -1]) cylinder(r = grip_r, h = lid_h + 2, $fn = 24);
    // engraved on the top face, reads correctly from outside
    if (label != "") translate([0, 0, lid_h - 0.6]) linear_extrude(1)
      text(label, size = 8, halign = "center", valign = "center");
    // soften top edge
    if (lid_lobes == 0) translate([0, 0, lid_h - 0.8])
      difference() { cylinder(d = lid_d + 2, h = 1); cylinder(d1 = lid_d, d2 = lid_d - 1.6, h = 0.81); }
  }
  // internal thread, clipped to the skirt, below the ceiling
  intersection() {
    helix_ridges(lid_wall_r, -1, lid_th_base, lid_th_crest, th_depth, 0, skirt_h);
    // starts above the mouth chamfer, so no sliver hangs off it
    translate([0, 0, lid_flare + 0.1]) cylinder(r = lid_wall_r + 0.1, h = skirt_h - lid_flare - 0.1);
  }
}

// Fit test: neck on a small plate + matching lid, both engraved with the label.
// Clearance changes both parts, so only mate pairs with the same label.
fit_text = fit_label == "" ? str(th_clear_z) : fit_label;

module fit_neck() {
  plate_t = 1.8;
  neck_out = neck_root_r + th_depth;
  difference() {
    translate([0, 0, -(body_h - plate_t)]) intersection() {
      body();
      translate([0, 0, body_h - plate_t]) cylinder(r = neck_out + 3.5, h = 50);
    }
    translate([neck_out + 1.9, 0, plate_t - 0.6]) rotate(90) linear_extrude(1)
      text(fit_text, size = 2.5, halign = "center", valign = "center");
  }
}

module fit_lid() translate([0, 0, lid_h]) rotate([180, 0, 0]) lid(fit_text);

// Lid as worn: open side down, sitting on the shoulder.
// Rotation phases the lid ridges halfway between the neck ridges.
module lid_on(lift = 0)
  translate([0, 0, body_h + lift]) rotate(-180 * th_pitch / lead) lid();

if (part == "body") body();
else if (part == "lid") translate([0, 0, lid_h]) rotate([180, 0, 0]) lid(); // print orientation
else if (part == "fit_test") { fit_neck(); translate([lid_d + 8, 0, 0]) fit_lid(); }
else if (part == "fit_neck") fit_neck();
else if (part == "fit_lid") fit_lid();
else if (part == "assembly") { color("#e8d9c4") body(); color("#c98f6a") lid_on(); }
else if (part == "exploded") { color("#e8d9c4") body(); color("#c98f6a") lid_on(18); }
else if (part == "section") difference() {
  union() { color("#e8d9c4") body(); color("#c98f6a") lid_on(); }
  translate([-100, 0, -1]) cube([200, 100, 100]);
}
