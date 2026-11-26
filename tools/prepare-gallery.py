"""Parse ReLieF dual-mode CG gallery definitions with 100% non-noise CG coverage and zero duplicates."""
import importlib.util
import json
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
DATA_DIR = ROOT / "probe/extracted/data"
CONV_DIR = ROOT / "converted"
CONV_DIR.mkdir(parents=True, exist_ok=True)

spec = importlib.util.spec_from_file_location("a0", ROOT / "tools/analyze_stop0.py")
a0 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a0)

HEROINE_TABS = [
    ("hinako", "日向子", "hinako.cg_storage"),
    ("ruka", "流花", "ruka.cg_storage"),
    ("momo", "萌萌", "momo.cg_storage"),
    ("ai", "艾", "ai.cg_storage"),
]
TAB_ORDER = [
    ("hinako", "日向子"),
    ("ruka", "流花"),
    ("momo", "萌萌"),
    ("ai", "艾"),
    ("cg", "共通/其他"),
    ("bg", "背景"),
]


def parse_raw_tabs(ks_rel: str, resolve):
    txt = (DATA_DIR / ks_rel).read_bytes().decode("utf-16")
    raw_by_tab = {}
    all_assets = {}
    all_specs = HEROINE_TABS + [("cg", "共通/其他", "cg.cg_storage"), ("bg", "背景", "bg.cg_storage")]
    for tab_id, tab_title, arr_var in all_specs:
        arr = a0.extract_tjs_array(txt, arr_var) or []
        pref = ["bg/", "cg/"] if tab_id == "bg" else ["cg/", "bg/"]
        groups = []
        for g_idx, entry in enumerate(arr):
            items = entry if isinstance(entry, list) else [entry]
            variants = []
            for v_idx, raw_ref in enumerate(items):
                res = resolve(raw_ref, pref)
                assert isinstance(res, dict), f"Unresolved gallery asset: {ks_rel} {tab_id}[{g_idx}][{v_idx}] = {raw_ref}"
                key = f"{res['source']}:{res['rel']}"
                all_assets[key] = {
                    "key": key,
                    "kind": "bg" if res["rel"].lower().startswith("bg/") else "cg",
                    "source": res["source"],
                    "rel": res["rel"],
                    "abs": res["abs"],
                    "raw_ref": raw_ref,
                }
                variants.append({"rawRef": raw_ref, "assetKey": key})
            groups.append(variants)
        raw_by_tab[tab_id] = groups
    return raw_by_tab, all_assets


def extra_group_stem(asset_key: str) -> tuple[str, str]:
    rel = asset_key.split(":", 1)[1]
    stem = pathlib.PurePosixPath(rel).stem
    tab = "ai" if ("アイ" in rel or "アイ" in stem) else "cg"
    base = re.sub(r"[_-]?\d+$", "", stem)
    return tab, f"{tab}:{base}"


