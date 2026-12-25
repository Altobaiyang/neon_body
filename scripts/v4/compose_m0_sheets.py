#!/usr/bin/env python3
"""Compose M0 QA contact sheets with exact landmark rulers, side plumb lines, A/B diff, and photo overlays."""
import json
import os
from PIL import Image, ImageDraw, ImageFilter, ImageChops

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
M0_DIR = os.path.join(REPO_DIR, "qa", "v4", "m0")
RAW_DIR = os.path.join(M0_DIR, "raw")
CROP_DIR = os.path.join(M0_DIR, "crops")
METRICS_PATH = os.path.join(M0_DIR, "m0_metrics.json")


def alpha_bbox(im):
    """Return (x0, y0, x1, y1) bounding box of non-transparent pixels."""
    a = im.split()[-1]
    return a.getbbox()


def extract_contour(im, color=(0, 255, 220), thickness=2):
    """Build crisp RGBA contour outline around non-transparent silhouette of im."""
    a = im.split()[-1]
    # Binarize alpha
    mask = a.point(lambda p: 255 if p > 80 else 0)
    dil = mask.filter(ImageFilter.MaxFilter(2 * thickness + 1))
    edge = ImageChops.subtract(dil, mask)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    solid = Image.new("RGBA", im.size, (*color, 255))
    out.paste(solid, (0, 0), edge)
    return out


def tint_rgba(im, tint_rgb, opacity=0.42):
    """Keep shading luminance of im, tint slightly toward tint_rgb, and scale alpha by opacity."""
    rgb = im.convert("RGB")
    a = im.split()[-1]
    tint_im = Image.new("RGB", im.size, tint_rgb)
    blended = Image.blend(rgb, tint_im, 0.35)
    a_scaled = a.point(lambda p: int(p * opacity))
    return Image.merge("RGBA", (*blended.split(), a_scaled))


def z_to_ortho_y(z_m, img_h, z_mid=0.85, ortho_scale=1.92):
    """Exact mapping from world Z (m) to pixel Y for VERTICAL ortho camera."""
    z_top = z_mid + 0.5 * ortho_scale
    return int(round((z_top - z_m) / ortho_scale * img_h))


