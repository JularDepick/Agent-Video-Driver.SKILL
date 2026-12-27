# 如何给 agent-video-driver 新增一种视频模板

本文件是新预设的接入规范. 目标只有一条: **新增一种视频体裁时, 只往 `templates/<id>/` 里加文件, 通用层 (`references/`, `scripts/`, `templates/` 顶层模板) 一行不改, 已有预设也不受影响.**

预设契约的权威定义在 `agent-video-driver/references/presets.md`; 本文件讲操作步骤与验收判据, 两者冲突时以 `presets.md` 为准并回头修正本文件.

相关规范:

- 新增视频预设: 本文件
- 新增 BGM 音频分析工程: [how2new.audio-analyse-project.md](../audio-analyse-project/docs/how2new.audio-analyse-project.md)

## 一, 先判断该不该做成预设

做成预设的条件 (满足两条以上再动手):

- 这类视频会反复制作, 是同一种体裁或同一栏目
- 有固定的外形与节奏: 画幅, 时长, 字幕形态, 配乐路线, 版式语法
- 有可复用的骨架: 场景函数结构, 色板, 确认单, 文案表
- 能说出它与通用流程的差异, 且这些差异不改引擎与验收底线

不该做成预设的情形:

- 一次性定制风格: 直接在工程 `theme.py` 与 `scene_module.py` 里改
- 只是换个配色或换一首 BGM: 走风格牌与配乐确认单, 不是新预设
- 新体裁需要通用引擎做不到的能力: 先补通用能力或写预设专属脚本, 并在 `preset.md` 写明能力边界

## 二, 目录与命名

预设目录: `agent-video-driver/templates/<id>/`, `<id>` 用小写字母, 数字与连字符, 且必须与 `preset.md` 的 `id` 字段一致. 目录名是唯一标识, 不随显示名变更.

```
templates/<id>/
├── preset.md        必需, frontmatter 清单加正文说明
├── genre.md         必需, 体裁方法论
├── audio.md         推荐, 声音契约
├── map-timeline.md  可选, 体裁专属的分镜表或数据表
├── arrange.txt      可选, 配乐逐小节意图表
├── theme.py         可选, 预设版配置源骨架
├── scene_module.py  可选, 预设版场景骨架
├── prompts/         可选, 确认单与文案表覆盖件
│   ├── brief.md
│   ├── requirements.md
│   ├── coverage.md
│   ├── style-and-score.md
│   ├── screen-script.md
│   └── storyboard.md
├── bgm/             可选, 预设自带默认 BGM 音频 (必须随模板作为默认配乐使用)
└── scripts/         可选, 预设专属脚本 (不得与通用 scripts/ 同名)
```

- 可选文件按需要放, 不放空壳; 没有的覆盖件自动回退到 `templates/` 顶层通用模板
- 预设的所有文件都留在自己目录里, 不往 `templates/` 顶层或通用 `scripts/` 放

## 三, 七步接入

1. 复制骨架: 把 `templates/preset-skeleton/` 整个复制成 `templates/<id>/`, 骨架目录是保留名, 发现时会被跳过
2. 填 `preset.md`: frontmatter 必填 `id`, `name`, `tagline`, `triggers`; 常用可选字段 `aspect`, `fps`, `bpm`, `dur`, `style`, `audio`, `bgm` (有 `bgm/` 目录时必填, 指向预设内音频). 正文写清适用与不适用, 默认值, 与通用流程的差异, 覆盖件清单, 能力边界
3. 写 `genre.md`: 体裁识别, 时间结构表, 写作规则, 画面语法, 合规与边界, 系列复用方式
4. 写 `audio.md`: 预设自带 BGM 的路径, 实测拍表命令, 选段/剪接命令与默认时长; 未带 BGM 时写内置引擎配方或用户自备路线. 使用模板时用户未明确要求额外音频, 必须直接使用自带 BGM, 不得退回程序化合成
5. 按需落覆盖件:
   - `theme.py`: 从 `preset-skeleton/theme.py` 改色板与字号, 保留全部锚点行
   - `scene_module.py`: 从 `templates/scene_module.py` 派生, 保留锚点行与 `SCENES`
   - `prompts/*.md`: 只覆盖需要改的确认单; 文案表要保证 `timing.py` 仍能按第二列读屏文字
   - 其他数据文档与 `scripts/`: 随包带进工程
6. 更新预设清单与路由: 跑 `presets.py --list` 确认出现, 需要时更新通用 `SKILL.md` 与 `references/routes.md` 中预设分流的示例
7. 跑验收: 见第五节

## 四, 锚点与覆盖件硬约束

`new_project.py --preset <id>` 会改写预设版配置里的常量, 下列行必须原样存在:

