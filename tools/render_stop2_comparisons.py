"""Render 3 PC-vs-Watch 1:1 comparison PNGs in reports/stop2/: title, sprites, and dialogue/choice UI."""
import json
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
DATA_DIR = ROOT / "probe/extracted/data"
SRC_DIR = ROOT / "src"
OUT_DIR = ROOT / "reports/stop2"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def make_watch_title() -> Image.Image:
    im = Image.new("RGBA", (432, 514), (247, 250, 243, 255))
    with Image.open(SRC_DIR / "common/ui/title-bg.jpg") as top:
        im.paste(top.convert("RGBA"), (0, 0))
    with Image.open(SRC_DIR / "common/ui/title-lower-bg.jpg") as bot:
        im.paste(bot.convert("RGBA"), (0, 243))
    # Centered vertical stack of 5 pure original-English buttons (StarT, LoaD, SysteM, ExtrA, ExiT)
    start_y = 243 + (271 - 222) // 2
    for idx, p in enumerate(["bt-start.png", "bt-load.png", "bt-system.png", "bt-extra.png", "bt-exit.png"]):
        with Image.open(SRC_DIR / "common/ui" / p) as b:
            im.alpha_composite(b.convert("RGBA"), ((432 - 280) // 2, start_y + idx * 46))
    return im.convert("RGB")


def make_pc_title() -> Image.Image:
    bg = Image.open(DATA_DIR / "image/title/start_01.jpg").convert("RGBA")
    bg.alpha_composite(Image.open(DATA_DIR / "image/title/frame.png").convert("RGBA"), (0, 0))
    bg.alpha_composite(Image.open(DATA_DIR / "image/title/logo.png").convert("RGBA"), (30, 35))
    bg.alpha_composite(Image.open(DATA_DIR / "image/title/title.png").convert("RGBA"), (338, 216))
    for name, x, y in [
        ("bt_start.png", 325, 601),
        ("bt_load.png", 460, 601),
        ("bt_system.png", 585, 601),
        ("bt_extra.png", 752, 601),
        ("bt_exit.png", 885, 601),
    ]:
        btn = Image.open(DATA_DIR / "image/title" / name).convert("RGBA")
        bg.alpha_composite(btn.crop((0, 0, btn.width // 3, btn.height)), (x, y))
    return bg.convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)


def make_pc_sprite_scene() -> Image.Image:
    bg = Image.open(DATA_DIR / "BG/学園/教室_昼.jpg").convert("RGBA")
    for base, body, mayu, eye, mouth, left in [
        ("司/司01", "制服", "通常", "通常", "笑い", -180),
        ("日向子/日向子01", "制服", "通常", "通常", "笑い", 302),
    ]:
        b = Image.open(DATA_DIR / "FG" / base / "体" / f"{body}.png").convert("RGBA")
        for part, val in [("眉", mayu), ("目", eye), ("口", mouth)]:
            b.alpha_composite(Image.open(DATA_DIR / "FG" / base / part / f"{val}.png").convert("RGBA"), (0, 0))
        bg.alpha_composite(b, (left, 10))
    msg = Image.open(DATA_DIR / "image/message.png").convert("RGBA")
    bg.alpha_composite(msg.resize((860, 190), Image.Resampling.LANCZOS), (150, 493))
    np_im = Image.open(DATA_DIR / "NP/日向子.png").convert("RGBA")
    bg.alpha_composite(np_im, (514, 477))
    return bg.convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)


def make_pc_choice_ui() -> Image.Image:
    bg = Image.open(DATA_DIR / "BG/学園/教室_昼.jpg").convert("RGBA")
    ch = Image.open(DATA_DIR / "image/Choice/choice.png").convert("RGBA")
    bar = ch.crop((0, 0, ch.width // 3, ch.height))
    font = ImageFont.truetype(str(SRC_DIR / "common/relief-text.ttf"), 24)
    for idx, lbl in enumerate(["赞成", "反对"]):
        y = 273 + 119 * idx
        bg.alpha_composite(bar, (315, y))
        draw = ImageDraw.Draw(bg)
        tw = draw.textlength(lbl, font=font)
        draw.text((315 + (bar.width - tw) // 2, y + 16), lbl, fill=(91, 122, 22, 255), font=font)
    return bg.convert("RGB").resize((640, 360), Image.Resampling.LANCZOS)


def make_watch_choice_ui() -> Image.Image:
    im = Image.new("RGBA", (432, 514), (255, 255, 255, 255))
    with Image.open(SRC_DIR / "common/ui/panel-bg.jpg") as pbg:
        im.paste(pbg.convert("RGBA"), (0, 0))
    bar = Image.open(SRC_DIR / "common/ui/choice-bar.png").convert("RGBA")
    font_title = ImageFont.truetype(str(SRC_DIR / "common/relief-text.ttf"), 22)
    font_opt = ImageFont.truetype(str(SRC_DIR / "common/relief-text.ttf"), 20)
    draw = ImageDraw.Draw(im)
    t = "选择下一步"
    draw.text(((432 - draw.textlength(t, font=font_title)) // 2, 20), t, fill=(78, 89, 70, 255), font=font_title)
    draw.line([(44, 52), (388, 52)], fill=(220, 228, 210, 255), width=1)
    for idx, lbl in enumerate(["赞成", "反对"]):
        y = 92 + idx * 72
        im.alpha_composite(bar, (22, y))
        tw = draw.textlength(lbl, font=font_opt)
        draw.text(((432 - tw) // 2, y + 14), lbl, fill=(75, 93, 31, 255), font=font_opt)
    return im.convert("RGB")


def side_by_side(pc: Image.Image, watch: Image.Image, title: str, out_path: pathlib.Path):
    h = max(pc.height, watch.height) + 48
    w = pc.width + watch.width + 48
    canvas = Image.new("RGB", (w, h), (242, 246, 236))
    canvas.paste(pc, (16, 36))
    canvas.paste(watch, (pc.width + 32, 36))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype(str(SRC_DIR / "common/relief-text.ttf"), 16)
    draw.text((16, 8), f"PC 原作 ({title})", fill=(65, 78, 52), font=font)
    draw.text((pc.width + 32, 8), f"REDMI Watch 5 (432x514)", fill=(91, 122, 22), font=font)
    canvas.save(out_path, format="PNG", optimize=True)


def main():
    side_by_side(make_pc_title(), make_watch_title(), "标题界面", OUT_DIR / "comparison_title.png")
    with Image.open(ROOT / "reports/sprites/05_overlap_dialogue.png") as ws:
        side_by_side(make_pc_sprite_scene(), ws.convert("RGB"), "双人立绘与白底文本框", OUT_DIR / "comparison_sprites.png")
    side_by_side(make_pc_choice_ui(), make_watch_choice_ui(), "选择支与面板 UI", OUT_DIR / "comparison_ui.png")
    print("Wrote 3 comparison PNGs to", OUT_DIR)


if __name__ == "__main__":
    main()
