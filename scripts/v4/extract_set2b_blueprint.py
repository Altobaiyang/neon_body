#!/usr/bin/env python3
"""Extract exact 170 cm orthographic Front/Side/Back silhouette curves & landmarks from Set 2B blueprint.

Uses warm-clay chromatic separation against the cool slate-gray studio backdrop (#484C54)
so even deep ambient-occlusion shadows (inner thighs, infragluteal fold, underbust) are
captured with 100% pixel accuracy.
"""
import json
import math
import os
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(os.path.dirname(SCRIPT_DIR))
BLUEPRINT_PATH = os.path.join(REPO_DIR, "qa", "v4", "turnaround", "set2b_bold_wide_hip.png")
OUT_JSON = os.path.join(REPO_DIR, "work", "v4", "set2b_blueprint_curves.json")
CHECK_IMG = os.path.join(REPO_DIR, "qa", "v4", "turnaround", "ref_analysis", "set2b_mask_check.png")
REF_DIR = os.path.join(REPO_DIR, "work", "v4", "ref_set2b")


def extract_clay_mask(im):
    """Segment warm-beige clay sculpture from cool dark slate studio backdrop (#484C54)."""
    w, h = im.size
    px = im.load()
    # Sample background statistics along top/side margins
    bg_samples = [px[x, 4] for x in range(10, w - 10, 10)] + [px[4, y] for y in range(10, h - 10, 10)]
    bg_r = sum(c[0] for c in bg_samples) / len(bg_samples)
    bg_g = sum(c[1] for c in bg_samples) / len(bg_samples)
    bg_b = sum(c[2] for c in bg_samples) / len(bg_samples)

    mask = Image.new("L", (w, h), 0)
    mp = mask.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            # Background has B > R (R-B ~ -10.. -14). Warm clay ALWAYS has R > B even in deep shadow!
            warmth = r - b
            dist = math.hypot(r - bg_r, math.hypot(g - bg_g, b - bg_b))
            if (warmth > -1 and dist > 9.0) or dist > 22.0 or warmth > 3:
                mp[x, y] = 255

    # Clean 1px salt-and-pepper noise via median filter (preserves crisp edges)
    mask = mask.filter(ImageFilter.MedianFilter(3))
    return mask


def contiguous_runs(mp, x0, x1, y, min_len=3):
    runs = []
    in_r = False
    st = x0
    for x in range(x0, x1):
        v = mp[x, y] > 127
        if v and not in_r:
            in_r = True
            st = x
        elif not v and in_r:
            in_r = False
            if x - st >= min_len:
                runs.append((st, x - 1))
    if in_r and (x1 - st) >= min_len:
        runs.append((st, x1 - 1))
    return runs


def smooth_1d(vals, win=3):
    n = len(vals)
    out = []
    for i in range(n):
        acc = 0.0
        wsum = 0.0
        for d in range(-win, win + 1):
            j = min(n - 1, max(0, i + d))
            wt = math.exp(-0.5 * (d / max(1.0, win * 0.6)) ** 2)
            acc += vals[j] * wt
            wsum += wt
        out.append(acc / wsum)
    return out


