"""Bake all ReLieF BG/CG JPEGs (432x243 q22) and FG sprite bodies + expression patches (scale 0.3375)."""
import importlib.util
import json
import pathlib
import sys
from PIL import Image, ImageOps

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
CONV_DIR = ROOT / "converted"
IMG_OUT = ROOT / "src/common/images"
PATCH_TMP = ROOT / "probe/raw_patches"
SPRITE_REP = ROOT / "reports/sprites"
STOP1_REP = ROOT / "reports/stop1"

for d in (IMG_OUT / "bg", IMG_OUT / "cg", IMG_OUT / "fg", PATCH_TMP, SPRITE_REP, STOP1_REP):
    d.mkdir(parents=True, exist_ok=True)

for old in list(IMG_OUT.rglob("*")) + list(PATCH_TMP.rglob("*")):
    if old.is_file():
        old.unlink()

spec = importlib.util.spec_from_file_location("a0", ROOT / "tools/analyze_stop0.py")
a0 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a0)

SCALE = 432.0 / 1280.0  # 0.3375
WATCH_W = 432
WATCH_H = 243
import os
BG_JPEG_QUALITY = int(os.environ.get("RELIEF_BG_Q", "52"))
CG_JPEG_QUALITY = int(os.environ.get("RELIEF_CG_Q", "62"))
BODY_MODE = os.environ.get("RELIEF_BODY_MODE", "p256")  # 'p256' or 'rgba'

SLOT_PC_COORDS = {
    "c": {"layer": 1, "pc_left": 62, "pc_top": 10},
    "l": {"layer": 2, "pc_left": -283, "pc_top": 10},
    "r": {"layer": 3, "pc_left": 426, "pc_top": 10},
    "cl": {"layer": 4, "pc_left": -180, "pc_top": 10},
    "cr": {"layer": 5, "pc_left": 302, "pc_top": 10},
    "drive": {"layer": 7, "pc_left": -400, "pc_top": 250},
}


def build_gamma_lut(gamma: float, ceil_val: int) -> list[int]:
    lut = []
    for i in range(256):
        v = round(((i / 255.0) ** (1.0 / gamma)) * ceil_val)
        lut.append(max(0, min(255, v)))
    return lut


LUT_NIGHT = [round(i * 230 / 255.0) for i in range(256)]
LUT_EVENING_R = build_gamma_lut(1.2, 255)
LUT_ID = list(range(256))


def apply_mask_and_flip(im: Image.Image, mask: str, fliplr: bool) -> Image.Image:
    if mask == "よる":
        r, g, b, a = im.split()
        r = r.point(LUT_NIGHT)
        g = g.point(LUT_NIGHT)
        b = b.point(LUT_NIGHT)
        im = Image.merge("RGBA", (r, g, b, a))
    elif mask == "ゆう":
        r, g, b, a = im.split()
        r = r.point(LUT_EVENING_R)
        im = Image.merge("RGBA", (r, g, b, a))
    if fliplr:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im


