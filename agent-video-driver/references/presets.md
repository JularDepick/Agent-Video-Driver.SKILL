# 预设层契约

本技能分两层: 通用层 (根目录的 `SKILL.md`, `references/`, `scripts/`, `templates/` 顶层文件) 只规定方法与纪律, 引擎与验收底线, **不绑定任何体裁, 风格, 配色或 BGM**; 预设层 (`templates/<预设名>/`) 把某一种视频体裁的模板, 默认值, 方法论与骨架打成一个可插拔的包.

两条解耦纪律:

- 通用层不写死任何预设的名字, 只在运行时通过 `scripts/presets.py` 发现与读取预设
- 预设只往自己的目录里放文件, 不改通用脚本, 不覆盖核心模板, 不覆盖内容底线与验收底线

## 一, 目录结构

```
templates/
├── (通用模板: theme.py, scene_module.py, brief.md, requirements.md, coverage.md,
│    style-and-score.md, screen-script.md, storyboard.md, stage-prompt.md)
├── preset-skeleton/          # 新增预设用的骨架, 发现时跳过
├── <id>/
│   ├── preset.md             # 必需, 清单: frontmatter 元数据 + 正文说明
│   ├── genre.md              # 必需, 体裁或风格方法论 (结构公式, 文案语法, 画面语法, 节奏)
│   ├── audio.md              # 推荐, 声音契约 (自带 BGM 用法或通用引擎配方)
│   ├── bgm/                  # 可选, 预设自带默认 BGM 音频 (使用模板时必须直接使用)
│   ├── prompts/              # 可选, 确认单与骨架覆盖件, 同名覆盖通用模板
│   │   ├── brief.md
│   │   ├── requirements.md
│   │   ├── coverage.md
│   │   ├── style-and-score.md
│   │   ├── screen-script.md
│   │   └── storyboard.md
│   ├── theme.py              # 可选, 预设版配置源骨架 (须保留锚点行)
│   ├── scene_module.py       # 可选, 预设版场景骨架 (须保留锚点行)
│   ├── scripts/              # 可选, 预设专属脚本, 起工程时复制进工程 scripts/
│   └── <其他文档或数据>        # 可选, 如 map-timeline.md, example-*.md, arrange.txt
└── ...
```

`templates/` 顶层只放通用模板; 任何属于某一种体裁的文件都放进对应预设目录, 不往顶层塞. 目录名统一用 kebab-case; 名为 `preset-skeleton` 的骨架目录与 `.` 开头的隐藏目录不是预设, `presets.py` 发现时跳过.

## 二, preset.md 清单格式

文件头必须是一段 `---` 包起来的 frontmatter, 一行一个 `key: value`; 收尾 `---` 之后是给人读的正文 (适用与不适用, 默认值说明, 与通用流程的差异, 风格契约, 声音契约, 能力边界与依赖).

| 字段 | 必填 | 取值 | 说明 |
|:---:|:---:|:---:|:---:|
| `id` | 是 | 小写字母, 数字, 连字符 | 必须与目录名一致 |
| `name` | 是 | 短文本 | 显示名 |
| `tagline` | 是 | 一句话 | 这个预设是什么 |
| `triggers` | 是 | 逗号分隔的词表 | 接管任务时的匹配词; 至少一个 |
| `aspect` | 否 | `16:9` / `9:16` / `1:1` | 缺省 `16:9` |
| `fps` | 否 | 正整数 | 缺省 `30` |
| `bpm` | 否 | 正数 | 缺省 `100` |
| `dur` | 否 | 正数秒 | 缺省 `108` |
| `style` | 否 | 短文本 | 视觉风格一句话摘要, 供 `--list` 与 `--show` 读 |
| `audio` | 否 | 短文本 | 声音路线一句话摘要 |
| `bgm` | 条件必填 | 预设内相对路径 | 自带默认 BGM 音频; 有 `bgm/` 目录时必须声明, 如 `bgm/we-never.mp3` |

### 预设自带 BGM 硬规则

当预设声明 `bgm` 时, 这个音频文件就是该模板的**默认且强制使用的全片配乐**:

- 用户命中该预设且**没有明确要求使用额外/替换音频**时, 必须直接使用预设自带 BGM; 不得改用 `music.py`, `orchestra.py` 等程序化合成, 不得改成静默, 不得自行写配乐
- 起工程 `new_project.py --preset <id>` 自动把该文件复制到工程 `audio/bgm/<文件名>`; 需要剪短或选段时, 用 `beats.py` 实测拍表, 再用 `cut_music.py` 从该文件派生, 输出可落到 `audio/score.wav`
- 确认单 `style-and-score.md` 必须把预设自带 BGM 写成默认路线, 不再把"程序化合成"或"静默"列为默认候选; 只有用户明确要求额外音频或替换配乐时, 才允许走其他路线, 并记入分镜表"已偏离预设 BGM"及 `credits.md`
- `bpm` 与 `dur` 的默认值应与自带 BGM 的实测拍表/选段一致; `audio.md` 必须写明 BGM 路径、推荐选段或整首、拍表实测命令与剪接命令
- `presets.py --check` 校验 `bgm` 文件存在且位于预设目录内; 有 `bgm/` 音频却不在 `preset.md` 声明 `bgm` 字段时直接报错

