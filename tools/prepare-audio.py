"""Transcode ReLieF Title BGM (bgm/title_BGM.ogg) and OP audio (video/ReLief_OP.wmv) to 36 kbps Opus."""
import json
import pathlib
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
FFMPEG = pathlib.Path(r"D:\codex\2026-09-06\g\work\libs\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe")
DATA_DIR = ROOT / "probe/extracted/data"
DEST = ROOT / "src/common"
STOP1_REP = ROOT / "reports/stop1"
DEST.mkdir(parents=True, exist_ok=True)
STOP1_REP.mkdir(parents=True, exist_ok=True)

TRACKS = [
    {
        "id": "title-bgm",
        "title": "ThemE of ReLieF",
        "archiveSource": "data.xp3: bgm/title_BGM.ogg (title.ks:19)",
        "src": DATA_DIR / "bgm/title_BGM.ogg",
        "dst": DEST / "title-bgm.opus",
        "bitrate": "36k",
    },
    {
        "id": "opening-bgm",
        "title": "ReLieF OP Audio",
        "archiveSource": "data.xp3: video/ReLief_OP.wmv",
        "src": DATA_DIR / "video/ReLief_OP.wmv",
        "dst": DEST / "opening-bgm.opus",
        "bitrate": "36k",
    },
]


def probe_duration_ms(path: pathlib.Path) -> int:
    res = subprocess.run([str(FFMPEG), "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr)
    if not m:
        return 0
    return round((int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) * 1000)


def main():
    report = []
    for tr in TRACKS:
        subprocess.run(
            [
                str(FFMPEG),
                "-y",
                "-i",
                str(tr["src"]),
                "-vn",
                "-c:a",
                "libopus",
                "-b:a",
                tr["bitrate"],
                "-vbr",
                "on",
                "-compression_level",
                "10",
                "-application",
                "audio",
                str(tr["dst"]),
            ],
            check=True,
            capture_output=True,
        )
        dur_ms = probe_duration_ms(tr["dst"])
        report.append({
            "id": tr["id"],
            "title": tr["title"],
            "archiveSource": tr["archiveSource"],
            "path": "/common/" + tr["dst"].name,
            "bitrate": tr["bitrate"],
            "durationMs": dur_ms,
            "sourceBytes": tr["src"].stat().st_size,
            "bytes": tr["dst"].stat().st_size,
        })

    out = {"tracks": report, "totalBytes": sum(r["bytes"] for r in report)}
    (STOP1_REP / "audio.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
