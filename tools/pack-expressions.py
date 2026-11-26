"""Pack ReLieF sprite expression patches into 256x256 256-color PNG atlases and render 5 sprite scenario screenshots."""
import json
import pathlib
import sys
from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
CONV_DIR = ROOT / "converted"
DEST = ROOT / "src/common/faces"
SPRITE_REP = ROOT / "reports/sprites"
STOP1_REP = ROOT / "reports/stop1"

DEST.mkdir(parents=True, exist_ok=True)
SPRITE_REP.mkdir(parents=True, exist_ok=True)
STOP1_REP.mkdir(parents=True, exist_ok=True)

for old in DEST.rglob("*"):
    if old.is_file():
        old.unlink()

import os
ATLAS_MODE = os.environ.get("RELIEF_ATLAS_MODE", "rgba")  # 'rgba' or 'p256'
ATLAS_COLORS = int(os.environ.get("RELIEF_ATLAS_COLORS", "256"))
ATLAS_SIZE = 256
PAD = 2


def main():
    mpath = CONV_DIR / "image-map.json"
    m = json.loads(mpath.read_text("utf-8"))

    patch_char = {}
    for v in m.values():
        if v.get("patch"):
            patch_char.setdefault(v["patch"], v["original"]["file"])

    patch_items = []
    for src in sorted(patch_char.keys(), key=lambda s: (patch_char[s], s)):
        p = pathlib.Path(src)
        with Image.open(p) as im:
            assert im.width <= ATLAS_SIZE and im.height <= ATLAS_SIZE, (src, im.size)
            patch_items.append((src, im.width, im.height, p.stat().st_size))

    sheets = []
    cur_items = []
    x = 0
    y = 0
    row_h = 0

    for src, w, h, _ in patch_items:
        if x > 0 and x + w > ATLAS_SIZE:
            x = 0
            y += row_h + PAD
            row_h = 0
        if y + h > ATLAS_SIZE:
            sheets.append(cur_items)
            cur_items = []
            x = 0
            y = 0
            row_h = 0
        cur_items.append((src, x, y, w, h))
        x += w + PAD
        row_h = max(row_h, h)
    if cur_items:
        sheets.append(cur_items)

    translation = {}
    before_bytes = sum(x[3] for x in patch_items)
    after_bytes = 0

    for atlas_idx, items in enumerate(sheets):
        canvas = Image.new("RGBA", (ATLAS_SIZE, ATLAS_SIZE), (0, 0, 0, 0))
        rel = f"{atlas_idx // 48:02d}/{atlas_idx % 48:02d}.png"
        for src, px, py, pw, ph in items:
            with Image.open(src) as im:
                canvas.paste(im.convert("RGBA"), (px, py))
            translation[src] = {"atlas": "/common/faces/" + rel, "rect": [px, py, pw, ph]}
        out_p = DEST / rel
        out_p.parent.mkdir(parents=True, exist_ok=True)
        if ATLAS_MODE == "rgba":
            canvas.save(out_p, format="PNG", optimize=True)
        else:
            canvas.quantize(colors=ATLAS_COLORS, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(
                out_p, format="PNG", optimize=True
            )
        after_bytes += out_p.stat().st_size

    for v in m.values():
        if v.get("patch"):
            t = translation[v["patch"]]
            v["patch"] = t["atlas"]
            v["patchAtlas"] = [ATLAS_SIZE, ATLAS_SIZE, t["rect"][0], t["rect"][1]]

    mpath.write_text(json.dumps(m, ensure_ascii=False, separators=(",", ":")), "utf-8")

    # Clean up temporary raw patches
    tmp_dir = ROOT / "probe/raw_patches"
    if tmp_dir.exists():
        for p in tmp_dir.rglob("*.png"):
            p.unlink()

    report = {
        "expressions": len(patch_char),
        "atlases": len(sheets),
        "atlasMode": ATLAS_MODE,
        "paletteColors": None if ATLAS_MODE == "rgba" else ATLAS_COLORS,
        "atlasSize": [ATLAS_SIZE, ATLAS_SIZE],
        "gutterPx": PAD,
        "beforePatchBytes": before_bytes,
        "afterAtlasBytes": after_bytes,
    }
    (STOP1_REP / "expression-atlases.json").write_text(json.dumps(report, indent=2), "utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
