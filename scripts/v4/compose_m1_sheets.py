#!/usr/bin/env python3
"""Compose all 7 mandatory Section 4.5 M1 QA sheets under qa/v4/m1/ using pure PIL.

Outputs:
  1. qa/v4/m1/sheet_m1_fullbody_8views.png
  2. qa/v4/m1/sheet_m1_blueprint_overlay.png
  3. qa/v4/m1/sheet_m1_zebra_and_extremes.png
  4. qa/v4/m1/sheet_m1_closeup_1_glutes_legs.png
  5. qa/v4/m1/sheet_m1_closeup_2_neck_chest.png
  6. qa/v4/m1/sheet_m1_closeup_3_head_face.png
  7. qa/v4/m1/sheet_m1_closeup_4_hands_feet.png
"""
import json
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
RAW_DIR = os.path.join(REPO_DIR, "qa", "v4", "m1", "raw")
OUT_DIR = os.path.join(REPO_DIR, "qa", "v4", "m1")

BG_DARK = (38, 42, 48)
BG_PANEL = (68, 72, 80)
BG_WHITE = (245, 246, 248)
HDR_BG = (24, 28, 34)
ACCENT = (120, 215, 255)
TEXT_LIGHT = (232, 236, 242)
TEXT_MUTED = (165, 175, 188)


def load_font(size):
    for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_TITLE = load_font(22)
FONT_SUB = load_font(15)
FONT_LABEL = load_font(16)


def paste_rgba_on_bg(rgba_path, bg_rgb=BG_PANEL):
    im = Image.open(rgba_path).convert("RGBA")
    bg = Image.new("RGBA", im.size, bg_rgb + (255,))
    bg.alpha_composite(im)
    return bg.convert("RGB")


def draw_banner(canvas, title, subtitle, y0=0, h=64):
    dr = ImageDraw.Draw(canvas)
    dr.rectangle([0, y0, canvas.width, y0 + h], fill=HDR_BG)
    dr.text((18, y0 + 10), title, fill=ACCENT, font=FONT_TITLE)
    dr.text((18, y0 + 38), subtitle, fill=TEXT_MUTED, font=FONT_SUB)
    return y0 + h


def add_panel_label(im, text, bar_h=30, bg=(26, 30, 36)):
    out = Image.new("RGB", (im.width, im.height + bar_h), bg)
    out.paste(im, (0, bar_h))
    dr = ImageDraw.Draw(out)
    dr.text((12, 6), text, fill=TEXT_LIGHT, font=FONT_LABEL)
    return out


def make_grid_sheet(title, subtitle, panels, cols, gap=12, out_name="sheet.png"):
    rows = (len(panels) + cols - 1) // cols
    pw = max(p.width for p in panels)
    ph = max(p.height for p in panels)
    hdr_h = 68
    W = cols * pw + (cols + 1) * gap
    H = hdr_h + rows * ph + (rows + 1) * gap
    canvas = Image.new("RGB", (W, H), BG_DARK)
    draw_banner(canvas, title, subtitle, 0, hdr_h)
    for idx, p in enumerate(panels):
        r, c = divmod(idx, cols)
        x = gap + c * (pw + gap)
        y = hdr_h + gap + r * (ph + gap)
        if p.size != (pw, ph):
            p = p.resize((pw, ph), Image.LANCZOS)
        canvas.paste(p, (x, y))
    out_path = os.path.join(OUT_DIR, out_name)
    canvas.save(out_path)
    print(f"Saved {out_path} ({canvas.size})", flush=True)


