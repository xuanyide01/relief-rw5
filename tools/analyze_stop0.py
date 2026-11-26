"""Stop 0 comprehensive forensics for ReLieF: 164 .ks inventory, CG/BG/FG resolution, dual CG mode, title/audio, and OP probe."""
import collections
import json
import pathlib
import re
import subprocess
import sys
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
DATA_DIR = ROOT / "probe" / "extracted" / "data"
PATCH_DIR = ROOT / "probe" / "extracted" / "patch"
REPORT_DIR = ROOT / "reports"
STOP0_DIR = REPORT_DIR / "stop0"
FFMPEG = pathlib.Path(r"D:\codex\2026-09-06\g\work\libs\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe")

ADULT_SCRIPTS = {
    "3_6h.ks",
    "6_2h.ks",
    "momo_1301h.ks",
    "hinako_1401h.ks",
    "ruka_801h.ks",
    "ai_h.ks",
    "hinako_h.ks",
    "momo_h.ks",
    "ruka_h.ks",
    "yuu_h.ks",
}

AUTO_PATH_LIST = [
    "bg/",
    "bg/アイキャッチ/",
    "bg/その他/",
    "bg/第一地区/",
    "bg/第二地区/",
    "bg/都心/",
    "bg/学園/",
    "bg/現実世界/",
    "cg/",
    "cg/アイ/",
    "cg/その他/",
    "cg/もも/",
    "cg/共通/",
    "cg/体験版/",
    "cg/体験版アイ/",
    "cg/体験版日向子/",
    "cg/体験版日向子h/",
    "cg/日向子/",
    "cg/流花/",
    "image/",
    "image/backlog/",
    "image/saveload/",
    "image/system/",
    "image/system/button/",
    "image/system/text/",
    "image/system/window/",
    "image/system/voice/",
    "image/system/sound/",
    "image/extra/",
    "image/extra/button/",
    "image/extra/gallary/",
    "image/extra/music/",
    "image/extra/movie/",
    "image/extra/memories/",
    "image/title/",
    "scenario/",
    "scenario/script/",
    "scenario/script/アイ/",
    "scenario/script/もも/",
    "scenario/script/日向子/",
    "scenario/script/流花/",
    "scenario/memories/",
    "np/",
    "thumb/",
    "video/",
    "bgm/",
    "fg/",
]


def decode_text_file(path: pathlib.Path):
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe"):
        return raw.decode("utf-16"), "utf-16-le-bom"
    if raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16"), "utf-16-be-bom"
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-bom"
    for enc in ("utf-8", "cp932", "utf-16-le"):
        try:
            return raw.decode(enc), enc
        except Exception:
            pass
    raise UnicodeDecodeError("unknown", raw, 0, 1, f"Cannot decode {path}")


def count_chars(text: str):
    hanzi = 0
    kana = 0
    for ch in text:
        code = ord(ch)
        if 0x4E00 <= code <= 0x9FFF or 0x3400 <= code <= 0x4DBF:
            hanzi += 1
        elif 0x3040 <= code <= 0x309F or 0x30A0 <= code <= 0x30FF:
            kana += 1
    return hanzi, kana