def build_ortho6_sheet(tier_tag, tier_label, metrics_tier, out_path):
    """Compose 6-view standard orthographic sheet with exact horizontal landmark rulers & side plumb line."""
    views = [
        ("front", "FRONT (Rest A-Pose)"),
        ("back", "BACK (Rest A-Pose)"),
        ("right", "SIDE (Facing Right + Plumb)"),
        ("left", "SIDE (Facing Left + Plumb)"),
        ("front34", "FRONT 3/4"),
        ("back34", "BACK 3/4"),
    ]
    cw, ch = 560, 896
    hdr_h = 46
    ftr_h = 76
    sheet = Image.new("RGB", (cw * 6, hdr_h + ch + ftr_h), (26, 28, 32))
    draw = ImageDraw.Draw(sheet)

    g = metrics_tier["global_cm"]
    s = metrics_tier["sections"]
    title = (
        f"M0 Level-1 Ortho 6-Views -- {tier_label} | H={g['height_cm']}cm Head={g['head_height_cm']}cm ({g['head_to_body_ratio']}H) "
        f"Sh={g['shoulder_max_width_cm']}cm Waist={s['waist_min']['width_cm']}x{s['waist_min']['depth_cm']}cm (D/W={s['waist_min']['d_over_w']}, C={s['waist_min']['circ_convex_cm']}) "
        f"Hip={g['hip_max_width_cm']}cm@{g['hip_max_z_cm']}cm (C={s['hip_peak']['circ_convex_cm']}, WHR_W={g['whr_width']}, WHR_C={g['whr_circ']})"
    )
    draw.text((16, 14), title, fill=(240, 244, 248))

    landmarks = [
        (1.700, "170.0 Crown"),
        (1.464, "146.4 Chin"),
        (1.400, "140.0 Acrom"),
        (1.225, "122.5 Bust"),
        (1.075, "107.5 Waist"),
        (0.875, "87.5 HipJnt"),
        (0.855, "85.5 HipPk"),
        (0.780, "78.0 Crotch"),
        (0.680, "68.0 Quad"),
        (0.465, "46.5 Knee"),
        (0.345, "34.5 Calf"),
        (0.075, "7.5 Ankle"),
        (0.000, "0.0 Sole"),
    ]

    for idx, (vkey, vtitle) in enumerate(views):
        p = os.path.join(RAW_DIR, f"ortho_{tier_tag}_{vkey}.png")
        im = Image.open(p).convert("RGBA").resize((cw, ch), Image.LANCZOS)
        bg = Image.new("RGBA", (cw, ch), (34, 37, 42, 255))
        comp = Image.alpha_composite(bg, im).convert("RGB")
        ox = idx * cw
        oy = hdr_h
        sheet.paste(comp, (ox, oy))
        draw.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], outline=(58, 62, 70), width=1)
        draw.text((ox + 12, oy + 8), vtitle, fill=(220, 230, 245))

        if vkey in ("front", "back", "right", "left"):
            for zm, ltxt in landmarks:
                yy = oy + z_to_ortho_y(zm, ch)
                col_line = (80, 200, 140) if zm in (1.700, 1.075, 0.855, 0.780, 0.000) else (75, 85, 98)
                draw.line([(ox, yy), (ox + cw, yy)], fill=col_line, width=1)
                if idx == 0:
                    draw.text((ox + 6, yy - 11), ltxt, fill=(130, 245, 185))

        if vkey in ("right", "left"):
            cx_plumb = ox + cw // 2
            draw.line([(cx_plumb, oy + 20), (cx_plumb, oy + ch - 20)], fill=(255, 90, 90), width=2)
            draw.text((cx_plumb + 6, oy + 26), "Plumb y=0", fill=(255, 120, 120))

    f1 = (
        f"Neck={s['neck_min']['width_cm']}x{s['neck_min']['depth_cm']}cm (C={s['neck_min']['circ_convex_cm']}) | "
        f"Bust convex={s['bust_peak']['circ_convex_cm']}cm / mesh={s['bust_peak']['circ_mesh_cm']}cm | "
        f"Underbust={s['underbust']['circ_convex_cm']}cm | GluteProj={g['glute_back_proj_cm']}cm | "
        f"Crotch={g['crotch_z_cm']}cm (Hip-Crotch={g['hip_joint_minus_crotch_cm']}cm)"
    )
    f2 = (
        f"Thigh={s['thigh_single']['width_cm']}cm / C={s['thigh_single']['circ_convex_cm']}cm (RestGap={g['inner_thigh_min_gap_mm']}mm@{g['inner_thigh_min_gap_z_cm']}cm) | "
        f"Knee={s['knee_single']['circ_convex_cm']}cm | Calf={s['calf_single']['circ_convex_cm']}cm | Ankle={s['ankle_single']['circ_convex_cm']}cm | "
        f"Foot={g['foot_len_cm']}x{g['foot_width_cm']}cm | Sym={metrics_tier['geometry']['max_sym_err_mm']}mm | "
        f"ALL_PASS={metrics_tier['all_pass']} Failed={metrics_tier['failed_checks']}"
    )
    draw.text((16, hdr_h + ch + 14), f1, fill=(215, 225, 235))
    draw.text((16, hdr_h + ch + 40), f2, fill=(140, 245, 175) if metrics_tier["all_pass"] else (255, 190, 110))
    sheet.save(out_path)
    print(f"Saved {out_path}")


