"""Generate authentic ReLieF-styled watch UI artwork, circular 192x192 icon, and dual-mode gallery.txt."""
import json
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
DATA_DIR = ROOT / "probe/extracted/data"
CONV_DIR = ROOT / "converted"
UI_DIR = ROOT / "src/common/ui"
UI_DIR.mkdir(parents=True, exist_ok=True)
FONT_SRC = pathlib.Path(r"C:\Windows\Fonts\msyhbd.ttc")
FONT_REG = pathlib.Path(r"C:\Windows\Fonts\msyh.ttc")


def load_font(size: int, bold: bool = False):
    p = FONT_SRC if (bold and FONT_SRC.exists()) else FONT_REG
    if p.exists():
        return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def make_title_bg():
    # Top 432x243 title visual: start_01.jpg + logo.png (30,35) + title.png (338,216)
    bg = Image.open(DATA_DIR / "image/title/start_01.jpg").convert("RGBA")
    logo = Image.open(DATA_DIR / "image/title/logo.png").convert("RGBA")
    title = Image.open(DATA_DIR / "image/title/title.png").convert("RGBA")
    bg.alpha_composite(logo, (30, 35))
    bg.alpha_composite(title, (338, 216))
    small = bg.convert("RGB").resize((432, 243), Image.Resampling.LANCZOS)
    out = UI_DIR / "title-bg.jpg"
    small.save(out, format="JPEG", quality=82, optimize=True, subsampling=2)
    return out.stat().st_size


def make_title_lower_bg():
    # Airy white & ReLieF lime (#b6da3d) chamfered lower panel matching start_01 & save.png
    im = Image.new("RGBA", (432, 271), (182, 218, 61, 255))
    draw = ImageDraw.Draw(im)
    # Soft pale sky-white chamfered card inset inside lime border
    draw.polygon([(12, 8), (420, 8), (424, 18), (424, 255), (414, 263), (18, 263), (8, 255), (8, 18)], fill=(248, 251, 244, 255))
    draw.polygon([(16, 12), (416, 12), (420, 20), (420, 251), (412, 259), (20, 259), (12, 251), (12, 20)], outline=(200, 212, 188, 255), fill=(255, 255, 255, 255))
    out = UI_DIR / "title-lower-bg.jpg"
    im.convert("RGB").save(out, format="JPEG", quality=78, optimize=True, subsampling=2)
    return out.stat().st_size


def draw_outlined_text(draw: ImageDraw.ImageDraw, pos, text: str, font, fill, stroke, stroke_w: int = 2):
    x, y = pos
    for dx in range(-stroke_w, stroke_w + 1):
        for dy in range(-stroke_w, stroke_w + 1):
            if dx * dx + dy * dy <= stroke_w * stroke_w + 1:
                draw.text((x + dx, y + dy), text, fill=stroke, font=font)
    draw.text((x, y), text, fill=fill, font=font)


def make_title_buttons():
    # Centered vertical 280x38 chamfered buttons with exact 5 original English buttons (StarT, LoaD, SysteM, ExtrA, ExiT).
    specs = [
        ("bt-start.png", "title/bt_start.png", 280, 38, True),
        ("bt-load.png", "title/bt_load.png", 280, 38, False),
        ("bt-system.png", "title/bt_system.png", 280, 38, False),
        ("bt-extra.png", "title/bt_extra.png", 280, 38, False),
        ("bt-exit.png", "title/bt_exit.png", 280, 38, False),
    ]
    stale_chapter = UI_DIR / "bt-chapter.png"
    if stale_chapter.exists():
        stale_chapter.unlink()
    sizes = {}

    for fname, src_rel, bw, bh, is_primary in specs:
        btn = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        draw = ImageDraw.Draw(btn)
        # ReLieF diagonal chamfered bar matching image/Choice/choice.png & image/message.png
        poly = [(10, 1), (bw - 2, 1), (bw - 2, bh - 11), (bw - 11, bh - 2), (1, bh - 2), (1, 10)]
        inner = [(12, 4), (bw - 5, 4), (bw - 5, bh - 13), (bw - 13, bh - 5), (4, bh - 5), (4, 12)]
        if is_primary:
            draw.polygon(poly, fill=(244, 250, 230, 255), outline=(158, 196, 36, 255), width=2)
            draw.polygon(inner, outline=(182, 218, 61, 200))
        else:
            draw.polygon(poly, fill=(255, 255, 255, 255), outline=(182, 218, 61, 255), width=2)
            draw.polygon(inner, outline=(228, 238, 208, 255))

        orig = Image.open(DATA_DIR / "image" / src_rel).convert("RGBA")
        w3 = orig.width // 3
        # State 0: original white fill with crisp grey outline
        glyph_crop = orig.crop((0, 0, w3, orig.height))
        bb = glyph_crop.getbbox()
        if bb:
            glyph_crop = glyph_crop.crop(bb)
        target_h = 22
        target_w = max(1, round(glyph_crop.width * target_h / glyph_crop.height))
        if target_w > bw - 36:
            target_w = bw - 36
            target_h = max(1, round(glyph_crop.height * target_w / glyph_crop.width))
        glyph_scaled = glyph_crop.resize((target_w, target_h), Image.Resampling.LANCZOS)
        gx = (bw - target_w) // 2
        gy = (bh - target_h) // 2
        btn.alpha_composite(glyph_scaled, (gx, gy))

        out_p = UI_DIR / fname
        btn.save(out_p, format="PNG", optimize=True)
        sizes[fname] = out_p.stat().st_size
    return sizes