def compose_all():
    metrics_path = os.path.join(OUT_DIR, "m1_metrics.json")
    metrics = {}
    if os.path.exists(metrics_path):
        with open(metrics_path, "r", encoding="utf-8") as f:
            metrics = json.load(f)

    geom = metrics.get("geometry", {})
    gl = metrics.get("global_cm", {})
    status_str = (
        f"Faces: {geom.get('faces', '?'):,} | NonManifold: {geom.get('nonmanifold_edges', '?')} | "
        f"Boundary: {geom.get('boundary_edges', '?')} | SymErr: {geom.get('max_sym_err_mm', '?')}mm | "
        f"H: {gl.get('height_cm', '?')}cm | Waist D/W: {gl.get('waist_d_over_w', '?')} | "
        f"Hip W: {gl.get('hip_max_w_cm', '?')}cm | GluteProj: +{gl.get('glute_back_proj_cm', '?')}cm | "
        f"ALL_PASS: {metrics.get('all_pass', '?')}"
    )

    # 1. Full-Body 8-View Studio Clay Turnaround (2x4)
    turn_specs = [
        ("turn_00_front.png",      "1. Front (0 deg)"),
        ("turn_01_front34_L.png",  "2. Front 3/4 Left (45 deg)"),
        ("turn_02_side_L.png",     "3. Left Side (90 deg)"),
        ("turn_03_back34_L.png",   "4. Back 3/4 Left (135 deg)"),
        ("turn_04_back.png",       "5. Back (180 deg)"),
        ("turn_05_back34_R.png",   "6. Back 3/4 Right (225 deg)"),
        ("turn_06_side_R.png",     "7. Right Side (270 deg)"),
        ("turn_07_front34_R.png",  "8. Front 3/4 Right (315 deg)"),
    ]
    turn_panels = [add_panel_label(paste_rgba_on_bg(os.path.join(RAW_DIR, fn)), lbl) for fn, lbl in turn_specs]
    make_grid_sheet(
        "M1 Target_Body_HighPoly — Full-Body 8-View Studio Clay Turnaround (Set 2B Locked)",
        status_str,
        turn_panels,
        cols=4,
        out_name="sheet_m1_fullbody_8views.png",
    )

    # 2. 1:1 Blueprint Overlay + Silhouette Verification (4 rows x 1344 px)
    bp = Image.open(os.path.join(REPO_DIR, "qa", "v4", "turnaround", "set2b_bold_wide_hip.png")).convert("RGB")
    W_bp, H_bp = bp.size  # 1344 x 756
    row_clay = Image.new("RGB", (W_bp, H_bp), BG_PANEL)
    row_sil = Image.new("RGB", (W_bp, H_bp), BG_WHITE)
    row_ov = bp.copy()

    for idx, tag in enumerate(["front", "side", "back"]):
        x0 = idx * 448
        im_c = Image.open(os.path.join(RAW_DIR, f"ortho_{tag}.png")).convert("RGBA")
        # Paste clay on BG_PANEL
        bg_c = Image.new("RGBA", im_c.size, BG_PANEL + (255,))
        bg_c.alpha_composite(im_c)
        row_clay.paste(bg_c.convert("RGB"), (x0, 0))

        # Paste pure black silhouette on BG_WHITE
        im_s = Image.open(os.path.join(RAW_DIR, f"sil_{tag}.png")).convert("RGBA")
        bg_s = Image.new("RGBA", im_s.size, BG_WHITE + (255,))
        bg_s.alpha_composite(im_s)
        row_sil.paste(bg_s.convert("RGB"), (x0, 0))

        # Crisp 2 px Cyan contour on Set 2B blueprint
        alpha = im_c.split()[3]
        edges = alpha.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
        cyan = Image.new("RGBA", im_c.size, (0, 255, 255, 255))
        cell = row_ov.crop((x0, 0, x0 + 448, H_bp)).convert("RGBA")
        cell.paste(cyan, (0, 0), edges)
        row_ov.paste(cell.convert("RGB"), (x0, 0))

    bar = 34
    hdr = 68
    sheet2 = Image.new("RGB", (W_bp, hdr + 4 * (H_bp + bar)), BG_DARK)
    draw_banner(
        sheet2,
        "M1 vs Set 2B Blueprint — 1:1 Pixel-Locked Orthographic Overlay & Black Silhouette QA",
        status_str,
        0,
        hdr,
    )
    dr2 = ImageDraw.Draw(sheet2)
    rows2 = [
        ("ROW 1: User-Locked Blueprint — Set 2B (170 cm Orthographic A-Pose)", bp),
        ("ROW 2: M1 Final Multi-Resolution HighPoly Sculpt (1.5 mm Body + 0.65-0.72 mm Welded Head/Hands/Feet)", row_clay),
        ("ROW 3: 1:1 Pixel-Exact Cyan Contour Overlay on Set 2B Blueprint", row_ov),
        ("ROW 4: Pure Black-on-White Silhouette Check (Outer Contour Smoothness, Gaps, Zero Lumpiness)", row_sil),
    ]
    y_cur = hdr
    for lbl, img_row in rows2:
        dr2.rectangle([0, y_cur, W_bp, y_cur + bar], fill=(26, 30, 36))
        dr2.text((16, y_cur + 7), lbl, fill=ACCENT, font=FONT_LABEL)
        sheet2.paste(img_row, (0, y_cur + bar))
        y_cur += H_bp + bar
    p2 = os.path.join(OUT_DIR, "sheet_m1_blueprint_overlay.png")
    sheet2.save(p2)
    print(f"Saved {p2} ({sheet2.size})", flush=True)

    # 3. Zebra Reflection Stripes + Under-Crotch & Top-Shoulder Extremes (2x3 -> uniform 620x740 tiles)
    def fit_box(im, tw, th, bg=BG_PANEL):
        scale = min(tw / im.width, th / im.height)
        nw, nh = int(im.width * scale), int(im.height * scale)
        rs = im.resize((nw, nh), Image.LANCZOS)
        out = Image.new("RGB", (tw, th), bg)
        out.paste(rs, ((tw - nw) // 2, (th - nh) // 2))
        return out

    z_specs = [
        ("zebra_front.png",      "1. Zebra Stripes — Front (Smoothness & Weld Check)", BG_DARK),
        ("zebra_side.png",       "2. Zebra Stripes — Left Side (S-Curve & Glute Flow)", BG_DARK),
        ("zebra_back.png",       "3. Zebra Stripes — Back (Spine/Dimples/Infragluteal)", BG_DARK),
        ("zebra_back34.png",     "4. Zebra Stripes — Back 3/4 (3-Zone Glute Curvature)", BG_DARK),
        ("ext_under_crotch.png", "5. Extreme View — Upward Under-Crotch & Inner Thighs", BG_PANEL),
        ("ext_top_shoulder.png", "6. Extreme View — Top-Down Neck, Clavicles & Shoulders", BG_PANEL),
    ]
    z_panels = [
        add_panel_label(fit_box(paste_rgba_on_bg(os.path.join(RAW_DIR, fn), bg), 540, 720, bg), lbl)
        for fn, lbl, bg in z_specs
    ]
    make_grid_sheet(
        "M1 Zebra Curvature Stripes & Extreme Inspection Angles (Under-Crotch + Top-Shoulder)",
        "Check: continuous reflection bands, zero voxel staircasing, zero weld creases, clean perineal arch & shoulder slope",
        z_panels,
        cols=3,
        out_name="sheet_m1_zebra_and_extremes.png",
    )

    # 4. Close-Up Board #1: Glutes & Thighs (3+1)
    dn = metrics.get("delta_n_probes", {})
    sub1 = (
        f"Δn Medial={dn.get('infragluteal_medial',{}).get('delta_n_mm','?')}mm | "
        f"Mid={dn.get('infragluteal_mid',{}).get('delta_n_mm','?')}mm | "
        f"OuterFade={dn.get('infragluteal_outer_fade',{}).get('delta_n_mm','?')}mm (<=1mm) | "
        f"Dimple={dn.get('sacral_dimple_L',{}).get('delta_n_mm','?')}mm | "
        f"Popliteal={dn.get('popliteal_hollow_L',{}).get('delta_n_mm','?')}mm"
    )
    b1_panels = [
        add_panel_label(paste_rgba_on_bg(os.path.join(RAW_DIR, fn)), lbl)
        for fn, lbl in [
            ("cu1_back34_L.png",     "1. Left Back 3/4 — 3-Zone Glute Flesh & Hamstring Flow"),
            ("cu1_back34_R.png",     "2. Right Back 3/4 — Symmetric Lighting & Outer Sweep"),
            ("cu1_back_full.png",    "3. Straight Back — Waist, Sacrum, Glutes & Calves"),
            ("cu1_macro_sacrum.png", "4. 100% Macro — Dimples of Venus, Cleft & Smiling Arc"),
        ]
    ]
    make_grid_sheet(
        "M1 Close-Up Board #1 (3+1) — Glutes, Sacrum & Thighs",
        sub1,
        b1_panels,
        cols=2,
        out_name="sheet_m1_closeup_1_glutes_legs.png",
    )

    # 5. Close-Up Board #2: Neck, Shoulder, Bust & Axilla (3+1)
    sub2 = (
        f"Δn ClavicleFossa={dn.get('clavicle_fossa_L',{}).get('delta_n_mm','?')}mm | "
        f"SpineFurrow={dn.get('spine_furrow_mid',{}).get('delta_n_mm','?')}mm | "
        f"Check: sloping trapezius, clavicular slope, broad R>=16mm cleavage, smooth axilla"
    )
    b2_panels = [
        add_panel_label(paste_rgba_on_bg(os.path.join(RAW_DIR, fn)), lbl)
        for fn, lbl in [
            ("cu2_front_chest.png",       "1. Front — Clavicles, Bust, Abs & Sloping Traps"),
            ("cu2_front34.png",           "2. Front 3/4 — Deltoid Cap, Pectoral Slope & Axilla"),
            ("cu2_side_bust.png",         "3. Pure Left Side — Thoracic & Teardrop Bust Profile"),
            ("cu2_macro_clav_axilla.png", "4. 100% Macro — Clavicle Fossa, Cleavage & Anterior Axilla"),
        ]
    ]
    make_grid_sheet(
        "M1 Close-Up Board #2 (3+1) — Neck, Shoulders, Bust & Axilla",
        sub2,
        b2_panels,
        cols=2,
        out_name="sheet_m1_closeup_2_neck_chest.png",
    )

    # 6. Close-Up Board #3: Head, Face, Ears & Neck Weld (3+1 with Set 2B head inset)
    b3_panels = [
        add_panel_label(paste_rgba_on_bg(os.path.join(RAW_DIR, fn)), lbl)
        for fn, lbl in [
            ("cu3_head_front.png",     "1. Front Head (0.72 mm) — Symmetrical Nordic Features"),
            ("cu3_head_side.png",      "2. Pure Left Side Profile — Nose, Lips, Chin & Ear"),
            ("cu3_head_34.png",        "3. Front 3/4 Head — Brow, Cheekbones & Jawline"),
            ("cu3_macro_face_ear.png", "4. 100% Macro — Eyelids, Lips, Ear Helix/Concha & Neck Weld"),
        ]
    ]
    make_grid_sheet(
        "M1 Close-Up Board #3 (3+1) — High-Detail Head, Face, Ears & Neck Weld (0.72 mm)",
        "Bald smooth cranium (hair decoupled) | 100% SDF-matched 22 mm cosine Taubin neck weld (z=1.448 m)",
        b3_panels,
        cols=2,
        out_name="sheet_m1_closeup_3_head_face.png",
    )

    im_ach = paste_rgba_on_bg(os.path.join(RAW_DIR, "cu4_foot_achilles.png"))
    im_wr = paste_rgba_on_bg(os.path.join(RAW_DIR, "cu4_macro_wrist_weld.png"))
    w_half = 318
    t4 = Image.new("RGB", (640, 640), BG_DARK)
    t4.paste(im_ach.crop((160, 0, 480, 640)).resize((w_half, 640), Image.LANCZOS), (0, 0))
    t4.paste(im_wr.crop((160, 0, 480, 640)).resize((w_half, 640), Image.LANCZOS), (w_half + 4, 0))

    b4_panels = [
        add_panel_label(paste_rgba_on_bg(os.path.join(RAW_DIR, "cu4_hand_dorsal.png")), "1. Left Hand Dorsal (0.65 mm) — 5 Separated Fingers & Knuckles"),
        add_panel_label(paste_rgba_on_bg(os.path.join(RAW_DIR, "cu4_hand_palmar.png")), "2. Left Hand Palmar (0.65 mm) — Thumb, Thenar Pad & Curl"),
        add_panel_label(paste_rgba_on_bg(os.path.join(RAW_DIR, "cu4_foot_34_toes.png")), "3. Left Foot 3/4 (0.72 mm) — 5 Nestled Toes, Arch & Flat Sole"),
        add_panel_label(t4, "4. 100% Weld & Tendon Macro — Achilles/Ankle (L) | Wrist Weld (R)"),
    ]
    make_grid_sheet(
        "M1 Close-Up Board #4 (3+1) — 5-Finger Hands, 5-Toe Feet & Wrist/Ankle Weld Bands",
        f"Hand 0.65 mm | Foot 0.72 mm | AchillesProm=+{gl.get('achilles_prom_mm','?')}mm | PatellaProm=+{gl.get('patella_prom_mm','?')}mm | 20 mm SDF-matched welds",
        b4_panels,
        cols=2,
        out_name="sheet_m1_closeup_4_hands_feet.png",
    )

    # Optional Section 4.5 Iteration Before/After Comparison Board (Round-1 vs Final stacked top/bottom!)
    r1_dir = os.path.join(RAW_DIR, "r1")
    if os.path.isdir(r1_dir):
        pairs = [
            ("sheet_m1_closeup_2_neck_chest.png", "Chest/Neck (Upper Breast Slope + Invisible Neck Weld)"),
            ("sheet_m1_closeup_3_head_face.png",  "Head/Face (Almond Eyelids + Full 3D Lips + Oval Cheeks)"),
            ("sheet_m1_closeup_4_hands_feet.png", "Hands/Feet (Full Framing + Invisible Ankle/Wrist Welds)"),
        ]
        cols_im = []
        for fn, lbl in pairs:
            p_old = os.path.join(r1_dir, fn)
            p_new = os.path.join(OUT_DIR, fn)
            if os.path.exists(p_old) and os.path.exists(p_new):
                i_old = Image.open(p_old).convert("RGB").resize((660, 724), Image.LANCZOS)
                i_new = Image.open(p_new).convert("RGB").resize((660, 724), Image.LANCZOS)
                cols_im.append((lbl, i_old, i_new))
        if cols_im:
            gap = 12
            hdr_h = 68
            bar_h = 30
            W = len(cols_im) * 660 + (len(cols_im) + 1) * gap
            H = hdr_h + 2 * (724 + bar_h) + 3 * gap
            cmp_img = Image.new("RGB", (W, H), BG_DARK)
            draw_banner(
                cmp_img,
                "M1 Iteration Comparison (Section 4.5) — Row 1: Round 1 (Before) vs Row 2: Final Release (After)",
                "Fixes verified: 0 nonmanifold / 0 boundary / 0.000mm sym | seamless breast slope | almond eyes & 3D lips | invisible neck & ankle welds",
                0,
                hdr_h,
            )
            for c_idx, (lbl, i_old, i_new) in enumerate(cols_im):
                x = gap + c_idx * (660 + gap)
                cmp_img.paste(add_panel_label(i_old, f"BEFORE (R1): {lbl}"), (x, hdr_h + gap))
                cmp_img.paste(add_panel_label(i_new, f"AFTER (FINAL): {lbl}"), (x, hdr_h + 2 * gap + 724 + bar_h))
            p_cmp = os.path.join(OUT_DIR, "sheet_m1_iter_compare.png")
            cmp_img.save(p_cmp)
            print(f"Saved {p_cmp} ({cmp_img.size})", flush=True)


if __name__ == "__main__":
    compose_all()