| 文件 | 锚点行 | 说明 |
|:---:|:---|:---|
| `theme.py` 与 `scene_module.py` | `BPM = ...` | 配乐与拍表 |
| 同上 | `DUR = ...` | 片长秒数 |
| 同上 | `FPS = ...` | 帧率 |
| 同上 | `FRAME_PREFIX = ...` | 帧目录前缀 |
| 同上 | `W, H = ...` | 画幅 |
| 同上 | `SEG = [k * BAR for k in (...)]` | 切点栅格写法固定, 数值由起工程脚本重写 |
| 同上 | `SEG_OF_DEMO = ...` | 无 plan.json 时的段落表 |
| 同上 | `SCREEN_COUNT = ...` | 各幕屏数兜底 |
| `scene_module.py` | `SCENES = [...]` | 只使用 `s_title` 与 `s_chart` 两个函数名, 由脚本按段数截取 |

其他约束:

- `triggers` 用英文逗号或中文逗号分隔, 至少一个; 触发词要具体, 避免 "视频", "制作" 这类泛词
- 预设 `prompts/` 只能放 `brief.md`, `requirements.md`, `coverage.md`, `style-and-score.md`, `screen-script.md`, `storyboard.md`; 其他文件放预设根目录
- 预设 `scripts/*.py` 文件名不得与 `agent-video-driver/scripts/` 下任何通用脚本同名; 需要复用通用脚本时在预设文档里写命令, 不复制通用脚本
- `preset.md` 的 `aspect` 只接受 `16:9`, `9:16`, `1:1`; `fps`, `bpm`, `dur` 必须为正数; `bgm` 必须指向预设目录内存在的音频文件, 有 `bgm/` 音频时必须声明
- 预设不豁免任何通用验收底线: 响度, 真峰, 段落落小节线, 静态段不超 2 秒, 字形体检等一律照旧

## 五, 验收清单

在 `agent-video-driver/` 目录下逐条跑, 全部通过才算接入完成:

```
python scripts/presets.py --check
python scripts/presets.py --list
python scripts/presets.py --show <id>
python scripts/new_project.py ..\temp\smoke-<id> --preset <id>
cd ..\temp\smoke-<id>
python scene_module.py segments
python scene_module.py at 0:3.5
python scene_module.py at 1:1.5
```

- `--check` 输出 `[PASS] <id>` 且退出码为 0; `--list` 里默认值, 画幅与触发词正确
- 冒烟工程里 `PRESET.md`, `genre.md`, 预设覆盖件与 `audio.md` 等随包文档齐全; `theme.py` 写入了预设的 BPM 与画幅; 预设声明 `bgm` 时 `audio/bgm/<文件名>` 已自动复制且与模板源文件逐字节一致
- `segments` 段数与 `SCENES` 个数一致; `at` 渲染不报错, 画面留白, 标题不越界, 文字不压字
- 有 `prompts/screen-script.md` 时, 用它当 `script.md` 跑一次 `timing.py script.md --bpm <BPM> --bars <小节数>` 确认能排出 `temp/plan.json`
- 预设带 BGM 时, 跑一次 `beats.py` 实测拍表与 `check_audio.py` 体检, 确认 `audio/bgm/` 副本被实际用进 `audio/score.wav`; 无 BGM 时才跑 `music.py` 配方与体检
- 冒烟目录验证完移入 `temp/.trash/`, 不留在仓库根

## 六, 反模式

- 在通用 `references/` 或 `scripts/` 里写 `if preset == "<id>"` 的分支: 预设耦合进通用层, 新增第二个预设时必然失控
- 复制一份通用引擎脚本进预设 `scripts/` 再改: 通用升级后两份分叉, 应在通用层加可选参数或直接写预设专属新脚本
- 只写 `preset.md` 不写 `genre.md`: `presets.py --check` 直接失败, 而且接管任务时没有方法论可读
- 在 `preset.md` 里宣称未实现的能力 (如"自动生成真实地图", "自动合成任意 BGM"): 交付时会变成静默降级, 这类能力只能写进能力边界并给替代路线
- 预设目录已有 `bgm/` 音频却不声明 `bgm` 字段, 或接管任务时放着自己的 BGM 不用却去跑 `music.py`/`orchestra.py`: 这是违反预设 BGM 硬规则的静默降级
- 把版权音频, 受保护图片或他人品牌素材打包进预设目录: 一律不要; 用户明确提供且要求随模板使用的音频按用户授权处理, 只写现有素材
- 让预设默认值替用户拍板: 预设默认只是确认单里标注来源的一条推荐路径, 仍要逐项确认

## 七, 更新既有预设或通用方法论的边界

- 只改某一种体裁: 只动 `templates/<id>/`, 改完重跑第五节验收
- 改所有体裁都受益的引擎或纪律: 动通用层, 同时在受影响预设目录里核对 `theme.py`, `scene_module.py` 的锚点未被破坏, 并对全部预设跑一次 `presets.py --check` 与冒烟起工程
- 通用层新增可覆盖的确认单或模板槽位时, 同步更新 `references/presets.md` 与本文件的锚点表