---
name: agent-video-driver
description: 用脚本化工具链从零驱动一条可交付的音视频成片, 不需要任何视频生成模型. 通用层覆盖结构化提示词脚手架, 内容核查与文案编排, 分镜设计, 逐拍卡点, 程序化画面渲染, 模板自带 BGM 剪接或程序化配乐合成, FFmpeg 编码封装, 以及在无视觉能力下用字符图与客观指标完成验收. 具体视频体裁与风格由 templates/<预设名>/ 下的预设包提供, 通用层不绑定任何预设.
whenToUse: 用户要求制作视频/短片/宣传片/讲解片/动态演示, 或要求把某个主题做成带配乐的音视频产物时
metadata:
  author: JularDepick
  version: 0.3.0
  verified-on: windows / Python 3.13 / Pillow 12 / NumPy 2 / FFmpeg 7
---

# Agent-Video-Driver

不依赖素材库与剪辑软件: 画面与音乐由代码算出, FFmpeg 封装成片. 接任务先按 `references/routes.md` 判断适用性 (适用: 逐帧代码画面, 零素材, 可复现可量化; 不适用: 写实影像, 素材剪辑, 配音).

## 零, 通用层与预设层

- **通用层** (本文件, `references/`, `scripts/`, `templates/` 顶层): 只定方法, 纪律, 引擎与验收底线, 不绑定体裁, 风格, 配色或 BGM
- **预设层** (`templates/<预设名>/`, 含 `preset.md` 与 `genre.md`): 体裁模板包, 可带默认值, 确认单覆盖件, 骨架, 预设脚本, 自带 BGM (`bgm` 字段 / `bgm/` 目录) 与声音配方; 由 `presets.py` 动态发现
- **预设自带 BGM 硬规则**: 命中预设且预设声明 `bgm` 时, 使用该预设**必须直接使用模板自带音频**作为默认全片配乐; 用户未明确要求额外/替换音频时, 不得改用 `music.py`, `orchestra.py` 等程序化合成, 不得改成静默, 不得自行写配乐. 起工程时 `new_project.py` 自动把该音频复制到工程 `audio/bgm/`; 需要剪辑时用 `beats.py` + `cut_music.py` 从该文件派生, 并在 `credits.md` 记明来源
- 接手先 `presets.py --list`; 命中触发词读其 `preset.md`, `genre.md` 与 `audio.md`, 默认值只作推荐并走确认单, 但预设自带 BGM 不降级为可选; 未命中按通用流程. 预设不得覆盖内容底线与验收底线. 契约见 `references/presets.md`, 新增见仓库 `docs/how2new.template.md`
- 起工程 `new_project.py <目录> --preset <id>`; 不带则落通用骨架

## 一, 两道确认门 (都不可跳过)

### 门一, 启动确认门

先报告代价并取得明确同意, 再开始渲染:

| 代价 | 典型量级 |
|:---:|:---:|
| Token | 30s 片约 5 到 10 万 output token, 90s 以上更高 |
| 中间帧 | 30s@30fps 约 900 张 PNG, 1080p 约 200MB; 90s 以上约 3000 张 |
| 耗时 | 轻负载 (每帧 20 到 40 绘制调用) 约 0.08 到 0.12 秒每帧; 重负载可到 1 秒量级 |
| 机器与会话 | 渲染与合成吃满 CPU; 一个会话只做一条片 |

报价前实测 `scene_module.py at <段>:<拍>`; 负载档可差数量级 (`performance.md`).

确认分三张单在需要答案时问 (模板在 `templates/`):

| 单 | 时机 | 问什么 |
|:---:|:---:|:---:|
| 立项单 `requirements.md` | 阶段 0 前, 与代价同次 | 主题, 受众, 看完记住什么, 必现与必不现的词, 自备素材, 时长档位, 画幅, 帧率, 是否分批, 作者署名, 交付文件命名, 输出目录, 交付形态, 交付语言, 附加交付物, 品牌三问, **第 17 项能力缺口声明 (必填)** |
| 覆盖度与结构单 `coverage.md` | 阶段 2 末 | 带出处的知识节点, 两三个覆盖方案, 重点与配比, 时长修正 |
| 风格与配乐单 `style-and-score.md` | 阶段 3 | 三张候选风格样图加推荐, 配乐试听, 配色方向, BPM, 确认模式 |