def build_ab_compare_sheet(metrics_a, metrics_b, out_path):
    """Side-by-side Tier A vs Tier B + direct Cyan/Magenta silhouette diff overlay."""
    views = [("front", "FRONT"), ("right", "SIDE"), ("back", "BACK"), ("back34", "BACK 3/4")]
    cw, ch = 500, 800
    hdr_h = 44
    sheet = Image.new("RGB", (cw * 4, hdr_h + ch * 3), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (16, 13),
        "M0 Tier A (Strict Photo, Cyan) vs Tier B (Refined Core, Magenta) -- Orthographic Rest Pose Comparison & Silhouette Diff",
        fill=(240, 244, 248),
    )

    for col, (vkey, vtitle) in enumerate(views):
        im_a = Image.open(os.path.join(RAW_DIR, f"ortho_tierA_{vkey}.png")).convert("RGBA").resize((cw, ch), Image.LANCZOS)
        im_b = Image.open(os.path.join(RAW_DIR, f"ortho_tierB_{vkey}.png")).convert("RGBA").resize((cw, ch), Image.LANCZOS)

        for row, (im_src, lbl) in enumerate([
            (im_a, f"Tier A ({vtitle}) -- W={metrics_a['sections']['waist_min']['width_cm']} H={metrics_a['global_cm']['hip_max_width_cm']}"),
            (im_b, f"Tier B ({vtitle}) -- W={metrics_b['sections']['waist_min']['width_cm']} H={metrics_b['global_cm']['hip_max_width_cm']}"),
        ]):
            bg = Image.new("RGBA", (cw, ch), (34, 37, 42, 255))
            comp = Image.alpha_composite(bg, im_src).convert("RGB")
            ox, oy = col * cw, hdr_h + row * ch
            sheet.paste(comp, (ox, oy))
            draw.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], outline=(55, 60, 68), width=1)
            draw.text((ox + 10, oy + 8), lbl, fill=(110, 235, 255) if row == 0 else (255, 145, 225))

        bg = Image.new("RGBA", (cw, ch), (28, 30, 35, 255))
        base_sil = tint_rgba(im_b, (120, 125, 135), opacity=0.40)
        ca = extract_contour(im_a, color=(0, 235, 255), thickness=2)
        cb = extract_contour(im_b, color=(255, 70, 210), thickness=2)
        diff = Image.alpha_composite(bg, base_sil)
        diff = Image.alpha_composite(diff, ca)
        diff = Image.alpha_composite(diff, cb).convert("RGB")
        ox, oy = col * cw, hdr_h + 2 * ch
        sheet.paste(diff, (ox, oy))
        draw.rectangle([ox, oy, ox + cw - 1, oy + ch - 1], outline=(55, 60, 68), width=1)
        draw.text((ox + 10, oy + 8), f"DIFF ({vtitle}): Cyan=Tier A | Magenta=Tier B", fill=(240, 240, 245))

    sheet.save(out_path)
    print(f"Saved {out_path}")


def overlay_model_on_photo(photo_im, model_rgba, y_top_frac, y_bot_frac, x_center_frac,
                           model_sub_bot_frac=1.0, tint_rgb=(0, 220, 255), contour_rgb=(0, 255, 230),
                           fixed_model_span_px=None):
    """Scale and align rendered RGBA model onto photo using crown & lower landmark pixel fractions."""
    pw, ph = photo_im.size
    bbox = alpha_bbox(model_rgba)
    if bbox is None:
        return photo_im.convert("RGB")
    mx0, my0, mx1, my1 = bbox
    full_mh = my1 - my0
    eff_mh = fixed_model_span_px if fixed_model_span_px is not None else max(1, int(round(full_mh * model_sub_bot_frac)))
    target_h = int(round((y_bot_frac - y_top_frac) * ph))
    scale = target_h / float(eff_mh)

    crop_m = model_rgba.crop((mx0, my0, mx1, my1))
    new_w = max(1, int(round(crop_m.width * scale)))
    new_h = max(1, int(round(crop_m.height * scale)))
    resized = crop_m.resize((new_w, new_h), Image.LANCZOS)

    canvas_m = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    px = int(round(x_center_frac * pw - new_w * 0.5))
    py = int(round(y_top_frac * ph))
    canvas_m.paste(resized, (px, py))

    tinted = tint_rgba(canvas_m, tint_rgb, opacity=0.34)
    contour = extract_contour(canvas_m, color=contour_rgb, thickness=2)

    out = photo_im.convert("RGBA")
    out = Image.alpha_composite(out, tinted)
    out = Image.alpha_composite(out, contour)
    return out.convert("RGB")


