"""Compute ReLieF Stop 1 asset budget breakdown and verify <25,000,000 bytes & <=4,100 entries."""
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
SRC_COMMON = ROOT / "src/common"
CONV_DIR = ROOT / "converted"
REPORTS = ROOT / "reports"

BUDGET_CAP = 25_000_000
ENTRY_CAP = 4_100


def main():
    imap = json.loads((CONV_DIR / "image-map.json").read_text("utf-8"))

    # Split BG/CG into base (data) vs adult/patch (patch)
    seen_bg_cg = set()
    base_bytes = 0
    base_count = 0
    adult_bytes = 0
    adult_count = 0

    for v in imap.values():
        if v["kind"] in ("bg", "cg"):
            src = v["src"]
            if src in seen_bg_cg:
                continue
            seen_bg_cg.add(src)
            if v.get("sourceArchive") == "patch":
                adult_bytes += v["bytes"]
                adult_count += 1
            else:
                base_bytes += v["bytes"]
                base_count += 1

    fg_files = list((SRC_COMMON / "images/fg").rglob("*"))
    fg_files = [p for p in fg_files if p.is_file()]
    face_files = [p for p in (SRC_COMMON / "faces").rglob("*") if p.is_file()]
    sprite_bytes = sum(p.stat().st_size for p in fg_files) + sum(p.stat().st_size for p in face_files)
    sprite_count = len(fg_files) + len(face_files)

    story_files = [p for p in (SRC_COMMON / "story").rglob("*") if p.is_file()]
    text_files = story_files + [SRC_COMMON / "graph.js", SRC_COMMON / "gallery.txt"]
    text_bytes = sum(p.stat().st_size for p in text_files if p.exists())
    text_count = sum(1 for p in text_files if p.exists())

    title_bgm_p = SRC_COMMON / "title-bgm.opus"
    title_bgm_bytes = title_bgm_p.stat().st_size if title_bgm_p.exists() else 0

    op_frames = [p for p in (SRC_COMMON / "opening").rglob("*") if p.is_file()]
    op_bgm_p = SRC_COMMON / "opening-bgm.opus"
    op_bytes = sum(p.stat().st_size for p in op_frames) + (op_bgm_p.stat().st_size if op_bgm_p.exists() else 0)
    op_count = len(op_frames) + (1 if op_bgm_p.exists() else 0)

    font_p = SRC_COMMON / "relief-text.ttf"
    font_bytes = font_p.stat().st_size if font_p.exists() else 0

    ui_files = [p for p in (SRC_COMMON / "ui").rglob("*") if p.is_file()] + [SRC_COMMON / "logo.png"]
    ui_bytes = sum(p.stat().st_size for p in ui_files if p.exists())
    ui_count = sum(1 for p in ui_files if p.exists())

    # Code + manifest + RPK signature overhead (~25 entries, ~150 KiB)
    code_overhead_bytes = 150_000
    code_overhead_entries = 25

    total_asset_bytes = base_bytes + adult_bytes + sprite_bytes + text_bytes + title_bgm_bytes + op_bytes + font_bytes + ui_bytes
    estimated_rpk_bytes = total_asset_bytes + code_overhead_bytes
    total_asset_files = base_count + adult_count + sprite_count + text_count + 1 + op_count + 1 + ui_count
    estimated_rpk_entries = total_asset_files + code_overhead_entries

    budget = {
        "capBytes": BUDGET_CAP,
        "capEntries": ENTRY_CAP,
        "fitsUnder25MB": estimated_rpk_bytes < BUDGET_CAP,
        "fitsUnder4100Entries": estimated_rpk_entries <= ENTRY_CAP,
        "downgradeNeeded": estimated_rpk_bytes >= BUDGET_CAP or estimated_rpk_entries > ENTRY_CAP,
        "breakdown": {
            "baseImagesData": {"files": base_count, "bytes": base_bytes},
            "adultImagesPatch": {"files": adult_count, "bytes": adult_bytes},
            "spritesAndFaceAtlases": {"files": sprite_count, "bytes": sprite_bytes, "fgBodies": len(fg_files), "faceAtlases": len(face_files)},
            "storyTextAndMetadata": {"files": text_count, "bytes": text_bytes, "storyChunks": len(story_files)},
            "titleBgm": {"files": 1, "bytes": title_bgm_bytes},
            "openingVideoAndAudio": {"files": op_count, "bytes": op_bytes, "opFrames": len(op_frames)},
            "subsetFont": {"files": 1, "bytes": font_bytes},
            "uiAndIcon": {"files": ui_count, "bytes": ui_bytes},
            "codeAndRpkOverheadEstimate": {"files": code_overhead_entries, "bytes": code_overhead_bytes},
        },
        "totalAssetFiles": total_asset_files,
        "totalAssetBytes": total_asset_bytes,
        "estimatedRpkEntries": estimated_rpk_entries,
        "estimatedRpkBytes": estimated_rpk_bytes,
        "headroomBytes": BUDGET_CAP - estimated_rpk_bytes,
        "headroomEntries": ENTRY_CAP - estimated_rpk_entries,
    }
    (REPORTS / "budget.json").write_text(json.dumps(budget, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(budget, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
