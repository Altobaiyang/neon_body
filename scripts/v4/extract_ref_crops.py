#!/usr/bin/env python3
"""Extract clean individual reference panels from @rikkecarine Instagram grid screenshots."""
import os
from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REF_DIR = os.path.join(REPO, "references", "original_images")
OUT_DIR = os.path.join(REPO, "qa", "v4", "m0", "crops")
os.makedirs(OUT_DIR, exist_ok=True)


def find_grid_bounds(im):
    """Detect white vertical & horizontal divider lines between IG grid tiles."""
    rgb = im.convert("RGB")
    w, h = rgb.size
    px = rgb.load()

    def is_white(c):
        return c[0] > 235 and c[1] > 235 and c[2] > 235

    # Vertical white columns (>60% white pixels)
    v_white = []
    for x in range(w):
        cnt = sum(1 for y in range(0, h, 4) if is_white(px[x, y]))
        if cnt > (h / 4) * 0.60:
            v_white.append(x)

    # Horizontal white rows (>60% white pixels)
    h_white = []
    for y in range(h):
        cnt = sum(1 for x in range(0, w, 4) if is_white(px[x, y]))
        if cnt > (w / 4) * 0.60:
            h_white.append(y)

    def group_runs(indices, limit):
        if not indices:
            return []
        runs = []
        s = e = indices[0]
        for idx in indices[1:]:
            if idx <= e + 2:
                e = idx
            else:
                runs.append((s, e))
                s = e = idx
        runs.append((s, e))
        # Return spans between runs that are wide enough (>120 px)
        spans = []
        prev = 0
        for rs, re in runs:
            if rs - prev > 120:
                spans.append((prev, rs))
            prev = re + 1
        if limit - prev > 120:
            spans.append((prev, limit))
        return spans

    cols = group_runs(v_white, w)
    rows = group_runs(h_white, h)
    return cols, rows


def main():
    grids = {
        "03": os.path.join(REF_DIR, "03_rikkecarine_ig_grid2_front_back_quads.png"),
        "04": os.path.join(REF_DIR, "04_rikkecarine_ig_grid3_double_biceps_back.png"),
        "05": os.path.join(REF_DIR, "05_rikkecarine_ig_grid4_fullbody_side.png"),
        "06": os.path.join(REF_DIR, "06_rikkecarine_ig_grid5_glute_back_side.png"),
    }
    bounds = {}
    for k, path in grids.items():
        im = Image.open(path)
        cols, rows = find_grid_bounds(im)
        bounds[k] = (im, cols, rows)
        print(f"Grid {k}: cols={cols}, rows={rows}")

    # Map (grid, row_idx, col_idx) -> output filename (0-indexed among >120px spans)
    targets = [
        ("05", 1, 0, "ref_front_05_olive.png"),
        ("06", 0, 1, "ref_front_06_black.png"),
        ("03", 1, 3, "ref_front_03_quads.png"),
        ("06", 0, 3, "ref_side_06_leopard.png"),
        ("06", 0, 2, "ref_back34_06_brown.png"),
        ("04", 1, 4, "ref_back_04_biceps.png"),
        ("03", 0, 1, "ref_head_03_side.png"),
        ("03", 1, 0, "ref_head_03_front.png"),
    ]

    crops = []
    for k, r, c, out_name in targets:
        im, cols, rows = bounds[k]
        x0, x1 = cols[c]
        y0, y1 = rows[r]
        crop = im.crop((x0 + 2, y0 + 2, x1 - 2, y1 - 2))
        out_path = os.path.join(OUT_DIR, out_name)
        crop.save(out_path)
        print(f"Saved {out_name}: {crop.size} from ({x0},{y0})-({x1},{y1})")
        crops.append((out_name, crop))

    # Build quick calibration contact sheet with 10% horizontal ruler lines
    cell_w, cell_h = 360, 480
    sheet = Image.new("RGB", (cell_w * 4, cell_h * 2), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for idx, (name, crop) in enumerate(crops):
        row = idx // 4
        col = idx % 4
        im_r = crop.copy()
        im_r.thumbnail((cell_w - 16, cell_h - 34), Image.LANCZOS)
        ox = col * cell_w + (cell_w - im_r.width) // 2
        oy = row * cell_h + 26 + (cell_h - 34 - im_r.height) // 2
        sheet.paste(im_r, (ox, oy))
        draw.text((col * cell_w + 10, row * cell_h + 6), f"{name} ({crop.width}x{crop.height})", fill=(235, 235, 240))
        # Draw 10% y-fraction guide ticks on image
        for frac in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]:
            yy = int(oy + im_r.height * frac)
            draw.line([(ox, yy), (ox + 22, yy)], fill=(0, 255, 180), width=1)
            draw.text((ox + 24, yy - 6), f"{frac:.1f}", fill=(0, 255, 180))
    sheet_path = os.path.join(OUT_DIR, "_crops_preview.png")
    sheet.save(sheet_path)
    print(f"Preview saved: {sheet_path}")


if __name__ == "__main__":
    main()
