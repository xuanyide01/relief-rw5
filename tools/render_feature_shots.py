"""Render 13 REDMI Watch 5 (432x514) feature screenshots covering every game screen & feature."""
import json
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont, ImageStat
from fontTools.ttLib import TTFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
SRC_DIR = ROOT / "src"
STORY_DIR = SRC_DIR / "common/story"
OUT_DIR = ROOT / "reports/screenshots"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FONT_PATH = SRC_DIR / "common/relief-text.ttf"


def fnt(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_PATH), size)


def assert_all_glyphs_present(texts: list[str]):
    cmap = TTFont(str(FONT_PATH)).getBestCmap() or {}
    missing = set()
    for t in texts:
        for ch in str(t or ""):
            if ch in (" ", "\n", "\r", "\t"):
                continue
            if ord(ch) not in cmap:
                missing.add(ch)
    if missing:
        raise AssertionError(f"Missing glyphs in relief-text.ttf: {sorted(missing)}")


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


def wrap_lines(text: str, font_size: int) -> list[str]:
    source = str(text or "")
    max_units = 376 / font_size
    out = []
    line = ""
    width = 0.0
    for ch in source:
        if ch == "\n":
            out.append(line)
            line = ""
            width = 0.0
            continue
        cw = 0.56 if ord(ch) < 128 else 1.0
        if line and width + cw > max_units:
            out.append(line)
            line = ch
            width = cw
        else:
            line += ch
            width += cw
    if line or not out:
        out.append(line)
    return out


def new_panel_bg() -> Image.Image:
    im = Image.new("RGBA", (432, 514), (247, 250, 243, 255))
    with Image.open(SRC_DIR / "common/ui/panel-bg.jpg") as bg:
        im.paste(bg.convert("RGBA"), (0, 0))
    return im


def draw_centered_text(draw: ImageDraw.ImageDraw, cx: float, y: float, text: str, font, fill):
    tw = draw.textlength(text, font=font)
    draw.text((cx - tw / 2, y), text, fill=fill, font=font)


def draw_panel_header(draw: ImageDraw.ImageDraw, title: str, y: int = 18, subtitle: str | None = None):
    draw_centered_text(draw, 216, y, title, fnt(22), (78, 89, 70, 255))
    div_y = y + 32
    draw.line([(44, div_y), (388, div_y)], fill=(220, 228, 210, 255), width=1)
    if subtitle:
        draw_centered_text(draw, 216, div_y + 8, subtitle, fnt(14), (118, 128, 108, 255))


def draw_menu_button(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, text: str, variant: str = "normal", font_size: int = 18):
    if variant == "primary":
        fill, border, tc = (182, 218, 61, 255), (147, 184, 32, 255), (255, 255, 255, 255)
    elif variant == "muted":
        fill, border, tc = (243, 246, 239, 255), (205, 212, 198, 255), (99, 109, 91, 255)
    else:
        fill, border, tc = (255, 255, 255, 255), (182, 218, 61, 255), (69, 82, 59, 255)
    draw.rounded_rectangle((x, y, x + w, y + h), radius=6, fill=fill, outline=border, width=2)
    fo = fnt(font_size)
    draw_centered_text(draw, x + w / 2, y + (h - font_size) / 2 - 2, text, fo, tc)


def draw_pager(draw: ImageDraw.ImageDraw, y: int, center_lbl: str = "返回", left_lbl: str = "‹ 上一页", right_lbl: str = "下一页 ›"):
    fo = fnt(15)
    for x, w, lbl in [(24, 96, left_lbl), (168, 96, center_lbl), (312, 96, right_lbl)]:
        draw.rounded_rectangle((x, y, x + w, y + 36), radius=6, fill=(242, 247, 232, 255), outline=(182, 218, 61, 255), width=1)
        draw_centered_text(draw, x + w / 2, y + 9, lbl, fo, (79, 99, 36, 255))