- 每项给 2 到 4 条具名路径加推荐; 全按推荐须在当次汇报列出实取值; 预设默认标来源
- 第 17 项对照 `references/limits.md` (能做/勉强/做不了); 落做不了写进表并给三条出路 (改需求/改分工/换路线); 用户坚持时记入分镜表验收记录
- 客观判据 (PSNR, 响度, 真峰, 色彩标签, 音画等长, 小节线, 静态段≤2s) 不进确认单
- 交付形态必问: 无旁白/有旁白 (用户自备人声)/竖屏/无声循环/多语言, 见 `references/routes.md`; 时长按内容量再校, 撑不起给三条路 (精简文案/缩音乐/剪音乐); 配色用户主权; 风格配乐候选须出样图与试听文件
- 确认模式: 逐步/一次/放手一条龙, 三档的停与放行判据如下:
  - 逐步: 每个交互节点汇报后等用户放行, 未放行不进下一阶段; 样片与分镜表都要拿到回执才继续
  - 一次: 立项单与风格配乐单确认后各节点自动推进, 仅撞上约束 (能力边界, 合规红线, 资源限额) 才回退请示; 门二的两次确认不省略
  - 放手一条龙: 除门一启动确认与门二合成确认外不停顿, 交付前集中验收
- 任何模式先出开头 10 秒带音轨样片; 未确认立项单只做探测与分镜草案
- 品牌片加问品牌色来源 (实测), 标志素材, 必现与必不现词

**交互纪律**: 先交付再提问; 静帧只管配色版面, 节奏与音画用带音轨样片; 重活前后报实测; 改需求先报价: 单屏文案→重渲重排 `script.md`; 幕序或增删→`plan.json`, 切点, 配乐, 全帧; 配色或风格→全帧与样图; 时长或 BPM→拍表, 配乐, 排程, 全帧; 分辨率或帧率→全帧重渲, 重做编码与 PSNR.

### 门二, 合成确认门

全量渲染与最终合成前各自再确认: 先 `python scripts/resources.py --for render|encode --frames N` 报核数, 负载, 内存, 磁盘与限额; 同意后按限额跑. 脚本内建: 不带 `-ConfirmAssembly`/`--yes` 只打印退出 3; `-ProbeOnly`/`--probe-only` 只探测; 资源不足退出 4, `-Force`/`--force` 才强行. 退出码见 `video_conf.py` (0 成功, 2 用法, 3 待确认, 4 应拦截, 5 真峰, 6 帧完整性, 7 状态不一致, 8 编码/混音失败, 9 流信息不合格, 10 响度不在验收区间, 11 PSNR 低于下限, 130 中断). 长片用 `assemble_core.py` 分批续跑, `--redo N` 重编, `assemble_progress.py` 只读进度.

**交互节点** (先交付再问): 1 代价与立项; 2 覆盖方案; 3 风格样图; 4 配乐试听; 5 分镜故事板; 6 开头 10 秒样片; 7 全量渲染前; 8 最终合成前; 9 交付验收. 阶段 6 逐屏终检是 Agent 自查.

**任务路由**: 新片未点名风格→全流程 0 到 8 且阶段 3 取三候选; 点名风格或参考片→全流程, 跳过取候选; 改已有片→按连带代价只重做受影响阶段; 单场或单效果→`scene_module.py at/stills` 验证后并回.

## 二, 九阶段流程 (0 到 8)

```
0 探测环境 -> 1 简报与提示词 -> 2 内容与文案 -> 3 风格与分镜 -> 4 配乐先行
  -> 5 分段渲染 -> 6 逐屏终检 -> 7 编码封装 -> 8 客观验收
```

每阶段落一个可检查产物; 阶段 1 到 3 提示词按 `references/prompt-scaffolding.md` 七模块; 阶段 5 与 7 各走一次门二. 细节见 `references/workflow.md`.

## 三, 目录与文件

```
<工作目录>/
├── theme.py       # 唯一配置源: 身份, 时间网格, 画幅, 色板, 字体, 幕表
├── prompts/       # brief.md, 阶段提示词, 三张确认单
├── script.md      # 屏文案表 (timing.py 输入); storyboard.md 分镜表与确认门
├── STYLE.md       # 风格牌面; credits.md 素材署名与许可
├── temp/          # 帧序列, plan.json, 包络, 试渲染, 校验图 (交付前清帧)
├── audio/         # bgm/ (预设自带 BGM), score*.wav, sfx*.wav
└── <产物目录>/     # 交付文件
```

- 技能包目录 `agent-video-driver/` (SKILL.md, references/, scripts/, templates/); 目录与预设名统一 kebab-case, 新增预设骨架在 `templates/preset-skeleton/`
- 中间帧只落 `temp/`; 相对路径优先; 一视频一命名前缀; 规范见 `references/conventions.md`

## 四, 风格候选与配乐试听

未点名风格或改已有片时才取候选: `style_lottery.py --pick 3` (可加 `--seed N`, `--tone light`, `--write <目录>`). 三张候选各出同内容样图加一句绑题材的推荐, 用户挑定; 牌堆 31 张分详细/指导/总览三档, 至少留一张轻的. 挑定后 `--style <id> --write <目录>` 落 `STYLE.md`; `--list` 看全牌, `--check` 校验一致; 选法见 `references/styles.md`.

