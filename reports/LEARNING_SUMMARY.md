# 先修工程《学习摘要》（Section 0）

为《ReLieF》→ REDMI Watch 5（`432×514`，完整版含 R18，包体上限 `25,000,000` B，条目上限 `4,100`）移植整理的参考工程关键经验：

## 1. `E:\Antigravity\cafestella-rw5\`（完整版 R18 构建 / 审计 / 交付先例）
- **构建与签名链**：固定使用 **`aiot-toolkit 1.1.0`**；通过 `quickapp.config.js` 的 `PreserveWatchAssets` 钩子与 `tools/build.cjs` 中拦截 `resource-plugin`（将 `>=10KB` 重压缩条件替换为 `false`）来保持预优化 PNG/JPEG 字节原样直通；随后经 `tools/repack-rpk.cjs` 执行 r1 尾部对齐与内外层 RPK 重签名，最终同步输出 `.rpk` 与 `.bin`。
- **静态审计链**：`tools/audit_package.py` + `tools/rpk_signature.py` 校验包体 `< 25,000,000` B、条目 `≤ 4,100`、ZIP CRC、内外层 `RPK Sig Block 42` 签名、全文件 SHA-256 摘要、`common/` 文件字节一致、全量图像 Pillow 解码与尺寸上限（`≤ 432×286`，OP 帧 `224×126`）、`192×192` RGBA 四角全透明圆形图标，以及嵌入字体对所有 `.txt` JSON 字符串的 100% 字形覆盖。
- **紧凑剧情分片与美术管线**：`chunk-codec.js` 将同背景/立绘的连续帧共享引用并打包为 `≤ 24–28 KiB` 增量 JSON 分片；背景与事件 CG 统一转为 `432×286` `q22` JPEG；立绘表情差分打包为 256 色 `256×256` 图集；标题曲与 OP 曲转为 `32 kbps` Opus，配合 `title-music.js` 提前停止防 EOF 守护与切换冷却；OP 提取为 `224×126` @ `5 fps` JPEG 序列并由 `opening.js` 时钟驱动。
- **交付规范**：`tools/package_handoff.py` 统一归集安装包、报告、对比图、源码、测试与 `SHA256SUMS.txt` 至 `handoff-to-deepseek/`。
- **本作关键差异（Section 4 硬性要求）**：`cafestella-rw5` 在游戏内阅读菜单/存档页（`menu`/`slots`/`overwrite`）仍保持播放标题曲；而《ReLieF》要求由显式 `screenState`（`TITLE` / `TITLE_SUB` / `GAME`）严格驱动音频——标题曲**仅在** `TITLE` 与 `TITLE_SUB`（由标题进入的二级界面）播放，进入 `GAME` 正文后淡出停止，游戏内打开菜单/设置/存档等界面**严禁**响起标题曲。

## 2. `E:\Antigravity\ginka-rw5\HANDOFF.md`（Stop 0 盘点流程参照）
- **可复现离线脚本化**：所有解析逻辑均沉淀为独立 Python 脚本（避免脆弱的 PowerShell 内联引号展开），脚本入口统一设置 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`，所有中间清单与报告落盘为 UTF-8 JSON 与 `STOP0_REPORT.md`。
- **严格归档优先级与完整性校验**：先建立全局资源表，明确 `patch.xp3` 同名覆盖 `data.xp3`；对每一条解包资源强制校验 `Adler-32`，做到 0 误差可追溯。
- **只读与工作区红线**：原作目录仅作只读流式读取，所有解包缓存、分析产物、工程代码全部隔离在专属工作区（`E:\Antigravity\relief-rw5\`）内。

## 3. `D:\codex\移植项目\senren-rw5\源码\`（阅读器骨架与关键避坑）
- **阅读器核心骨架**：`engine.js` 维护有界状态（`node`/`index`/`flag`/`progress`/`history`），支持 30 槽 `storage` 存读档与覆盖确认、`auto-reader.js` 自动阅读、章节跳过（遇选择支/OP 停止）、24 步上一句回退，以及成人分支选项保留（由玩家亲自决策不代选）。
- **系统边界与设备坑位**：
  - `title-music.js` 严禁写入系统共享音量；OP 与标题曲定时器须有界且在 `onHide`/`onDestroy` 彻底清理。
  - **条目上限 `rpkpackage -19`**：设备安装器在 ~4,177 条目报错，必须将 RPK 总条目控制在 `≤ 4,100`（通过将剧情分片上限适当收紧至 `28 KiB` 合并块数）。
  - **字形空框修复**：子集化时必须开启 `desubroutinize=True` + `hinting=False`，内联 CFF 全局子程序（`globalSubrs = 0`），彻底避免手表端 FreeType 执行 `callgsubr` 失败导致的空框。
  - **自动化单测**：使用 `node --test tests/*.test.cjs` 基于 Node `vm` 沙盒模拟 `storage`/`file`/`audio`/定时器，对引擎状态、30 槽位、音频状态机、OP 与立绘幂等进行回归验证。