def make_dialogue_bg():
    # ReLieF 432x271 ruled-notebook frame (horizontal rules rendered per row inside <scroll> so scrolling & font sizes always align)
    canvas = Image.new("RGBA", (432, 271), (247, 250, 243, 255))
    draw = ImageDraw.Draw(canvas)
    # Top speaker header strip (y = 0..38)
    draw.rectangle((0, 0, 432, 38), fill=(242, 247, 232, 255))
    draw.rectangle((0, 0, 6, 38), fill=(182, 218, 61, 255))
    draw.line([(0, 38), (432, 38)], fill=(182, 218, 61, 255), width=2)

    # Chamfered notebook box (y = 44..226, x = 10..422) matching image/message.png
    outer = [(10, 44), (412, 44), (422, 58), (422, 226), (20, 226), (10, 212)]
    inner = [(14, 48), (409, 48), (418, 60), (418, 222), (23, 222), (14, 210)]
    draw.polygon(outer, fill=(255, 255, 255, 255), outline=(191, 197, 187, 255))
    draw.polygon(inner, outline=(216, 221, 212, 255))

    # Footer bar (y = 230..271)
    draw.rectangle((0, 230, 432, 271), fill=(244, 248, 238, 255))
    draw.line([(0, 230), (432, 230)], fill=(214, 224, 198, 255), width=1)
    out = UI_DIR / "dialogue-bg.png"
    canvas.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(out, format="PNG", optimize=True)
    return out.stat().st_size


def make_choice_bar():
    # Crop normal state (left 1/3) of image/Choice/choice.png (1950x59)
    im = Image.open(DATA_DIR / "image/Choice/choice.png").convert("RGBA")
    w = im.width // 3
    normal = im.crop((0, 0, w, im.height))
    resized = normal.resize((388, 54), Image.Resampling.LANCZOS)
    out = UI_DIR / "choice-bar.png"
    resized.save(out, format="PNG", optimize=True)
    return out.stat().st_size


def make_panel_bg():
    # ReLieF lime-bordered white chamfered card backdrop matching base_cg.png / save.png
    im = Image.new("RGBA", (432, 514), (182, 218, 61, 255))
    draw = ImageDraw.Draw(im)
    # Outer white chamfered sheet
    draw.polygon([(12, 8), (416, 8), (424, 24), (424, 502), (412, 506), (20, 506), (8, 490), (8, 16)], fill=(255, 255, 255, 255), outline=(212, 222, 200, 255))
    draw.polygon([(16, 13), (412, 13), (419, 26), (419, 497), (409, 501), (23, 501), (13, 487), (13, 20)], outline=(228, 234, 222, 255))
    out = UI_DIR / "panel-bg.jpg"
    im.convert("RGB").save(out, format="JPEG", quality=76, optimize=True, subsampling=2)
    return out.stat().st_size


def make_logo_icon():
    src_path = ROOT / "probe/cover_source.jpg"
    if not src_path.exists():
        src_path = pathlib.Path(r"D:\Steam\appcache\librarycache\1518770\library_hero.jpg")
    src = Image.open(src_path).convert("RGBA")
    # Crop 580x580 around Ai's face & outstretched hand (from 1920x620 hero artwork)
    crop = src.crop((510, 0, 1090, 580)).resize((192, 192), Image.Resampling.LANCZOS)
    mask = Image.new("L", (192, 192), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((2, 2, 190, 190), fill=255)
    out_im = Image.new("RGBA", (192, 192), (0, 0, 0, 0))
    out_im.paste(crop, (0, 0), mask)
    out = ROOT / "src/common/logo.png"
    out_im.save(out, format="PNG", optimize=True)
    return out.stat().st_size


def build_gallery_files():
    raw = json.loads((CONV_DIR / "gallery-raw.json").read_text("utf-8"))
    imap = json.loads((CONV_DIR / "image-map.json").read_text("utf-8"))

    def convert_mode(mode_obj):
        tabs = []
        for tab in mode_obj["tabs"]:
            groups = []
            for g in tab["groups"]:
                variants = []
                for v in g["variants"]:
                    mapped = imap.get(v["assetKey"])
                    assert mapped, f"Missing baked gallery asset: {v['assetKey']}"
                    variants.append(mapped["src"])
                groups.append({"id": g["id"], "index": g["index"], "variants": variants})
            tabs.append({"id": tab["id"], "title": tab["title"], "groups": groups})
        return {"cgBase": mode_obj["cgBase"], "tabs": tabs}

    out = {
        "defaultMode": "r18",
        "r18": convert_mode(raw["r18"]),
        "allage": convert_mode(raw["allage"]),
    }
    (CONV_DIR / "gallery.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
    gal_txt = ROOT / "src/common/gallery.txt"
    gal_txt.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return gal_txt.stat().st_size


def main():
    res = {
        "titleBgBytes": make_title_bg(),
        "titleLowerBgBytes": make_title_lower_bg(),
        "titleButtons": make_title_buttons(),
        "dialogueBgBytes": make_dialogue_bg(),
        "choiceBarBytes": make_choice_bar(),
        "panelBgBytes": make_panel_bg(),
        "logoBytes": make_logo_icon(),
        "galleryTxtBytes": build_gallery_files(),
    }
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
