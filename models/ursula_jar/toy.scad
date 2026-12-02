// Baby toy jar: chunky 3-start thread, ~0.8 turn, long neck so the lid visibly
// travels 12mm, self-centering tapered neck + flared lid mouth, lobed knob lid.
// Same modules as jar.scad; only parameters differ.
include <jar.scad>

part = "assembly"; // [assembly, exploded, section, body, lid, fit_test, fit_neck, fit_lid]

perims    = 3;     // sturdier walls for a baby
body_len  = 56;
body_wid  = 48;
body_h    = 24;

th_starts  = 3;    // catches every 120°: almost any drop engages
th_crest   = 1.0;  // blunt ridges: nothing to snag or cross-thread
th_engage  = 0.9;  // deep, chunky ridges (depth 1.2)
th_clear_r = 0.3;  // fit-tested on the jar thread
th_clear_z = 0.3;

lid_h      = 14;   // 2mm top + 12mm skirt = 12mm of visible travel
lid_top    = 2;
lid_d      = 46;   // knob core; lobes stick out past it
lid_lobes  = 6;
lobe_d     = 8;    // protrudes ~4mm; 14 felt way too big
lid_flare  = 1.0;
neck_taper = 1.5;