命令行参数的优先级: `new_project.py` 显式传入的 `--bpm --dur --fps --aspect --width/--height` 高于预设缺省, 预设缺省高于通用缺省.

## 三, 覆盖件与优先级

`new_project.py --preset <id>` 落工程时按下表取源文件, 左列命中就用预设版, 否则回退通用模板:

| 工程内文件 | 预设覆盖位置 | 通用回退 |
|:---:|:---:|:---:|
| `theme.py` | `<id>/theme.py` | `templates/theme.py` |
| `scene_module.py` | `<id>/scene_module.py` | `templates/scene_module.py` |
| `prompts/brief.md` | `<id>/prompts/brief.md` | `templates/brief.md` |
| `prompts/requirements.md` | `<id>/prompts/requirements.md` | `templates/requirements.md` |
| `prompts/coverage.md` | `<id>/prompts/coverage.md` | `templates/coverage.md` |
| `prompts/style-and-score.md` | `<id>/prompts/style-and-score.md` | `templates/style-and-score.md` |
| `script.md` | `<id>/prompts/screen-script.md` | `templates/screen-script.md` |
| `storyboard.md` | `<id>/prompts/storyboard.md` | `templates/storyboard.md` |

另外: 预设根目录的 `preset.md` 落成工程里的 `PRESET.md`; 预设根目录其余普通文件 (md 文档, txt 配料表等) 原样拷进工程根目录, 但 `theme.py` 与 `scene_module.py` 除外 (它们已按命令行参数改写落盘, 不会被原样覆盖); 预设 `scripts/*.py` 拷进工程 `scripts/`; 预设 `bgm` 字段指向的音频拷进工程 `audio/bgm/` 并在终端明确提示"必须直接使用".

`theme.py` 与 `scene_module.py` 若放预设版, 必须保留 `new_project.py` 用来改写的锚点行:

- 两者都要有: `BPM = ...`, `DUR = ...`, `FPS = ...`, `FRAME_PREFIX = ...`, `W, H = ...`, `SEG = [k * BAR for k in (...)]`, `SEG_OF_DEMO = ...`, `SCREEN_COUNT = ...`
- `scene_module.py` 还要有: `SCENES = [...]`, 且 `SCENES` 只用 `s_title` 与 `s_chart` 这两个函数名, 由 `new_project.py` 按段数截取
- 预设 `scripts/` 下的脚本文件名不得与通用 `scripts/` 同名, 预设不得覆盖通用引擎

## 四, 发现, 展示与校验

```
python scripts/presets.py --list          列出现有预设与默认值
python scripts/presets.py --show <id>     看某个预设的摘要与配套文件
python scripts/presets.py --check         校验所有预设的元数据与配套文件 (失败退出码 1)
python scripts/presets.py --json          供程序读取的清单
```

`--check` 检查: frontmatter 必填字段齐全, `id` 与目录名一致, `aspect` 在三档之内, 数值为正, `genre.md` 存在, 声明的 `bgm` 文件存在且在预设目录内 (有 `bgm/` 音频时必须声明), 预设版 `theme.py` / `scene_module.py` 的锚点齐全, 预设 `prompts/` 只出现可覆盖清单里的文件, 预设 `scripts/` 不与通用脚本同名.

## 五, 接管任务时的用法

1. 接到视频任务先跑 `python scripts/presets.py --list`, 看任务是否命中某个预设的 `triggers`
2. 命中: 读该预设的 `preset.md`, `genre.md` 与 `audio.md` (若有), 把它的默认值与覆盖件当作**推荐路径**, 照常走三张确认单, 在汇报里标出取值的预设来源; 起工程用 `--preset <id>`
3. 预设自带 `bgm` 时: 起工程后直接使用 `audio/bgm/` 下的模板音频作为默认全片配乐, 按 `audio.md` 的拍表实测/剪接命令制作 `audio/score.wav`; 用户未明确要求额外音频时不得改用程序化引擎或静默, 确认单里把模板 BGM 标为"预设默认 (必须)"
4. 没命中: 按通用流程, 风格从牌堆取三张候选, 配乐从两套引擎试听, 起工程不带 `--preset`
5. 预设与用户要求冲突时以用户为准, 并在分镜表里写明"已偏离预设 X 的哪一条" (例如用户明确要求自备配乐时, 写"已偏离预设 BGM"); 未明确要求时不得主动偏离预设 BGM
6. 预设不豁免任何通用验收判据; 预设声明的能力边界要同步写进对应预设的 `preset.md`, 通用 `references/limits.md` 只写通用层的能力边界

新增或修改预设的步骤与示例见仓库 `docs/how2new.template.md`.