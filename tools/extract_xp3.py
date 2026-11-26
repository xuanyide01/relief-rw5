"""Read-only XP3 unpacker and Adler-32 verifier for ReLieF (data.xp3 + patch.xp3)."""
import json
import pathlib
import struct
import sys
import zlib

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC_DIR = pathlib.Path(r"G:\SteamLibrary\steamapps\common\ReLieF")
ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
OUT_BASE = ROOT / "probe" / "extracted"
REPORT_DIR = ROOT / "reports" / "stop0"

XP3_MAGIC = b"XP3\r\n \n\x1a\x8bg\x01"
INVALID_NTFS_CHARS = set('<>:"\\|?*')
NON_OP_WMV_LIMIT_BYTES = 500 * 1024 * 1024


def sanitize_rel_path(xp3_path: str) -> str:
    norm = xp3_path.replace("\\", "/").lstrip("/")
    parts = []
    for seg in norm.split("/"):
        if not seg or seg in (".", ".."):
            continue
        cleaned = "".join("_" if (ch in INVALID_NTFS_CHARS or ord(ch) < 32) else ch for ch in seg)
        parts.append(cleaned)
    return "/".join(parts)


def read_xp3_index(fp):
    hdr = fp.read(48)
    if len(hdr) < 19 or hdr[:11] != XP3_MAGIC:
        raise ValueError(f"Invalid XP3 magic: {hdr[:11]!r}")
    off1 = struct.unpack_from("<Q", hdr, 11)[0]
    if off1 == 23:
        _minor, _flags, _idx_sz, idx_off = struct.unpack_from("<IBQQ", hdr, 19)
    else:
        idx_off = off1
    fp.seek(idx_off)
    cflag = struct.unpack("<B", fp.read(1))[0]
    if cflag == 1:
        comp_sz, raw_sz = struct.unpack("<QQ", fp.read(16))
        raw = zlib.decompress(fp.read(comp_sz))
        if len(raw) != raw_sz:
            raise ValueError(f"Index size mismatch: {len(raw)} != {raw_sz}")
    else:
        raw_sz = struct.unpack("<Q", fp.read(8))[0]
        raw = fp.read(raw_sz)
    return idx_off, raw


def parse_index_entries(raw: bytes):
    entries = []
    pos = 0
    total = len(raw)
    while pos < total:
        tag = raw[pos : pos + 4]
        sz = struct.unpack_from("<Q", raw, pos + 4)[0]
        chunk = raw[pos + 12 : pos + 12 + sz]
        pos += 12 + sz
        if tag != b"File":
            continue
        sub = 0
        info = None
        segments = []
        adler32 = None
        while sub < len(chunk):
            stag = chunk[sub : sub + 4]
            ssz = struct.unpack_from("<Q", chunk, sub + 4)[0]
            sdata = chunk[sub + 12 : sub + 12 + ssz]
            sub += 12 + ssz
            if stag == b"info":
                flags, orig_size, arch_size, nlen = struct.unpack_from("<IQQH", sdata, 0)
                fname = sdata[22 : 22 + nlen * 2].decode("utf-16le", errors="strict")
                info = (flags, orig_size, arch_size, fname)
            elif stag == b"segm":
                for off in range(0, len(sdata), 28):
                    sflags, start, seg_orig, seg_arch = struct.unpack_from("<IQQQ", sdata, off)
                    segments.append((sflags, start, seg_orig, seg_arch))
            elif stag == b"adlr":
                adler32 = struct.unpack_from("<I", sdata, 0)[0]
        if info is None:
            raise ValueError("XP3 File chunk missing info subchunk")
        flags, orig_size, arch_size, fname = info
        norm = fname.replace("\\", "/").lstrip("/")
        entries.append(
            {
                "path": fname,
                "norm_path": norm,
                "norm_lower": norm.lower(),
                "flags": flags,
                "encrypted": bool(flags & 0x80000000),
                "orig_size": orig_size,
                "arch_size": arch_size,
                "adler32": adler32,
                "segments": segments,
            }
        )
    return entries


