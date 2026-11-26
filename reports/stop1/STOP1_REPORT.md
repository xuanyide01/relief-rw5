# 《ReLieF》→ REDMI Watch 5 Stop 1 数据编译与预算报告

## 1. 剧本与双模式图库编译
- **剧情编译**（[story-compile-report.json](file:///E:/Antigravity/relief-rw5/reports/stop1/story-compile-report.json)、[graph.json](file:///E:/Antigravity/relief-rw5/converted/graph.json)）：
  - 节点总数 **`115`**（含 **`10`** 个 `adult: true` 节点：`5` 段主线 H + `5` 段回想 Omake），章节目录 **`91`** 项，回想入口 **`10`** 项，总帧数 **`24,880`**（正文 `24,879` + OP `1`）。
  - 保留全部选择支与分支变量（`momo1/momo2`、`ruka1/ruka2`、`ai_pick` 受 `trueClear` 门控），并在 5 处主线 H 入口设置 `adultMode == 1` 条件边（完整版默认开启，支持单测切换）。
  - **分片打包**（[story-chunks.json](file:///E:/Antigravity/relief-rw5/reports/stop1/story-chunks.json)）：**`178`** 个增量 JSON 分片，最大单片 **`26,623` B**（≤ `26,624` B），正文分片总计 `2,855,714` B，`src/common/graph.js` `29,096` B。
- **双 CG 模式图库**（[gallery.json](file:///E:/Antigravity/relief-rw5/converted/gallery.json)、[gallery.txt](file:///E:/Antigravity/relief-rw5/src/common/gallery.txt)）：
  - 默认 R18（`base_cg`）：`6` 标签页 **`246` 组 / `1,345` 张**；全年龄（`allage_base_cg`）：**`209` 组 / `562` 张**；全部组号与脚本 `flag*` 一致，缺失 **`0`**。

## 2. 图像、立绘与 5 场景取证
- **BG/CG 烘焙**（[images-prepare.json](file:///E:/Antigravity/relief-rw5/reports/stop1/images-prepare.json)）：合并去重 **`789`** 张（`data` 基础图 `413` 张 `2,693,374` B + `patch` 成人图 `376` 张 `2,562,265` B），统一 `432×243` JPEG (`q=22`)，未解析 **`0`**。
- **立绘与表情图集**（[expression-atlases.json](file:///E:/Antigravity/relief-rw5/reports/stop1/expression-atlases.json)、[conversion_table.md](file:///E:/Antigravity/relief-rw5/reports/sprites/conversion_table.md)）：
  - `4,894` 次立绘请求 100% 映射：`192` 个裁切身体（`2,466,888` B，按 `s = 0.3375` 换算）+ `4,045` 个表情补丁打包为 **`115`** 张 `256×256` 256 色图集（`1,819,199` B）。
  - 5 个典型场景截图已生成于 `reports/sprites/`：[01_enter.png](file:///E:/Antigravity/relief-rw5/reports/sprites/01_enter.png)、[02_dual.png](file:///E:/Antigravity/relief-rw5/reports/sprites/02_dual.png)、[03_exit.png](file:///E:/Antigravity/relief-rw5/reports/sprites/03_exit.png)、[04_costume_change.png](file:///E:/Antigravity/relief-rw5/reports/sprites/04_costume_change.png)、[05_overlap_dialogue.png](file:///E:/Antigravity/relief-rw5/reports/sprites/05_overlap_dialogue.png)。

## 3. 音频、OP 与字体
- **音频**（[audio.json](file:///E:/Antigravity/relief-rw5/reports/stop1/audio.json)）：`title-bgm.opus`（`ThemE of ReLieF`，`36 kbps` Opus，`174,960 ms`，`997,150` B）；`opening-bgm.opus`（`36 kbps` Opus，`112,760 ms`，`504,987` B）。
- **OP**（[opening.json](file:///E:/Antigravity/relief-rw5/reports/stop1/opening.json)）：`224×126` @ `5 fps` (`q=30` JPEG)，共 **`563`** 帧，`1,348,930` B。
- **字体**（[text-font.json](file:///E:/Antigravity/relief-rw5/reports/stop1/text-font.json)）：`NotoSansSC-VF.ttf`（`wght=400` 静态实例化，`desubroutinize=True`、`hinting=False`），覆盖 **`3,094`** 码位（`3,096` 字形），缺字 **`0`**，体积 **`861,856` B**。

## 4. 25 MB 预算结论（[budget.json](file:///E:/Antigravity/relief-rw5/reports/budget.json)）

| 分项 | 文件数 | 字节 |
| --- | ---: | ---: |
| 基础图（`data` BG+CG） | 413 | 2,693,374 |
| 成人图（`patch` R18 CG） | 376 | 2,562,265 |
| 立绘（`192` 身体 + `115` 表情图集） | 307 | 4,286,087 |
| 文本与元数据（`178` 分片 + `graph.js` + `gallery.txt`） | 180 | 2,960,969 |
| 标题曲（`title-bgm.opus`） | 1 | 997,150 |
| OP（`563` 帧 + `opening-bgm.opus`） | 564 | 1,853,917 |
| 字体子集（`relief-text.ttf`） | 1 | 861,856 |
| UI 与图标 | 3 | 87,283 |
| 代码与 RPK 签名预估 | ~25 | ~150,000 |
| **合计（估算 RPK）** | **1,870**（≤ 4,100） | **16,452,901**（< 25,000,000） |

**结论**：**25 MB 预算完全够用（余量 `8,547,099` B，条目余量 `2,230`）**，无需任何画质或立绘降级。
