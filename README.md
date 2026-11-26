# 《Re:LieF ～献给亲爱的你～》REDMI Watch 5 移植版

《Re:LieF ～献给亲爱的你～》（*Re:LieF ~Shin'ai naru Anata e~*）面向 **REDMI Watch 5**（`432×514` Xiaomi Vela QuickApp）的 R18 完整版非官方同人移植工程（包含完整主线/分线剧情、全部 R18 H 场景与全量 CG、双 CG 模式、标题曲、OP 动画及自动播放系统）。

> **测试环境说明**：本版所有 UI、音频状态机、CG 鉴赏、立绘时机、OP 与自动播放逻辑均已在官方 **Xiaomi Vela 5.0 REDMI Watch 5 模拟器**（`432×514`，`128 MB RAM`）实机运行验证（`18/18` 单元测试通过，`audit_package.py` 双层签名与全文件摘要校验通过，`physicalDeviceTested: false` 尚未连接真机手表硬件测试）。已针对 Watch 5 物理屏幕大 R 角将四角按钮与提示条向内收紧安全留白。

---

## 标题界面展示

上方 `432×243` 还原原作主视觉与 Logo，下方 `432×271` 采用 `#b6da3d` 酸橙绿切角边框与白底细格卡片，保留**原作 PC 从左到右顺序的 5 枚英文按键**竖向居中排列（`StarT` → `LoaD` → `SysteM` → `ExtrA` → `ExiT`），章节目录整合入 `ExtrA` 鉴赏枢纽内；应用图标为 `192×192` 圆形裁剪艾主视觉头像：

![标题界面](screenshots/01-title.png)

### 实机功能预览（Xiaomi Vela Watch 5 模拟器截图）

| 剧情与笔记本对话框 | 双模式 CG 鉴赏 | `ExtrA` · H 回想（免解锁） | `ExtrA` · 影片与结局（免解锁） |
| :---: | :---: | :---: | :---: |
| ![剧情对话](screenshots/08-play-reading.png) | ![CG 鉴赏](screenshots/04-gallery.png) | ![H 回想](screenshots/05c-memories.png) | ![影片与 OP](screenshots/05b-movies.png) |

---

## 核心特性

- **包体与规格**：
  - 包名：`com.antigravity.relief.rw5` · 应用名：`ReLieF`（`v0.1.0`，`designWidth: 432`）
  - 签名包体积：`21,258,705 B`（约 `20.27 MiB`，`< 25,000,000 B` 上限），ZIP 条目：`1,911`（`<= 4,100`）
  - 应用图标：`src/common/logo.png`（`192×192` RGBA 圆形裁剪自原画无字艾主视觉图）
  - 编译器：`aiot-toolkit 1.1.0`
- **完整中文剧本与免解锁 `ExtrA`**：
  - 合并原作 `data.xp3` 与 `patch.xp3` 的 `108` 个可玩 `.ks` 剧本与 `5` 个 H Omake 回想剧本，编译为 **`115`** 个剧情节点（含 **`10`** 个 `adult: true` 节点）、**`91`** 项章节目录、**`10`** 项 H 回想入口与 **`24,880`** 帧（`24,879` 句官方简体中文台词 + `1` OP 节点），压缩为 **`178`** 个紧凑增量 JSON 分片。
  - 完整保留 `4` 条角色路线（日向子 / 流花 / 萌萌 / 艾真结局）、`8` 处选择支、`2_6` 三线通关门控与「系统设置 → R18 完整模式」开关。
  - **`ExtrA` 全部直达**：解除 `MemorieS`（全部 `10` 段 H 回想）与 `MoviE`（OP 动画 + 序章/四线结局直达）前置解锁限制，点击即可直接观看；`ChapteR` 支持按路线快速跳转任意章节。