配乐优先使用当前预设自带 BGM: 预设声明 `bgm` 时直接以工程 `audio/bgm/` 下的模板音频为默认配乐, 用户未明确要求额外音频时不做出路线选择或替换, 见 `presets.md` 的 BGM 硬规则. 预设未带 BGM 时, 两套引擎才不设全局默认, 由试听决定: `orchestra.py` (管弦乐) 与 `music.py` (键盘电子), 阶段 3 各出 8 秒试听由用户选; 都支持逐小节意图表 (`--arrange`/`--arrange-file`/`--arrange-fill`), 一行一意图 (blank, intro, bed, drive, full, break, fall, rise, out, tail). 禁止全片一套配置, 高频占比过半, 声墙盖拍点. 拟音优先自产 (`sfx.py`), 转场不用噪声 whoosh, 约半数切点留空, 全片至少两处静默. 锚点先用 `audio_env.py` 实测再钉. 细节见 `references/audio-engine.md`.

## 五, 脚本与模板 (用法见各脚本 `--help` 与 references)

- 工程与排程: `new_project.py` (预设/画幅/宽高/BPM/时长/帧率/风格参数), `presets.py` (列举/查看/校验), `timing.py` (小节/锚点), `resources.py`, `fonts.py`, `tokens.py`, `render_parallel.py` (按帧区间开子进程并行渲染)
- 风格牌堆: `styles.py` (牌面数据), `style_lottery.py` (候选抽签, 指定牌面与两表一致性校验)
- 画面: `canvas.py` (文字/形状/缓动/发光, 图片 `image`/`image_panel`, `curve`, `mix`), `img_np.py`, `three.py`, `print_kit.py`
- 声音: `dsp.py`, `orchestra.py`, `music.py`, `sfx.py`, `beats.py`, `loops.py`, `cut_music.py`, `audio_env.py`, `check_audio.py`
- 验收: `check_env.py`, `check_text.py`, `check_layout.py`, `check_ink.py`, `check_redaction.py`, `qa.py`, `brightness.py`, `psnr_check.py`, `preview.py`, `gif_preview.py`, `perf_probe.py`
- 编码与常量: `assemble.ps1`, `assemble_core.py`, `assemble_progress.py`, `bench_encode.py`; `video_conf.py` (命名, 阈值, 退出码, 编码参数与验收门槛唯一来源), `font_paths.py`
- 模板: `templates/` 顶层通用模板为 `theme.py`, `scene_module.py` 与 7 份流程 md (简报/阶段提示词/三张确认单/屏文案/分镜表); 预设见 `references/presets.md`. 默认 Python + Pillow 路线, 浏览器路线在受限沙箱不可用, 不影响流程 (`pitfalls.md`)

## 六, 内容底线 (四条不可协商)

1. **事实有出处**: 年份, 人名, 数字, 引语都能追到可靠来源并记链接; 估算标注, 二手说法写清来源
2. **素材可用**: 外部图, 字体, 音效, 配乐逐项核许可并写 `credits.md`; 未采用候选也列出写原因
3. **不画真人脸**: 不用 AI 生成真人脸; AI 生成画面按平台标注
4. **画面只依赖时间**: 随机性定种子, 同一帧每次渲出来逐字节一致

细则与发布前清单见 `references/content-and-rights.md`.

## 七, 工程铁律 (短表, 完整坑表见 `references/pitfalls.md`)

