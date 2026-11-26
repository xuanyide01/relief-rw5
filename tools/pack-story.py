"""Pack compiled ReLieF story nodes into <=28 KiB compact delta chunks + lean src/common/graph.js."""
import json
import os
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
CONV_DIR = ROOT / "converted"
STORY_DIR = ROOT / "src/common/story"
STOP1_REP = ROOT / "reports/stop1"

STORY_DIR.mkdir(parents=True, exist_ok=True)
STOP1_REP.mkdir(parents=True, exist_ok=True)

for old in STORY_DIR.rglob("*"):
    if old.is_file():
        old.unlink()

SCALE = 432.0 / 1280.0  # 0.3375
SLOT_PC_COORDS = {
    "c": (62, 10),
    "l": (-283, 10),
    "r": (426, 10),
    "cl": (-180, 10),
    "cr": (302, 10),
    "drive": (-400, 250),
}
CHUNK_LIMIT = int(os.environ.get("RELIEF_CHUNK_BYTES", "26624"))


def dump(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def encode_chunk_frame(f, prev_bg, prev_sp):
    if f.get("kind") == "op":
        return {"kind": "op"}, prev_bg, prev_sp
    bg = f["bg"]
    sp = f["sp"]
    obj = {}
    if f["s"]:
        obj["s"] = f["s"]
    if f["t"]:
        obj["t"] = f["t"]
    if prev_bg is None or bg != prev_bg:
        obj["b"] = bg
    if prev_sp is None:
        if sp:
            obj["p"] = sp
    elif sp != prev_sp:
        obj["p"] = sp
    return obj, bg, sp


def main():
    graph = json.loads((CONV_DIR / "graph.json").read_text("utf-8"))
    images = json.loads((CONV_DIR / "image-map.json").read_text("utf-8"))

    missing = []
    record_count = 0
    largest = 0
    chunks = 0

    for key, n in graph["nodes"].items():
        raw = json.loads((CONV_DIR / f"{key}.json").read_text("utf-8"))
        frames = []
        for f in raw:
            if f.get("kind") == "op":
                frames.append({"kind": "op"})
                continue
            a = f["art"]
            bg = images.get(a["background"])
            if not bg:
                missing.append(a["background"])
                continue
            sprites = []
            seen_slots = set()
            for s in a.get("sprites", []):
                slot = str(s["slot"])
                assert slot not in seen_slots, f"Duplicate slot {slot} in {key}"
                seen_slots.add(slot)
                im = images.get(s["asset"])
                if not im:
                    missing.append(s["asset"])
                    continue
                pos = s.get("pos", "c")
                def_l, def_t = SLOT_PC_COORDS.get(pos, (62, 10))
                pc_l = s.get("left", def_l)
                pc_t = s.get("top", def_t)
                w = im["width"]
                h = im["height"]
                left = round(pc_l * SCALE) + im["watchOffsetX"]
                top = max(0, min(243 - h, round(pc_t * SCALE)))
                if not im.get("drive"):
                    left = max(0, min(432 - w, left))
                else:
                    left = max(-w // 3, min(432 - (w * 2) // 3, left))
                if im.get("patch"):
                    rx, ry, pw, ph = im["patchRect"]
                    atlas = im["patchAtlas"]
                    sprites.append([
                        im["src"], w, h, left, top, slot, None,
                        im["patch"], pw, ph, left + rx, top + ry,
                        atlas[0], atlas[1], -atlas[2], -atlas[3],
                    ])
                else:
                    sprites.append([im["src"], w, h, left, top, slot])

            frames.append({
                "s": f.get("speaker", ""),
                "t": f.get("text", ""),
                "bg": bg["src"],
                "sp": sprites,
            })
            record_count += 1

        n["chunks"] = []
        part = []
        size = 2
        prev_bg = None
        prev_sp = None

        def flush():
            nonlocal chunks, largest, part, size, prev_bg, prev_sp
            if not part:
                return
            rel = f"{chunks // 48:02d}/{chunks % 48:02d}.txt"
            out_p = STORY_DIR / rel
            out_p.parent.mkdir(parents=True, exist_ok=True)
            text = dump(part)
            out_p.write_text(text, "utf-8")
            largest = max(largest, len(text.encode("utf-8")))
            n["chunks"].append({"file": rel, "count": len(part)})
            chunks += 1
            part = []
            size = 2
            prev_bg = None
            prev_sp = None

        for f in frames:
            enc, next_bg, next_sp = encode_chunk_frame(f, prev_bg, prev_sp)
            b = len(dump(enc).encode("utf-8")) + 1
            if size + b > CHUNK_LIMIT and part:
                flush()
                enc, next_bg, next_sp = encode_chunk_frame(f, None, None)
                b = len(dump(enc).encode("utf-8")) + 1
            part.append(enc)
            size += b
            prev_bg = next_bg
            prev_sp = next_sp
        flush()

    assert not missing, f"Missing image map entries: {missing[:5]}"

    lean_nodes = {}
    for nid, n in graph["nodes"].items():
        ln = {
            "title": n["title"],
            "chapter": n["chapter"],
            "route": n["route"],
            "count": n["count"],
        }
        if n.get("adult"):
            ln["adult"] = True
        if n.get("ops"):
            ln["ops"] = n["ops"]
        if n.get("complete"):
            ln["complete"] = n["complete"]
        if n.get("choices"):
            ln["choices"] = n["choices"]
        if n.get("next"):
            ln["next"] = n["next"]
        if n.get("chunks"):
            ln["chunks"] = n["chunks"]
        lean_nodes[nid] = ln

    graph_rt = {
        "version": graph.get("version", 1),
        "initial": graph["initial"],
        "adultEnabled": graph.get("adultEnabled", True),
        "chapters": graph["chapters"],
        "memories": graph["memories"],
        "nodes": lean_nodes,
    }

    graph_js = ROOT / "src/common/graph.js"
    graph_js.write_text("export const graph=" + dump(graph_rt) + ";\n", "utf-8")

    report = {
        "nodes": len(graph_rt["nodes"]),
        "textRecords": record_count,
        "chunks": chunks,
        "chunkLimitBytes": CHUNK_LIMIT,
        "maximumChunkBytes": largest,
        "storyBytes": sum(p.stat().st_size for p in STORY_DIR.rglob("*.txt")),
        "graphJsBytes": graph_js.stat().st_size,
    }
    (STOP1_REP / "story-chunks.json").write_text(json.dumps(report, indent=2), "utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