def bake_bg_cg(key: str, item: dict, idx: int) -> dict:
    src_path = pathlib.Path(item["abs"])
    kind = "bg" if item["rel"].lower().startswith("bg/") else "cg"
    sub = f"{idx // 48:02d}/{idx % 48:02d}.jpg"
    out_path = IMG_OUT / kind / sub
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with Image.open(src_path) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        if abs((w / h) - (WATCH_W / WATCH_H)) < 0.02:
            fitted = rgb.resize((WATCH_W, WATCH_H), Image.Resampling.LANCZOS)
        else:
            contained = ImageOps.contain(rgb, (WATCH_W, WATCH_H), Image.Resampling.LANCZOS)
            fitted = Image.new("RGB", (WATCH_W, WATCH_H), (0, 0, 0))
            fitted.paste(contained, ((WATCH_W - contained.width) // 2, (WATCH_H - contained.height) // 2))
        q = CG_JPEG_QUALITY if kind == "cg" else BG_JPEG_QUALITY
        fitted.save(out_path, format="JPEG", quality=q, optimize=True, subsampling=2)

    return {
        "kind": kind,
        "sourceArchive": item["source"],
        "origRel": item["rel"],
        "src": f"/common/images/{kind}/{sub}",
        "width": WATCH_W,
        "height": WATCH_H,
        "bytes": out_path.stat().st_size,
    }


def main():
    _, resolve = a0.build_merged_asset_index()

    # Check graph reachability
    graph = json.loads((CONV_DIR / "graph.json").read_text("utf-8"))
    seen = set()
    q = [graph["initial"]] + [m["node"] for m in graph["memories"]]
    while q:
        cur = q.pop()
        if cur in seen or cur == "@end":
            continue
        seen.add(cur)
        n = graph["nodes"][cur]
        for c in n.get("choices", []):
            q.append(c["to"])
        for nx in n.get("next", []):
            q.append(nx["to"])
    unreachable = set(graph["nodes"].keys()) - seen
    assert not unreachable, f"Unreachable graph nodes: {unreachable}"

    reqs = json.loads((CONV_DIR / "image-requests.json").read_text("utf-8"))
    gal_raw = json.loads((CONV_DIR / "gallery-raw.json").read_text("utf-8"))

    # Union of all unique BG/CG items
    bg_cg_map = {}
    for r in reqs:
        if r["kind"] in ("bg", "cg"):
            bg_cg_map[r["key"]] = r
    for r in gal_raw["uniqueAssets"]:
        bg_cg_map[r["key"]] = r

    image_map = {}
    for idx, (k, item) in enumerate(sorted(bg_cg_map.items())):
        image_map[k] = bake_bg_cg(k, item, idx)

    # Deduplicate sprite bodies and expressions
    sprite_reqs = [r for r in reqs if r["kind"] == "sprite"]
    body_cache = {}
    expr_cache = {}

    for r in sprite_reqs:
        bkey = r["bodyKey"]
        if bkey not in body_cache:
            base = r["base"]
            body_name = r["body"]
            res = resolve(f"FG/{base}/体/{body_name}.png")
            assert isinstance(res, dict), f"Missing FG body: {r}"
            with Image.open(res["abs"]) as bim:
                rgba = bim.convert("RGBA")
                bw, bh = rgba.size
                crop_h = min(bh, 470 if r["drive"] else 710)
                sliced = rgba.crop((0, 0, bw, crop_h))
                sliced = apply_mask_and_flip(sliced, r["mask"], r["fliplr"])
                bb = sliced.getbbox()
                assert bb is not None, f"Empty body bbox: {r}"
                x0, _y0, x1, _y1 = bb
                trimmed = sliced.crop((x0, 0, x1, crop_h))
                ww = max(1, round((x1 - x0) * SCALE))
                wh = max(1, round(crop_h * SCALE))
                resized = trimmed.resize((ww, wh), Image.Resampling.LANCZOS)
                b_idx = len(body_cache)
                rel = f"{b_idx // 48:02d}/b_{b_idx % 48:02d}.png"
                out_p = IMG_OUT / "fg" / rel
                out_p.parent.mkdir(parents=True, exist_ok=True)
                if BODY_MODE == "rgba":
                    resized.save(out_p, format="PNG", optimize=True)
                else:
                    resized.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
                        out_p, format="PNG", optimize=True
                    )
                body_cache[bkey] = {
                    "src": "/common/images/fg/" + rel,
                    "pcCanvasW": bw,
                    "pcCropH": crop_h,
                    "pcTrimX0": x0,
                    "pcTrimX1": x1,
                    "watchOffsetX": round(x0 * SCALE),
                    "width": ww,
                    "height": wh,
                    "bytes": out_p.stat().st_size,
                    "file": f"FG/{base}/体/{body_name}.png",
                }

        ekey = r["exprKey"]
        if ekey not in expr_cache:
            base = r["base"]
            binfo = body_cache[bkey]
            bw, crop_h = binfo["pcCanvasW"], binfo["pcCropH"]
            comp = Image.new("RGBA", (bw, crop_h), (0, 0, 0, 0))
            has_part = False
            for part, fld in [("眉", "mayu"), ("目", "eye"), ("目染めなし", "noeye"), ("口", "mouth"), ("効果", "effect")]:
                val = r.get(fld)
                if not val:
                    continue
                pr = resolve(f"FG/{base}/{part}/{val}")
                assert isinstance(pr, dict), f"Missing FG part {part}/{val}: {r}"
                with Image.open(pr["abs"]) as pim:
                    p_rgba = pim.convert("RGBA")
                    if p_rgba.size != (bw, p_rgba.height):
                        pass
                    p_crop = p_rgba.crop((0, 0, min(bw, p_rgba.width), min(crop_h, p_rgba.height)))
                    if p_crop.size != (bw, crop_h):
                        tmp = Image.new("RGBA", (bw, crop_h), (0, 0, 0, 0))
                        tmp.paste(p_crop, (0, 0))
                        p_crop = tmp
                    comp = Image.alpha_composite(comp, p_crop)
                    has_part = True
            if has_part:
                comp = apply_mask_and_flip(comp, r["mask"], r["fliplr"])
                fbb = comp.getbbox()
            else:
                fbb = None

            if fbb is None:
                expr_cache[ekey] = None
            else:
                fx0, fy0, fx1, fy1 = fbb
                patch_im = comp.crop((fx0, fy0, fx1, fy1))
                pw = max(1, round((fx1 - fx0) * SCALE))
                ph = max(1, round((fy1 - fy0) * SCALE))
                patch_resized = patch_im.resize((pw, ph), Image.Resampling.LANCZOS)
                e_idx = len(expr_cache)
                p_path = PATCH_TMP / f"p_{e_idx:04d}.png"
                patch_resized.save(p_path, format="PNG")
                expr_cache[ekey] = {
                    "tmpPath": str(p_path),
                    "pcFaceBox": [fx0, fy0, fx1, fy1],
                    "pw": pw,
                    "ph": ph,
                }

        binfo = body_cache[bkey]
        einfo = expr_cache[ekey]
        entry = {
            "kind": "sprite",
            "src": binfo["src"],
            "width": binfo["width"],
            "height": binfo["height"],
            "watchOffsetX": binfo["watchOffsetX"],
            "drive": r["drive"],
            "original": {"file": binfo["file"]},
        }
        if einfo is not None:
            fx0, fy0, _fx1, _fy1 = einfo["pcFaceBox"]
            rel_x = round((fx0 - binfo["pcTrimX0"]) * SCALE)
            rel_y = round(fy0 * SCALE)
            entry["patch"] = einfo["tmpPath"]
            entry["patchRect"] = [rel_x, rel_y, einfo["pw"], einfo["ph"]]
        image_map[r["key"]] = entry

    (CONV_DIR / "image-map.json").write_text(json.dumps(image_map, ensure_ascii=False, separators=(",", ":")), "utf-8")

    # Write conversion table (PC -> Watch -> Screen occupied pixels)
    conv_rows = []
    for pos, info in SLOT_PC_COORDS.items():
        pc_l = info["pc_left"]
        pc_t = info["pc_top"]
        # Typical trimmed body width ~400px in PC -> ~135px on watch (with trimX0 ~377 -> watchOffsetX ~127)
        typ_x0 = 377
        typ_w_pc = 380
        w_left_full = round(pc_l * SCALE)
        w_left_trimmed = round((pc_l + typ_x0) * SCALE)
        w_top = round(pc_t * SCALE)
        w_w = round(typ_w_pc * SCALE)
        w_h = round((470 if pos == "drive" else 710) * SCALE)
        vis_x0 = max(0, w_left_trimmed)
        vis_x1 = min(WATCH_W, w_left_trimmed + w_w)
        vis_y0 = max(0, w_top)
        vis_y1 = min(WATCH_H, w_top + w_h)
        conv_rows.append({
            "slot": pos,
            "layer": info["layer"],
            "pc_canvas": "1280x720",
            "pc_layer_size": "1154x1456",
            "pc_left": pc_l,
            "pc_top": pc_t,
            "scale": SCALE,
            "watch_stage": f"{WATCH_W}x{WATCH_H}",
            "watch_untrimmed_left": w_left_full,
            "watch_typical_trimmed_left": w_left_trimmed,
            "watch_top": w_top,
            "watch_typical_size": f"{w_w}x{w_h}",
            "screen_occupied_box": f"[{vis_x0},{vis_y0}]..[{vis_x1},{vis_y1}] ({max(0,vis_x1-vis_x0)}x{max(0,vis_y1-vis_y0)} px)",
        })
    (SPRITE_REP / "conversion_table.json").write_text(json.dumps(conv_rows, ensure_ascii=False, indent=2), "utf-8")

    md = [
        "# 立绘坐标换算表（PC 1280×720 → Watch 432×243，比例 s = 0.3375）",
        "",
        "依据 `scenario/macro.ks` `@chara` / `@drive_mode_in` 与 `system/Config.tjs`（`1280×720`）换算至表盘舞台 `432×243`（对话框下方 `271px`）。",
        "",
        "| 槽位 | 图层 | 原作坐标 `(left, top)` | 换算基准 `top` | 典型裁切后手表位置 `(left, top)` | 典型手表尺寸 `(w×h)` | 屏幕实际占位像素区间 |",
        "| --- | :---: | --- | ---: | --- | --- | --- |",
    ]
    for row in conv_rows:
        md.append(
            f"| `{row['slot']}` | {row['layer']} | `({row['pc_left']}, {row['pc_top']})` | {row['watch_top']} | `({row['watch_typical_trimmed_left']}, {row['watch_top']})` | `{row['watch_typical_size']}` | {row['screen_occupied_box']} |"
        )
    (SPRITE_REP / "conversion_table.md").write_text("\n".join(md) + "\n", "utf-8")

    rep = {
        "bgCgCount": len(bg_cg_map),
        "bgCgBytes": sum(image_map[k]["bytes"] for k in bg_cg_map),
        "spriteRequests": len(sprite_reqs),
        "uniqueBodies": len(body_cache),
        "bodyBytes": sum(v["bytes"] for v in body_cache.values()),
        "uniqueExpressions": sum(1 for v in expr_cache.values() if v is not None),
        "unresolved": 0,
    }
    (STOP1_REP / "images-prepare.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
