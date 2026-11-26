# 《ReLieF》→ REDMI Watch 5 Stop 0 盘点与取证报告

## 1. 归档解包与完整性校验（`extract_xp3.py`）
- **归档格式**：标准 KiriKiri XP3 v2（无 `Hxv4` / 文件名哈希混淆，全部明文 UTF-16LE 路径）。
- **`data.xp3`**（`2,998,199,705` B）：总条目 **`11,844`**（加密标记 `0`）
  - 解包 **`3,076`** 条；跳过 `sound/`（`8,761` 条语音/SE）与非 OP `.wmv`（`7` 条共 `891,334,041` B > 500 MB；**已完整解包 OP `video/ReLief_OP.wmv`** `97,384,184` B）。
  - **Adler-32 校验**：`3,076 / 3,076` 通过（`0` 失败）。
- **`patch.xp3`**（`298,568,964` B）：总条目 **`807`**（`CG/` 427 + `Thumb/` 380，全量解包）。
  - **Adler-32 校验**：`807 / 807` 通过（`0` 失败）。
- 完整索引表：[xp3_index.json](file:///E:/Antigravity/relief-rw5/reports/stop0/xp3_index.json)

## 2. `.ks` 脚本盘点与剧情/成人结构（`analyze_stop0.py`）
- **脚本总数**：**`164`** 个（全部为 UTF-16LE 带 BOM，中文解码 `100%` 正常）：
  - 剧情剧本（`scenario/script/**`）：**`109`** 个
  - 回想剧本（`scenario/memories/**`）：**`10`** 个（5 个 H 回想 + 5 个 `*_omake.ks`）
  - 系统/UI/宏/图库剧本（`scenario/*.ks`）：**`45`** 个
- **字数统计**：汉字 **`710,249`**，假名 **`126,581`**。
- **路线、选择支与结局（4 路线 / 4 结局，8 处选择支脚本）**：
  - **共通线**（`start.ks` → `1_0.ks` … `2_6_選択合流.ks`）：含 `1_2.ks`、`2_1.ks`、`2_2a.ks`、`2_2b.ks`、`2_3.ks`、`2_5.ks`、`2_6.ks` 7 处选择支（其中 `2_6.ks` 第 4 项「无法局限于一个方面」在同时满足 `sf.ruka_memories_flag==1 && sf.momo_memories_flag==1 && sf.hinako_memories_flag==1` 时解锁）。
  - **萌萌线（`もも`）**：`momo_1.ks` – `momo_15.ks`（含 `momo_1301H.ks`），置位 `sf.momo_memories_flag=1`，回 `title.ks`。
  - **流花线（`流花`）**：`ruka_1.ks` – `ruka_10.ks`（含 `ruka_801H.ks`），置位 `sf.ruka_memories_flag=1`，回 `title.ks`。
  - **日向子线（`日向子`）**：`hinako_1.ks` – `hinako_17.ks`（含 `hinako_1401H.ks`），置位 `sf.hinako_memories_flag=1`，回 `title.ks`。
  - **艾/真结局线（`アイ`）**：`3_1.ks` – `7_0.ks`（含 `3_4.ks` 选择支、`3_6H.ks`、`6_2H.ks`），置位 `sf.ai_memories_flag=1` 并触发全 CG/全曲目解锁，回 `script/title.ks`。
- **10 个成人脚本清单与 CG 取证**（详见 [ks_inventory.json](file:///E:/Antigravity/relief-rw5/reports/stop0/ks_inventory.json)）：
  - 主线内 H 剧本（5 个）：`momo_1301H.ks`（39 CG）、`3_6H.ks`（38 调用 / 33 唯一 CG）、`6_2H.ks`（45 调用 / 44 唯一 CG）、`hinako_1401H.ks`（45 CG）、`ruka_801H.ks`（32 CG）。
  - 回想 H 剧本（5 个）：`ai_h.ks`（45/44）、`hinako_h.ks`（45）、`momo_h.ks`（39）、`ruka_h.ks`（32）、`yuu_h.ks`（38/33）。
  - **引用校验**：全剧本共 `398` 次成人 `@cg` 调用（`193` 张唯一 CG），**`193 / 193`（100%）全部来自 `patch.xp3`，`missing = 0`**；全 164 个脚本全部 BG/CG/FG 静态引用 **`unresolved = 0`**。

## 3. 双 CG 模式与图库编号规则（[cg_mode_analysis.json](file:///E:/Antigravity/relief-rw5/reports/stop0/cg_mode_analysis.json)）
- **切换开关**（`scenario/first.ks`）：检测 `patch.xp3` 是否存在以设置 `r18version`；完整版（`true`）加载 `cg_mode_init.ks`（`cg.base = 'base_cg'`），全年龄版（`false`）加载 `allage_cg_mode_init.ks`（`cg.base = 'allage_base_cg'`）。
- **分组与编号规则**：按 6 个独立表维护 0-based 组序号 `[i]` 与组内差分序号 `[j]`：
  - `cg`（`flagcg` / `sf.cg_flag`）：R18 **`101` 组 / `662` 张** vs 全年龄 `81` 组 / `267` 张
  - `hinako`（`flaghinako` / `sf.hinako_cg_flag`）：R18 **`22` 组 / `132` 张** vs 全年龄 `18` 组 / `42` 张
  - `ruka`（`flagruka` / `sf.ruka_cg_flag`）：R18 **`12` 组 / `81` 张** vs 全年龄 `9` 组 / `27` 张
  - `momo`（`flagmomo` / `sf.momo_cg_flag`）：R18 **`15` 组 / `96` 张** vs 全年龄 `11` 组 / `28` 张
  - `ai`（`flagai` / `sf.ai_cg_flag`）：R18 **`51` 组 / `265` 张** vs 全年龄 `45` 组 / `89` 张
  - `bg`（`flagbg` / `sf.bg_cg_flag`）：R18 / 全年龄均为 **`45` 组 / `109` 张**
  - **合计**：R18 **`246` 组 / `1,345` 张**（缺失 `0`）；全年龄 **`209` 组 / `562` 张**（缺失 `0`）。

## 4. 标题画面、UI 布局、音频与立绘取证（[title.json](file:///E:/Antigravity/relief-rw5/reports/title.json)）
- **标题曲（实证）**：`scenario/title.ks:19` 为 `@bgm src="title_BGM" time=1000`（对应 `bgm/title_BGM.ogg`，曲名 `ThemE of ReLieF`，`271 kb/s` Vorbis，`02:54.95`，`5,939,531` B）；`*start` 在跳转前执行 `@bgmout`（L167）；`movie_play.ks:80` 播完影片后重新 `@bgm src="title_BGM" time=1000`。
- **标题画面与进度解锁**：
  - `title.ks` 背景不随进度变化（固定 `start_scroll` 入场 + `start_01` + `frame` + `logo` + `title` + 5 个固定按钮 `bt_start/bt_load/bt_system/bt_extra/bt_exit`）。
  - 随进度解锁的二级菜单位于 `memories.ks`（4 位女主 H 回想各自受 `sf.*_memories_flag==1` 控制）与 `movie.ks`（8 部影片各自受 `sf.movie_flag` / `sf.*_flag` 控制，且通任一角色线解锁 `Prologue`+`OP`，通 `ai` 线置 `sf.movie_flag=1` 全解锁）。
- **原作画布与文本框**：`Config.tjs` `1280×720`；`message0` 位于 `left=150, top=493, width=980, height=190`；名牌 `layer=99` 位于 `left=514, top=477`；CG/H 场景启用 `@cinema_mode_in`（`message1` `left=210, top=500, width=860, height=190`，隐藏 `layer 98/99`）。
- **立绘机制（`macro.ks` `@chara`）**：`FG/` 下共 `14` 个角色目录，每角色由 `体/*.png` + `眉/` + `目/`（或 `目染めなし/`）+ `口/` + 可选 `効果/` 合成；5 个槽位：`c`（layer 1, `left=62, top=10`）、`l`（layer 2, `left=-283`）、`r`（layer 3, `left=426`）、`cl`（layer 4, `left=-180`）、`cr`（layer 5, `left=302`），`c/l/r` 与 `cl/cr` 互斥自动清对方槽位。

## 5. OP 与字体探测（[media_probe.json](file:///E:/Antigravity/relief-rw5/reports/stop0/media_probe.json)）
- **OP 视频**：`video/ReLief_OP.wmv`（`97,384,184` B，`WMV3` `1280×720` `30 fps` `01:53.13` + `wmav2` `44100 Hz` 立体声）已用本地 `ffmpeg` 成功抽帧至 [op_test_frame.png](file:///E:/Antigravity/relief-rw5/probe/op_test_frame.png)（`1280×720` RGB，`1,496,600` B，Pillow 校验正常）。
- **字体**：原作 `font/` 含 26 个 `.tft` 预渲染点阵字体；系统盘可用 `C:\Windows\Fonts\NotoSansSC-VF.ttf`（可用 `fontTools.varLib.instancer` 实例化 `wght=400` 静态子集 + `desubroutinize=True` + `hinting=False`）。

## 6. Stop 0 验收清单
- [x] `data.xp3`（11,844 条）与 `patch.xp3`（807 条）全量解包与 `Adler-32` 0 误差校验
- [x] 164 个 `.ks` 全量 UTF-16LE 中文解码完成（`710,249` 汉字）
- [x] 10 个成人脚本 `193` 张唯一 CG 100% 存在（`missing=0`）
- [x] 双 CG 模式（`base_cg` 246 组 / `allage_base_cg` 209 组）与 6 套 `flag*` 规则确认
- [x] 标题曲实证落盘 `title_BGM.ogg`；`ReLief_OP.wmv` 抽帧验证通过
- [x] 全部写入严格限于 `E:\Antigravity\relief-rw5\`
