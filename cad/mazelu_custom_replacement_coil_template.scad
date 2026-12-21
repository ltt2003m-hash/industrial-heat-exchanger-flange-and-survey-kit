// ============================================================================
// MAZELU Heat Exchange — Parametric Industrial Replacement Finned-Tube Coil
// Open-Source 3D Envelope & Connection Verification Template (OpenSCAD)
//
// Manufacturer (Export): Wuxi Mazelu Heat Exchange Technology Co., Ltd.
// Official Website:      https://www.wxjnhr.com/en/
// Interactive RFQ Tool:  https://ltt2003m-hash.github.io/industrial-heat-exchanger-flange-and-survey-kit/overseas-coil-rfq-builder.html
// Sole Email / WhatsApp: sales@wxjnhr.com | +86 187 9561 3962
// License:               MIT
//
// Purpose:
//   Allows HVAC / mechanical / plant engineers to verify AHU cabinet clearance,
//   header side (LH/RH facing air-entering side), and DN100/ANSI/EN/JIS/GOST
//   flange centerline fitment BEFORE requesting a custom 2D fabrication drawing
//   (MOQ 1 unit, custom-built from field dimensions).
// ============================================================================

/* [1. Core & Casing Dimensions (mm)] */
finned_length_mm   = 1500;   // FL: Finned core length (mm) [e.g. 59.06 in]
finned_height_mm   = 1000;   // FH: Finned core height (mm) [e.g. 39.37 in]
casing_depth_mm    = 220;    // C:  Casing depth along airflow (mm)
flange_border_mm   = 45;     // Top/bottom casing flange width (mm)
end_plate_thk_mm   = 3;      // End sheet thickness (mm)
header_box_w_mm    = 95;     // Header enclosure width per side (mm)

/* [2. Tube & Fin Geometry (Visual Representation)] */
tube_rows          = 4;      // Number of tube rows deep
tubes_per_row      = 12;     // Visual tube count along height
tube_od_mm         = 16;     // Tube OD (15.88 mm / 5/8" or 16 mm / 25 mm)
fin_pitch_visual   = 40;     // Visual fin spacing (mm) for lightweight 3D preview

/* [3. Connections & Handedness (Facing Air-Entering Side)] */
// "RH" = Connections on Right when facing air-entering side
// "LH" = Connections on Left when facing air-entering side
connection_hand    = "RH";
header_od_mm       = 60.3;   // Main header pipe OD (mm)
nozzle_dn_od_mm    = 48.3;   // Connection stub OD (mm)
nozzle_stub_len_mm = 110;    // Stub projection beyond end plate (mm)
flange_od_mm       = 150;    // Connection flange OD (e.g. DN40=150, DN100 EN=220, ANSI=228.6, JIS=210, GOST=215)
flange_thk_mm      = 18;     // Flange thickness (mm)

$fn = 28;

overall_len = finned_length_mm + 2 * header_box_w_mm;
overall_h   = finned_height_mm + 2 * flange_border_mm;

module casing_frame() {
    color([0.76, 0.79, 0.82]) {
        // Top and bottom channels
        translate([-header_box_w_mm, 0, 0])
            cube([overall_len, casing_depth_mm, flange_border_mm]);
        translate([-header_box_w_mm, 0, finned_height_mm + flange_border_mm])
            cube([overall_len, casing_depth_mm, flange_border_mm]);

        // Left and right tube sheets / end plates
        translate([-header_box_w_mm, 0, flange_border_mm])
            cube([header_box_w_mm, casing_depth_mm, finned_height_mm]);
        translate([finned_length_mm, 0, flange_border_mm])
            cube([header_box_w_mm, casing_depth_mm, finned_height_mm]);
    }
}

module finned_core() {
    // Representative tubes
    color([0.78, 0.45, 0.25]) {
        row_pitch = (casing_depth_mm - 50) / max(1, tube_rows - 1);
        z_pitch   = (finned_height_mm - 60) / max(1, tubes_per_row - 1);
        for (r = [0 : tube_rows - 1]) {
            y_pos = 25 + (tube_rows == 1 ? (casing_depth_mm - 50)/2 : r * row_pitch);
            for (t = [0 : tubes_per_row - 1]) {
                z_pos = flange_border_mm + 30 + (tubes_per_row == 1 ? (finned_height_mm - 60)/2 : t * z_pitch);
                translate([0, y_pos, z_pos])
                    rotate([0, 90, 0])
                        cylinder(h = finned_length_mm, d = tube_od_mm);
            }
        }
    }

    // Representative fins
    color([0.85, 0.88, 0.91, 0.72]) {
        fin_count = floor(finned_length_mm / fin_pitch_visual);
        for (i = [1 : fin_count - 1]) {
            translate([i * fin_pitch_visual, 12, flange_border_mm + 6])
                cube([1.6, casing_depth_mm - 24, finned_height_mm - 12]);
        }
    }
}

module headers_and_nozzles() {
    dir = (connection_hand == "RH") ? 1 : -1;
    x_base = (connection_hand == "RH") ? (finned_length_mm + header_box_w_mm) : (-header_box_w_mm);
    y_in  = casing_depth_mm * 0.30;
    y_out = casing_depth_mm * 0.70;
    z_top = flange_border_mm + finned_height_mm * 0.82;
    z_bot = flange_border_mm + finned_height_mm * 0.18;

    color([0.20, 0.45, 0.65]) {
        // Upper (Supply / Steam Inlet) stub + flange
        translate([x_base + (dir < 0 ? -nozzle_stub_len_mm : 0), y_in, z_top])
            rotate([0, 90, 0])
                cylinder(h = nozzle_stub_len_mm, d = nozzle_dn_od_mm);
        translate([x_base + (dir > 0 ? nozzle_stub_len_mm - flange_thk_mm : -nozzle_stub_len_mm), y_in, z_top])
            rotate([0, 90, 0])
                cylinder(h = flange_thk_mm, d = flange_od_mm);

        // Lower (Return / Condensate Outlet) stub + flange
        translate([x_base + (dir < 0 ? -nozzle_stub_len_mm : 0), y_out, z_bot])
            rotate([0, 90, 0])
                cylinder(h = nozzle_stub_len_mm, d = nozzle_dn_od_mm);
        translate([x_base + (dir > 0 ? nozzle_stub_len_mm - flange_thk_mm : -nozzle_stub_len_mm), y_out, z_bot])
            rotate([0, 90, 0])
                cylinder(h = flange_thk_mm, d = flange_od_mm);
    }
}

// Assemble complete parametric replacement coil
casing_frame();
finned_core();
headers_and_nozzles();