- **双 CG 模式与零重复全量鉴赏**：
  - 对齐原作 `cg_mode_init.ks` 与 `allage_cg_mode_init.ks` 6 个分类标签页（`日向子` / `流花` / `萌萌` / `艾` / `共通/其他` / `背景`），跨页去重并补全全部非噪点 CG（R18 `165` 组 / `756` 张，全年龄 `149` 组 / `380` 张），切换分类即刻高亮响应，并与系统设置「R18 完整模式」联动。
- **高精度美术烘焙、立绘时机与笔记本对话框**：
  - 全量 `789` 张 BG/CG 烘焙为高质量 JPEG（`CG q=72` / `BG q=62`）；`192` 个立绘身体与 `4,045` 个表情补丁打包为 `115` 张 256 色 `256×256` 图集，修复立绘与 CG 进退场及切镜时机。
  - 还原 `message.png` 笔记本细格纸卡对话框，横线随文本行动态渲染，支持长文本滚动与 `24px`（`38px` 行高）/ `28px`（`40px` 行高）字号切换，行与横线严格对齐。
  - 内置静态子集字体 `relief-text.ttf`（`NotoSansSC-VF` 静态实例化 `wght=400`，`3,097` 码位 / `3,099` 字形，`862,024 B`，`0` 缺字）。
- **音频状态机与 OP 动画**：
  - 标题曲 `title-bgm.opus`（`ThemE of ReLieF`，`36 kbps` Opus）由显式 `screenState`（`TITLE` / `TITLE_SUB` / `GAME` / `OP`）驱动：仅在标题与标题入口的二级界面播放，进入游戏正文及游戏内菜单后彻底静音。
  - 收录 `ReLief_OP.wmv`（`224×126` @ `5 fps` 共 `563` 帧 + `opening-bgm.opus`），支持点击屏幕随时跳过。
- **自动播放系统**：
  - 在阅读菜单开启 `自动播放：开启 / 关闭`，并在阅读菜单或系统设置切换 `自动速度`：**慢速 `2.6s` / 标准 `1.5s`（默认）/ 快速 `0.8s`**；超过 `60` 字的段落每多 `1` 字延长 `55 ms`（最多额外延长 `5s`）。
  - 自动播放期间固定按 `30 ms / 字` 逐字显示，保留手动模式原有的 `即时 / 逐字` 设置；遇选择支、打开菜单/存读档、切入后台或正文拖动/惯性滚动时自动暂停，返回或停止滚动后重新计时；点击「`上一句`」、结局、报错、返回标题或退出均取消自动播放；仅保存速度档位，每次启动默认关闭（不写入存档或通关记录）。

---

## 本地构建与校验

### 环境要求
- Node.js（含内置 `node:test`）与 Python 3
- 小米 Vela `aiot-toolkit 1.1.0`（构建并签名 RPK）及 Watch 5 官方模拟器（`tools/emulator-server.cjs`）

### 常用命令

```bash
# 运行核心引擎、音频状态机、立绘时机与自动播放单元测试（18 项）
node --test tests/*.test.cjs

# 构建并签名 REDMI Watch 5 .rpk / .bin 安装包
node tools/build.cjs

# 执行 ZIP CRC、内外层签名、文件摘要、缺字与图像静态审计
python tools/audit_package.py

# 生成 13 张参考 UI 截图到 reports/screenshots/
python tools/render_feature_shots.py

# 启动 Watch 5 官方 Vela 模拟器控制服务 (http://127.0.0.1:43199)
node tools/emulator-server.cjs
```

---

## 安装使用

可前往本仓库 [Releases](../../releases) 页面下载已签名构建产物 `relief-rw5-v0.1.0.rpk`（或 `relief-rw5-v0.1.0.bin`），并核对 `SHA256SUMS.txt` 后，通过官方小米 Vela 工具链或 REDMI Watch 5 开发者调试环境安装至设备。

---

## 版权声明

本仓库仅包含面向 REDMI Watch 5 的移植阅读器工程、构建工具链与资源转换脚本。原作《Re:LieF ～献给亲爱的你～》之全部剧本、美术、音乐与角色版权归 **RASK** 所有，请支持正版。