def dedupe_mode(ks_rel: str, resolve, baked_cg_keys: list[str], is_allage: bool):
    raw_by_tab, all_assets = parse_raw_tabs(ks_rel, resolve)

    # Count heroine exclusivity so shared multi-heroine CGs route to 共通/其他 ("cg") cleanly without duplicates
    heroine_presence = {}
    for hid, _, _ in HEROINE_TABS:
        hkeys = {v["assetKey"] for grp in raw_by_tab[hid] for v in grp}
        for k in hkeys:
            heroine_presence.setdefault(k, set()).add(hid)
    shared_heroine_keys = {k for k, hs in heroine_presence.items() if len(hs) > 1}

    assigned = set()
    final_groups = {tid: [] for tid, _ in TAB_ORDER}

    # 1. Exclusive heroine CGs
    for hid, _, _ in HEROINE_TABS:
        for grp in raw_by_tab[hid]:
            kept = []
            for v in grp:
                k = v["assetKey"]
                if k in shared_heroine_keys or k in assigned:
                    continue
                assigned.add(k)
                kept.append({"index": len(kept), "rawRef": v["rawRef"], "assetKey": k})
            if kept:
                final_groups[hid].append(kept)

    # 2. Common CGs + deferred shared multi-heroine CGs
    deferred_shared_groups = []
    for hid, _, _ in HEROINE_TABS:
        for grp in raw_by_tab[hid]:
            kept = []
            for v in grp:
                k = v["assetKey"]
                if k not in assigned:
                    assigned.add(k)
                    kept.append({"index": len(kept), "rawRef": v["rawRef"], "assetKey": k})
            if kept:
                deferred_shared_groups.append(kept)

    for grp in raw_by_tab["cg"]:
        kept = []
        for v in grp:
            k = v["assetKey"]
            if k in assigned:
                continue
            assigned.add(k)
            kept.append({"index": len(kept), "rawRef": v["rawRef"], "assetKey": k})
        if kept:
            final_groups["cg"].append(kept)
    final_groups["cg"].extend(deferred_shared_groups)

    # 3. Extra non-noise baked CG assets missing from *_cg_mode_init.ks (excluding patch assets in allage)
    extra_buckets = {}
    for k in sorted(baked_cg_keys):
        if k in assigned:
            continue
        if "ノイズ" in k:
            continue
        if is_allage and k.startswith("patch:"):
            continue
        tab, bkey = extra_group_stem(k)
        extra_buckets.setdefault((tab, bkey), []).append(k)
    for (tab, _), keys in sorted(extra_buckets.items()):
        grp = []
        for k in sorted(keys):
            if k in assigned:
                continue
            assigned.add(k)
            grp.append({"index": len(grp), "rawRef": k.split(":", 1)[1], "assetKey": k})
        if grp:
            final_groups[tab].append(grp)

    # 4. Background gallery (remaining unassigned BGs only)
    for grp in raw_by_tab["bg"]:
        kept = []
        for v in grp:
            k = v["assetKey"]
            if k in assigned:
                continue
            assigned.add(k)
            kept.append({"index": len(kept), "rawRef": v["rawRef"], "assetKey": k})
        if kept:
            final_groups["bg"].append(kept)

    out_tabs = []
    seen_verify = set()
    for tab_id, tab_title in TAB_ORDER:
        formatted = []
        for idx, variants in enumerate(final_groups[tab_id]):
            for v in variants:
                assert v["assetKey"] not in seen_verify, f"Duplicate gallery asset {v['assetKey']}"
                seen_verify.add(v["assetKey"])
            formatted.append({
                "index": idx,
                "id": f"{tab_id}_{idx:03d}",
                "tab": tab_id,
                "variants": variants,
            })
        out_tabs.append({
            "id": tab_id,
            "title": tab_title,
            "groupCount": len(formatted),
            "variantCount": sum(len(g["variants"]) for g in formatted),
            "groups": formatted,
        })

    if not is_allage:
        required_cgs = {k for k in baked_cg_keys if "ノイズ" not in k}
        missing = required_cgs - seen_verify
        assert not missing, f"R18 gallery missing baked CGs: {sorted(missing)}"

    return out_tabs, all_assets


def main():
    _, resolve = a0.build_merged_asset_index()
    imap_path = CONV_DIR / "image-map.json"
    baked_cg_keys = []
    if imap_path.exists():
        imap = json.loads(imap_path.read_text("utf-8"))
        baked_cg_keys = [k for k, v in imap.items() if v.get("kind") == "cg"]

    r18_tabs, r18_assets = dedupe_mode("scenario/cg_mode_init.ks", resolve, baked_cg_keys, is_allage=False)
    allage_tabs, allage_assets = dedupe_mode("scenario/allage_cg_mode_init.ks", resolve, baked_cg_keys, is_allage=True)

    merged_assets = dict(r18_assets)
    merged_assets.update(allage_assets)

    out = {
        "defaultMode": "r18",
        "r18": {
            "cgBase": "base_cg",
            "tabs": r18_tabs,
            "totalGroups": sum(t["groupCount"] for t in r18_tabs),
            "totalVariants": sum(t["variantCount"] for t in r18_tabs),
        },
        "allage": {
            "cgBase": "allage_base_cg",
            "tabs": allage_tabs,
            "totalGroups": sum(t["groupCount"] for t in allage_tabs),
            "totalVariants": sum(t["variantCount"] for t in allage_tabs),
        },
        "uniqueAssets": list(merged_assets.values()),
    }
    out_path = CONV_DIR / "gallery-raw.json"
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), "utf-8")
    print(
        f"Gallery deduped: R18={out['r18']['totalGroups']} groups/{out['r18']['totalVariants']} variants, "
        f"AllAge={out['allage']['totalGroups']} groups/{out['allage']['totalVariants']} variants, "
        f"bakedCGs={len(baked_cg_keys)}, tabs={[ (t['id'], t['groupCount'], t['variantCount']) for t in r18_tabs ]}"
    )


if __name__ == "__main__":
    main()
