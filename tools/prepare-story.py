"""Compile all ReLieF .ks story & omake scripts into graph.json, node frames, image requests, and text-source."""
import importlib.util
import json
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
DATA_DIR = ROOT / "probe/extracted/data"
CONV_DIR = ROOT / "converted"
REPORT_DIR = ROOT / "reports/stop1"
CONV_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("a0", ROOT / "tools/analyze_stop0.py")
a0 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a0)

SPEAKER_MAP = {
    "司": "司",
    "日向子": "日向子",
    "流花": "流花",
    "もも": "萌萌",
    "アイ": "艾",
    "理人": "理人",
    "トト": "图图",
    "ミリャ": "米莉亚",
    "伊砂": "伊砂",
    "三国": "三国",
    "アルファ": "阿尔法",
    "ユウ": "优",
    "響子": "响子",
    "紗希": "纱希",
    "義貴": "义贵",
    "？？？": "？？？",
    "真": "真",
    "夏奈": "夏奈",
    "斎藤": "斋藤",
    "二上司": "二上司",
    "おばあちゃん": "老奶奶",
    "人事部長": "人事部长",
    "新田父": "新田父",
    "クラスメイト": "同学",
    "日向子の父": "日向子之父",
    "少女": "少女",
    "女の子": "女孩",
    "先生": "老师",
    "医師": "医生",
    "医者": "医生",
    "男子生徒": "男学生",
    "女子生徒": "女学生",
}

SLOT_FROM_POS = {"c": "1", "l": "2", "r": "3", "cl": "4", "cr": "5"}
SLOT_ORDER = {"2": 0, "4": 1, "1": 2, "5": 3, "3": 4, "7": 5}

DEFAULT_TITLE_BY_PREFIX = {
    "1_0": "序章",
    "1_1": "第1章 · 第一天",
    "1_2": "第1章 · 组成小组",
    "1_2_choice_1": "第1章 · 赞成",
    "1_2_choice_2": "第1章 · 反对",
    "1_2_choice_after": "第1章 · 午后",
    "1_3": "第1章 · 日向子游仙境",
    "1_4": "第1章 · 探索",
    "1_5": "第1章 · 夜晚",
    "1_6": "第1章 · 练习",
    "1_7": "第1章 · 约定",
    "1_8": "第1章 · 交错",
    "1_9": "第1章 · 秘密",
    "1_10": "第1章 · 回响",
    "2_1": "第2章 · 休日",
    "2_2a": "第2章 · 上街闲逛",
    "2_2b": "第2章 · 前往图书馆",
    "2_3": "第2章 · 讨厌蔬菜",
    "2_4": "第2章 · 改变",
    "2_5": "第2章 · 料理",
    "2_6": "第2章 · 必要之物",
    "2_6_選択合流": "第2章 · 分歧前夜",
}


