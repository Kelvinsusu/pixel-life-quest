# Pixel Life Quest 🎮

**把你的人生经历，变成一部 8-bit 像素横版闯关游戏视频。**
Turn your life story into an 8-bit platformer video — one YAML file, a folder of photos, one command.

![screens](docs/screens.png)

写一份 YAML 剧本，放几张照片，运行一条命令，你会得到：

- 🎬 **1080p 像素游戏视频**：主角跑酷、顶砖块、踩怪、掉坑、GAME OVER → CONTINUE、喷气背包打 BOSS、插旗通关
- 🎵 **原创 8-bit 配乐 + 音效**：numpy 实时合成（方波 / 三角波 / 噪声鼓），自动跟画面卡点，没有任何版权音乐
- 🖼 **横版 16:9 + 竖版 9:16 封面**：适合视频号 / 抖音 / B 站 / YouTube
- 📸 **照片自动像素化**：你的照片会被降色成像素画，作为每一关的背景

> 整个视频完全确定性生成：同一份剧本，每次输出一模一样，方便反复微调。

## Showcase

这个工具最早用来做 **《KELVIN 的创业大冒险》**（TBD LAB 出品）—— 一位创业者 16 年职业经历的像素游戏版，在视频号和 X 上获得了很好的反响。
👉 观看原片：[x.com/0xkellll/status/2127634087435514317](https://x.com/0xkellll/status/2127634087435514317)

仓库里的示例 `examples/demo` 是一个**完全虚构**的故事（ALEX 和她的咖啡机器人创业），示例照片也都是程序画出来的。

![cover](docs/cover_16x9.jpg)

## 快速开始

需要 Python 3.9+ 和 [ffmpeg](https://ffmpeg.org/)。

```bash
git clone https://github.com/Kelvinsusu/pixel-life-quest.git
cd pixel-life-quest
pip install -r requirements.txt

# 渲染示例（约 1–2 分钟）
python -m pixelquest examples/demo/story.yaml --out out
```

输出在 `out/`：`story.mp4`、`story.wav`、`story_cover_16x9.png`、`story_cover_9x16.png`。

只想先看几帧效果（秒出）：

```bash
python -m pixelquest examples/demo/story.yaml --out out --preview 5,20,50
```

### 字体

中文需要一款**像素/点阵字体**，程序会自动寻找：

| 系统 | 推荐 |
|---|---|
| Linux | `sudo apt install fonts-wqy-zenhei`（文泉驿正黑，自动使用其点阵版） |
| macOS / Windows | 下载 [Fusion Pixel Font（缝合像素字体）](https://github.com/TakWolf/fusion-pixel-font/releases)，把 `.ttf` 放进本仓库的 `fonts/` 文件夹 |

也可以手动指定：`--font /path/to/font.ttf [--font-index 0]`。

## 做你自己的版本

1. 复制 `examples/demo` 为 `my-story/`
2. 把你的照片放进 `my-story/photos/`（jpg/png，横图效果最好；iPhone 的 HEIC 请先导出为 JPG）
3. 改写 `my-story/story.yaml`
4. `python -m pixelquest my-story/story.yaml --out out`

### 剧本格式

```yaml
meta:
  hero_name: ALEX            # HUD 和起名界面显示的名字（≤8 字符）
  title_small: ALEX 的
  title: 创业大冒险
  subtitle: A FOUNDER'S 8-BIT ADVENTURE
  stats: [[职业, 咖啡机器人创业者], [弱点, DDL]]   # 角色属性卡
  lives: 3
  credit: XX 出品
  cover: {hook: GAME OVER 过一次，她按下了 CONTINUE, tag: 8 年 · 2 次从零到一}

hero: {hair: [60, 34, 24], glasses: false}   # 可选：发色/肤色/裤子/鞋/眼镜

scenes:                      # 按顺序播放
  - presents                 # 出品方开场
  - title                    # 标题 + PRESS START
  - name                     # 输入名字 + 属性卡
  - level: {...}             # 一关（见下）
  - choice: {question: 要不要辞职？, options: [继续打工, 辞职创业！], pick: 1}
  - save: {text: 读取存档中……}  # 故障风转场
  - end: {headline: GAME NOT OVER, lines: [第一行, 第二行]}
```

**关卡 `level`** —— 每关之前会自动插入 `WORLD x-x` 标题卡。

| 字段 | 说明 |
|---|---|
| `world` / `label` / `sub` | 标题卡与 HUD 上的文字 |
| `photos` | 本关背景照片（文件名，在 `photos/` 里） |
| `mode` | `run`（默认）· `fall`（掉坑 → GAME OVER? → CONTINUE）· `fly`（喷气背包飞行，可配 `boss`）· `flag`（插旗通关 + 烟花）· `next`（下一关大门 + LOADING） |
| `ground` | 地面风格：sand / office / green / party / blue / grey / factory / purple / road / night / studio |
| `shirt` | 主角衣服：white / black / green / lime / yellow / grey / purple / navy / red / blue 或 `[r,g,b]` |
| `events` | 按顺序自动排布：`coin` 吃金币 · `pit` 跳坑 · `stomp: 标签` 踩怪 · `block: 文字` 顶砖块 · `power: {text, icon, toast, rainbow}` 道具 |
| `dialogs` | 对话框，自动平均分布在关卡里；也可写 `{at: 1.0, to: 3.5, lines: [...]}` |
| `counter` | 右上角计数器 `{label, from, to}` |
| `bar` | 血条 / 能量条 `{label, from, to}` |
| `bonus: true` | 后半关切换到奖励关音乐 + 金币雨 |
| `revive` | 复活 1UP，画面从黑白恢复彩色 `{at, text, toast}` |
| `stop` + `sprout` / `sign` | 停下来种一棵小树 / 立一块路牌 |
| `boss` | `fly` 模式：`{name, attack, reward, toast}` |
| `music` | 覆盖配乐参数 `{key, bpm, minor, duty, vol}` |
| `duration` | 关卡时长（秒），默认 8（fall 12 / fly 11） |

完整示例见 [`examples/demo/story.yaml`](examples/demo/story.yaml)。

## 工作原理

- 画面在 **320×180** 的虚拟画布上逐像素绘制，再 ×6 放大到 1920×1080，加一点扫描线
- 所有精灵（主角、金币、砖块、怪物、BOSS）都是代码里的 ASCII 点阵图
- 游戏机制根据「跳跃事件」自动排布：金币沿抛物线摆放、砖块在跳跃最高点被顶、怪物在落地点被踩
- 每个画面帧都是时间 `t` 的纯函数，帧直接管道送进 ffmpeg 编码
- 配乐是一首原创的 8 小节主题，按关卡情绪变调 / 变速 / 转小调；音效（跳、金币、踩怪、1UP、GAME OVER……）与画面事件同一张时间表，天然卡点

```
pixelquest/
  gfx.py        像素画布、字体、精灵
  pixelate.py   照片 → 像素画
  engine.py     关卡与各类场景的渲染
  story.py      YAML → 时间线
  chiptune.py   8-bit 配乐与音效合成
  cover.py      横竖版封面
  cli.py        命令行
```

## English

**Pixel Life Quest** turns a YAML story plus a folder of photos into a 1080p 8-bit platformer video with an original chiptune soundtrack and 16:9 / 9:16 covers.

```bash
pip install -r requirements.txt          # plus ffmpeg on your PATH
python -m pixelquest examples/demo/story.yaml --out out
```

- Chinese text needs a pixel CJK font: `apt install fonts-wqy-zenhei` on Linux, or drop [Fusion Pixel Font](https://github.com/TakWolf/fusion-pixel-font/releases) into `fonts/`.
- Each `level` supports modes `run`, `fall` (GAME OVER → CONTINUE), `fly` (jetpack + boss fight), `flag` (stage clear) and `next` (loading the next level). Events (`coin`, `pit`, `stomp`, `block`, `power`) are auto-timed along the level.
- All music is synthesised from scratch with numpy (pulse, triangle and noise channels). No copyrighted tunes are used.
- The demo story and photos are entirely fictional. The original video it was built for: [KELVIN's Startup Adventure](https://x.com/0xkellll/status/2127634087435514317).

## License

MIT © 2026 Kelvin Chenxin Sun · TBD LAB
