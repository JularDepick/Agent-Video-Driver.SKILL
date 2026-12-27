<div align="center">

# Agent-Video-Driver.SKILL

[![Version](https://img.shields.io/badge/Version-0.3.0-green)](https://github.com/JularDepick/Agent-Video-Driver.SKILL/tree/v0.3.0)
[![Copyright](https://img.shields.io/badge/Copyright-JularDepick-0066AA)](./COPYRIGHT)
[![License](https://img.shields.io/badge/License-Apache--2.0-yellow)](./LICENSE)

[English](./README_en-US.md) |
[简体中文](./README.md)

</div>

---

## 这是什么?

一个 Agent SKILL, 让你的 Agent 用脚本化的工具链自主生成视频, 不需要任何视频生成模型.

它不依赖素材库, 也不依赖剪辑软件: 画面由代码逐帧算出来, 配乐由代码合成出来, 最后用 FFmpeg 编码封装. 观感走的是动效设计, 因此每一帧都可复现, 每一处卡点都可验证.

覆盖通用内容场景: 科普讲解片, 产品宣传片, 数据动画, 片头片尾, 年度回顾.

核心产物是 [`agent-video-driver`](./agent-video-driver), 一份可直接装进技能目录的 SKILL bundle.

## 能做什么

| 能力 | 说明 |
|:---:|:---|
| 结构化提示词脚手架 | 一份全片共用的简报, 加上每阶段七模块提示词 (role / context / task / specs / style / avoid / check), 子代理只拿简报与当阶段提示词, 上下文干净 |
| 内容与合规底线 | 事实有出处且追不到就删, 素材许可逐项核实并写进署名文件, 不画真人脸并标注 AI 生成内容, 画面只依赖时间且定种子; 品牌色必须实测, 画面上的数字要与代码实际值对账; 含个人信息的素材走三层去敏并自动推导禁用词反查 |
| 文案与节奏 | 开场语法, 单屏字数与阅读速度的量化模型, 字/秒诊断区间 (低于 4 太空, 高于 16 读不完), 信息密度守恒 (单屏信息量不超过 9, 拆屏前后 N x I x D 相等), 三幕占比与保留率台阶, 叙事线索, 关键句落在音乐能量变化的那一小节 |
| 逐拍卡点 | 结构层, 事件层, 音效层三层对齐; 段内四拍职责; 全片运动峰值与锚点前后帧两种验证手段互补 |
| 画面引擎 | 超采样画布抗锯齿, 缓动与节拍原语, 字号反解与字高对齐, 字距与逐字错帧, 落位压印, 发光与加性光晕, 界面感强的抽象图形与卡片组件 (不是网页或 DOM 渲染; 容器与贴图框的越界没有自动检查, 要自己核), 外部图片 (贴产品照, Logo 与界面截图, 带圆角与软投影), 分层绘制 (整层画完再按不透明度与混合模式合回), 曲线按拍逐段生长, 颜色混合; 转场手法目录覆盖硬切到遮盖揭示与出入画 (遮罩揭示一类没有自动检查) |
| 立体与印刷 | 纯 Python 3D 点云渲染与隐藏线刻版; 印刷与 riso 路线的纸底, 网点, 分色, 乘法叠印与套印偏移 |
| 性能口径 | 单帧成本探针把一帧按 Pillow 矢量与文字, numpy 后期, 3D 点云, PNG 落盘四段拆开计时, 给绝对毫秒与占比, 并附算子对照表; 报价前按自己实测的复杂度折算, 不直接引用标称值, 该优化与不该优化的判据也成文 |
| 能力边界 | 有一份按画面, 声音, 数据, 语言, 交付五个维度分"能做 / 勉强 / 做不了"三栏的边界页; 立项单第 17 项必填能力缺口声明, 拿它当对照表逐条核用户提的每一条交付特征, 落在"做不了"栏的一律写进表里让用户选处理方式, 不许照文档指引静默降级成交付物 |
| 风格牌堆 | 31 张可直接落地的风格牌 (含逐帧手绘, 等轴2.5D, 扁平矢量, 线条动画, 3D渲染, 形变动画, 贴纸风科普, 赛博朋克HUD, 弥散渐变玻璃拟态, 几何构成包豪斯, 复古Synthwave, 像素风, 液态流动, 综艺花字等商用流行风格), 缺省取三张差别看得见的候选交给用户挑 (可复现, 可排除上一条, 单张抽签只在用户说"你定就行"时兜底), 取候选落成项目里的 `STYLE_candidates.md`, 用户挑定后用 `--style <id> --write .` 再落成 `STYLE.md`; 改牌堆数据后跑一次 `style_lottery.py --check` 校验两张表一致 |
| 配乐引擎 | 管弦乐与电子两套音色库, 编排按小节意图表逐小节给意图 (留白, 推进, 全奏, break, 回落, 收束), 暖调母带链含过采样真峰压制; 低内存机器可降采样合成或分段写盘拼接 |
| 声音设计与拟音 | 三层声音在分镜阶段就定成声音设计表 (环境层, 拟音层, 配乐状态); 拟音由代码自产 (swell, bloom, glide, harp, thump, paper, ding, noise_bed 等 14 种音色, 带峰值表), 用户素材可逐条替换; 脚本自查稀疏度, 噪声 whoosh 次数与最长留白; 转场不用噪声 whoosh, 约一半切点留空 |
| 音频回画面 | 逐帧 RMS 包络, 平滑包络, 四段频段占比与逐小节曲线按帧索引导出, 场景模块取用后元素能跟着音乐实际强弱起伏; 帧率不一致直接报错; 同一条曲线给出建议钉关键句的小节号, 锚点先测后钉 |
| 用户自备音乐 | 反推拍表, 找无接缝小节, 按小节剪接且接缝落在精确的小节线上, 剪完复测拍表 |
| 无视觉验收 | 字符图构图核对 (亮场用墨迹模式, 细线稿用梯度模式), 前后帧对比, 编码前逐屏终检表 (带幕号, p95 与 p99 双档判偏暗, 唯一色数与饱和度, 自动判空白帧与平板帧), 屏号到幕号到场景函数的反查, 计划抽帧总览, GIF 运动预览, 亮度多张输入与 markdown 落表, 字形体检 (可读计划与场景源码), 版面静态体检 (按真实墨迹查相交并查越界; 只抽文字不抽容器, 卡片溢出要另核), 文字墨迹覆盖率查"框里有没有字", 与纯背景差分查每帧都存在的静态叠加缺陷, 去敏反查, 独立 PSNR 复测, 从成片解码回来量真峰 |
| 编码封装 | 帧序列编码, 混音, 响度归一, 真峰验收, 流信息与画质质检; 编码显式写 bt709 色彩标签与固定 GOP, 交付前回读色彩标签与音画等长, 不合格直接拒绝出片; 两条编码路线的退出码语义完全一致 (0 成功 / 2 用法错误 / 3 等二次确认 / 4 应拦截 / 5 真峰不合格 / 6 帧完整性不合格 / 7 状态文件不一致 / 8 编码或混音失败 / 9 成片流信息不合格 / 10 响度不合格 / 11 PSNR 不合格 / 130 中断), 可直接写进自动化判断, 完整定义见 `agent-video-driver/scripts/video_conf.py` 的 `EXIT_MEANING`; 两道帧完整性硬闸 (编码前按字节体检帧目录, 编码后核对实际解码帧数), 拦的是帧数齐但内容没写完的坏帧; 长片走分批路线: 断点续跑, `--redo` 只重编指定批次, 配套只读进度前端轮询状态文件, 帧空洞与批次自检在进门前拦截; 可选硬件编码器, 并附编码路线对比工具 (先分离解码与滤镜与编码三段开销) |
| 流程安全门 | 确认单分三张分时问, 不再一次问完: 立项单 (主题, 受众, 看完记住什么, 必现与必不现的词, 自备素材, 时长档位, 画幅, 帧率, 是否分批, 作者署名, 交付文件命名, 输出目录, 交付形态, 交付语言, 附加交付物, 品牌三问, 能力缺口声明; 五种交付形态里"无声循环展示"目前要手工绕编码脚本的音轨开关), 覆盖度与结构单 (带出处的知识节点, 两到三个覆盖方案与结构骨架, 重点与配比, 时长修正), 风格与配乐单 (三张候选样图加推荐, 配乐试听, 配色, BPM, 确认模式); 每一项给 2 到 4 条具名路径加一条推荐, 不许静默套默认; 全量渲染与最终合成前各再确认一次; 重活先探测核数, 负载, 内存与磁盘, 按限额跑, 不按满核跑; 任何要用户拍板的节点都先交产物路径再提问 |
| 跨平台字体 | 中文字体与等宽字体跨平台探测: 环境变量目录, fc-list, 系统字体目录三级, 探测结果生成 `FONT_PATH` 片段; 并行渲染按帧区间开独立进程, 帧目录与总帧数以场景模块为准 |
| 画幅自适应 | 画面引擎支持 16:9 / 9:16 / 1:1 三档预设与自定义偶数宽高, 组件坐标由画幅短边派生, 竖屏与方屏不是简单裁切而是完整构图; 资源限额按画幅面积折算 |
| 工程脚手架 | 一条命令起工程: 建目录, 把脚本复制成工程内的自包含副本, 生成骨架 (简报, 阶段提示词, 三张确认单, 屏文案表, 分镜表, 署名文件) 并写好工程根的 `theme.py` (身份, 时间网格, 画幅, 色板, 字体, 幕表都在这一处, 场景模块优先从它取值, 删掉它也能回退); `--aspect` 定画幅, 随 `--bpm --dur --fps` 一起写进 theme.py |

## 工作流程

```
0 探测环境 -> 1 简报与提示词 -> 2 内容与文案 -> 3 风格与分镜
  -> 4 配乐先行 -> 5 分段渲染 -> 6 逐屏终检 -> 7 编码封装 -> 8 客观验收
```

每个阶段都落一个可检查的产物再往下走. 前三个阶段与用户往返, 确认模式可选逐步确认, 一次确认或放手一条龙 (每条岔口选了什么要留痕; 三档下开头 10 秒样片这一节点都不省略).

不可省略的交付节点: 覆盖度与结构先让用户挑一个方案; 风格取三张差别看得见的候选各出一张同内容的样图, 附绑题材的推荐, 由用户挑定; 配色由用户拍板 (给三到五个色相方向挑, 或直接给主色与底色, 必须落到明确色值); 配乐出两到三段 8 秒试听选音色取向; 三项齐了才写分镜, 分镜故事板默认给看 (阶段 3 用真实绘制代码渲 6 到 9 个关键镜头拼成一张板, 连同最没把握的地方一起交回执); 全量渲染前再出开头约 10 秒的带音轨连续样片, 交出文件路径等回执; 全量渲染与最终合成这两步各自再过一次确认门, 交资源探测报告与限额建议等同意. 每个节点都是先交产物再提问, 静态帧判断不了节奏与转场.

## 快速开始

在一个空目录里打开你的 Agent, 说:

```
用 agent-video-driver 技能把 <你的主题> 做成一条 <时长> 的视频
```

Agent 会先报告代价 (token 消耗, 中间帧数量, 渲染耗时, 机器占用, 会话独占) 并取得同意, 再开始探测环境与写分镜.
到全量渲染与最终合成这两步, 它会各自再确认一次, 并把资源探测结果与打算采用的限额一起给你看.

想手动跑通一遍, 在技能目录内依次执行:

```
python scripts/new_project.py ../my-video --bpm 100 --dur 108 --prefix proj
cd ../my-video
python scripts/style_lottery.py --pick 3 --write .
python scripts/check_env.py
python scripts/timing.py script.md --bpm 100 --bars 45
python scripts/orchestra.py 108 100 score.wav "7.2,16.8,26.4,36,50.4,64.8,79.2,91.2,103.2"
python scene_module.py probe
python scene_module.py plan
python scripts/resources.py --for render --frames 3240
python scene_module.py render 0 810
python scripts/resources.py --for encode --frames 3240 --out-dir out
powershell -ExecutionPolicy Bypass -File scripts\assemble.ps1 -Frames temp\frames_proj -Audio audio\score.wav -Out out\成片.mp4 -ProbeOnly
powershell -ExecutionPolicy Bypass -File scripts\assemble.ps1 -Frames temp\frames_proj -Audio audio\score.wav -Out out\成片.mp4 -ConfirmAssembly
python scripts/qa.py out/成片.mp4 --plan temp/plan.json
```

`new_project.py` 会把脚本复制成工程内的自包含副本, 并生成八份骨架 (简报, 阶段提示词, 三张确认单, 屏文案表, 分镜表, 署名文件) 与工程根的 `theme.py`, 之后在工程目录里跑即可; 候选风格清单不随起工程生成, 由阶段 3 的 `style_lottery.py --write` 按技能侧流程落盘; 手工起工程时, `script.md` 的模板是 `templates/screen-script.md` (模板名与产物名不同), `scene_module.py` 照 `templates/scene_module.py` 复制, 三张确认单从 `templates/` 复制到 `prompts/`.
只装了 Windows PowerShell 5.1 的机器不要写 `pwsh` (根本不存在), 并且务必带 `-ExecutionPolicy Bypass`, 否则默认执行策略会拦下未签名脚本; 换成 `pwsh` 时同样保留 `-File` 形式.
长片把最后两条命令换成分批路线, 进度另开一个终端看:

```
python scripts/assemble_core.py --frames temp\frames_proj --audio audio\score.wav --out out\成片.mp4 --batches 8 --preset medium --yes
python scripts/assemble_progress.py --watch
```

## 需要什么

| 依赖 | 用途 | 缺失影响 |
|:---:|:---|:---|
| Python 3 | 全部脚本 | 无法运行 |
| numpy | 画面背景, 配乐合成, 验收指标 | 无法渲染与合成 |
| Pillow | 画面绘制与帧导出 | 无法渲染 |
| FFmpeg 与 FFprobe | 编码, 混音, 抽帧, 质检 | 无法出片 |
| 中文字体 | 上屏文字 | 中文变豆腐块 |
| zstandard | 可选, 仅 token 统计 | 失去片尾成本字幕 |

默认路线不需要浏览器, 不需要 Node.js, 不需要任何素材库. `python scripts/check_env.py` 会逐项报告当前环境能不能跑.

## 安装

把仓库根目录的 [`agent-video-driver`](./agent-video-driver) 目录拷进你的技能目录即可, 发现深度只有一层.

技能分两层: 通用流程不绑定任何体裁, `templates/<id>/` 是可选视频预设 (内置 `vke` 类 PPT 知识讲解与 `whatif` 假如xxxx 架空地图推演), 起工程时用 `--preset <id>` 接入; 新增预设见 `docs/how2new.template.md`.

也可以直接从 [Releases](https://github.com/JularDepick/Agent-Video-Driver.SKILL/releases) 下载 `Agent-Video-Driver.SKILL*.zip`, 解压出来的 `agent-video-driver/` 直接可用.

也可以把这一句交给任何编程 Agent:

```
从 https://github.com/JularDepick/Agent-Video-Driver.SKILL 安装 agent-video-driver 技能
```

## 音频分析工程

`audio-analyse-project/` 收录配套 BGM 分析资产, 随主仓库完整入库, 规范 BGM 只在对应视频预设的 `bgm/` 目录保存一份. 各音频分析工程的项目文档与用户说明见以下链接:

- VKE 音频分析工程: [项目文档 (Agent)](./audio-analyse-project/vke/AGENTS.project.md) | [说明 (人类用户)](./audio-analyse-project/vke/README.md)
- Whatif 音频分析工程: [项目文档 (Agent)](./audio-analyse-project/whatif/AGENTS.project.md) | [说明 (人类用户)](./audio-analyse-project/whatif/README.md)
- 新增音频分析工程规范: [how2new.audio-analyse-project.md](./audio-analyse-project/docs/how2new.audio-analyse-project.md)

## 目录结构

文件名称规范化前后的完整映射见 [filename-mapping.md](./docs/filename-mapping.md)。

仓库:

```
Agent-Video-Driver.SKILL/
├── .github/                    # GitHub Actions 工作流
├── site/                       # 项目站点, 说明见 site/README.md
├── agent-video-driver/         # 核心产物, 技能本体
├── audio-analyse-project/      # 音频分析工程合集, 见上方链接导读
├── docs/                       # 版本文档默认不创建 (v*-*.md 被 git 忽略); 现有 how2new.template.md (新增预设规范) 与 filename-mapping.md (文件名映射)
├── COPYRIGHT                   # 版权文件
├── LICENSE                     # 许可证文件
├── README.md                   # 中文 README
└── README_en-US.md             # 英文 README
```

技能本体:

```
agent-video-driver/
├── SKILL.md                    # 入口: 两道确认门与交互节点表, 九阶段流程, 内容底线, 三十三条工程铁律, 验收标准
├── references/                 # 按需读取的深度文档
├── scripts/                    # 可直接复用或复制的脚本
└── templates/                  # 通用骨架与预设层: 顶层是通用模板, <id>/ 是各视频预设, preset-skeleton/ 是新增预设的骨架
```

`SKILL.md` 第十节的参考文档索引给出推荐阅读顺序, 排序只由那张表承担, 文件名不带序号.

## 做不了什么

画面与声音都是代码算出来的, 这个决定同时封住了能力面的两端. 下面几类做不了, 下单前请先确认:

| 做不了 | 具体形态 |
|:---:|:---|
| 画一个像的东西 | 人物与角色表演, 实拍影像, 手绘笔触与水彩油画质感, 网页或 DOM 渲染, 真 3D 材质渲染, 粒子系统与流体模拟 |
| 照片混剪 | 能贴单张图片 (产品照, Logo, 界面截图), 但没有相册组织, 推移与照片间转场编排 |
| 任意曲风 | 配乐是管弦乐与键盘电子两族音色, 做不出摇滚, 爵士, 芯片音或世界音乐; 要任意曲风请自备音乐, 由本技能按小节剪接, 也能变速变调 |
| 喂数据文件 | 没有 CSV 或 JSON 读取入口, 图表数据要在场景模块里写死; 更没有实时数据联动 |
| 多语言到根上 | 阿拉伯文与天城文字体表没有候选, 不支持竖排; 中英混排没问题 |
| 交付可编辑工程 | 出的是一条成片, 不是 AE / PR / Figma 这类可编辑工程 |

另有三类能做到但要绕路: 无声循环展示 (编码脚本没有关音轨的开关), 硬字幕 (要手工加字幕流), 自定义字体 (要手工改工程根的 theme.py).

用外部图片时另有三处要人工补: 贴图框的越界与压字没有自动检查 (版面体检只抽文字, 不抽容器与贴图框), 贴进来的截图或照片上的文字不去敏反查查不到 (反查只扫文本文件), 贴图这一动作本身不留痕 (素材许可与署名要靠 credits.md 与分镜表记).

逐条对照表见技能内的 `references/limits.md`; 下单前 Agent 会把它当立项单第 17 项逐条核, 落在做不了栏的会先问你怎么办, 不会静默降级成交付物.

## 设计取舍

- **代码出片而不是生成式出片**: 画面与音乐都由代码算出来, 于是同一帧每次渲出来都一样, 卡点可以量化验证, 修改只需改参数. 代价是画面风格有边界, 不适合写实影像与真人出镜
- **配乐先行**: 先定音乐就锁死了时间轴, 画面切点跟着音乐切点走, 不需要后期对轨
- **风格取候选而不是替用户定**: 引擎能做的风格差别很大, 放任自流时它总做最响的那一支; 所以缺省取三张落在不同档位的候选, 各出一张同内容的样图加一条绑题材的推荐让用户挑, 而牌里一半以上是轻的; 单张抽签只在用户说"你定就行"时兜底
- **无视觉也要能验收**: 多数 Agent 看不到自己渲的图, 所以验收全部建立在可量化的替代手段上, 并由 Agent 明确告知用户"观感需要你过目"
- **不引入外部依赖**: 只用 Python 标准库加 numpy 加 Pillow 加 FFmpeg, 离线可用, 版本可控

## 版权信息

Copyright &copy; 2026 JularDepick

详见 [COPYRIGHT](./COPYRIGHT).

## 许可证

本仓库采用 [Apache-2.0 许可证](./LICENSE).

## 友情链接

- 开源本地优先的对话式 AI 多轨视频剪辑器: https://github.com/0xsline/OpenChatCut/
- 43 种影片风格的 Agent 导演技能库, 每种风格配一支纯代码短片, 含导演与技法两份方法论: https://github.com/lemomo-ai/lemo-opuscar/
- 两种视觉风格各一份的 Agent 视频技能: https://github.com/tuzhechen2005/opus-video-skills/
- Remotion 视频框架的最佳实践技能库: https://github.com/buainoai/remotion-skills/
- 纯代码生成动态图形成片的 Agent 技能: https://github.com/HRuiCcc/RuiC-motion-reel/
- 把一个主题做成科普讲解片的 Agent 技能: https://github.com/Win-Hao/knowledge-video/

## 迭代说明

本项目技能由 Agent 驱动迭代, 参考了 [友情链接](#友情链接) 各个仓库的工作流程和设计思路, 并在多轮实际生产中进行"实测-反馈-优化"迭代.