def extract_entry_bytes(fp, entry) -> bytes:
    parts = []
    for sflags, start, seg_orig, seg_arch in entry["segments"]:
        fp.seek(start)
        chunk = fp.read(seg_arch)
        if len(chunk) != seg_arch:
            raise IOError(f"Short read for {entry['path']}: {len(chunk)} != {seg_arch}")
        if sflags & 1:
            chunk = zlib.decompress(chunk)
        if len(chunk) != seg_orig:
            raise ValueError(f"Segment size mismatch for {entry['path']}: {len(chunk)} != {seg_orig}")
        parts.append(chunk)
    data = b"".join(parts)
    if len(data) != entry["orig_size"]:
        raise ValueError(f"Total size mismatch for {entry['path']}: {len(data)} != {entry['orig_size']}")
    if entry["adler32"] is not None:
        actual = zlib.adler32(data) & 0xFFFFFFFF
        if actual != entry["adler32"]:
            raise ValueError(
                f"Adler-32 mismatch for {entry['path']}: got 0x{actual:08x}, expected 0x{entry['adler32']:08x}"
            )
    return data


def main():
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    OUT_BASE.mkdir(parents=True, exist_ok=True)

    summary = {"archives": {}, "entries": []}
    adler_failures = []

    for arc_key, arc_name in [("data", "data.xp3"), ("patch", "patch.xp3")]:
        arc_path = SRC_DIR / arc_name
        arc_out = OUT_BASE / arc_key
        arc_out.mkdir(parents=True, exist_ok=True)

        with open(arc_path, "rb") as fp:
            idx_off, idx_raw = read_xp3_index(fp)
            entries = parse_index_entries(idx_raw)

            non_op_wmv_bytes = sum(
                e["orig_size"]
                for e in entries
                if e["norm_lower"].startswith("video/") and e["norm_lower"] != "video/relief_op.wmv"
            )
            skip_non_op_wmv = non_op_wmv_bytes > NON_OP_WMV_LIMIT_BYTES

            extracted_count = 0
            skipped_sound = 0
            skipped_video = 0
            verified_adler = 0

            for idx, e in enumerate(entries):
                low = e["norm_lower"]
                should_extract = True
                skip_reason = None
                if arc_key == "data" and low.startswith("sound/"):
                    should_extract = False
                    skip_reason = "sound_excluded_by_spec"
                    skipped_sound += 1
                elif arc_key == "data" and skip_non_op_wmv and low.startswith("video/") and low != "video/relief_op.wmv":
                    should_extract = False
                    skip_reason = "non_op_wmv_over_500mb"
                    skipped_video += 1

                local_rel = sanitize_rel_path(e["norm_path"])
                extracted_flag = False
                if should_extract:
                    out_file = arc_out / local_rel
                    out_file.parent.mkdir(parents=True, exist_ok=True)
                    try:
                        data = extract_entry_bytes(fp, e)
                        out_file.write_bytes(data)
                        extracted_count += 1
                        extracted_flag = True
                        if e["adler32"] is not None:
                            verified_adler += 1
                    except Exception as exc:
                        adler_failures.append({"archive": arc_name, "path": e["path"], "error": str(exc)})
                        raise

                summary["entries"].append(
                    {
                        "archive": arc_name,
                        "index": idx,
                        "xp3_path": e["path"],
                        "norm_path": e["norm_path"],
                        "norm_lower": low,
                        "local_rel": f"{arc_key}/{local_rel}" if extracted_flag else None,
                        "orig_size": e["orig_size"],
                        "arch_size": e["arch_size"],
                        "adler32": f"0x{e['adler32']:08x}" if e["adler32"] is not None else None,
                        "encrypted": e["encrypted"],
                        "extracted": extracted_flag,
                        "skip_reason": skip_reason,
                    }
                )

        summary["archives"][arc_name] = {
            "source_bytes": arc_path.stat().st_size,
            "index_offset": idx_off,
            "total_entries": len(entries),
            "encrypted_entries": sum(1 for e in entries if e["encrypted"]),
            "extracted_entries": extracted_count,
            "skipped_sound_entries": skipped_sound,
            "skipped_non_op_video_entries": skipped_video,
            "non_op_wmv_total_bytes": non_op_wmv_bytes,
            "adler32_verified": verified_adler,
        }
        print(
            f"[{arc_name}] total={len(entries)} extracted={extracted_count} "
            f"skipped_sound={skipped_sound} skipped_video={skipped_video} "
            f"adler_ok={verified_adler} non_op_wmv_bytes={non_op_wmv_bytes}"
        )

    summary["adler_failures"] = adler_failures
    assert not adler_failures, f"Adler-32 failures: {adler_failures}"

    out_json = REPORT_DIR / "xp3_index.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), "utf-8")
    print(f"Wrote {out_json} ({out_json.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
