"""Extract ReLieF OP (video/ReLief_OP.wmv) into 224x126 @ 5 fps JPEG frames + timeline.json."""
import json
import pathlib
import re
import subprocess
import sys
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
FFMPEG = pathlib.Path(r"D:\codex\2026-09-06\g\work\libs\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe")
OP_WMV = ROOT / "probe/extracted/data/video/ReLief_OP.wmv"

RAW_DIR = ROOT / "probe/opening_raw"
DEST_DIR = ROOT / "src/common/opening"
CONV_DIR = ROOT / "converted/opening"
STOP1_REP = ROOT / "reports/stop1"

for d in (RAW_DIR, DEST_DIR, CONV_DIR, STOP1_REP):
    d.mkdir(parents=True, exist_ok=True)

for old in list(RAW_DIR.glob("*.png")) + [p for p in DEST_DIR.rglob("*") if p.is_file()]:
    old.unlink()

FPS = 5
WIDTH = 224
HEIGHT = 126
JPEG_QUALITY = 30


def main():
    probe = subprocess.run([str(FFMPEG), "-i", str(OP_WMV)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", probe.stderr)
    duration_s = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 113.13
    duration_ms = round(duration_s * 1000)

    subprocess.run(
        [
            str(FFMPEG),
            "-y",
            "-i",
            str(OP_WMV),
            "-vf",
            f"fps={FPS},scale={WIDTH}:{HEIGHT}:flags=lanczos",
            str(RAW_DIR / "f_%04d.png"),
        ],
        check=True,
        capture_output=True,
    )

    raw_frames = sorted(RAW_DIR.glob("f_*.png"))
    total_bytes = 0
    timeline_frames = []

    for i, fp in enumerate(raw_frames):
        rel = f"{i // 48:02d}/{i % 48:02d}.jpg"
        out_p = DEST_DIR / rel
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(fp) as im:
            im.convert("RGB").save(out_p, format="JPEG", optimize=True, quality=JPEG_QUALITY, subsampling=2)
        sz = out_p.stat().st_size
        total_bytes += sz
        timeline_frames.append({
            "index": i,
            "atMs": round(i * 1000 / FPS),
            "src": "/common/opening/" + rel,
            "bytes": sz,
        })

    timeline = {
        "sourceArchive": "data.xp3: video/ReLief_OP.wmv",
        "fps": FPS,
        "width": WIDTH,
        "height": HEIGHT,
        "durationMs": duration_ms,
        "frameCount": len(timeline_frames),
        "totalBytes": total_bytes,
        "jpegQuality": JPEG_QUALITY,
        "frames": timeline_frames,
    }
    (CONV_DIR / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), "utf-8")
    summary = {k: v for k, v in timeline.items() if k != "frames"}
    (STOP1_REP / "opening.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