1. 先配乐后画面, 画面切点=配乐切点
2. 入场动画以拍写死, 不用秒数近似
3. 单位坐标与像素坐标显式分开
4. 段落调度用区间映射, 打印起止帧核对
5. 帧序列只写 `temp/`, 交付前清干净
6. 并行渲染各进程各写各的, 不用共享队列
7. 混音频段: 高频占比过半刺耳, 低频过半浑浊
8. 总线压缩时间常数不短于 0.3 秒
9. 时长不小于小节且每小节都出现的声部会成声墙
10. 上屏文本过三层编码关与字形审计, 缺字形改写法或换字体
11. 编码后量 PSNR, 不低于 45dB
12. 无视觉能力时用字符图逐帧核对加客观指标
13. 一个会话只做一条片
14. 全量渲染与最终合成前先探测资源并按限额, 各自再确认
15. 字号由目标宽度反解, 字距按字号倍数给
16. 按字高对齐用 `cap_metrics` 工具组
17. 缓动返回值只作一种用途, 不当"动画播完"的门
18. 上屏数字与代码实际值对账
19. 音轨 AAC 384k, 真峰从成片解码回来量
20. 分批只切视频流, 音频整条处理; 用 `-start_number` 加 `-frames:v`, 不用 `-vf select`
21. 渲染中冻结场景源码; 要改先停进程, 改完重渲受影响区间并 `--redo`, 重测 PSNR 与响度
22. 源帧改过必重编受影响批 (`--redo`), 先 `scene_module.py screen N` 反查
23. 换编码路线: 先 PSNR 定底线, 再拆解码/滤镜/编码开销, 最后动 preset 或编码器; NVENC 须重测 PSNR
24. 转场不用噪声 whoosh, 用和弦 swell/钟声 bloom/滑音 glide/琶音 harp, 约半数切点留空, 全片至少两处静默
25. 同屏文字墨迹区间不得相交; 中文墨迹约 1.0 倍字号, 拉丁 H 约 0.72 倍; 相邻中文块至少留 `0.15 x 前块字号`; 编码前跑 `check_layout.py`
26. 帧数齐不等于帧可用: 编码前按字节体检帧目录, 编码后按 `nb_read_frames` 核对, 两道都过才混音
27. 编码显式写 bt709 四参数 (colorspace, color_primaries, color_trc, color_range tv), 滤镜链用 `setparams` 打标, 交付前回读, 不合格退出 9
28. 音画等长: 成片分离读两条流 duration, 容差一帧
29. 相邻帧差分查不出静态叠加缺陷: 每幕抽帧与纯背景相减, 最上元素之上须干净
30. 每条自检首次用要造违反项做负向对照, 确认能报错
31. 文字框里真有字: 已声明文字框墨迹占比不低于 2%
32. 优化前后 A/B 逐像素比, 最大差不超过 1 色阶
33. 用户说去掉某物时先列职责再动手; 与底部字幕一字不差是重复绘制 bug; 删版式元素须写进交付说明

## 八, 验收标准 (交付前全绿, 方法与实测口径见 `references/verification.md`)

| 项 | 判据 |
|:---:|:---|
| 字形与版面 | 无缺字形 (`check_text.py`); 同函数文本墨迹框不相交, 不越安全边距, 未解析项已核对; 文字框墨迹占比≥2% (`check_ink.py`) |
| 构图与亮度 | 每段 2 帧字符图, 每屏 1 帧总览 (`preview.py` + `qa.py`); 无空场与偏暗屏 (p95 与 p99 达标其一即不算偏暗, 两档都低于 120 才判偏暗), 相邻屏 MAE≥1.0, 无 BLANK 与 FLAT |
| 静态叠加 | 与纯背景差分只在内容区与字幕条内 (`qa.py --bg`) |
| 自检与确定性 | 每条检查做过负向对照; 同帧渲两次逐字节一致 (`perf_probe.py --hash`) |
| 帧与时长 | 编码前无 0 字节帧; 编码后 `nb_read_frames` 等于计划帧数 (差≤1); 时长精确到帧; 差分峰落小节线正负 1 帧 (`qa.py --anchor`) |
| 画质 | 与源帧 PSNR>45dB (`psnr_check.py`); 编码路线质检低于下限退出 11 |
| 声音 | 集成响度 -16 到 -14 LUFS, 真峰≤-1.0 dBTP; 响度出界退出 10, 真峰超限退出 5 |
| 封装 | 三色彩标签 bt709 且 range tv; 音画 duration 差≤1 帧, 不合格退出 9; `ffmpeg -v error -i <成片> -f null -` 退出 0 无输出; 首帧非全黑 |
| 体积与内容 | 1080p 每 30s≤15MB (CRF 18 到 20); 上屏文字均有出处 |

## 九, 署名策略

视频产物默认不加作者信息, 由门一问一次; 要求时只放片尾卡并给出可替换常量位置. 作者 JularDepick, 版本见 frontmatter metadata.

## 十, 参考文档索引 (按序读, 均在 `references/` 下)

`1 routes.md` 路由分流; `2 limits.md` 能力边界 (门一必查); `3 workflow.md` 九阶段; `4 prompt-scaffolding.md` 提示词七模块; `5 narrative.md` 开场与节奏; `6 direction.md` 导演与镜头; `7 content-and-rights.md` 来源与许可; `8 styles.md` 风格牌; `9 beat-sync.md` 三层对齐; `10 transitions.md` 转场; `11 audio-engine.md` 配乐与拟音; `12 visual-engine.md` 画面 API; `13 performance.md` 性能; `14 three-d.md` 3D; `15 print-engine.md` 印刷; `16 text-and-encoding.md` 文本编码; `17 verification.md` 验收; `18 desensitization.md` 去敏; `19 pitfalls.md` 坑表; `20 conventions.md` 规范; `21 presets.md` 预设契约. 文件名不带序号, 排序只由本表承担; 新增文档插行, 新增脚本或骨架同步更新第五节与 `limits.md`.