def build_merged_asset_index():
    """Merge data + patch (patch overrides data) matching KAG's case-insensitive Storages.addAutoPath lookup."""
    by_full = {}
    by_stem = {}
    by_basename = collections.defaultdict(list)
    by_basestem = collections.defaultdict(list)

    for source_name, base_dir in [("data", DATA_DIR), ("patch", PATCH_DIR)]:
        for p in sorted(base_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(base_dir).as_posix()
            low = rel.lower()
            stem_low = low.rsplit(".", 1)[0] if "." in low.rsplit("/", 1)[-1] else low
            rec = {"source": source_name, "rel": rel, "abs": str(p), "bytes": p.stat().st_size}
            by_full[low] = rec
            by_stem[stem_low] = rec
            bname = low.rsplit("/", 1)[-1]
            bstem = bname.rsplit(".", 1)[0] if "." in bname else bname
            by_basename[bname].append((low, rec))
            by_basestem[bstem].append((low, rec))

    def resolve(ref: str, prefer_prefixes=None):
        if not ref:
            return None
        q = ref.strip().strip('"').strip("'").replace("\\", "/").lstrip("/").lower()
        if not q or q.startswith("&") or q.startswith("%"):
            return "DYNAMIC"
        if q in by_full:
            return by_full[q]
        if q in by_stem:
            return by_stem[q]
        prefixes = list(prefer_prefixes or []) + AUTO_PATH_LIST
        for pref in prefixes:
            cand = pref + q
            if cand in by_full:
                return by_full[cand]
            if cand in by_stem:
                return by_stem[cand]
        if "/" not in q:
            if q in by_basename and len(by_basename[q]) == 1:
                return by_basename[q][0][1]
            if q in by_basestem and len(by_basestem[q]) == 1:
                return by_basestem[q][0][1]
        return None

    return by_full, resolve


def parse_kag_attrs(arg_str: str):
    attrs = {}
    i = 0
    n = len(arg_str)
    while i < n:
        while i < n and arg_str[i].isspace():
            i += 1
        if i >= n:
            break
        k_start = i
        while i < n and arg_str[i] not in "= \t\r\n":
            i += 1
        key = arg_str[k_start:i].lower()
        while i < n and arg_str[i].isspace():
            i += 1
        if i < n and arg_str[i] == "=":
            i += 1
            while i < n and arg_str[i].isspace():
                i += 1
            if i < n and arg_str[i] in ('"', "'"):
                quote = arg_str[i]
                i += 1
                v_start = i
                while i < n and arg_str[i] != quote:
                    i += 1
                val = arg_str[v_start:i]
                if i < n and arg_str[i] == quote:
                    i += 1
            else:
                v_start = i
                while i < n and not arg_str[i].isspace():
                    i += 1
                val = arg_str[v_start:i]
            attrs[key] = val
        else:
            if key:
                attrs[key] = True
    return attrs


def extract_commands(text: str):
    cmds = []
    in_iscript = False
    for lineno, raw_line in enumerate(text.splitlines(), 1):
        s = raw_line.strip()
        if not s or s.startswith(";"):
            continue
        if s.lower().startswith("@iscript") or "[iscript]" in s.lower():
            in_iscript = True
            continue
        if s.lower().startswith("@endscript") or "[endscript]" in s.lower():
            in_iscript = False
            continue
        if in_iscript:
            continue
        if s.startswith("*"):
            cmds.append((lineno, "_label", {"raw": s[1:]}))
            continue
        if s.startswith("@"):
            parts = s[1:].split(None, 1)
            tag = parts[0].lower()
            attrs = parse_kag_attrs(parts[1]) if len(parts) > 1 else {}
            cmds.append((lineno, tag, attrs))
        else:
            for m in re.finditer(r"\[([^\[\]]+)\]", raw_line):
                inner = m.group(1).strip()
                if not inner:
                    continue
                parts = inner.split(None, 1)
                tag = parts[0].lower()
                attrs = parse_kag_attrs(parts[1]) if len(parts) > 1 else {}
                cmds.append((lineno, tag, attrs))
    return cmds


def extract_tjs_array(text: str, var_name: str):
    matches = list(re.finditer(rf"{re.escape(var_name)}\s*=\s*\[", text))
    if not matches:
        return None
    m = matches[-1]
    start = m.end() - 1
    depth = 0
    in_str = None
    i = start
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == "\\" and i + 1 < len(text):
                i += 2
                continue
            if ch == in_str:
                in_str = None
        else:
            if ch in ("'", '"'):
                in_str = ch
            elif ch == "[":
                depth += 1
            elif ch == "]":
                depth -= 1
                if depth == 0:
                    block = text[start : i + 1]
                    # Strip // comments outside strings
                    cleaned_lines = []
                    for line in block.splitlines():
                        cleaned_lines.append(re.sub(r"//.*$", "", line))
                    cleaned = "\n".join(cleaned_lines)
                    # TJS permits empty/void slots like ,, or [,
                    while ",," in cleaned:
                        cleaned = cleaned.replace(",,", ",None,")
                    cleaned = re.sub(r"\[\s*,", "[None,", cleaned)
                    return eval(cleaned, {"__builtins__": {}}, {})
        i += 1
    return None


def analyze_cg_mode(resolve_asset):
    init_files = {
        "r18": DATA_DIR / "scenario" / "cg_mode_init.ks",
        "allage": DATA_DIR / "scenario" / "allage_cg_mode_init.ks",
    }
    modes = {}
    groups_map = [
        ("cg", "flagcg", "sf.cg_flag", "cg.cg_storage", "cg.cg_sstorage"),
        ("hinako", "flaghinako", "sf.hinako_cg_flag", "hinako.cg_storage", "hinako.cg_sstorage"),
        ("ruka", "flagruka", "sf.ruka_cg_flag", "ruka.cg_storage", "ruka.cg_sstorage"),
        ("momo", "flagmomo", "sf.momo_cg_flag", "momo.cg_storage", "momo.cg_sstorage"),
        ("ai", "flagai", "sf.ai_cg_flag", "ai.cg_storage", "ai.cg_sstorage"),
        ("bg", "flagbg", "sf.bg_cg_flag", "bg.cg_storage", "bg.cg_sstorage"),
    ]
    for mode_key, path in init_files.items():
        text, _ = decode_text_file(path)
        m_base = re.search(r"cg\.base\s*=\s*'([^']+)'", text)
        groups = {}
        missing = []
        patch_hits = []
        for gname, macro, flag_var, arr_var, thumb_var in groups_map:
            arr = extract_tjs_array(text, arr_var) or []
            thumbs = extract_tjs_array(text, thumb_var) or []
            variants_count = 0
            resolved_count = 0
            for idx, entry in enumerate(arr):
                items = entry if isinstance(entry, list) else [entry]
                for v_idx, item in enumerate(items):
                    variants_count += 1
                    pref = ["bg/", "cg/"] if gname == "bg" else ["cg/", "bg/"]
                    res = resolve_asset(item, pref)
                    if res is None:
                        missing.append({"group": gname, "group_index": idx, "variant_index": v_idx, "ref": item})
                    elif isinstance(res, dict):
                        resolved_count += 1
                        if res["source"] == "patch":
                            patch_hits.append(res["rel"])
            thumb_missing = []
            for idx, entry in enumerate(thumbs):
                items = entry if isinstance(entry, list) else [entry]
                for item in items:
                    if resolve_asset(item, ["thumb/"]) is None:
                        thumb_missing.append({"group": gname, "index": idx, "ref": item})
            groups[gname] = {
                "macro": macro,
                "flag_var": flag_var,
                "group_count": len(arr),
                "variant_count": variants_count,
                "resolved_variants": resolved_count,
                "thumb_missing_count": len(thumb_missing),
                "sample_first_3": arr[:3],
            }
        modes[mode_key] = {
            "script": str(path.relative_to(DATA_DIR).as_posix()),
            "cg_base": m_base.group(1) if m_base else None,
            "groups": groups,
            "total_groups": sum(g["group_count"] for g in groups.values()),
            "total_variants": sum(g["variant_count"] for g in groups.values()),
            "missing_cg_assets": missing,
            "patch_resolved_count": len(set(patch_hits)),
        }

    # Check gallery scripts
    gallary_scripts = {}
    for gname in ["gallary.ks", "gallary_hinako.ks", "gallary_ruka.ks", "gallary_momo.ks", "gallary_ai.ks", "gallary_bg.ks"]:
        gt, _ = decode_text_file(DATA_DIR / "scenario" / gname)
        gallary_scripts[gname] = {
            "lines": len(gt.splitlines()),
            "uses_r18version": "r18version" in gt,
            "target_objects": sorted(set(re.findall(r"\b(cg|hinako|ruka|momo|ai|bg)\.", gt))),
            "flag_vars": sorted(set(re.findall(r"sf\.[a-zA-Z0-9_]+", gt))),
        }

    return {
        "dual_mode_switch": "first.ks sets r18version = Storages.isExistentStorage(System.exePath + 'patch.xp3'); calls cg_mode_init.ks if true else allage_cg_mode_init.ks",
        "numbering_rule": "Each gallery tab uses a dedicated 0-based group index array (cg.cg_storage[i], hinako.cg_storage[i], ruka.cg_storage[i], momo.cg_storage[i], ai.cg_storage[i], bg.cg_storage[i]) with nested 0-based variant index [j], recorded in sf.cg_flag / sf.hinako_cg_flag / sf.ruka_cg_flag / sf.momo_cg_flag / sf.ai_cg_flag / sf.bg_cg_flag via flagcg/flaghinako/flagruka/flagmomo/flagai/flagbg macros inside @cg/@bg.",
        "modes": modes,
        "gallary_scripts": gallary_scripts,
    }


def analyze_title_and_ui(ks_texts):
    title_txt = ks_texts["scenario/title.ks"]
    extra_txt = ks_texts["scenario/extra_menu.ks"]
    memories_txt = ks_texts["scenario/memories.ks"]
    movie_txt = ks_texts["scenario/movie.ks"]
    music_txt = ks_texts["scenario/music.ks"]
    music_init_txt = ks_texts["scenario/music_mode_init.ks"]
    window_txt = ks_texts["scenario/window.ks"]
    system_menu_txt = ks_texts["scenario/system_menu.ks"]
    macro_txt = ks_texts["scenario/macro.ks"]
    config_tjs = decode_text_file(DATA_DIR / "system" / "Config.tjs")[0]

    # Collect all sf.* assignments across all scripts to document route/ending/unlock flags
    sf_sets = collections.defaultdict(list)
    for rel, txt in ks_texts.items():
        for lineno, line in enumerate(txt.splitlines(), 1):
            for m in re.finditer(r"(sf\.[a-zA-Z0-9_]+)\s*=\s*([^;\]\r\n]+)", line):
                var = m.group(1)
                if any(k in var for k in ("memories", "movie", "end", "clear", "route", "extra", "gallary")):
                    sf_sets[var].append({"script": rel, "line": lineno, "expr": line.strip()})

    # Parse music_storage / music_caption
    music_storages = extract_tjs_array(music_init_txt, "music.music_storage") or []
    music_captions = extract_tjs_array(music_init_txt, "music.music_caption") or []
    bgm_title_idx = music_storages.index("title_BGM") if "title_BGM" in music_storages else -1

    # Extract title.ks verbatim key snippets
    title_lines = title_txt.splitlines()
    title_snippets = {
        "bgm_command": [f"L{i+1}: {l}" for i, l in enumerate(title_lines) if "bgm" in l.lower()],
        "background_and_layers": [f"L{i+1}: {l}" for i, l in enumerate(title_lines) if "[image " in l.lower()],
        "buttons": [f"L{i+1}: {l}" for i, l in enumerate(title_lines) if "[button " in l.lower() or "[locate " in l.lower()],
        "start_transition": [f"L{i+1}: {l}" for i, l in enumerate(title_lines[149:167], 150)],
    }

    # Check scWidth / scHeight
    m_w = re.search(r"scWidth\s*=\s*(\d+)", config_tjs)
    m_h = re.search(r"scHeight\s*=\s*(\d+)", config_tjs)

    # Check fg sprite macro geometry from macro.ks
    chara_section = []
    in_chara = False
    for i, l in enumerate(macro_txt.splitlines(), 1):
        if '[macro name="chara"]' in l:
            in_chara = True
        if in_chara:
            chara_section.append(f"L{i}: {l}")
            if "[endmacro]" in l:
                break

    return {
        "canvas": {
            "scWidth": int(m_w.group(1)) if m_w else 1280,
            "scHeight": int(m_h.group(1)) if m_h else 720,
            "dialogue_box": {
                "message0_init": "left=150 top=493 width=980 height=200 marginl=74 margint=53 marginr=60 marginb=45 (layer 98 image left=150 top=493 width=980 height=190 storage=message)",
                "message0_messagein": "left=150 top=493 width=980 height=190 marginl=100 margint=45 marginr=100 marginb=45 (layer 98 image left=150 top=493 width=860 height=190 storage=message)",
                "nameplate_layer99": "left=514 top=477 storage=NP/<speaker>",
                "cinema_mode_message1": "left=210 top=500 width=860 height=190 opacity=0 marginl=60 margint=45 marginr=60 marginb=45",
            },
        },
        "title_bgm": {
            "macro_call": '@bgm src="title_BGM" time=1000',
            "source_script": "scenario/title.ks:19",
            "music_caption": music_captions[bgm_title_idx] if 0 <= bgm_title_idx < len(music_captions) else None,
            "asset_path": "bgm/title_BGM.ogg",
            "stop_on_start": "@bgmout at scenario/title.ks:166 before [jump storage=\"script/start.ks\"]",
            "replay_after_movie": "@bgm src=\"title_BGM\" time=1000 at scenario/movie_play.ks:80",
        },
        "title_background": {
            "dynamic_by_progress": False,
            "evidence": "title.ks uses fixed background assets: animated intro scrolls start_scroll then crossfades image/title/start_ + frame + image/title/logo (left=30, top=35) + title (left=338, top=216); *menu_skip directly renders image/title/start_01 + frame + image/title/logo + title. No sf.* conditional expression changes the title background in title.ks.",
            "assets": [
                "image/title/white.png",
                "BG/start_scroll (or image/start_scroll)",
                "image/title/start_.png",
                "image/title/start_01.png",
                "image/title/logo.png",
                "image/title.png",
                "image/frame.png",
                "image/title/bt_start.png",
                "image/title/bt_load.png",
                "image/title/bt_system.png",
                "image/title/bt_extra.png",
                "image/title/bt_exit.png",
            ],
        },
        "title_and_extra_unlock_conditions": {
            "title_buttons_always_enabled": ["bt_start (*start)", "bt_load (*load)", "bt_system (*system)", "bt_extra (*extra)", "bt_exit (*exit)"],
            "memories_unlock_conditions_in_memories_ks": {
                "ruka": "sf.ruka_memories_flag == 1",
                "momo": "sf.momo_memories_flag == 1",
                "ai": "sf.ai_memories_flag == 1",
                "hinako": "sf.hinako_memories_flag == 1",
            },
            "movie_unlock_conditions_in_movie_ks": {
                "auto_unlock_rules": [
                    "sf.movie_flag=1 cond='sf.ai_memories_flag==1'",
                    "sf.plologe_movie_flag=1, sf.op_movie_flag=1 cond='sf.momo_memories_flag==1 || sf.hinako_memories_flag==1 || sf.ruka_memories_flag==1'",
                ],
                "Prologue.wmv": "sf.movie_flag==1 || sf.plologe_movie_flag==1",
                "ReLief_OP.wmv": "sf.movie_flag==1 || sf.op_movie_flag==1",
                "ED_hinako.wmv": "sf.movie_flag==1 || sf.hinako_memories_flag==1",
                "ED_ruka.wmv": "sf.movie_flag==1 || sf.ruka_memories_flag==1",
                "ED_momo.wmv": "sf.movie_flag==1 || sf.momo_memories_flag==1",
                "DaisyBell.wmv": "sf.movie_flag==1 || sf.daisybell_movie_flag==1",
                "ピアノ二重奏.wmv": "sf.movie_flag==1 || sf.piano_movie_flag==1",
                "GED_voice.wmv": "sf.movie_flag==1 || sf.ai_memories_flag==1",
            },
            "sf_flag_setters": dict(sf_sets),
        },
        "title_ks_snippets": title_snippets,
        "sprite_macro_chara": chara_section,
        "system_ui_references": {
            "extra_menu_tabs": ["gallary.ks", "memories.ks (if r18version)", "music.ks", "movie.ks"],
            "system_menu_tabs": ["window.ks", "text.ks", "sound.ks", "voice.ks"],
        },
    }


def probe_media():
    op_wmv = DATA_DIR / "video" / "ReLief_OP.wmv"
    title_ogg = DATA_DIR / "bgm" / "title_BGM.ogg"
    test_frame = ROOT / "probe" / "op_test_frame.png"

    def ffprobe_text(p: pathlib.Path):
        res = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(p)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        return res.stderr

    op_info = ffprobe_text(op_wmv)
    bgm_info = ffprobe_text(title_ogg)

    # Extract 1 test frame at 35s
    subprocess.run(
        [str(FFMPEG), "-y", "-ss", "00:00:35", "-i", str(op_wmv), "-frames:v", "1", str(test_frame)],
        check=True,
        capture_output=True,
    )
    im = Image.open(test_frame)
    im.load()
    frame_size = im.size
    frame_mode = im.mode

    # Check font availability
    noto_vf = pathlib.Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
    tfts = sorted((DATA_DIR / "font").glob("*.tft"))

    return {
        "op_wmv": {
            "path": str(op_wmv),
            "bytes": op_wmv.stat().st_size,
            "ffmpeg_probe": op_info,
            "test_frame_path": str(test_frame),
            "test_frame_bytes": test_frame.stat().st_size,
            "test_frame_size": list(frame_size),
            "test_frame_mode": frame_mode,
        },
        "title_bgm": {
            "path": str(title_ogg),
            "bytes": title_ogg.stat().st_size,
            "ffmpeg_probe": bgm_info,
        },
        "fonts": {
            "original_tft_count": len(tfts),
            "original_tft_names": [p.name for p in tfts],
            "static_subset_candidate": str(noto_vf) if noto_vf.exists() else None,
        },
    }


def main():
    STOP0_DIR.mkdir(parents=True, exist_ok=True)
    by_full, resolve_asset = build_merged_asset_index()

    ks_files = sorted(DATA_DIR.rglob("*.ks"))
    assert len(ks_files) == 164, f"Expected 164 .ks files, got {len(ks_files)}"

    ks_texts = {}
    scripts_meta = []
    story_graph_edges = []
    adult_cg_audit = []
    total_hanzi = 0
    total_kana = 0

    all_bg_refs = set()
    all_cg_refs = set()
    all_fg_refs = set()
    unresolved_refs = []

    for p in ks_files:
        rel = p.relative_to(DATA_DIR).as_posix()
        txt, enc = decode_text_file(p)
        ks_texts[rel] = txt
        hanzi, kana = count_chars(txt)
        total_hanzi += hanzi
        total_kana += kana

        is_story = rel.startswith("scenario/script/")
        is_memories_scene = rel.startswith("scenario/memories/")
        low_name = p.name.lower()
        is_adult = low_name in ADULT_SCRIPTS or low_name.endswith("h.ks")

        cmds = extract_commands(txt)
        labels = []
        jumps = []
        calls = []
        choices = []
        cg_refs = []
        bg_refs = []
        fg_cmds = []
        bgm_refs = []
        video_refs = []

        for lineno, tag, attrs in cmds:
            if tag == "_label":
                raw_lbl = attrs["raw"]
                if "|" in raw_lbl:
                    lbl_id, lbl_title = raw_lbl.split("|", 1)
                else:
                    lbl_id, lbl_title = raw_lbl, ""
                if lbl_id not in ("", "save", "label"):
                    labels.append({"line": lineno, "id": lbl_id, "title": lbl_title})
                elif lbl_title and not labels:
                    labels.append({"line": lineno, "id": lbl_id, "title": lbl_title})
            elif tag == "jump":
                st = attrs.get("storage", "")
                tg = attrs.get("target", "")
                jumps.append({"line": lineno, "storage": st, "target": tg, "cond": attrs.get("cond")})
                if is_story or is_memories_scene:
                    story_graph_edges.append({"from": rel, "line": lineno, "type": "jump", "storage": st, "target": tg})
            elif tag == "call":
                st = attrs.get("storage", "")
                tg = attrs.get("target", "")
                calls.append({"line": lineno, "storage": st, "target": tg})
            elif tag in ("choice", "choice3", "choice4", "link"):
                choices.append({"line": lineno, "tag": tag, "label": attrs.get("label", ""), "result": attrs.get("result", ""), "target": attrs.get("target", ""), "storage": attrs.get("storage", "")})
            elif tag == "cg":
                src = attrs.get("src", "")
                if src:
                    cg_refs.append(src)
                    all_cg_refs.add(src)
                    res = resolve_asset(src, ["cg/", "bg/"])
                    if res is None:
                        unresolved_refs.append({"script": rel, "line": lineno, "tag": "cg", "src": src})
                    if is_adult:
                        adult_cg_audit.append({
                            "script": rel,
                            "line": lineno,
                            "src": src,
                            "resolved": res is not None,
                            "source_archive": res["source"] if isinstance(res, dict) else str(res),
                            "resolved_path": res["rel"] if isinstance(res, dict) else None,
                        })
            elif tag == "bg":
                src = attrs.get("src", "")
                if src:
                    bg_refs.append(src)
                    all_bg_refs.add(src)
                    res = resolve_asset(src, ["bg/", "cg/"])
                    if res is None:
                        unresolved_refs.append({"script": rel, "line": lineno, "tag": "bg", "src": src})
            elif tag in ("chara", "drive_mode_in"):
                base = attrs.get("base")
                body = attrs.get("body")
                mayu = attrs.get("mayu")
                eye = attrs.get("eye")
                noeye = attrs.get("noeye")
                mouth = attrs.get("mouth")
                effect = attrs.get("effect")
                fg_cmds.append({"line": lineno, "pos": attrs.get("pos"), "base": base, "body": body})
                if base and isinstance(base, str) and not base.startswith("&"):
                    parts_to_check = []
                    if body and not str(body).startswith("&"):
                        parts_to_check.append(f"FG/{base}/体/{body}.png")
                    if mayu and not str(mayu).startswith("&"):
                        parts_to_check.append(f"FG/{base}/眉/{mayu}")
                    if eye and not str(eye).startswith("&"):
                        parts_to_check.append(f"FG/{base}/目/{eye}")
                    if noeye and not str(noeye).startswith("&"):
                        parts_to_check.append(f"FG/{base}/目染めなし/{noeye}")
                    if mouth and not str(mouth).startswith("&"):
                        parts_to_check.append(f"FG/{base}/口/{mouth}")
                    if effect and not str(effect).startswith("&"):
                        parts_to_check.append(f"FG/{base}/効果/{effect}")
                    for fp in parts_to_check:
                        all_fg_refs.add(fp)
                        if resolve_asset(fp) is None:
                            unresolved_refs.append({"script": rel, "line": lineno, "tag": tag, "src": fp})
            elif tag in ("bgm", "bgm1", "bgm2", "bgm3", "playbgm", "fadeinbgm"):
                src = attrs.get("src") or attrs.get("storage")
                if src:
                    bgm_refs.append(src)
            elif tag == "openvideo":
                st = attrs.get("storage")
                if st:
                    video_refs.append(st)

        # Infer dialogue line count (non-empty, non-command, non-comment lines outside iscript)
        text_lines = 0
        in_iscript = False
        for raw_line in txt.splitlines():
            s = raw_line.strip()
            if not s or s.startswith(";"):
                continue
            if s.lower().startswith("@iscript") or "[iscript]" in s.lower():
                in_iscript = True
                continue
            if s.lower().startswith("@endscript") or "[endscript]" in s.lower():
                in_iscript = False
                continue
            if in_iscript or s.startswith("*") or s.startswith("@"):
                continue
            cleaned = re.sub(r"\[[^\[\]]+\]", "", s).strip()
            if cleaned:
                text_lines += 1

        scripts_meta.append(
            {
                "path": rel,
                "category": "story" if is_story else ("memories_scene" if is_memories_scene else "system"),
                "adult": is_adult,
                "encoding": enc,
                "bytes": p.stat().st_size,
                "lines": len(txt.splitlines()),
                "text_lines": text_lines,
                "hanzi": hanzi,
                "kana": kana,
                "labels": labels[:10],
                "jumps": jumps,
                "choices": choices,
                "cg_count": len(cg_refs),
                "unique_cgs": sorted(set(cg_refs)),
                "bg_count": len(bg_refs),
                "chara_count": len(fg_cmds),
                "bgm_refs": sorted(set(bgm_refs)),
                "video_refs": sorted(set(video_refs)),
            }
        )

    assert total_hanzi > 100000, f"Unexpectedly low Hanzi count: {total_hanzi}"

    # Verify 0 missing adult CG references
    missing_adult_cgs = [x for x in adult_cg_audit if not x["resolved"]]

    # Also check memories/* scripts for any image/cg tags
    memories_scenes = [s for s in scripts_meta if s["category"] == "memories_scene"]

    # Check how each route ends
    endings = []
    for s in scripts_meta:
        if s["category"] == "story":
            for j in s["jumps"]:
                if "title" in str(j["storage"]).lower() or not s["jumps"]:
                    endings.append({"script": s["path"], "jump": j})

    ks_inv = {
        "total_ks": len(scripts_meta),
        "story_ks": sum(1 for s in scripts_meta if s["category"] == "story"),
        "memories_scene_ks": len(memories_scenes),
        "system_ks": sum(1 for s in scripts_meta if s["category"] == "system"),
        "adult_ks_list": [s["path"] for s in scripts_meta if s["adult"]],
        "total_hanzi": total_hanzi,
        "total_kana": total_kana,
        "unique_bg_refs": len(all_bg_refs),
        "unique_cg_refs": len(all_cg_refs),
        "unique_fg_part_refs": len(all_fg_refs),
        "unresolved_asset_refs": unresolved_refs,
        "adult_cg_audit": {
            "total_cg_calls": len(adult_cg_audit),
            "unique_cgs": len(set(x["src"] for x in adult_cg_audit)),
            "from_data": len(set(x["src"] for x in adult_cg_audit if x["source_archive"] == "data")),
            "from_patch": len(set(x["src"] for x in adult_cg_audit if x["source_archive"] == "patch")),
            "missing_count": len(missing_adult_cgs),
            "missing": missing_adult_cgs,
            "details": adult_cg_audit,
        },
        "story_edges": story_graph_edges,
        "endings_detected": endings,
        "scripts": scripts_meta,
    }
    (STOP0_DIR / "ks_inventory.json").write_text(json.dumps(ks_inv, ensure_ascii=False, indent=2), "utf-8")

    cg_mode = analyze_cg_mode(resolve_asset)
    (STOP0_DIR / "cg_mode_analysis.json").write_text(json.dumps(cg_mode, ensure_ascii=False, indent=2), "utf-8")

    title_report = analyze_title_and_ui(ks_texts)
    (REPORT_DIR / "title.json").write_text(json.dumps(title_report, ensure_ascii=False, indent=2), "utf-8")

    media_report = probe_media()
    (STOP0_DIR / "media_probe.json").write_text(json.dumps(media_report, ensure_ascii=False, indent=2), "utf-8")

    print(f"KS total={ks_inv['total_ks']} story={ks_inv['story_ks']} mem={ks_inv['memories_scene_ks']} sys={ks_inv['system_ks']}")
    print(f"Hanzi={total_hanzi} Kana={total_kana}")
    print(f"Adult scripts={len(ks_inv['adult_ks_list'])}: {ks_inv['adult_ks_list']}")
    print(f"Adult CG calls={ks_inv['adult_cg_audit']['total_cg_calls']} unique={ks_inv['adult_cg_audit']['unique_cgs']} from_data={ks_inv['adult_cg_audit']['from_data']} from_patch={ks_inv['adult_cg_audit']['from_patch']} missing={ks_inv['adult_cg_audit']['missing_count']}")
    print(f"Unresolved script asset refs={len(unresolved_refs)}")
    print(f"CG mode R18: {cg_mode['modes']['r18']['total_groups']} groups / {cg_mode['modes']['r18']['total_variants']} variants / missing={len(cg_mode['modes']['r18']['missing_cg_assets'])}")
    print(f"CG mode AllAge: {cg_mode['modes']['allage']['total_groups']} groups / {cg_mode['modes']['allage']['total_variants']} variants / missing={len(cg_mode['modes']['allage']['missing_cg_assets'])}")
    print(f"OP test frame: {media_report['op_wmv']['test_frame_size']} {media_report['op_wmv']['test_frame_mode']} ({media_report['op_wmv']['test_frame_bytes']} B)")


if __name__ == "__main__":
    main()