def storage_to_node_id(storage: str) -> str:
    s = storage.strip().strip('"').strip("'").replace("\\", "/")
    s = re.sub(r"^scenario/", "", s, flags=re.IGNORECASE)
    s = re.sub(r"^script/", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\.ks$", "", s, flags=re.IGNORECASE)
    if "/" in s:
        s = s.rsplit("/", 1)[-1]
    return s


def strip_inline_tags(line: str) -> str:
    # Convert [r] to newline; preserve ruby base text; strip other tags
    line = re.sub(r"\[r\]", "\n", line, flags=re.IGNORECASE)
    line = re.sub(r"\[([^\[\]]+)\]", "", line)
    return line


def sprite_asset_key(attrs: dict, is_drive: bool) -> tuple[str, dict]:
    base = str(attrs.get("base", "")).strip()
    body = str(attrs.get("body", "")).strip()
    mayu = str(attrs.get("mayu", "")).strip()
    eye = str(attrs.get("eye", "")).strip()
    noeye = str(attrs.get("noeye", "")).strip()
    mouth = str(attrs.get("mouth", "")).strip()
    effect = str(attrs.get("effect", "")).strip()
    mask = str(attrs.get("mask", "")).strip()
    fliplr = str(attrs.get("fliplr", "false")).strip().lower() == "true"

    body_key = f"fg_body:{base}|{body}|{mask}|{int(fliplr)}|{int(is_drive)}"
    expr_key = f"fg_expr:{base}|{mayu}|{eye}|{noeye}|{mouth}|{effect}|{mask}|{int(fliplr)}"
    combo_key = f"fg:{base}|{body}|{mayu}|{eye}|{noeye}|{mouth}|{effect}|{mask}|{int(fliplr)}|{int(is_drive)}"
    meta = {
        "key": combo_key,
        "kind": "sprite",
        "base": base,
        "body": body,
        "mayu": mayu,
        "eye": eye,
        "noeye": noeye,
        "mouth": mouth,
        "effect": effect,
        "mask": mask,
        "fliplr": fliplr,
        "drive": is_drive,
        "bodyKey": body_key,
        "exprKey": expr_key,
    }
    return combo_key, meta


def classify_route(rel: str) -> tuple[str, bool]:
    low = rel.lower()
    if rel.startswith("scenario/memories/"):
        return "memories", True
    if "/もも/" in rel:
        return "momo", low.endswith("h.ks")
    if "/日向子/" in rel:
        return "hinako", low.endswith("h.ks")
    if "/流花/" in rel:
        return "ruka", low.endswith("h.ks")
    if "/アイ/" in rel:
        return "ai", low.endswith("h.ks")
    return "common", False


def parse_script_lines(
    lines,
    script_rel: str,
    resolve_asset,
    image_requests: dict,
    init_state=None,
    r18_mode=True,
    momo_flag=0,
):
    state = {
        "bg": init_state["bg"] if init_state else "data:BG/その他/none.png",
        "sprites": dict(init_state["sprites"]) if init_state else {},
        "speaker": "",
        "title": "",
        "message_layer": "message0",
    }

    frames = []
    pending_text = []
    choices = []
    next_jumps = []
    complete = []
    cond_stack = []  # list of bools (active/inactive)

    def is_active():
        return all(cond_stack)

    def register_bg_cg(raw_ref: str, prefer):
        res = resolve_asset(raw_ref, prefer)
        assert isinstance(res, dict), f"Unresolved image {raw_ref} in {script_rel}"
        key = f"{res['source']}:{res['rel']}"
        if key not in image_requests:
            image_requests[key] = {
                "key": key,
                "kind": "bg" if res["rel"].lower().startswith("bg/") else "cg",
                "source": res["source"],
                "rel": res["rel"],
                "abs": res["abs"],
                "raw_ref": raw_ref,
            }
        return key

    def flush_dialogue():
        nonlocal pending_text
        if not pending_text:
            return
        text = "\n".join(pending_text).strip("\r\n")
        pending_text = []
        if not text:
            return
        # Assert idempotent slot invariant: at most 1 sprite per slot
        assert len(state["sprites"]) == len(set(state["sprites"].keys()))
        visible_slots = [s for s in state["sprites"] if state["sprites"][s].get("visible", True)]
        ordered_slots = sorted(visible_slots, key=lambda s: SLOT_ORDER.get(s, 99))
        sp_list = [{k: v for k, v in state["sprites"][s].items() if k != "visible"} for s in ordered_slots]
        frames.append({
            "speaker": state["speaker"],
            "text": text,
            "art": {
                "background": state["bg"],
                "sprites": sp_list,
            },
        })

    def eval_cond_expr(exp: str) -> bool:
        e = exp.strip()
        if e == "r18version":
            return r18_mode
        if e == "!r18version":
            return not r18_mode
        if "f.momo_root_flag==1" in e:
            return momo_flag == 1
        if "sf.yuu_voice_flag!=1" in e:
            return False
        if "sf.ruka_memories_flag==1 && sf.momo_memories_flag==1 && sf.hinako_memories_flag==1" in e:
            return True
        return True

    in_iscript = False
    for lineno, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s or s.startswith(";"):
            continue
        low = s.lower()
        if low.startswith("@iscript") or "[iscript]" in low:
            in_iscript = True
            continue
        if low.startswith("@endscript") or "[endscript]" in low:
            in_iscript = False
            continue
        if in_iscript:
            continue

        # Handle conditional blocks cleanly
        if low.startswith("[if ") or low.startswith("@if "):
            m = re.search(r"exp\s*=\s*(['\"])(.*?)\1", s)
            exp = m.group(2) if m else ""
            cond_stack.append(eval_cond_expr(exp))
            continue
        if low.startswith("[elsif ") or low.startswith("@elsif "):
            if cond_stack:
                prev = cond_stack.pop()
                m = re.search(r"exp\s*=\s*(['\"])(.*?)\1", s)
                exp = m.group(2) if m else ""
                cond_stack.append((not prev) and eval_cond_expr(exp))
            continue
        if low == "[else]" or low == "@else":
            if cond_stack:
                cond_stack[-1] = not cond_stack[-1]
            continue
        if low == "[endif]" or low == "@endif":
            if cond_stack:
                cond_stack.pop()
            continue

        if not is_active():
            continue

        if s.startswith("*"):
            lbl = s[1:]
            if "|" in lbl:
                lid, ltitle = lbl.split("|", 1)
                if ltitle.strip() and not state["title"]:
                    state["title"] = ltitle.strip()
            continue

        # Parse @tag or [tag] lines
        if s.startswith("@"):
            parts = s[1:].split(None, 1)
            cmds = [(parts[0].lower(), a0.parse_kag_attrs(parts[1]) if len(parts) > 1 else {})]
            plain = ""
        else:
            cmds = []
            for m in re.finditer(r"\[([^\[\]]+)\]", s):
                inner = m.group(1).strip()
                if not inner:
                    continue
                p2 = inner.split(None, 1)
                cmds.append((p2[0].lower(), a0.parse_kag_attrs(p2[1]) if len(p2) > 1 else {}))
            plain = strip_inline_tags(s).strip()

        for tag, attrs in cmds:
            if tag == "current":
                if attrs.get("layer"):
                    state["message_layer"] = str(attrs["layer"])
            elif tag == "bg":
                src = attrs.get("src", "")
                if src:
                    state["bg"] = register_bg_cg(src, ["bg/", "cg/"])
            elif tag == "cg":
                src = attrs.get("src", "")
                if src:
                    if str(attrs.get("layer", "base")).lower() == "base":
                        state["sprites"].clear()
                    state["bg"] = register_bg_cg(src, ["cg/", "bg/"])
            elif tag == "blackout":
                state["bg"] = register_bg_cg("その他/none", ["bg/"])
                state["sprites"].clear()
            elif tag in ("all_layer_out", "all_out"):
                st = attrs.get("storage", "BG/その他/none")
                state["bg"] = register_bg_cg(st, ["bg/"])
                state["sprites"].clear()
            elif tag == "noch":
                state["sprites"].clear()
            elif tag == "charaout":
                pos = str(attrs.get("pos", "")).lower()
                slot = SLOT_FROM_POS.get(pos)
                if slot:
                    state["sprites"].pop(slot, None)
            elif tag == "drive_mode_out":
                state["sprites"].pop("7", None)
            elif tag in ("chara", "drive_mode_in"):
                is_drive = tag == "drive_mode_in"
                pos = "drive" if is_drive else str(attrs.get("pos", "c")).lower()
                slot = "7" if is_drive else SLOT_FROM_POS.get(pos, "1")
                if slot in ("1", "2", "3"):
                    state["sprites"].pop("4", None)
                    state["sprites"].pop("5", None)
                elif slot in ("4", "5"):
                    state["sprites"].pop("1", None)
                    state["sprites"].pop("2", None)
                    state["sprites"].pop("3", None)
                key, meta = sprite_asset_key(attrs, is_drive)
                if key not in image_requests:
                    image_requests[key] = meta
                sp_entry = {
                    "slot": slot,
                    "pos": pos,
                    "asset": key,
                    "visible": str(attrs.get("visible", "true")).strip().lower() != "false",
                }
                if attrs.get("left") not in (None, True) and not str(attrs["left"]).startswith("&"):
                    sp_entry["left"] = int(float(attrs["left"]))
                if attrs.get("top") not in (None, True) and not str(attrs["top"]).startswith("&"):
                    sp_entry["top"] = int(float(attrs["top"]))
                state["sprites"][slot] = sp_entry
            elif tag == "all_chara_fore":
                pos_vals = {str(v).lower() for v in attrs.values() if isinstance(v, str)}
                any_matched = False
                for sp in state["sprites"].values():
                    if sp["pos"] in pos_vals:
                        sp["visible"] = True
                        any_matched = True
                if not any_matched:
                    for sp in state["sprites"].values():
                        sp["visible"] = True
            elif tag == "freeimage":
                lay = str(attrs.get("layer", ""))
                if lay in ("1", "2", "3", "4", "5", "7"):
                    state["sprites"].pop(lay, None)
            elif tag == "name":
                raw_sp = str(attrs.get("src", "")).strip()
                state["speaker"] = SPEAKER_MAP.get(raw_sp, raw_sp)
            elif tag == "noname":
                pass
            elif tag in ("lr", "lrcm", "p"):
                flush_dialogue()
            elif tag == "mr":
                flush_dialogue()
                state["speaker"] = ""
            elif tag == "openvideo":
                st = str(attrs.get("storage", ""))
                if "relief_op" in st.lower():
                    flush_dialogue()
                    frames.append({"kind": "op"})
            elif tag in ("choice", "choice3", "choice4"):
                lbl = str(attrs.get("label", "")).strip()
                res_lbl = str(attrs.get("result", "")).lstrip("*").strip()
                if lbl:
                    choices.append({"text": lbl, "result": res_lbl})
            elif tag == "eval":
                exp = str(attrs.get("exp", ""))
                if "sf.momo_memories_flag=1" in exp:
                    complete.append("momo")
                elif "sf.ruka_memories_flag=1" in exp:
                    complete.append("ruka")
                elif "sf.hinako_memories_flag=1" in exp:
                    complete.append("hinako")
                elif "sf.ai_memories_flag=1" in exp:
                    complete.append("ai")
            elif tag == "jump":
                st = str(attrs.get("storage", ""))
                tg = str(attrs.get("target", "")).lstrip("*")
                if st:
                    next_jumps.append({"storage": st, "target": tg})

        if plain and state["message_layer"] != "message2":
            pending_text.append(plain)

    flush_dialogue()
    return {
        "title": state["title"],
        "frames": frames,
        "choices": choices,
        "next_jumps": next_jumps,
        "complete": sorted(set(complete)),
        "end_state": state,
    }


def main():
    _, resolve_asset = a0.build_merged_asset_index()
    image_requests = {}

    story_files = sorted(
        p for p in (DATA_DIR / "scenario/script").rglob("*.ks") if p.name.lower() != "start.ks"
    )
    omake_files = sorted((DATA_DIR / "scenario/memories").glob("*_omake.ks"))
    all_files = story_files + omake_files

    parsed_by_id = {}
    for p in all_files:
        rel = p.relative_to(DATA_DIR).as_posix()
        nid = storage_to_node_id(rel)
        txt = p.read_bytes().decode("utf-16")
        lines = txt.splitlines()

        if nid == "2_3":
            # Split 2_3 around [if exp="f.momo_root_flag==1"] .. [endif]
            idx_if = next(i for i, l in enumerate(lines) if "f.momo_root_flag==1" in l)
            idx_end = next(i for i in range(idx_if, len(lines)) if lines[i].strip().lower() == "[endif]")
            r_a = parse_script_lines(lines[:idx_if], rel, resolve_asset, image_requests)
            r_m = parse_script_lines(
                lines[idx_if + 1 : idx_end],
                rel,
                resolve_asset,
                image_requests,
                init_state=r_a["end_state"],
                momo_flag=1,
            )
            r_b = parse_script_lines(
                lines[idx_end + 1 :],
                rel,
                resolve_asset,
                image_requests,
                init_state=r_a["end_state"],
            )
            parsed_by_id["2_3_a"] = (rel, r_a)
            parsed_by_id["2_3_momo"] = (rel, r_m)
            parsed_by_id["2_3_b"] = (rel, r_b)
        else:
            parsed_by_id[nid] = (rel, parse_script_lines(lines, rel, resolve_asset, image_requests))

    # Propagate end_state from choice parent scripts into choice branch & merge child scripts
    CHILD_PARENT = [
        ("1_2_choice_1", "1_2"),
        ("1_2_choice_2", "1_2"),
        ("1_2_choice_after", "1_2_choice_1"),
        ("2_2a_選択１", "2_2a"),
        ("2_2a_選択２", "2_2a"),
        ("2_2a_選択合流", "2_2a_選択１"),
        ("2_2b_選択１", "2_2b"),
        ("2_2b_選択２", "2_2b"),
        ("2_2b_選択３", "2_2b"),
        ("2_2b_選択合流", "2_2b_選択１"),
        ("2_3_選択１", "2_3_b"),
        ("2_3_選択２", "2_3_b"),
        ("2_3_選択合流", "2_3_選択１"),
        ("2_5_選択１", "2_5"),
        ("2_5_選択２", "2_5"),
        ("2_5_選択合流", "2_5_選択１"),
        ("2_6_選択１", "2_6"),
        ("2_6_選択２", "2_6"),
        ("2_6_選択３", "2_6"),
        ("2_6_選択４", "2_6"),
        ("2_6_選択合流", "2_6_選択１"),
        ("3_4_選択1", "3_4"),
        ("3_4_選択2", "3_4"),
        ("3_4_選択合流", "3_4_選択1"),
    ]
    for child_id, parent_id in CHILD_PARENT:
        rel, _ = parsed_by_id[child_id]
        lines = (DATA_DIR / rel).read_bytes().decode("utf-16").splitlines()
        parent_state = parsed_by_id[parent_id][1]["end_state"]
        parsed_by_id[child_id] = (
            rel,
            parse_script_lines(lines, rel, resolve_asset, image_requests, init_state=parent_state),
        )

    # Build graph nodes and exact story transitions
    nodes = {}
    chapters = []
    text_source = []

    # Ordered node sequence for clean chapter directory
    ordered_ids = [
        # Common
        "1_0", "1_1", "1_2", "1_2_choice_1", "1_2_choice_2", "1_2_choice_after",
        "1_3", "1_4", "1_5", "1_6", "1_7", "1_8", "1_9", "1_10",
        "2_1", "2_2a", "2_2a_選択１", "2_2a_選択２", "2_2a_選択合流",
        "2_2b", "2_2b_選択１", "2_2b_選択２", "2_2b_選択３", "2_2b_選択合流",
        "2_3_a", "2_3_momo", "2_3_b", "2_3_選択１", "2_3_選択２", "2_3_選択合流",
        "2_4", "2_5", "2_5_選択１", "2_5_選択２", "2_5_選択合流",
        "2_6", "2_6_選択１", "2_6_選択２", "2_6_選択３", "2_6_選択４", "2_6_選択合流",
        # Hinako
        "hinako_1", "hinako_2", "hinako_3", "hinako_4", "hinako_5", "hinako_6",
        "hinako_7", "hinako_8", "hinako_9", "hinako_10", "hinako_11", "hinako_12",
        "hinako_13", "hinako_14", "hinako_1401H", "hinako_15", "hinako_16", "hinako_17",
        # Ruka
        "ruka_1", "ruka_2", "ruka_3", "ruka_4", "ruka_5", "ruka_6", "ruka_7",
        "ruka_801H", "ruka_9", "ruka_10",
        # Momo
        "momo_1", "momo_2", "momo_3", "momo_4", "momo_5", "momo_6", "momo_7",
        "momo_8", "momo_9", "momo_10", "momo_11", "momo_12", "momo_13",
        "momo_1301H", "momo_1302", "momo_14", "momo_15",
        # Ai (True)
        "3_1", "3_2", "3_3", "3_4", "3_4_選択1", "3_4_選択2", "3_4_選択合流",
        "3_5", "3_6", "3_6H", "3_7",
        "4_1", "4_2", "4_3", "5_0", "5_1x", "5_2x", "5_3x",
        "6_1", "6_2", "6_2H", "6_3", "6_4", "7_0",
        # Omake adult memories
        "hinako_omake", "ruka_omake", "momo_omake", "ai_omake", "yuu_omake",
    ]
    assert set(ordered_ids) == set(parsed_by_id.keys()), (
        set(ordered_ids) - set(parsed_by_id.keys()),
        set(parsed_by_id.keys()) - set(ordered_ids),
    )

    # Choice label -> target node + flag effect mapping
    CHOICE_OVERRIDES = {
        "1_2": [
            {"text": "赞成", "to": "1_2_choice_1", "effect": ["c12", 1]},
            {"text": "反对", "to": "1_2_choice_2", "effect": ["c12", 2]},
        ],
        "2_1": [
            {"text": "上街闲逛", "to": "2_2a", "effect": ["momo1", 1]},
            {"text": "前往图书馆", "to": "2_2b", "effect": ["momo1", 0]},
        ],
        "2_2a": [
            {"text": "知道", "to": "2_2a_選択１", "effect": ["c22a", 1]},
            {"text": "不清楚", "to": "2_2a_選択２", "effect": ["c22a", 2]},
        ],
        "2_2b": [
            {"text": "日向子", "to": "2_2b_選択１", "effect": ["ruka1", 0]},
            {"text": "流花", "to": "2_2b_選択２", "effect": ["ruka1", 1]},
            {"text": "米莉亚", "to": "2_2b_選択３", "effect": ["ruka1", 0]},
        ],
        "2_3_b": [
            {"text": "帮她吃", "to": "2_3_選択１", "effect": ["c23", 1]},
            {"text": "不帮", "to": "2_3_選択２", "effect": ["c23", 2]},
        ],
        "2_5": [
            {"text": "当然很好吃", "to": "2_5_選択１", "effect": ["c25", 1]},
            {"text": "和米莉亚的感想一样", "to": "2_5_選択２", "effect": ["c25", 2]},
        ],
        "2_6": [
            {"text": "人际交流", "to": "2_6_選択１", "effect": ["route_pick", 1]},
            {"text": "紧跟变化", "to": "2_6_選択２", "effect": ["ruka2", 1]},
            {"text": "引领变化", "to": "2_6_選択３", "effect": ["momo2", 1]},
            {
                "text": "无法局限于一个方面",
                "to": "2_6_選択４",
                "effect": ["ai_pick", 2],
                "when": ["trueClear == 1", False],
            },
        ],
        "3_4": [
            {"text": "玩沙滩球", "to": "3_4_選択1", "effect": ["c34", 1]},
            {"text": "玩沙子", "to": "3_4_選択2", "effect": ["c34", 2]},
        ],
    }

    # Explicit H-branch transitions (matching [if exp="r18version"] in original scripts)
    NEXT_OVERRIDES = {
        "2_2a_選択合流": [{"to": "2_3_a"}],
        "2_2b_選択合流": [{"to": "2_3_a"}],
        "2_3_a": [
            {"to": "2_3_momo", "when": ["momo1 == 1", False]},
            {"to": "2_3_b"},
        ],
        "2_3_momo": [{"to": "2_3_b"}],
        "2_6_選択合流": [
            {"to": "momo_1", "when": ["momo1 == 1 && momo2 == 1", False]},
            {"to": "ruka_1", "when": ["ruka1 == 1 && ruka2 == 1", False]},
            {"to": "3_1", "when": ["ai_pick == 2", False]},
            {"to": "hinako_1"},
        ],
        "momo_13": [
            {"to": "momo_1301H", "when": ["adultMode == 1", False]},
            {"to": "momo_1302"},
        ],
        "3_6": [
            {"to": "3_6H", "when": ["adultMode == 1", False]},
            {"to": "3_7"},
        ],
        "6_2": [
            {"to": "6_2H", "when": ["adultMode == 1", False]},
            {"to": "4_3"},
        ],
        "hinako_14": [
            {"to": "hinako_1401H", "when": ["adultMode == 1", False]},
            {"to": "hinako_15"},
        ],
        "ruka_7": [
            {"to": "ruka_801H", "when": ["adultMode == 1", False]},
            {"to": "ruka_9"},
        ],
    }

    total_frames = 0
    for idx, nid in enumerate(ordered_ids):
        rel, res = parsed_by_id[nid]
        route, is_adult = classify_route(rel)
        title = res["title"] or DEFAULT_TITLE_BY_PREFIX.get(nid, nid)
        frames = res["frames"]
        ops = [i for i, f in enumerate(frames) if f.get("kind") == "op"]

        (CONV_DIR / f"{nid}.json").write_text(json.dumps(frames, ensure_ascii=False), "utf-8")
        for f in frames:
            if f.get("text"):
                text_source.append({"node": nid, "speaker": f.get("speaker", ""), "text": f["text"]})

        if nid in NEXT_OVERRIDES:
            next_edges = NEXT_OVERRIDES[nid]
        elif nid in CHOICE_OVERRIDES:
            next_edges = []
        else:
            raw_jumps = res["next_jumps"]
            if not raw_jumps:
                next_edges = [{"to": "@end"}]
            else:
                tgt = storage_to_node_id(raw_jumps[-1]["storage"])
                if tgt in ("title", "memories", "extra_menu"):
                    next_edges = [{"to": "@end"}]
                else:
                    if tgt == "2_3":
                        tgt = "2_3_a"
                    assert tgt in parsed_by_id, f"Unknown target {tgt} from {nid}"
                    next_edges = [{"to": tgt}]

        node_obj = {
            "title": title,
            "chapter": nid,
            "route": route,
            "count": len(frames),
        }
        if is_adult:
            node_obj["adult"] = True
        if ops:
            node_obj["ops"] = ops
        if res["complete"]:
            node_obj["complete"] = res["complete"]
        if nid in CHOICE_OVERRIDES:
            node_obj["choices"] = CHOICE_OVERRIDES[nid]
        if next_edges:
            node_obj["next"] = next_edges
        nodes[nid] = node_obj
        total_frames += len(frames)

        # Add readable chapter directory entries (skip micro-merge fragments except main ones)
        if not nid.endswith(("_選択１", "_選択２", "_選択３", "_選択４", "_選択1", "_選択2", "_choice_1", "_choice_2", "_momo", "_b")) and route != "memories":
            ch_title = title
            if nid == "2_3_a":
                ch_title = "第2章 · 讨厌蔬菜"
            chapters.append({"node": nid, "title": ch_title, "route": route, "adult": is_adult})

    memories = [
        {"id": "hinako_h", "title": "日向子 H 场景（本篇）", "node": "hinako_1401H", "requires": "hinako", "adult": True},
        {"id": "hinako_omake", "title": "日向子 H Omake", "node": "hinako_omake", "requires": "hinako", "adult": True},
        {"id": "ruka_h", "title": "流花 H 场景（本篇）", "node": "ruka_801H", "requires": "ruka", "adult": True},
        {"id": "ruka_omake", "title": "流花 H Omake", "node": "ruka_omake", "requires": "ruka", "adult": True},
        {"id": "momo_h", "title": "萌萌 H 场景（本篇）", "node": "momo_1301H", "requires": "momo", "adult": True},
        {"id": "momo_omake", "title": "萌萌 H Omake", "node": "momo_omake", "requires": "momo", "adult": True},
        {"id": "ai_h", "title": "艾 H 场景（本篇）", "node": "6_2H", "requires": "ai", "adult": True},
        {"id": "yuu_h", "title": "阿尔法/优 H 场景（本篇）", "node": "3_6H", "requires": "ai", "adult": True},
        {"id": "ai_omake", "title": "艾 H Omake", "node": "ai_omake", "requires": "ai", "adult": True},
        {"id": "yuu_omake", "title": "优 H Omake", "node": "yuu_omake", "requires": "ai", "adult": True},
    ]

    graph = {
        "version": 1,
        "initial": "1_0",
        "adultEnabled": True,
        "chapters": chapters,
        "memories": memories,
        "nodes": nodes,
    }

    (CONV_DIR / "graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2), "utf-8")
    (CONV_DIR / "image-requests.json").write_text(json.dumps(list(image_requests.values()), ensure_ascii=False, indent=2), "utf-8")
    (CONV_DIR / "text-source.json").write_text(json.dumps(text_source, ensure_ascii=False), "utf-8")

    rep = {
        "nodes": len(nodes),
        "adultNodes": sum(1 for n in nodes.values() if n.get("adult")),
        "chapters": len(chapters),
        "memories": len(memories),
        "totalFrames": total_frames,
        "textLines": len(text_source),
        "imageRequests": len(image_requests),
        "bgCgRequests": sum(1 for v in image_requests.values() if v["kind"] in ("bg", "cg")),
        "spriteRequests": sum(1 for v in image_requests.values() if v["kind"] == "sprite"),
    }
    (REPORT_DIR / "story-compile-report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(rep, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
