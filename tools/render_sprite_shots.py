"""Render 5 typical sprite scenario screenshots (432x514) with authentic ReLieF white ruled-paper UI."""
import json
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
SRC_DIR = ROOT / "src"
STORY_DIR = SRC_DIR / "common/story"
OUT_DIR = ROOT / "reports/sprites"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def decode_chunk(raw):
    frames = []
    cur_bg = ""
    cur_sp = []
    for f in raw:
        if f.get("kind") == "op":
            frames.append(f)
            continue
        if "b" in f:
            cur_bg = f["b"]
        if "p" in f:
            cur_sp = f["p"]
        frames.append({"s": f.get("s", ""), "t": f.get("t", ""), "bg": cur_bg, "sp": cur_sp})
    return frames


def render_watch_frame(frame: dict, chapter_title: str, out_path: pathlib.Path, font_path: pathlib.Path):
    canvas = Image.new("RGBA", (432, 514), (247, 250, 243, 255))
    bg_path = SRC_DIR / frame["bg"].lstrip("/")
    with Image.open(bg_path) as bg:
        canvas.paste(bg.convert("RGBA"), (0, 0))

    for sp in frame.get("sp", []):
        src = sp[0]
        w, h, left, top = sp[1], sp[2], sp[3], sp[4]
        with Image.open(SRC_DIR / src.lstrip("/")) as body:
            b_rgba = body.convert("RGBA")
            if b_rgba.size != (w, h):
                b_rgba = b_rgba.resize((w, h), Image.Resampling.LANCZOS)
            canvas.alpha_composite(b_rgba, (left, top))
        if len(sp) > 7 and sp[7]:
            atlas_src = sp[7]
            pw, ph, pleft, ptop = sp[8], sp[9], sp[10], sp[11]
            ax, ay = -sp[14], -sp[15]
            with Image.open(SRC_DIR / atlas_src.lstrip("/")) as atlas:
                patch = atlas.convert("RGBA").crop((ax, ay, ax + pw, ay + ph))
                canvas.alpha_composite(patch, (pleft, ptop))

    dlg_bg = SRC_DIR / "common/ui/dialogue-bg.png"
    if dlg_bg.exists():
        with Image.open(dlg_bg) as dbg:
            canvas.alpha_composite(dbg.convert("RGBA"), (0, 243))

    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(font_path), 20) if font_path.exists() else ImageFont.load_default()
    font_text = ImageFont.truetype(str(font_path), 24) if font_path.exists() else ImageFont.load_default()
    small = ImageFont.truetype(str(font_path), 14) if font_path.exists() else ImageFont.load_default()

    speaker = frame.get("s", "") or "旁白"
    draw.text((16, 250), speaker, fill=(91, 122, 22, 255), font=font)
    draw.text((250, 254), chapter_title[:12], fill=(119, 130, 111, 255), font=small)

    text = frame.get("t", "").replace("\n", " ")
    lines = []
    cur = ""
    width_acc = 0.0
    max_units = 376 / 24
    for ch in text:
        cw = 0.56 if ord(ch) < 128 else 1.0
        if cur and width_acc + cw > max_units:
            lines.append(cur)
            cur = ch
            width_acc = cw
        else:
            cur += ch
            width_acc += cw
    if cur:
        lines.append(cur)
    # Dynamic per-line horizontal rules inside <scroll> (top=243+38+14=295, lineHeight=38px, 4 rows)
    scroll_top = 243 + 38 + 14
    lh = 38
    for idx in range(4):
        rule_y = scroll_top + (idx + 1) * lh - 1
        draw.line([(24, rule_y), (408, rule_y)], fill=(220, 226, 214, 255), width=1)
        if idx < len(lines):
            draw.text((24, scroll_top + idx * lh + 6), lines[idx], fill=(54, 61, 49, 255), font=font_text)

    for bx, lbl in [(20, "上一句"), (177, "菜单"), (334, "下一句 ›")]:
        draw.rounded_rectangle((bx, 476, bx + 78, 504), radius=6, fill=(255, 255, 255, 255), outline=(182, 218, 61, 255))
        tw = draw.textlength(lbl, font=small)
        draw.text((bx + (78 - tw) / 2, 482), lbl, fill=(79, 99, 36, 255), font=small)

    canvas.convert("RGB").save(out_path, format="PNG", optimize=True)


def main():
    graph_txt = (SRC_DIR / "common/graph.js").read_text("utf-8")
    graph = json.loads(graph_txt.replace("export const graph=", "").rstrip(";\n\r "))
    font_path = SRC_DIR / "common/relief-text.ttf"

    shots = {}
    for nid, node in graph["nodes"].items():
        all_frames = []
        for ch in node.get("chunks", []):
            raw = json.loads((STORY_DIR / ch["file"]).read_text("utf-8"))
            all_frames.extend(decode_chunk(raw))

        for i, f in enumerate(all_frames):
            if f.get("kind") == "op":
                continue
            sp = f.get("sp", [])
            prev = all_frames[i - 1] if i > 0 and all_frames[i - 1].get("kind") != "op" else None
            prev_sp = prev.get("sp", []) if prev else []

            if "enter" not in shots and len(sp) == 1 and len(prev_sp) == 0 and f.get("t"):
                shots["enter"] = (f, node["title"])
            if "dual" not in shots and len(sp) == 2 and f.get("t"):
                shots["dual"] = (f, node["title"])
            if "exit" not in shots and len(sp) == 0 and len(prev_sp) >= 1 and f.get("t"):
                shots["exit"] = (f, node["title"])
            if (
                "costume" not in shots
                and len(sp) == 1
                and len(prev_sp) == 1
                and sp[0][5] == prev_sp[0][5]
                and sp[0][0] != prev_sp[0][0]
                and f.get("t")
            ):
                shots["costume"] = (f, node["title"])
            if "overlap" not in shots and len(sp) >= 2 and f.get("s") and len(f.get("t", "")) >= 30:
                shots["overlap"] = (f, node["title"])

        if len(shots) == 5:
            break

    mapping = [
        ("enter", "01_enter.png"),
        ("dual", "02_dual.png"),
        ("exit", "03_exit.png"),
        ("costume", "04_costume_change.png"),
        ("overlap", "05_overlap_dialogue.png"),
    ]
    rendered = {}
    for key, fname in mapping:
        frame, title = shots[key]
        out_p = OUT_DIR / fname
        render_watch_frame(frame, title, out_p, font_path)
        rendered[fname] = {"chapter": title, "speaker": frame.get("s", ""), "spriteCount": len(frame.get("sp", [])), "bytes": out_p.stat().st_size}
    (OUT_DIR / "shots_manifest.json").write_text(json.dumps(rendered, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(rendered, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