def build_photo_overlay_sheet(out_path):
    """Build 3-row x 6-col smartphone mirror-selfie perspective photo overlay sheet."""
    # (title, crop_file, persp_key, y_top, y_bot, x_center, model_sub_bot_frac, fixed_span_px)
    # Note for head_side: ortho_scale=0.34m on 720px height -> head height 0.236m = 500 px exact!
    panels = [
        ("05 Front (Olive)", "ref_front_05_olive.png", "front", 0.125, 0.925, 0.490, 1.00, None),
        ("06 Front (Black)", "ref_front_06_black.png", "front", 0.205, 0.903, 0.448, 1.00, None),
        ("06 Side (Leopard)", "ref_side_06_leopard.png", "side", 0.032, 0.855, 0.376, 0.726, None),
        ("06 Back-3/4 (Brown)", "ref_back34_06_brown.png", "back34", 0.130, 0.985, 0.446, 0.955, None),
        ("04 Back (Biceps)", "ref_back_04_biceps.png", "back", 0.205, 0.972, 0.475, 1.00, None),
        ("03 Head Profile", "ref_head_03_side.png", "head_side", 0.398, 0.638, 0.536, 1.00, int(round(0.236 / 0.34 * 720))),
    ]

    pw, ph = 359, 480
    hdr_h = 46
    row_lbl_h = 26
    sheet = Image.new("RGB", (pw * len(panels), hdr_h + (ph + row_lbl_h) * 3), (22, 24, 28))
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (14, 14),
        "M0 Smartphone Mirror-Selfie Perspective Overlay (f=26mm, z_cam=1.20m, d=3.6m) -- Row 1: @rikkecarine Photos | Row 2: Tier A (Cyan) | Row 3: Tier B (Magenta)",
        fill=(242, 245, 250),
    )

    for col, (ptitle, cfile, pkey, yt, yb, xc, sub_f, fspan) in enumerate(panels):
        photo = Image.open(os.path.join(CROP_DIR, cfile)).convert("RGB")
        if photo.size != (pw, ph):
            photo = photo.resize((pw, ph), Image.LANCZOS)

        ox = col * pw
        oy0 = hdr_h
        draw.text((ox + 8, oy0 + 5), f"REF: {ptitle}", fill=(230, 235, 240))
        sheet.paste(photo, (ox, oy0 + row_lbl_h))

        ma = Image.open(os.path.join(RAW_DIR, f"persp_tierA_{pkey}.png")).convert("RGBA")
        ov_a = overlay_model_on_photo(
            photo, ma, yt, yb, xc, model_sub_bot_frac=sub_f,
            tint_rgb=(40, 220, 255), contour_rgb=(0, 255, 230), fixed_model_span_px=fspan,
        )
        oy1 = hdr_h + (ph + row_lbl_h)
        draw.text((ox + 8, oy1 + 5), f"Tier A Overlay: {ptitle}", fill=(90, 240, 255))
        sheet.paste(ov_a, (ox, oy1 + row_lbl_h))

        mb = Image.open(os.path.join(RAW_DIR, f"persp_tierB_{pkey}.png")).convert("RGBA")
        ov_b = overlay_model_on_photo(
            photo, mb, yt, yb, xc, model_sub_bot_frac=sub_f,
            tint_rgb=(255, 95, 210), contour_rgb=(255, 90, 220), fixed_model_span_px=fspan,
        )
        oy2 = hdr_h + 2 * (ph + row_lbl_h)
        draw.text((ox + 8, oy2 + 5), f"Tier B Overlay: {ptitle}", fill=(255, 130, 230))
        sheet.paste(ov_b, (ox, oy2 + row_lbl_h))

    sheet.save(out_path)
    print(f"Saved {out_path}")


def main():
    with open(METRICS_PATH, "r", encoding="utf-8") as f:
        metrics = json.load(f)
    ma = metrics["tiers"]["tier_A"]
    mb = metrics["tiers"]["tier_B"]
    build_ortho6_sheet("tierA", "Tier A (Strict Original Photo)", ma, os.path.join(M0_DIR, "sheet_m0_tierA_ortho6.png"))
    build_ortho6_sheet("tierB", "Tier B (Refined Core, Recommended)", mb, os.path.join(M0_DIR, "sheet_m0_tierB_ortho6.png"))
    build_ab_compare_sheet(ma, mb, os.path.join(M0_DIR, "sheet_m0_AB_compare.png"))
    build_photo_overlay_sheet(os.path.join(M0_DIR, "sheet_m0_photo_overlay.png"))


if __name__ == "__main__":
    main()
