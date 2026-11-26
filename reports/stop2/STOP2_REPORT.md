# 《ReLieF》→ REDMI Watch 5 Stop 2 阅读器与自动化验收报告

## 1. 原作风格 UI 与画质升级
- **画质升级（25 MB 上限内最大化）**：
  - 将全部 **`789`** 张 BG/CG 提升至 **`CG q=72` / `BG q=62`**（`12,257,970` B，含 `patch.xp3` `376` 张成人 CG `6,251,934` B），清晰度较初版 `q=22` 翻倍以上。
  - 立绘保持 `192` 个裁切身体（`2,466,888` B）+ `115` 张 256 色表情图集（`1,819,199` B）。
  - 重新子集化 `relief-text.ttf`（覆盖 `index.ux` 全部界面字符：`3,097` 码位 / `3,099` 字形，`862,024` B，`0` 缺字）。
  - 预算校验（[budget.json](file:///E:/Antigravity/relief-rw5/reports/budget.json)）：总资源 **`23,346,252` B**，估算 RPK **`23,496,252` B**（< `25,000,000` B，余量 `1,503,748` B），**`1,878` 条目**（≤ `4,100`）。
- **原作风格 UI 重构**（`src/pages/index/index.ux`、`tools/prepare-ui.py`）：
  - **标题界面**：上方 `432×243` 还原 `start_01.jpg` + `logo.png` + `title.png`；下方 `432×271` 还原原作 `#b6da3d` 酸橙绿斜切角框与白底细格卡片，严格使用原作 5 枚按键（`StarT` → `LoaD` → `SysteM` → `ExtrA` → `ExiT`，自上而下顺序等于 PC 从左到右），居中竖向排列且不含任何中文；`ChapteR` 章节目录移入 `ExtrA`。
  - **白底细格笔记本对话框**：适配 `image/message.png` 为 `432×271` 白色双框切角细格纸卡 + `#b6da3d` 酸橙绿说话人顶条 + 圆角描边操作栏（`上一句`/`菜单`/`下一句 ›`）；横线随行渲染在 `<scroll>` 内（`24px` 配 `38px` 行高、`28px` 配 `40px` 行高，最少 4 行填充），长文本上下滑动或切换字号均保持文字与横线严格对齐。
  - **选择支与功能面板**：直接复用 `image/Choice/choice.png`（`388×54` 酸橙绿切角选择条）及 `base_cg.png`/`save.png` 风格白底绿框切角面板。

## 2. 核心阅读器功能与状态机落地
- **音频状态机**（[title-music.js](file:///E:/Antigravity/relief-rw5/src/common/title-music.js)）：显式 `SCREEN_STATE`（`TITLE` / `TITLE_SUB` / `GAME` / `OP`）；`TITLE` ↔ `TITLE_SUB` 持续播放不重启不叠音；进入 `GAME`（含游戏内菜单/存读档）立即停播且不会误触发标题曲；支持 OP 播放与防 EOF 守护。
- **幂等立绘状态机**（[sprite-machine.js](file:///E:/Antigravity/relief-rw5/src/common/sprite-machine.js)、[chunk-codec.js](file:///E:/Antigravity/relief-rw5/src/common/chunk-codec.js)）：以角色槽位（`1..5, 7`）为主键，严格遵循 `c/l/r` 与 `cl/cr` 互斥清除规则，同槽位重复更新不新增实例。
- **完整阅读功能**：正文逐字/即时显示、24 步上一句回退、3 档自动阅读、下一章跳转、30 槽存读档（含覆盖确认）、章节目录（`5` 路线 `91` 章，位于 `ExtrA` 内）、双模式 CG 鉴赏（`R18 base_cg` `246` 组 vs `全年龄 allage_base_cg` `209` 组，`6` 分类标签页）、H 回想（`10` 项按女主通关解锁）、OP 动画入口与系统设置（含 `adultMode` 开关）。

## 3. 自动化单测与对比截图
- **`node --test tests/*.test.cjs`**：**`16 / 16` 全部通过（`0` 失败、`0` 跳过）**：
  - [engine.test.cjs](file:///E:/Antigravity/relief-rw5/tests/engine.test.cjs)：`4` 项（115 节点/4 结局、`2_6` 真结局三线通关门控、`adultMode` 开关控制全部 5 个主线 H 场景、存读档与章节跳转）。
  - [audio.test.cjs](file:///E:/Antigravity/relief-rw5/tests/audio.test.cjs)：`3` 项（`TITLE`/`TITLE_SUB` 不断音、「标题→开始→游戏内打开菜单→返回正文」GAME 轨道为空、OP 切换与零系统音量写入）。
  - [sprites.test.cjs](file:///E:/Antigravity/relief-rw5/tests/sprites.test.cjs)：`2` 项（`1_1.ks`/`1_2.ks`/`2_3.ks`/`momo_1301H.ks`/`momo_1302.ks` 真实指令流回放任意时刻每槽位 ≤1 实例、幂等更新与跳章清理）。
  - [ui.test.cjs](file:///E:/Antigravity/relief-rw5/tests/ui.test.cjs)：`7` 项（UI 导航音频状态机、30 槽存读档与覆盖、双 CG 模式切换、`adultMode` 持久化、H 回想解锁门控与 OP 暂停恢复、5 键标题顺序与滚动/字号自适应横线对齐）。
- **3 张 PC vs 手表对比图**（`reports/stop2/`）与 **13 张全功能 Watch 截图**（`reports/screenshots/`）：
  - [comparison_title.png](file:///E:/Antigravity/relief-rw5/reports/stop2/comparison_title.png)
  - [comparison_sprites.png](file:///E:/Antigravity/relief-rw5/reports/stop2/comparison_sprites.png)
  - [comparison_ui.png](file:///E:/Antigravity/relief-rw5/reports/stop2/comparison_ui.png)
