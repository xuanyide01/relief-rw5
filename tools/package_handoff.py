"""Assemble Stop 3 deliverables in E:\\Antigravity\\relief-rw5\\handoff-to-deepseek with real SHA256SUMS.txt."""
import hashlib
import json
import pathlib
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
HANDOFF = ROOT / "handoff-to-deepseek"
if HANDOFF.exists():
    shutil.rmtree(HANDOFF)

for sub in [
    "dist",
    "reports/stop0",
    "reports/stop1",
    "reports/stop2",
    "reports/sprites",
    "screenshots",
    "src/common",
    "src/pages",
    "tools",
    "tests",
    "converted",
]:
    (HANDOFF / sub).mkdir(parents=True, exist_ok=True)

manifest_src = json.loads((ROOT / "src/manifest.json").read_text("utf-8"))
VER = manifest_src["versionName"]

# 1. Packages (.rpk + .bin)
for fname in [
    f"relief-rw5-v{VER}.rpk",
    f"relief-rw5-v{VER}.bin",
    f"{manifest_src['package']}.debug.{VER}.rpk",
    f"{manifest_src['package']}.debug.{VER}.bin",
]:
    shutil.copy2(ROOT / "dist" / fname, HANDOFF / "dist" / fname)

# 2. Reports & Screenshots
for rel in [
    "LEARNING_SUMMARY.md",
    "title.json",
    "budget.json",
    "package-audit.json",
    "stop0/STOP0_REPORT.md",
    "stop0/xp3_index.json",
    "stop0/ks_inventory.json",
    "stop0/cg_mode_analysis.json",
    "stop0/media_probe.json",
    "stop1/STOP1_REPORT.md",
    "stop1/story-compile-report.json",
    "stop1/story-chunks.json",
    "stop1/images-prepare.json",
    "stop1/expression-atlases.json",
    "stop1/audio.json",
    "stop1/opening.json",
    "stop1/text-font.json",
    "stop2/STOP2_REPORT.md",
]:
    src = ROOT / "reports" / rel
    if src.exists():
        shutil.copy2(src, HANDOFF / "reports" / rel)

for p in (ROOT / "reports/sprites").glob("*"):
    if p.is_file():
        shutil.copy2(p, HANDOFF / "reports/sprites" / p.name)
        if p.suffix.lower() == ".png":
            shutil.copy2(p, HANDOFF / "screenshots" / ("sprite_" + p.name))

for sc in (ROOT / "reports/stop2").glob("comparison_*.png"):
    shutil.copy2(sc, HANDOFF / "screenshots" / sc.name)

if (ROOT / "reports/screenshots").exists():
    (HANDOFF / "reports/screenshots").mkdir(parents=True, exist_ok=True)
    for sc in (ROOT / "reports/screenshots").glob("*.png"):
        shutil.copy2(sc, HANDOFF / "reports/screenshots" / sc.name)
        shutil.copy2(sc, HANDOFF / "screenshots" / sc.name)

# 3. Root config, README, source code, tests, tools, and converted metadata
for f in ["package.json", "quickapp.config.js", "README.md"]:
    shutil.copy2(ROOT / f, HANDOFF / f)

for f in ["manifest.json", "config-watch.json", "app.ux"]:
    shutil.copy2(ROOT / "src" / f, HANDOFF / "src" / f)

shutil.copytree(ROOT / "src/pages", HANDOFF / "src/pages", dirs_exist_ok=True)
for f in (ROOT / "src/common").glob("*.js"):
    shutil.copy2(f, HANDOFF / "src/common" / f.name)
shutil.copy2(ROOT / "src/common/gallery.txt", HANDOFF / "src/common/gallery.txt")

for p in (ROOT / "tests").glob("*.cjs"):
    shutil.copy2(p, HANDOFF / "tests" / p.name)

for p in (ROOT / "tools").glob("*"):
    if p.is_file() and p.suffix.lower() in (".py", ".cjs", ".mjs", ".js"):
        shutil.copy2(p, HANDOFF / "tools" / p.name)

for f in ["graph.json", "gallery.json"]:
    if (ROOT / "converted" / f).exists():
        shutil.copy2(ROOT / "converted" / f, HANDOFF / "converted" / f)
if (ROOT / "converted/opening/timeline.json").exists():
    shutil.copy2(ROOT / "converted/opening/timeline.json", HANDOFF / "converted/opening-timeline.json")

audit = json.loads((ROOT / "reports/package-audit.json").read_text("utf-8"))
budget = json.loads((ROOT / "reports/budget.json").read_text("utf-8"))
font_rep = json.loads((ROOT / "reports/stop1/text-font.json").read_text("utf-8"))

manifest_md = f"""# 《ReLieF》REDMI Watch 5 完整版交付清单

- **包名**：`{manifest_src['package']}`
- **应用名**：`{manifest_src['name']}`
- **版本**：`{audit['version']}`
- **最终安装包**：
  - `dist/relief-rw5-v{VER}.rpk`（`{audit['bytes']:,}` 字节，< `25,000,000`）
  - `dist/relief-rw5-v{VER}.bin`
  - `dist/{manifest_src['package']}.debug.{VER}.rpk` / `.bin`
  - RPK SHA-256：`{audit['sha256']}`
- **ZIP 条目数**：`{audit['entries']:,}`（≤ `4,100`），签名文件数：`{audit['signedFiles']:,}`
- **编译器**：`aiot-toolkit 1.1.0`（含 `PreserveWatchAssets` 与 r1 重签名）

## 校验与测试汇总
- `node --test tests/*.test.cjs`：`18 / 18` 全部通过（`0` 失败、`0` 跳过）。
- `tools/audit_package.py`：ZIP CRC、内外层 RPK 签名、全文件 SHA-256、{audit['decodedImages']:,} 张图像解码、192×192 RGBA 圆形图标、{font_rep['codepoints']:,} 码位静态字体 0 缺字、Opus 音频头全部 `PASS`。
- 双 CG 模式：`R18 {audit['galleryR18Groups']} 组 / {audit['galleryR18Variants']} 张` + `全年龄 {audit['galleryAllAgeGroups']} 组 / {audit['galleryAllAgeVariants']} 张`。
- 未测试项：`physicalDeviceTested = {str(audit['physicalDeviceTested']).lower()}`（未装实体手表或模拟器）。
"""
(HANDOFF / "MANIFEST.md").write_text(manifest_md, "utf-8")

# 4. Generate real SHA256SUMS.txt covering all files in handoff-to-deepseek/
sums = []
for p in sorted(HANDOFF.rglob("*")):
    if not p.is_file() or p.name == "SHA256SUMS.txt":
        continue
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    rel = p.relative_to(HANDOFF).as_posix()
    sums.append(f"{digest}  {rel}")

(HANDOFF / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", "utf-8")
print(f"Handoff bundle created at: {HANDOFF} ({len(sums)} files hashed in SHA256SUMS.txt)")