def render_play_screen(frame: dict, chapter_title: str, font_size: int, scroll_y: int, out_path: pathlib.Path, rendered_texts: list[str]):
    im = Image.new("RGBA", (432, 514), (247, 250, 243, 255))
    with Image.open(SRC_DIR / frame["bg"].lstrip("/")) as bg:
        im.paste(bg.convert("RGBA"), (0, 0))

    for sp in frame.get("sp", []):
        src = sp[0]
        w, h, left, top = sp[1], sp[2], sp[3], sp[4]
        with Image.open(SRC_DIR / src.lstrip("/")) as body:
            b_rgba = body.convert("RGBA")
            if b_rgba.size != (w, h):
                b_rgba = b_rgba.resize((w, h), Image.Resampling.LANCZOS)
            im.alpha_composite(b_rgba, (left, top))
        if len(sp) > 7 and sp[7]:
            atlas_src = sp[7]
            pw, ph, pleft, ptop = sp[8], sp[9], sp[10], sp[11]
            ax, ay = -sp[14], -sp[15]
            with Image.open(SRC_DIR / atlas_src.lstrip("/")) as atlas:
                patch = atlas.convert("RGBA").crop((ax, ay, ax + pw, ay + ph))
                im.alpha_composite(patch, (pleft, ptop))

    with Image.open(SRC_DIR / "common/ui/dialogue-bg.png") as dbg:
        im.alpha_composite(dbg.convert("RGBA"), (0, 243))

    draw = ImageDraw.Draw(im)
    speaker = frame.get("s", "") or "旁白"
    chap = chapter_title[:12]
    rendered_texts.extend([speaker, chap, frame.get("t", "")])
    draw.text((16, 250), speaker, fill=(91, 122, 22, 255), font=fnt(20))
    draw.text((250, 254), chap, fill=(119, 130, 111, 255), font=fnt(14))

    lh = 40 if font_size == 28 else 38
    lines = wrap_lines(frame.get("t", ""), font_size)
    total_rows = max(4, len(lines))
    content_h = total_rows * lh
    scroll_layer = Image.new("RGBA", (384, content_h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scroll_layer)
    ft = fnt(font_size)
    text_offset_y = max(2, (lh - font_size) // 2 - 1)
    for idx in range(total_rows):
        rule_y = (idx + 1) * lh - 1
        sdraw.line([(0, rule_y), (384, rule_y)], fill=(220, 226, 214, 255), width=1)
        if idx < len(lines) and lines[idx]:
            sdraw.text((0, idx * lh + text_offset_y), lines[idx], fill=(54, 61, 49, 255), font=ft)

    max_scroll = max(0, content_h - 164)
    clamped = max(0, min(scroll_y, max_scroll))
    viewport = scroll_layer.crop((0, clamped, 384, clamped + 164))
    im.alpha_composite(viewport, (24, 295))

    if content_h > 164:
        bar_h = max(24, int(164 * 164 / content_h))
        bar_y = 295 + int((164 - bar_h) * clamped / max(1, max_scroll))
        draw.rounded_rectangle((412, bar_y, 415, bar_y + bar_h), radius=1, fill=(182, 218, 61, 220))

    for bx, lbl in [(20, "上一句"), (177, "菜单"), (334, "下一句 ›")]:
        rendered_texts.append(lbl)
        draw.rounded_rectangle((bx, 476, bx + 78, 504), radius=6, fill=(255, 255, 255, 255), outline=(182, 218, 61, 255), width=1)
        draw_centered_text(draw, bx + 39, 482, lbl, fnt(14), (79, 99, 36, 255))

    im.convert("RGB").save(out_path, format="PNG", optimize=True)


def render_01_title():
    im = Image.new("RGBA", (432, 514), (247, 250, 243, 255))
    with Image.open(SRC_DIR / "common/ui/title-bg.jpg") as top:
        im.paste(top.convert("RGBA"), (0, 0))
    with Image.open(SRC_DIR / "common/ui/title-lower-bg.jpg") as bot:
        im.paste(bot.convert("RGBA"), (0, 243))
    start_y = 243 + (271 - 222) // 2
    for idx, p in enumerate(["bt-start.png", "bt-load.png", "bt-system.png", "bt-extra.png", "bt-exit.png"]):
        with Image.open(SRC_DIR / "common/ui" / p) as b:
            im.alpha_composite(b.convert("RGBA"), ((432 - 280) // 2, start_y + idx * 46))
    im.convert("RGB").save(OUT_DIR / "01_title.png", format="PNG", optimize=True)


def render_04_choice(rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw_panel_header(draw, "选择下一步", y=22)
    rendered_texts.extend(["选择下一步", "赞成", "反对", "打开菜单"])
    with Image.open(SRC_DIR / "common/ui/choice-bar.png") as bar:
        bar_rgba = bar.convert("RGBA")
        for idx, lbl in enumerate(["赞成", "反对"]):
            y = 104 + idx * 74
            im.alpha_composite(bar_rgba, (22, y))
            draw_centered_text(draw, 216, y + 14, lbl, fnt(20), (75, 93, 31, 255))
    draw_menu_button(draw, 116, 440, 200, 38, "打开菜单", variant="muted", font_size=16)
    im.convert("RGB").save(OUT_DIR / "04_choice.png", format="PNG", optimize=True)


def render_05_menu(rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw_panel_header(draw, "阅读菜单", y=16)
    items = [
        ("保存进度", "normal"),
        ("读取进度", "normal"),
        ("下一章 ›", "normal"),
        ("自动播放：关闭", "normal"),
        ("自动速度：标准", "normal"),
        ("显示速度：即时", "normal"),
        ("字号：标准", "normal"),
        ("返回游戏", "primary"),
        ("返回标题", "muted"),
    ]
    rendered_texts.append("阅读菜单")
    for i, (lbl, var) in enumerate(items):
        rendered_texts.append(lbl)
        draw_menu_button(draw, 32, 56 + i * 46, 368, 38, lbl, variant=var, font_size=17)
    im.convert("RGB").save(OUT_DIR / "05_menu.png", format="PNG", optimize=True)


def render_06_slots(graph: dict, previews: list[tuple[str, str]], rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw_panel_header(draw, "读取进度", y=16, subtitle="第 1 / 8 页 · 共 30 个存档位")
    rows = [
        (True, "存档 01", f"{previews[0][0]} · 已保存", previews[0][1][:19] + "…"),
        (True, "存档 02", f"{previews[1][0]} · 已保存", previews[1][1][:19] + "…"),
        (False, "存档 03", "空存档位", "点击即可保存当前进度"),
        (False, "存档 04", "空存档位", "点击即可保存当前进度"),
    ]
    rendered_texts.extend(["读取进度", "第 1 / 8 页 · 共 30 个存档位", "‹ 上一页", "返回", "下一页 ›"])
    for i, (occ, title, meta, prev) in enumerate(rows):
        rendered_texts.extend([title, meta, prev])
        y = 84 + i * 87
        bgc = (243, 249, 230, 255) if occ else (247, 249, 245, 255)
        bdc = (182, 218, 61, 255) if occ else (210, 217, 204, 255)
        draw.rounded_rectangle((24, y, 408, y + 80), radius=6, fill=bgc, outline=bdc, width=2)
        draw.text((36, y + 7), title, fill=(91, 122, 22, 255), font=fnt(16))
        draw.text((36, y + 30), meta, fill=(63, 71, 57, 255), font=fnt(15))
        draw.text((36, y + 53), prev, fill=(119, 129, 111, 255), font=fnt(14))
    draw_pager(draw, 444)
    im.convert("RGB").save(OUT_DIR / "06_slots.png", format="PNG", optimize=True)


def render_07_extra(rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw_panel_header(draw, "鉴赏模式 · ExtrA", y=24, subtitle="GallerY · MemorieS · MoviE · ChapteR")
    items = [
        ("CG 鉴赏 (GallerY)", "primary"),
        ("H 回想 (MemorieS)", "normal"),
        ("影片与 OP (MoviE)", "normal"),
        ("章节目录 (ChapteR)", "normal"),
        ("返回标题", "muted"),
    ]
    rendered_texts.extend(["鉴赏模式 · ExtrA", "GallerY · MemorieS · MoviE · ChapteR"])
    for i, (lbl, var) in enumerate(items):
        rendered_texts.append(lbl)
        draw_menu_button(draw, 32, 110 + i * 60, 368, 44, lbl, variant=var, font_size=18)
    im.convert("RGB").save(OUT_DIR / "07_extra.png", format="PNG", optimize=True)


def render_08_directory(graph: dict, rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw_panel_header(draw, "章节选择 · 共通剧情", y=18, subtitle="第 1 / 5 页（从 ExtrA 进入）")
    normal_ch = [c for c in graph["chapters"] if not c.get("adult")][:2]
    adult_ch = [c for c in graph["chapters"] if c.get("adult")][:2]
    cards = [
        (normal_ch[0]["title"], False),
        (normal_ch[1]["title"], False),
        ("★ " + adult_ch[0]["title"], True),
        ("★ " + adult_ch[1]["title"], True),
    ]
    rendered_texts.extend(["章节选择 · 共通剧情", "第 1 / 5 页（从 ExtrA 进入）", "‹ 上一页", "返回", "下一页 ›"])
    for i, (lbl, adult) in enumerate(cards):
        rendered_texts.append(lbl)
        y = 88 + i * 82
        draw.rounded_rectangle((30, y, 402, y + 66), radius=6, fill=(255, 255, 255, 255), outline=(182, 218, 61, 255), width=2)
        tc = (184, 59, 94, 255) if adult else (62, 71, 54, 255)
        draw_centered_text(draw, 216, y + 22, lbl, fnt(18), tc)
    draw_pager(draw, 444, center_lbl="返回")
    im.convert("RGB").save(OUT_DIR / "08_directory.png", format="PNG", optimize=True)


def render_09_gallery_r18(gallery_data: dict, rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw.text((24, 18), "CG 鉴赏", fill=(78, 89, 70, 255), font=fnt(22))
    draw.rounded_rectangle((280, 18, 408, 46), radius=6, fill=(182, 218, 61, 255))
    draw_centered_text(draw, 344, 23, "R18完整版", fnt(14), (255, 255, 255, 255))
    draw.line([(24, 52), (408, 52)], fill=(220, 228, 210, 255), width=1)

    tabs = [("共通/其他", True), ("日向子", False), ("流花", False), ("萌萌", False), ("艾", False), ("背景", False)]
    tx = 22
    for title, active in tabs:
        rendered_texts.append(title)
        tw = int(draw.textlength(title, font=fnt(13))) + 14
        bgc = (182, 218, 61, 255) if active else (242, 245, 238, 255)
        fgc = (255, 255, 255, 255) if active else (91, 102, 83, 255)
        draw.rounded_rectangle((tx, 60, tx + tw, 84), radius=5, fill=bgc)
        draw_centered_text(draw, tx + tw / 2, 64, title, fnt(13), fgc)
        tx += tw + 5

    sub = "R18 模式 · 第 1 / 26 页（共 101 组）"
    rendered_texts.extend(["CG 鉴赏", "R18完整版", sub, "‹ 上一页", "返回", "下一页 ›"])
    draw_centered_text(draw, 216, 92, sub, fnt(14), (118, 128, 108, 255))

    groups = gallery_data["r18"]["tabs"][0]["groups"][:4]
    positions = [(24, 120), (222, 120), (24, 278), (222, 278)]
    for idx, (gx, gy) in enumerate(positions):
        grp = groups[idx]
        cap = f"No.{idx + 1:02d} ({len(grp['variants'])}差分)"
        rendered_texts.append(cap)
        draw.rounded_rectangle((gx, gy, gx + 186, gy + 148), radius=6, fill=(248, 251, 244, 255), outline=(207, 224, 176, 255), width=2)
        with Image.open(SRC_DIR / grp["variants"][0].lstrip("/")) as cg:
            thumb = cg.convert("RGBA").resize((176, 99), Image.Resampling.LANCZOS)
            im.alpha_composite(thumb, (gx + 5, gy + 5))
        draw_centered_text(draw, gx + 93, gy + 116, cap, fnt(13), (77, 88, 68, 255))

    draw_pager(draw, 444)
    im.convert("RGB").save(OUT_DIR / "09_gallery_r18.png", format="PNG", optimize=True)


def render_10_gallery_viewer(gallery_data: dict, rendered_texts: list[str]):
    im = Image.new("RGBA", (432, 514), (255, 255, 255, 255))
    draw = ImageDraw.Draw(im)
    hinako_tab = next(t for t in gallery_data["r18"]["tabs"] if t["id"] == "hinako")
    idx = min(8, len(hinako_tab["groups"]) - 1)
    grp = hinako_tab["groups"][idx]
    cap = f"日向子 CG #{idx + 1} · 差分 1 / {len(grp['variants'])}"
    rendered_texts.extend([cap, "‹ 上一组", "返回列表", "下一组 ›"])
    with Image.open(SRC_DIR / grp["variants"][0].lstrip("/")) as cg:
        im.paste(cg.convert("RGBA"), (0, 108))
    draw_centered_text(draw, 216, 376, cap, fnt(16), (91, 122, 22, 255))
    draw_pager(draw, 422, center_lbl="返回列表", left_lbl="‹ 上一组", right_lbl="下一组 ›")
    im.convert("RGB").save(OUT_DIR / "10_gallery_viewer.png", format="PNG", optimize=True)


def render_11_memories(graph: dict, rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw_panel_header(draw, "H 回想 · MemorieS", y=18, subtitle="第 1 / 3 页（R18 完整版共 10 段）")
    mems = graph["memories"][:4]
    rows = [(mems[i]["title"], True) for i in range(4)]
    rendered_texts.extend(["H 回想 · MemorieS", "第 1 / 3 页（R18 完整版共 10 段）", "‹ 上一页", "返回", "下一页 ›"])
    for i, (lbl, unlocked) in enumerate(rows):
        rendered_texts.append(lbl)
        y = 88 + i * 82
        bdc = (182, 218, 61, 255) if unlocked else (220, 226, 214, 255)
        tc = (77, 102, 26, 255) if unlocked else (154, 163, 146, 255)
        draw.rounded_rectangle((30, y, 402, y + 66), radius=6, fill=(255, 255, 255, 255), outline=bdc, width=2)
        draw_centered_text(draw, 216, y + 22, lbl, fnt(18), tc)
    draw_pager(draw, 444)
    im.convert("RGB").save(OUT_DIR / "11_memories.png", format="PNG", optimize=True)


def render_12_movies_op(rendered_texts: list[str]):
    im = Image.new("RGBA", (432, 514), (0, 0, 0, 255))
    draw = ImageDraw.Draw(im)
    frame_path = SRC_DIR / "common/opening/05/40.jpg"
    with Image.open(frame_path) as sheet:
        mean_val = sum(ImageStat.Stat(sheet).mean) / 3
        assert 60 <= mean_val <= 220, f"OP frame {frame_path} is too dark/bright: {mean_val:.1f}"
        frame = sheet.convert("RGBA").resize((432, 243), Image.Resampling.LANCZOS)
        im.alpha_composite(frame, (0, 128))
    rendered_texts.extend(["ReLieF OP 动画", "点击跳过 OP"])
    draw_centered_text(draw, 216, 62, "ReLieF OP 动画", fnt(20), (255, 255, 255, 255))
    draw_centered_text(draw, 216, 404, "点击跳过 OP", fnt(16), (182, 218, 61, 255))
    im.convert("RGB").save(OUT_DIR / "12_movies_op.png", format="PNG", optimize=True)


def render_13_config(rendered_texts: list[str]):
    im = new_panel_bg()
    draw = ImageDraw.Draw(im)
    draw_panel_header(draw, "系统设置 · SysteM", y=16)
    items = [
        ("游戏音效：开启", "normal"),
        ("R18 完整模式：开启", "normal"),
        ("字号：标准", "normal"),
        ("显示速度：即时", "normal"),
        ("自动速度：标准", "normal"),
        ("返回", "muted"),
    ]
    rendered_texts.append("系统设置 · SysteM")
    for i, (lbl, var) in enumerate(items):
        rendered_texts.append(lbl)
        draw_menu_button(draw, 32, 74 + i * 62, 368, 44, lbl, variant=var, font_size=18)
    im.convert("RGB").save(OUT_DIR / "13_config.png", format="PNG", optimize=True)


def main():
    graph = json.loads((SRC_DIR / "common/graph.js").read_text("utf-8").replace("export const graph=", "").rstrip(";\n\r "))
    gallery_data = json.loads((ROOT / "converted/gallery.json").read_text("utf-8"))

    sample_24 = None
    sample_long = None
    previews = []
    for nid, node in graph["nodes"].items():
        all_frames = []
        for ch in node.get("chunks", []):
            raw = json.loads((STORY_DIR / ch["file"]).read_text("utf-8"))
            all_frames.extend(decode_chunk(raw))
        for f in all_frames:
            if f.get("kind") == "op" or not f.get("t"):
                continue
            if len(previews) < 2 and len(f["t"]) >= 16:
                if not previews or previews[-1][0] != node["title"]:
                    previews.append((node["title"], f["t"].replace("\n", " ")))
            if sample_24 is None and len(f.get("sp", [])) >= 1 and 24 <= len(f["t"]) <= 54:
                sample_24 = (f, node["title"])
            if sample_long is None and len(f.get("sp", [])) >= 1 and len(wrap_lines(f["t"], 28)) >= 6:
                sample_long = (f, node["title"])
        if sample_24 and sample_long and len(previews) >= 2:
            break

    rendered_texts: list[str] = []
    render_01_title()
    render_play_screen(sample_24[0], sample_24[1], 24, 0, OUT_DIR / "02_play_24px.png", rendered_texts)
    render_play_screen(sample_long[0], sample_long[1], 28, 42, OUT_DIR / "03_play_28px_long_scroll.png", rendered_texts)
    render_04_choice(rendered_texts)
    render_05_menu(rendered_texts)
    render_06_slots(graph, previews, rendered_texts)
    render_07_extra(rendered_texts)
    render_08_directory(graph, rendered_texts)
    render_09_gallery_r18(gallery_data, rendered_texts)
    render_10_gallery_viewer(gallery_data, rendered_texts)
    render_11_memories(graph, rendered_texts)
    render_12_movies_op(rendered_texts)
    render_13_config(rendered_texts)

    assert_all_glyphs_present(rendered_texts)
    shots = sorted(p.name for p in OUT_DIR.glob("*.png"))
    print(f"Rendered {len(shots)} feature screenshots to {OUT_DIR} (0 missing glyphs): {shots}")


if __name__ == "__main__":
    main()