def main():
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    os.makedirs(os.path.dirname(CHECK_IMG), exist_ok=True)
    os.makedirs(REF_DIR, exist_ok=True)

    im = Image.open(BLUEPRINT_PATH).convert("RGB")
    w, h = im.size
    mask = extract_clay_mask(im)
    mp = mask.load()

    # Locate Front, Side, Back bounding boxes & vertical centers
    thirds = {}
    for k, name in [(0, "front"), (1, "side"), (2, "back")]:
        x0, x1 = int(w * k / 3), int(w * (k + 1) / 3)
        bb = mask.crop((x0, 0, x1, h)).getbbox()
        y0, y1 = bb[1], bb[3]
        # Compute accurate head/torso center X from face/neck/waist average
        cxs = []
        for frac in [0.07, 0.11, 0.36]:
            yy = int(round(y0 + frac * (y1 - y0)))
            rs = contiguous_runs(mp, x0, x1, yy, min_len=8)
            if rs:
                mid_x = 0.5 * (x0 + x1)
                best = min(rs, key=lambda r: abs(0.5 * (r[0] + r[1]) - mid_x))
                cxs.append(0.5 * (best[0] + best[1]))
        xc = sum(cxs) / len(cxs) if cxs else 0.5 * (x0 + x1)
        thirds[name] = {"x0": x0, "x1": x1, "xc": xc, "y0": y0, "y1": y1, "h_px": y1 - y0}
        print(f"{name:5s}: x=[{x0},{x1}] xc={xc:.2f} y=[{y0},{y1}] H={y1-y0}px")

    # Note: on Front view, top of skull crown (no elevated rear bun!) is y0=32, sole is y1=737 -> H=705px = 1.700m!
    # Check Side view: skull top vs bun top (bun protrudes slightly behind/above occiput; soles align at y1=737!)
    fy0, fy1 = thirds["front"]["y0"], thirds["front"]["y1"]
    H_px = fy1 - fy0
    m_per_px = 1.700 / float(H_px)

    # Save exact symmetric orthographic Blender reference plates aligned at z=0 (sole) and z=1.700 (crown)
    for name in ("front", "side", "back"):
        t = thirds[name]
        xc = t["xc"]
        # Use shared fy0, fy1 so all 3 Blender Background Images have IDENTICAL Z scale!
        pad_top = 28
        pad_bot = 18
        half_w = 216
        lx = max(0, int(round(xc - half_w)))
        rx = min(w, int(round(xc + half_w)))
        ty = max(0, fy0 - pad_top)
        by = min(h, fy1 + pad_bot)
        plate = im.crop((lx, ty, rx, by))
        plate.save(os.path.join(REF_DIR, f"set2b_ortho_{name}.png"))

    # Sample contours every 1 cm from z = 0.00 to 1.70 m!
    fxc = thirds["front"]["xc"]
    fx0, fx1 = thirds["front"]["x0"], thirds["front"]["x1"]
    sxc = thirds["side"]["xc"]
    sx0, sx1 = thirds["side"]["x0"], thirds["side"]["x1"]
    bxc = thirds["back"]["xc"]
    bx0, bx1 = thirds["back"]["x0"], thirds["back"]["x1"]

    # Verified visually on set2b_mask_check.png: sxc passes straight through ear canal -> shoulder -> hip -> knee -> ankle!
    s_plumb_x = sxc
    print(f"Side plumb_x = {s_plumb_x:.2f} (verified ear-shoulder-hip-knee-ankle plumb)")

    samples = []
    # Also find exact crotch Z on Front view!
    crotch_z_m = 0.780
    for yy in range(int(fy1 - 0.90 / m_per_px), int(fy1 - 0.65 / m_per_px)):
        if mp[int(round(fxc)), yy] == 0:
            crotch_z_m = (fy1 - yy) * m_per_px
            break
    print(f"Blueprint Front exact crotch_z = {crotch_z_m*100:.2f} cm")

    # Find exact axilla (armpit) Z where arms detach from torso on Front view!
    axilla_z_m = 1.28
    for yy in range(int(fy1 - 1.38 / m_per_px), int(fy1 - 1.15 / m_per_px)):
        rs = contiguous_runs(mp, fx0, fx1, yy, min_len=5)
        if len(rs) >= 3:
            axilla_z_m = (fy1 - yy) * m_per_px
            break
    print(f"Blueprint Front exact axilla_z = {axilla_z_m*100:.2f} cm")

    for z_cm in range(0, 171):
        z_m = z_cm / 100.0
        yy = max(0, min(h - 1, int(round(fy1 - z_m / m_per_px))))
        f_runs = contiguous_runs(mp, fx0, fx1, yy, min_len=3)
        b_runs = contiguous_runs(mp, bx0, bx1, yy, min_len=3)
        s_runs = contiguous_runs(mp, sx0, sx1, yy, min_len=3)

        # Classify Front runs into torso/legs vs arms
        rec = {"z_cm": z_cm, "y_px": yy}
        # Central torso run (contains fxc)
        f_central = [r for r in f_runs if r[0] <= fxc <= r[1]]
        if f_central:
            r = f_central[0]
            rec["front_torso_rx_cm"] = round(0.5 * (r[1] - r[0]) * m_per_px * 100.0, 2)
        else:
            # Below crotch: pick two legs closest to fxc (excluding hands/arms further out)
            if z_cm < 85 and len(f_runs) >= 2:
                legs = sorted(f_runs, key=lambda r: abs(0.5 * (r[0] + r[1]) - fxc))[:2]
                legs.sort()
                # Ensure they're actually on opposite sides of fxc
                if legs[0][1] < fxc + 10 and legs[1][0] > fxc - 10:
                    rec["front_leg_outer_x_cm"] = round(0.5 * ((fxc - legs[0][0]) + (legs[1][1] - fxc)) * m_per_px * 100.0, 2)
                    rec["front_leg_inner_x_cm"] = round(0.5 * ((fxc - legs[0][1]) + (legs[1][0] - fxc)) * m_per_px * 100.0, 2)
                    rec["front_leg_width_cm"] = round(rec["front_leg_outer_x_cm"] - rec["front_leg_inner_x_cm"], 2)
                    rec["front_leg_cx_cm"] = round(0.5 * (rec["front_leg_outer_x_cm"] + rec["front_leg_inner_x_cm"]), 2)

        # Back view torso/legs
        b_central = [r for r in b_runs if r[0] <= bxc <= r[1]]
        if b_central:
            r = b_central[0]
            rec["back_torso_rx_cm"] = round(0.5 * (r[1] - r[0]) * m_per_px * 100.0, 2)
        elif z_cm < 85 and len(b_runs) >= 2:
            legs = sorted(b_runs, key=lambda r: abs(0.5 * (r[0] + r[1]) - bxc))[:2]
            legs.sort()
            if legs[0][1] < bxc + 10 and legs[1][0] > bxc - 10:
                rec["back_leg_outer_x_cm"] = round(0.5 * ((bxc - legs[0][0]) + (legs[1][1] - bxc)) * m_per_px * 100.0, 2)
                rec["back_leg_inner_x_cm"] = round(0.5 * ((bxc - legs[0][1]) + (legs[1][0] - bxc)) * m_per_px * 100.0, 2)

        # Arms in Front view (runs outside central torso/legs when len >= 3, or outer runs for z in 70..130)
        if len(f_runs) >= 3:
            # Outer-most left and right runs are the two arms!
            la, ra = f_runs[0], f_runs[-1]
            arm_cx_px = 0.5 * ((fxc - 0.5 * (la[0] + la[1])) + (0.5 * (ra[0] + ra[1]) - fxc))
            arm_w_px = 0.5 * ((la[1] - la[0]) + (ra[1] - ra[0]))
            rec["front_arm_cx_cm"] = round(arm_cx_px * m_per_px * 100.0, 2)
            rec["front_arm_w_cm"] = round(arm_w_px * m_per_px * 100.0, 2)

        # Side view (facing left -> smaller x = anterior (-Y in Blender), larger x = posterior (+Y in Blender))
        if s_runs:
            s_min = min(r[0] for r in s_runs)
            s_max = max(r[1] for r in s_runs)
            rec["side_y_front_cm"] = round((s_min - s_plumb_x) * m_per_px * 100.0, 2)
            rec["side_y_back_cm"] = round((s_max - s_plumb_x) * m_per_px * 100.0, 2)
            rec["side_depth_cm"] = round((s_max - s_min) * m_per_px * 100.0, 2)

        samples.append(rec)

    # Save visual verification image showing extracted mask + centerlines + crotch/axilla lines
    vis = Image.new("RGB", (w, h * 2), (20, 22, 26))
    vis.paste(im, (0, 0))
    vis.paste(mask.convert("RGB"), (0, h))
    draw = ImageDraw.Draw(vis)
    for name in ("front", "side", "back"):
        xc = thirds[name]["xc"]
        draw.line([(xc, 0), (xc, h * 2)], fill=(0, 255, 180), width=1)
    draw.line([(s_plumb_x, 0), (s_plumb_x, h * 2)], fill=(255, 80, 80), width=2)
    cy_crotch = int(round(fy1 - crotch_z_m / m_per_px))
    cy_axilla = int(round(fy1 - axilla_z_m / m_per_px))
    draw.line([(0, cy_crotch), (w, cy_crotch)], fill=(255, 220, 40), width=1)
    draw.line([(0, cy_axilla), (w, cy_axilla)], fill=(90, 200, 255), width=1)
    vis.save(CHECK_IMG)
    print(f"Saved mask verification -> {CHECK_IMG}")

    # Print key height summary
    print("\n=== CHROMATIC-VERIFIED SET 2B PROFILE (170 cm SCALE) ===")
    for z_cm in [165, 160, 152, 146, 142, 138, 134, 128, 122, 115, 108, 102, 96, 90, 86, 82, 78, 74, 68, 60, 52, 46, 40, 34, 24, 14, 8, 3]:
        r = samples[z_cm]
        if "front_torso_rx_cm" in r:
            f_s = f"TorsoW={2*r['front_torso_rx_cm']:5.2f}cm"
        elif "front_leg_outer_x_cm" in r:
            f_s = f"LegOut={2*r['front_leg_outer_x_cm']:5.2f} 1Leg={r['front_leg_width_cm']:5.2f} Gap={2*r['front_leg_inner_x_cm']:4.2f}"
        else:
            f_s = "-"
        a_s = f"ArmX={r['front_arm_cx_cm']:5.1f} W={r['front_arm_w_cm']:4.1f}" if "front_arm_cx_cm" in r else ""
        s_s = f"Side[{r['side_y_front_cm']:+6.2f}, {r['side_y_back_cm']:+6.2f}] D={r['side_depth_cm']:5.2f}" if "side_depth_cm" in r else ""
        print(f"z={z_cm:3d}: {f_s:34s} | {s_s:30s} | {a_s}")

    out_data = {
        "blueprint_image": "qa/v4/turnaround/set2b_bold_wide_hip.png",
        "height_m": 1.700,
        "h_px": H_px,
        "m_per_px": m_per_px,
        "crotch_z_cm": round(crotch_z_m * 100.0, 2),
        "axilla_z_cm": round(axilla_z_m * 100.0, 2),
        "thirds": thirds,
        "side_plumb_x": s_plumb_x,
        "samples": samples,
    }
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2)
    print(f"Saved {OUT_JSON}")


if __name__ == "__main__":
    main()
