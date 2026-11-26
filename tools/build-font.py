"""Build static subset TTF font for ReLieF RW5 from NotoSansSC-VF (instanced wght=400, desubroutinize=True, hinting=False)."""
import json
import pathlib
import sys
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(r"E:\Antigravity\relief-rw5")
SOURCE = pathlib.Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf")
OUT_FONT = ROOT / "src/common/relief-text.ttf"
STOP1_REP = ROOT / "reports/stop1"
OUT_FONT.parent.mkdir(parents=True, exist_ok=True)
STOP1_REP.mkdir(parents=True, exist_ok=True)

chars = set(chr(x) for x in range(32, 127))


def collect(val):
    if isinstance(val, str):
        chars.update(val)
    elif isinstance(val, list):
        for x in val:
            collect(x)
    elif isinstance(val, dict):
        for x in val.values():
            collect(x)


collect(json.loads((ROOT / "converted/text-source.json").read_text("utf-8")))
chars.update((ROOT / "converted/graph.json").read_text("utf-8"))
chars.update((ROOT / "converted/gallery.json").read_text("utf-8"))

UI_STRINGS = (
    "ReLieF献给亲爱的你开始游戏继续阅读章节选择CG画廊系统设置"
    "开场动画返回确认取消存档读档自动快进跳过历史记录成人模式全年龄模式"
    "已通关全部结局日向子流花萌萌艾阿尔法优图图米莉亚理人共通剧情H回想"
    "第页共个快速存档自动存档删除清空重置音量静音无语音文本速度显示速度"
    "鉴赏模式新游戏加载中阅读完毕上一句下一句下一章菜单返回标题关闭开启标准大号"
    "全年龄CG切换双CG模式已解锁未解锁点击切换上一组下一组返回列表默认"
)
chars.update(UI_STRINGS)

index_ux = ROOT / "src/pages/index/index.ux"
if index_ux.exists():
    chars.update(index_ux.read_text("utf-8"))
chars.discard("\ufeff")


def main():
    vf = TTFont(SOURCE)
    static_font = instancer.instantiateVariableFont(vf, {"wght": 400})

    cmap = static_font.getBestCmap()
    missing = sorted(c for c in chars if not c.isspace() and ord(c) >= 32 and ord(c) not in cmap)
    coverage = {ord(c) for c in chars if ord(c) >= 32 and (not c.isspace() or c == " ") and ord(c) in cmap}

    options = subset.Options()
    options.layout_features = []
    options.drop_tables += ["BASE", "GSUB", "GPOS", "VORG", "vhea", "vmtx"]
    options.desubroutinize = True
    options.hinting = False

    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=coverage)
    subsetter.subset(static_font)

    for name in static_font["name"].names:
        if name.nameID in (1, 3, 4, 6, 16):
            name.string = "ReLieFWatchText".encode(name.getEncoding(), errors="replace")

    static_font.save(OUT_FONT)
    verify_cmap = set(TTFont(OUT_FONT).getBestCmap())
    assert coverage <= verify_cmap, f"Subset cmap mismatch: {coverage - verify_cmap}"

    report = {
        "font": "ReLieFWatchText",
        "source": str(SOURCE),
        "instancedAxis": {"wght": 400},
        "desubroutinize": True,
        "hinting": False,
        "codepoints": len(coverage),
        "glyphs": len(static_font.getGlyphOrder()),
        "missingChars": missing,
        "fontBytes": OUT_FONT.stat().st_size,
        "path": "/common/relief-text.ttf",
    }
    (STOP1_REP / "text-font.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
