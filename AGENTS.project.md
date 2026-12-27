# AGENTS 项目信息

> 本文件由 [AGENTS.md](./AGENTS.md) 第二部项目信息模板迁移而来, 各启用章节在此维护, 随主工程仓库完整入库, 不加入 git 忽略.
> 启用状态: 概述, 技术栈, 架构, 目录结构, 工作流程, 开发时配置文件, 设计细节, 版本号索引, 快捷命令, GitHub Actions 工作流; 辅助脚本章节未启用, 本文件不收录.

## 概述

Agent-Video-Driver.SKILL 是一个 Agent 技能仓库，核心产物是 `agent-video-driver` 这份 SKILL bundle，它赋予以 LLM 为核心的 Agent「用代码自主做出一条可交付的音视频成片」的能力。

- 技术路线: 画面由 Python + Pillow 逐帧计算，配乐由 Python + NumPy 合成，最后用 FFmpeg 编码封装。Agent 侧不依赖浏览器、Node.js 与任何素材库
- 技能内容: 结构化提示词脚手架、三张分时确认单 (立项单含交付形态与交付语言) 与交互节点总表、任务路由与交付形态分流、导演方法论、内容与合规底线 (含三层去敏、禁用词反查与宣称纪律)、文案与节奏经验 (含信息密度守恒与字/秒判读)、31 张风格牌堆与候选机制、逐拍卡点方法论、转场手法目录、画面引擎 (含 3D 点云与隐藏线刻版、印刷与 riso 原语、版面骨架与层级画序)、两套配乐引擎与逐小节意图编排、自产拟音与音频包络回画面、用户自备音乐的小节剪接、工程级配置源、单帧成本探针与持续负载口径、无视觉能力下的验收手段 (含版面静态体检、文字墨迹覆盖率、与纯背景差分、帧完整性与色彩标签音画等长两道成片硬闸)、阶段汇报范例、编码封装脚本
- 覆盖题材: 科普讲解片、产品宣传片、数据动画、片头片尾、年度回顾等通用内容场景
- 当前阶段: 初创阶段, 已发布 `v0.3.0`; 迭代依据为四轮输入 (第四轮是两轮全面性审计与随之而来的修复)
  - 首轮 (用户实测的四条痛点: 配乐先行策略效果、交互流程详细度、默认值过多、未参考同类仓库) 据此完成交互、风格、声音三层重构, 并按同类仓库参考分析补齐 31 张风格牌堆、3D 点云、印刷与 riso、转场手法目录、导演方法论、任务路由、阶段汇报范例、工程级配置源与音频包络回画面
  - 次轮 (两份 0.1.0 版本实测报告, 共 15 项) 完成阻断级两项与其余 13 项: `assemble.ps1` 的 PowerShell 5.1 参数拼接、帧完整性两道硬闸 (编码前字节体检加编码后 `nb_read_frames` 核对)、逐屏判据改 p95 与 p99 达标其一、新增 `scripts/check_layout.py` 版面碰撞检测、中文墨迹与字高带的口径澄清、顶杠高度反推公式、颗粒强度与体积的悬崖表、抽签种子落盘、`check_text.py` 的三层精度档、`qa.py` 的重渲预警与 MAE 自动判定、`perf_probe.py` 单帧成本探针与 `references/performance.md` 等
  - 第三轮 (融合同类仓库 `scripted-video-production` 的实践经验, 用户指定全量落地) 补齐六大类判据缺口: 内容与结构 (信息密度守恒、三幕占比与保留率台阶、宣称纪律)、版式与视觉 (三级字阶与最小字号、行宽行高、视觉权重、留白占比、发光三层、版面骨架与容器内对称)、运动 (十二条动画原则、大位移按距离缩放、lead/follower、禁周期晃动)、验收探测器 (负向对照纪律、与纯背景差分、文字墨迹覆盖率、空白与平板帧、越界与容器溢出、确定性哈希、色带)、过程纪律 (删除纪律、反馈五步分类法、样板先行与按批次验收、持续负载实测、优化 A/B 逐像素)、交付形态 (五种形态分流与附加交付物); 另修掉一个实质缺陷: 三条编码命令此前都没有显式写 bt709 色彩标签
  - 第四轮 (两轮全面性审计: 一轮查各维度选择面是否被收窄, 一轮查工作流对内容的披露是否完整) 修掉 12 处会让技能静默失效的缺陷并补三项能力: 两条编码路线的退出码语义统一 (此前帧完整性与编码失败各用了不同且互换的码), 成片色彩标签改为在滤镜链里给帧打标签 (此前只有色彩空间真正写入容器, 三标签闸恒定判不合格), 自建画字封装会让版面体检整体空转并返回全绿 (改为进未解析项), 字形体检参数拼错会静默假绿 (改为报用法错误), 画质与亮度检查判出不合格却无条件正常退出 (改为返回退出码 1), 逐屏终检表补上 p99 列并按两个分位数达标其一判偏暗; 新增引擎贴外部图片 (产品照, Logo, 界面截图), 三个此前只有文档没有实现的画面原语, 能力边界页 `references/limits.md` 与立项单第 17 项能力缺口声明; 版本号迭代到 `v0.3.0`
- 产物运行时的工作流程写在技能内 `agent-video-driver/references/workflow.md`，本文件不重复
- 当前结构: 技能本体已从 `skills/` 迁到仓库根 `agent-video-driver/`, 并拆成「通用层 + 预设层」两层; 预设层有 `templates/vke/` (Vibe 知识大赏, 类 PPT 知识讲解) 与 `templates/whatif/` (假如xxxx, 架空地图推演), 新增预设规范在 `docs/how2new.template.md`; 另有 `audio-analyse-project/` 音频分析工程合集, 收录 `vke` 与 `whatif` 两个音频分析工程, 通用工具在 `audio-analyse-project/scripts/`, 新增规范在 `audio-analyse-project/docs/how2new.audio-analyse-project.md`; 文件名称规范化映射见 `docs/filename-mapping.md`; 版本号仍为 `v0.3.0`, 未迭代
- 根目录 `AGENTS.template.md` 是协作守则的模板源文件 (合订本, 第二部模板默认关闭), 用于对照与同步上游模板到 `AGENTS.md`; 不参与技能运行, 不进入发布包

## 技术栈

| 层 | 技术 | 说明 |
|:---:|:---:|:---:|
| 画面 | Python + Pillow | 超采样画布逐帧绘制，SS 倍渲染后降采样得到抗锯齿 |
| 立体与印刷 | Python + NumPy + Pillow | 3D 点云投影、画家算法遮挡与隐藏线刻版；纸底、网点、分色与套印，不引入新依赖 |
| 配乐 | Python + NumPy | 程序化合成音色与编排，输出 48kHz 立体声 WAV |
| 编码 | FFmpeg 与 FFprobe | H.264 编码（可选硬件编码器）、AAC 混音、响度归一、抽帧与质检、编码路线对比 |
| 工具脚本 | Python 3 标准库 | 文案排程、拍表分析、验收与字形体检、分批合成后端与只读进度前端 |
| 外壳脚本 | PowerShell | 一次编完整段的编码封装脚本 `assemble.ps1`，调用一律用 `powershell -ExecutionPolicy Bypass -File` |
| 前端站点 | Nuxt.js + Vue 3 | `site/` 下的独立静态站点，核心源码在 `site/src/`，构建产物在 `site/dist/` |
| 站点部署 | GitHub Actions + GitHub Pages | 构建 `site/dist/` 后部署到 Pages |
| 技能发布 | GitHub Actions Releases | Release 发布时把根目录 `agent-video-driver/` 打包成 zip，上传到 Release assets |

> 当项目技术栈发生变化时需要自主更新并告知用户

## 架构

> 主要指前后端架构、服务架构。当项目架构发生变化时需要自主更新并告知用户

本仓库没有服务端与前端运行时，是一条「离线工具链 + 文档」的纯静态结构。

- 技能本体 `agent-video-driver/` 是唯一核心产物，按 SKILL bundle 约定由 `SKILL.md` + `references/` + `scripts/` + `templates/` 四部分组成
- `SKILL.md` 是指南与索引层，`references/` 是按需读取的方法论层，`scripts/` 与 `templates/` 是被复制进用户工作目录的能力层
- `references/` 有两个入口文档: `routes.md` 回答该不该用本技能 (含预设分流), `presets.md` 定义预设层契约; 阶段汇报范例已随预设迁到 `templates/vke/example-explainer.md`; `limits.md` 是能力边界页 (逐项列能做 / 勉强 / 做不了), 立项单第 17 项拿它当对照表; 其余文档按 `SKILL.md` 第十节的推荐顺序读
- `scripts/` 按职责分六组: 共享常量 (`video_conf` `font_paths`), 引擎 (`canvas` `img_np` `three` `print_kit` `dsp` `orchestra` `music` `sfx`), 工程与排程 (`new_project` `timing` `audio_env` `render_parallel` `resources` `fonts` `tokens` `presets`), 验收与探测 (`check_env` `check_text` `check_layout` `check_ink` `check_redaction` `check_audio` `qa` `brightness` `psnr_check` `preview` `gif_preview` `beats` `loops` `cut_music` `perf_probe` `bench_encode`), 风格牌堆 (`styles` `style_lottery`), 编码封装 (`assemble.ps1` `assemble_core` `assemble_progress`)
- 验收与探测这一组里有两条上下游: `check_layout.py` 从场景源码静态抽出文字框并 `--json` 落盘, `check_ink.py` 拿这份 JSON 到已渲染的帧上量"框里有没有字"; 前者是静态的, 后者是渲染后的, 缺一个就有一类缺陷查不出来
- 风格牌堆有两个来源: 牌面数据在 `scripts/styles.py`, 逐牌说明与总览表在 `references/styles.md`, 两者的一致性由 `style_lottery.py --check` 当场校验
- 同类仓库的对比与重构方案属开发期过程产物, 不进交付
- 用户工程的配置面收拢在工程根的 `theme.py`（无预设时由 `templates/theme.py` 生成，命中预设时由 `templates/<id>/theme.py` 生成），身份、时间网格、画幅、色板、字体与幕表都在这一处，场景模块优先从它取值
- 预设层契约: `templates/<id>/preset.md` 用 frontmatter 声明 id, name, tagline, triggers 与可选默认值 (aspect, fps, bpm, dur, style, audio); 预设可带 genre.md, audio.md, 体裁专属文档, prompts/ 覆盖件, theme.py, scene_module.py 与 scripts/; 通用层不写死任何预设名, 只在运行时用 `scripts/presets.py` 发现与校验; `new_project.py --preset <id>` 按「命令行 > 预设默认 > 通用默认」落工程并优先取预设覆盖件
- 音频分析工程是主工程仓库内的内部工程集合, 位于 `audio-analyse-project/<id>/`, 不是独立仓库, 随主工程仓库入库并在被主工程吸纳使用后通过主工程间接入库其成果; 每个音频分析工程独立开发并单独维护自己的 `.gitignore`, 不把工程级忽略规则写入根目录 `.gitignore`; 提交时保证单个 commit 只包含某一个音频分析工程内容或只包含主工程内容; 全体 `AGENTS.md` 系列文档 (根目录与各音频分析工程内) 均完整入库, 不得加入忽略列表
- 音频分析工程内允许在 `audio/` 保留本地 MP3 副本, 但必须被该工程 `.gitignore` 忽略; 规范音频唯一存放于对应主技能模板 `agent-video-driver/templates/<id>/bgm/`, 各工程 `README.md` 必须用相对路径链接指向对应模板 BGM, 保证同一 MP3 不在仓库出现多个提交副本; 各工程 `analysis/` 存放解析脚本生成的 CSV, JSON, NPZ 等中间数据与图表, 缺失项由用户后续补齐; 跨音频分析工程通用脚本集中在 `audio-analyse-project/scripts/` 并配套 `README.md`; 新增音频分析工程规范见 `audio-analyse-project/docs/how2new.audio-analyse-project.md`, 由 `docs/how2new.template.md` 链接导读; 相关术语统一使用「音频分析工程」
- 音频侧从一条配乐扩成三层: 配乐 (逐小节意图编排), 拟音轨 (自产音色或用户素材, 按 cue 表落位), 按帧导出的音频包络 (供画面取用)
- `scripts/video_conf.py` 与 `scripts/font_paths.py` 是共享常量层: 帧文件命名, 帧完整性阈值, 退出码语义表, 编码器参数映射, 验收门槛与字体路径表各只有一处定义
  它存在的理由是这些值都有多个消费方 (渲染侧与编码/抽帧/验收/预览侧), 过去每处各写一份, 而改一处漏其余几处的症状是**静默**的, 只体现为偏色, 掉帧或残片, 不报错
- 技能运行时把用户的工作目录当作项目根，中间产物落 `temp/`，最终产物落用户指定的交付目录
- `site/` 与 `.github/workflows/` 是分发与展示层，不参与技能运行
- `site/` 是一个独立的 Nuxt.js 静态站点，与技能本体没有代码依赖：技能本体只用 Python，站点只用 Node.js。站点核心源码在 `site/src/`，`site/resource/` 保持空目录不提交视频，构建产物 `site/dist/` 由 Pages 工作流发布
- 站点与技能本体共用同一份对外文案（一句话介绍、能力清单、阶段划分），改动其一要同步另一处。同步口径分两半：能力清单（`CAPABILITIES` 与 `STAGES`）要与两个 README 的"能做什么"与"工作流程"对应；一句话介绍（`tagline`）要与两个 README 及 `SKILL.md` 的 `description` 保持一致
- 站点的页面内容全部数据化在 `site/src/constants/site.ts`，页面组件只负责渲染，改版面文案不需要动组件
- 站点的说明文档是 `site/README.md`：主 `README.md` 与 `README_en-US.md` 只保留站点入口，不展开站点的技术栈、源码结构与构建方式，站点侧的一切工程细节都写进 `site/README.md`

## 目录结构

> 指工作目录的树形图结构文本,默认采用 `src/` 源码结构,具体结构以本段落具体值和项目状态优先。当目录结构发生变化时需要自主更新并告知用户

```
Agent-Video-Driver.SKILL/
├── .github/
│   └── workflows/              # GitHub Actions 工作流
├── site/                       # GitHub Pages 静态站 (独立 Nuxt.js 应用)
│   ├── public/                 # 站点静态资源
│   ├── resource/               # 预留目录, 保持为空, 不提交视频
│   ├── src/                    # 站点核心源码
│   │   ├── assets/css/         # 全局样式与设计令牌
│   │   ├── components/         # 组件
│   │   ├── composables/        # 组合式函数
│   │   ├── constants/          # 站点可替换内容, 作者信息, 与首屏脚本共用的存储键名
│   │   ├── layouts/            # 布局
│   │   ├── pages/              # 页面
│   │   └── app.vue             # 应用根组件
│   ├── .gitignore              # 站点自身的忽略规则
│   ├── .nvmrc                  # 构建用的 Node 主版本
│   ├── nuxt.config.ts          # 站点构建配置
│   ├── package.json            # 站点依赖与脚本
│   ├── tsconfig.json           # 站点 TypeScript 配置
│   ├── README.md               # 站点的说明文档
│   └── version.ts              # 站点版本号, 迭代时只改这里
├── agent-video-driver/         # 核心产物: 技能本体
│   ├── SKILL.md                # 技能入口与索引
│   ├── references/             # 方法论文档 (presets.md 为预设层契约)
│   ├── scripts/                # 可复用脚本 (presets.py 为预设发现与校验)
│   └── templates/              # 顶层通用模板与预设层
│       ├── preset-skeleton/    # 新增预设的骨架, 保留名, 发现时跳过
│       ├── vke/                # 预设: Vibe 知识大赏 (类 PPT 知识讲解)
│       ├── whatif/             # 预设: 假如xxxx (架空地图推演)
│       └── (顶层通用模板与覆盖件回退源)
├── audio-analyse-project/      # 音频分析工程合集(内部工程, 随主仓库入库)
│   ├── docs/                   # how2new.audio-analyse-project.md (新增音频分析工程规范)
│   ├── scripts/                # 跨音频分析工程通用工具与 README.md
│   ├── vke/                    # VKE 音频分析工程
│   └── whatif/                 # Whatif 音频分析工程
├── docs/                       # 版本文档默认不创建 (v*-*.md 被 git 忽略); 现有 how2new.template.md (新增预设规范) 与 filename-mapping.md (文件名映射)
├── tests/                      # pytest 冒烟与静态测试套件
├── AGENTS.project.md           # 项目信息, 随主工程入库
├── requirements.txt            # Python 依赖声明 (与 README 依赖口径对齐)
├── temp/                       # 开发期临时产物, 被 git 忽略
├── AGENTS.md                   # Agent 开发协作守则, 随主工程入库
├── AGENTS.template.md          # 协作守则模板源文件 (更新 AGENTS.md 时对照)
├── COPYRIGHT                   # 版权文件
├── LICENSE                     # 许可证文件
├── README.md                   # 中文 README
├── README_en-US.md             # 英文 README
└── version.index.md            # 版本号出现位置索引
```


## 工作流程

> 指项目产物运行时的工作流程,一般只需要给出主要流程及其分支,如果有需要或用户指定时则可以补充次要流程或分支

## 开发时配置文件

> 主要指源码目录中影响项目核心功能的配置文件,例如 `package.json` `config.ini`(如果有);此处只需要给出具体文件列表和功能性说明即可,无需给出文件具体内容

本项目没有 `package.json` `config.ini` 这类传统配置文件，影响核心功能的「配置」以源码内全局常量的形式存在。

- `agent-video-driver/scripts/canvas.py`: 画面引擎全局配置。画布尺寸、超采样倍数、帧率、时长、BPM 与由它派生的拍长与小节长、切点数组、原点与单位、帧序列输出目录、字体路径映射。由模块级函数 `configure()` 覆盖，必须在 `import canvas as cv` 之后调用
- `agent-video-driver/scripts/dsp.py`: 音频采样率常量 `SR`，全项目音频链路的唯一来源
- `agent-video-driver/scripts/resources.py`: 重活前的资源限额规则常量。逻辑核数到线程数与并行进程数的换算、三档负载阈值、编码预设与进程优先级、磁盘与内存的拦截阈值
- `agent-video-driver/scripts/styles.py`: 风格牌堆数据源。31 张牌的惯用手法、底板、字体、配乐取向与完整度档，是取候选与出样图的唯一数据来源；与 `references/styles.md` 的牌堆总览表互为校验对象，一致性由 `style_lottery.py --check` 校验
- `agent-video-driver/templates/theme.py`: 工程级配置模板，也是用户工程唯一的配置源。身份与署名、时间网格 (FPS, BPM, DUR 与派生的 BEAT, BAR, BARS, NFRAMES)、画幅与帧前缀、色板、字体与字号、段落与幕表。由 `new_project.py` 复制到工程根并按命令行参数写好
- `agent-video-driver/templates/scene_module.py`: 场景骨架。优先从工程根的 `theme.py` 取值，没有该文件时回退到文件内的同名常量，于是单独复制这个模板也能跑
- `site/nuxt.config.ts`: 站点构建配置。`srcDir` 指向 `src/`、`app.baseURL` 站点挂载路径、`devServer` 本地地址与端口、`nitro.preset`、页面默认 head
- `site/package.json`: 站点依赖与脚本，含 `engines.node` 约束；`nuxt` 版本被精确锁定，原因见设计细节
- `site/.nvmrc`: 站点构建使用的 Node 主版本，Pages 工作流用 `node-version-file` 读取它
- `site/version.ts`: 站点版本号的唯一来源，页脚与徽章都从它读；迭代版本号时改这一处，并手工同步 `agent-video-driver/SKILL.md` 的 `metadata.version` 与两个 README 的版本徽章
- `.github/workflows/build-site-and-deploy-as-pages.yml`: 站点构建与部署工作流，构建 `site/dist/` 后发布，触发路径为 `site/**` 与本工作流自身
- `.github/workflows/release-skill.yml`: 技能发布工作流，Release 被 publish 时触发，打包根目录 `agent-video-driver/` 并上传到 Release assets

其中 `canvas.py` 与 `theme.py` 是设计细节与核心功能的分界, 改动其一都会影响所有产物, 改动前需要提醒用户确认。

## 设计细节

> 主要指可个性化修改但不影响项目核心功能的设计细节,某个项第一次使用时一般需要取默认值方便开发者知悉和维护,具体包括但不限于:
>
> - 项目产物文件名 `<main_name>(.<type>)?`,默认取 `<项目名称>(.<type>)?`
> - 项目产物运行时:
>   - 占用的文件系统文件夹:
>     - 用户目录 `~/<main_name>/`,默认取 `~/<项目名称>/`
>     - 工作目录 `<workspace>/<main_name>/`,默认取 `<workspace>/<项目名称>/`
>   - 监听的地址和端口 `<address>:<port>`,默认取 `localhost:8080`
>
> 当项目设计细节具有全局常量/宏/独立代码文件的定义形式时,需要在本段落具体内容末尾添加索引性说明(文件路径、行数、宏/量名称)。
> 特别地,当项目状态中的设计细节具体值与本段落设计细节值发生冲突时,需要向用户报告请求决策,不要自行决定

- 项目产物：技能 bundle 目录名 `agent-video-driver`，与 `SKILL.md` frontmatter 的 `name` 一致；项目名称 `Agent-Video-Driver.SKILL`
- 项目产物运行时不占用用户目录，全部落在用户指定的工作目录内；相对工作目录的固定文件夹为：
  - `theme.py`: 工程级配置源，由 `new_project.py` 按命令行参数写好，场景模块优先从它取值
  - `prompts/`: 简报 `brief.md`、各阶段提示词，以及三张确认单 (`requirements.md` 立项单, `coverage.md` 覆盖度与结构单, `style-and-score.md` 风格与配乐单)
  - `temp/`: 一切中间产物。帧序列 `<前缀>/n%05d.png`、排程结果 `plan.json` 与 `plan.md`、音频包络 `score_env.npz` 与逐小节表 `qa/audio_bars.md`、试渲染、校验图、字符图预览、分批合成的状态 `assemble_state.json` 与分段目录 `_seg_<成片名>/`
  - `audio/`: 配乐 `score*.wav` 与音效 `sfx*.wav`
  - `script.md`, `storyboard.md`, `STYLE.md`, `credits.md`: 屏文案表, 分镜表 (含声音设计一节), 挑定的风格牌面, 素材署名
  - `<产物目录>/`: 最终交付文件，默认 `out/`
- 监听的地址和端口：不适用。本项目不提供服务；浏览器渲染路线在受限沙箱下不可用，默认路线只用文件系统与子进程
- 版本徽章显示文字中的版本号不带前缀字母 `v`，见 `README.md` 与 `README_en-US.md`
- 视频产物默认不加作者信息，由启动确认门问一次，用户要求时才加片尾卡
- 交互面: 确认单分三张分时问 (立项单在阶段 0 之前与代价披露同一次, 覆盖度与结构单在阶段 2 末, 风格与配乐单在阶段 3); 每一项给 2 到 4 条具名路径加一条推荐, 不许静默套默认; 确认模式三档 (逐步确认, 一次确认, 放手一条龙)
- 风格选择: 用户没有点名风格或参考片时取三张差别看得见的候选, 各出一张同内容样图, 附一条绑题材的推荐由用户挑定; 单张抽签只在用户说"你定就行"时兜底; 牌堆两张表的一致性由 `python agent-video-driver/scripts/style_lottery.py --check` 当场校验
- 声音设计: 拟音由代码自产 (14 种音色带峰值表), 用户素材可逐条替换; 转场不用噪声 whoosh, 约一半切点留空, 全片至少两处真实静默; 音频包络按帧导出, 取用时校验帧率是否与画面一致
- 能力边界写在一处: `references/limits.md` 按画面/声音/数据/语言/交付五个维度分能做/勉强/做不了三栏. 门一的立项单第 17 项必须逐条核对它并把落空项写给用户; 本技能最容易发生的失败不是报错, 是撞上做不了的特征时照文档降级成交付物 (要人物做成文字排版片, 要赛博朋克做成管弦乐, 要照片做成没有照片的动效片)
- 外部图片是引擎唯一接位图的入口: `canvas.py` 的 `image` 与 `image_panel`, 带圆角与软投影, 超采样倍率自动处理, EXIF 方向自动转正, 同一张图按 mtime 缓存. 立项单允许用户带图与 `content-and-rights.md` 要求 Logo 用真素材都靠它落地; `check_layout.py` 只抽文字绘制调用, 容器与贴图框都不抽, 贴图框的越界要自己核
- 三处此前只有文档没有实现, 本轮补上: `canvas.mix()` 颜色混合, `canvas.C.begin()/end()` 整层绘制再合入, `canvas.C.curve()` 按折线总长截断的逐段生长. 文档里引用但签名写错的三处 (styles.md 与 visual-engine.md 的 curve) 一并改正
- 配乐编排: 一小节一行意图表决定每小节的配器与力度, 不给意图表时回退到按切点分段的十行配器表
- 站点挂载路径为仓库子路径 `/Agent-Video-Driver.SKILL/`，与 GitHub Pages 地址一致；构建前用环境变量 `NUXT_APP_BASE_URL` 可覆盖成根路径或自定义域名
- 站点本地开发地址与端口为 `localhost:7878`，由用户指定，与本章节模板给的默认值 `8080` 不同；Nuxt 自身的默认端口是 3000，已在 `site/nuxt.config.ts` 的 `devServer` 显式改成 7878
- 站点不内置参考成片：`site/resource/` 保持为空目录，不向仓库提交任何视频文件；页面不设视频展示区，`nuxt.config.ts` 不再挂载 `resource/`，Pages 工作流只校验 `dist/index.html`、`dist/.nojekyll` 与 baseURL
- 主 `README.md` 与 `README_en-US.md` 不设参考成片段落，也不引用仓库内的视频文件
- 站点 `nuxt` 版本精确锁在 `4.5.2`：`4.6.0` 会让 `nuxt generate` 的预渲染全部返回 500（报 `Either manifest or precomputed data must be provided`），已用一个全新空工程复现，与本项目代码无关。升级前必须先跑一遍 `npm run generate` 验证
- 站点前端遵守第 11 章：不用浏览器原生弹窗（自定义飘窗 `useSiteToast`）、不用原生二次确认（`ConfirmButton` 的 3 秒替换确认）、默认隐藏侧边滚动条并在导航栏提供回退开关、表格文本居中
- 站点作者信息由 `site/src/constants/site.ts` 的 `AUTHOR` 常量控制，页脚 `AuthorFooter` 挂在默认布局里，每个页面都会带上
- 站点默认暗色主题，导航栏可切到亮色，选择记在 localStorage，刷新不丢；切换只改 `html` 上的 `data-theme`，亮色令牌写在 `html[data-theme="light"]`，只覆盖颜色，间距与字号不重复
- 站点默认隐藏浏览器侧边滚动条，开关也在导航栏（`ScrollbarToggle` 与 `ThemeToggle` 并排），首次访问用飘窗告知一次并说明去哪里切回来
- 首屏套用主题与滚动条偏好由 `site/nuxt.config.ts` 生成的内联脚本完成：它排在样式表之前，所以不会先亮后暗，也不会让滚动条闪一下；脚本读的键名与类名从 `site/src/constants/storage.ts` 取，内联脚本与浏览器端不会各写一份
- 两套主题都单独测过对比度：正文与次级文字不低于 4.5:1，交互控件边框不低于 3:1；亮色不是把暗色反转，而是换更深一档的同色系，否则浅色在白底上达不到 4.5:1
- **站点产物里不出现仓库内部细节**：页脚只留版权、作者与许可证，不写源码路径、常量名、构建方式这类信息；面向开发者的说明集中在 `site/README.md`，不进入页面
- 站点版本号由 `site/version.ts` 的 `SITE_VERSION` 控制，站点源码里不再出现第二处版本字面量；它与技能 `SKILL.md` 的 `metadata.version` 必须一致，但两者之间没有自动同步，靠改动时手工对齐
- 站点样式只有 `site/src/assets/css/main.css` 一个文件，颜色、间距、字号、层级全部走文件顶部的设计令牌，组件里不写裸值；水平内边距由 `--gutter: clamp(20px, 5vw, 48px)` 自适应，可点区域由 `--tap: 44px` 保证
- 站点的可访问性底线：正文对比度不低于 4.5:1，交互控件边框不低于 3:1（用 `--line-control`），焦点环必须可见，尊重系统的减弱动效设置；实测值记录在 `site/README.md`
- 站点断点只有 1024 / 767 / 400 三档：桌面把流程与取舍拆两列，平板收紧导航保持一行，手机导航排两行且隐藏次要入口；手机宽度下要求首屏与导航相加仍在一屏之内
- 站点布局有两个必踩的坑，改动时注意：flex 与 grid 子项的 `min-width` 默认是 `auto`，遇到长串不换行文本会把整页撑宽，必须显式设 `min-width: 0`；grid 容器的 `gap` 与子元素 `margin` 会叠加，间距只能由一处负责
- 风格牌堆共 31 张, 牌面完整度分三档 (详细牌 10 张, 指导牌 14 张, 总览牌 7 张), 三张候选里至少留一张轻的; 数据在 `agent-video-driver/scripts/styles.py`, 逐牌说明与牌堆总览表在 `agent-video-driver/references/styles.md`
- 画面引擎支持 16:9 / 9:16 / 1:1 三档画幅预设与自定义偶数宽高, 组件坐标由画幅短边派生, 竖屏与方屏是完整构图而不是裁切
- 版面静态体检的默认留白系数是前一块字号的 0.15 倍 (依据是中文墨迹约 1.0 倍字号而拉丁字高带约 0.72 倍), 由 `check_layout.py --gap-ratio` 覆盖
- 单帧成本探针把一帧按 Pillow 矢量与文字, numpy 后期, 3D 点云, PNG 落盘四段拆开计时; 负载档与算子规模在 `agent-video-driver/scripts/perf_probe.py`, 口径与优化判据见 `agent-video-driver/references/performance.md`

索引性说明（全局常量定义位置）：

- `agent-video-driver/scripts/canvas.py` 第 41 到 83 行: `W` `H` `SS` `FPS` `DUR` `BPM` `BEAT` `BAR` `CUTS` `OX` `OY` `U` `FRAMES` `FRAME_PATTERN` `frame_path()` `FONT_PATH` `margin_px()` `caption_y()` `footer_y()`; 第 311 到 341 行: `configure()` `aspect_preset()`
- `agent-video-driver/scripts/video_conf.py`: 帧文件命名, 帧完整性阈值, 退出码语义表, 编码器参数映射与验收门槛的唯一来源; `color_args()` `gop_args()` `encoder_args()` 与两条编码路线共用
- `agent-video-driver/scripts/font_paths.py`: 字体路径表与字形回退链的唯一来源, 渲染与两处体检共用
- `agent-video-driver/scripts/dsp.py` 第 13 行: `SR`
- `agent-video-driver/scripts/resources.py` 第 48 到 80 行: `THREADS_MIN` `THREADS_MAX` `THREADS_DIV` `WORKERS_MIN` `WORKERS_MAX` `LOAD_BUSY_PERCENT` `LOAD_SLOW_PERCENT` `LOAD_BLOCKED_PERCENT` `SLOW_MIN_LOGICAL` `PRESET_SLOW` `PRESET_MEDIUM` `PRIORITY` `FRAME_PNG_MB` `VIDEO_FPS` `OUT_MB_PER_30S` `DISK_SAFETY` `MEM_BLOCKED_GB`
- `agent-video-driver/scripts/orchestra.py` 第 362 到 385 行: `INTENT_ROWS` `INTENT_ALIAS`
- `agent-video-driver/scripts/music.py` 第 266 行与第 289 行: `INTENT_ROWS` `INTENT_ALIAS` (与 `orchestra.py` 同名同语义, 映射到键盘与电子音色)
- `agent-video-driver/scripts/sfx.py` 第 61 到 63 行: `WHOOSH_WARN` `DENSITY_MIN_SECONDS` `SILENCE_HINT_SECONDS`; 第 338 到 352 行: `SYNTH_TABLE`, 第 363 与 364 行: `CHORD_SYNTHS` `LEN_SYNTHS`
- `agent-video-driver/scripts/audio_env.py` 第 41 到 42 行: `BAND_EDGES` `BAND_NAMES`
- `agent-video-driver/scripts/styles.py` 第 29 行起: 牌堆数据 `DECK`; 第 540 到 634 行: `draw_many()` `deck_table()` `check_deck()` (牌堆与总览表的一致性校验)
- `agent-video-driver/scripts/timing.py` 第 146 行: `parse_bars_spec()` (小节播放表解析, 与 `cut_music.py` 的剪辑表同口径)
- `agent-video-driver/scripts/three.py` 第 273 行: `KEY` (3D 点云的主光方向)
- `agent-video-driver/scripts/print_kit.py` 第 23 到 37 行: `INK` `TONES` (印刷油墨色与网点档)
- `agent-video-driver/scripts/perf_probe.py` 第 59 到 94 行: `SLOW_ROUNDS` `N_LINE` `N_DISC` `N_RRECT` `N_POLY` `N_DASHED` `N_ARC` `N_GLOW_LINE` `N_GLOW_DISC` `N_TEXT` `SAMPLE_NU` `SAMPLE_NV` `OBJ_R_RATIO` `SPLAT` `SOFTEN` `SHIFT_D` `ONESHOT_SIGMA` `PNG_COMPRESS` `PNG_COMPRESS_ALT` `COV_THRESHOLD`; 第 407 行: `sustained()` (持续负载实测, 撞功耗墙后尾部变慢, 工期与并行度用持续值); 第 572 行: `frame_hash()` (同一帧渲两次比字节哈希, 核确定性)
- `agent-video-driver/templates/theme.py` 第 18 到 91 行: `AUTHOR` `AUTHOR_URL` `CREDIT_LINE` `BYLINE` `FPS` `BPM` `DUR` `BEAT` `BAR` `BARS` `NFRAMES` `W` `H` `FRAME_PREFIX` `BG_TOP` `BG_BOT` `BG_LIGHT` `ACCENT_1` `ACCENT_2` `ACCENT_3` `ACCENT_4` `TEXT` `TEXT_DIM` `FONT_TITLE` `FONT_TEXT` `FONT_MONO` `FONT_MONO_REGULAR` `SIZE_SUB` `SIZE_EMPHASIS` `SIZE_CAPTION` `SIZE_NOTE` `TRACK_TITLE` `TRACK_CAPTION` `SEG` `SEG_OF_DEMO` `SCREEN_COUNT`
- `agent-video-driver/templates/scene_module.py` 第 53 到 122 行: 取值函数 `tval()` 与回退常量 `BPM` `DUR` `W` `H` `SEG` `CUTS` `PLAN` `WORKERS_DIV` `WORKERS_MAX` `SEG_OF_DEMO` `SCREEN_COUNT` (优先级 theme.py 高于回退常量), 第 104 行: 可选的包络钩子 `ENV`
- `agent-video-driver/scripts/assemble_core.py` 第 68 行: `MIN_FRAME_BYTES` `FRAME_TOLERANCE` (取自 `video_conf.py`); 第 114 到 164 行: `broken_frames()` `report_broken()` `probe_frame_count()` `probe_stream_tags()` `stream_tag_gaps()` `probe_av_durations()` (后三个是成片流信息硬闸: 色彩标签与音画等长); 第 363 行起: `color_args()` `gop_args()` (薄封装, 真实定义在 `video_conf.py`, 三条编码命令共用同一套)
- `agent-video-driver/scripts/qa.py` 第 83 到 87 行: `MAE_NEAR_SAME` `MAE_DUPLICATE` `REWRITE_WINDOW_S` `REWRITE_FRAC`; 第 92 到 106 行: `BLANK_LUMA` `BLANK_UNIQ` `FLAT_SAT` `FLAT_UNIQ` `UNIQ_W` `BG_DIFF_LUMA` `SAFE_FRAC` `FIRST_FRAME_LUMA` (空白帧, 平板帧, 与纯背景差分, 首帧非黑四类的判据值); 第 490 到 491 行: `P95_MIN` `P99_MIN` (偏暗两档门槛); 第 505 行: `dark_verdict()` (两个分位数达标其一才算合格, 防暗场构图被误伤)
- `agent-video-driver/scripts/brightness.py` 第 42 到 45 行: `P95_MIN` `P99_MIN` `BRIGHT_FRAC_LOW`; 第 48 到 49 行: `NEAR_BLACK` `NEAR_WHITE` (近黑近白占比); 第 58 行: `banding()` (色带同值段统计); 第 152 行: `judge()` (亮部判据取 p95 与 p99 达标其一); 判出不合格时返回退出码 1, 不再只打印
- `agent-video-driver/scripts/check_layout.py` 第 59 到 66 行: `TEXT_CALLS` `DEFAULT_GAP_RATIO`; 未登记却长得像画字的调用会进未解析项 (防自建封装让检查整体空转); 第 92 行: `collect_scopes()` (函数与分支标签, 用于排除跨幕与互斥分支的误报); 第 274 行: `ink_rect()`; 第 559 行: `jsonable()` (把块的 frozenset 标签转成 JSON 能写的形态, 不转的话 `--json` 会直接抛序列化错误); 第 581 行: `analyse()`; 第 619 行: `out_of_bounds()` (越界档, 下沿边距单独放宽给底部字幕带)
- `agent-video-driver/scripts/check_text.py` 第 138 行: `DRAW_CALLS`; 第 183 行: `_drawn_pairs()`, 第 285 行: `drawn_text_pairs()`, 第 299 行: `check_by_kind()` (三层精度档); 不认识的选项按用法错误返回退出码 2, 不再当成待体检文本
- `agent-video-driver/scripts/check_env.py` 第 82 到 99 行: `BROWSER_HINTS` `browser_hint()` (浏览器启动退出码的排查清单)

## 版本号索引

- 当前版本: `v0.3.0`
- 上一版本: `v0.2.0` (tag `v0.2.0`); 版本文档按 AGENTS.md 规则默认不创建, 用户可见变化量不另存发行说明文件
- 版本号在各文件中出现的具体位置见根目录 `version.index.md`

> 版本号中 `x` 表示十进制数,不限制位数,无前导 0

## 快捷命令

> 主要指 Agent 开发时使用的命令,如安装依赖、热重载、构建产物、清理残留;需要按照项目实际需求选择性补充,注意适配开发环境的命令行类型

```
python agent-video-driver/scripts/check_env.py
python agent-video-driver/scripts/presets.py --check          # 预设层元数据与配套文件校验
python agent-video-driver/scripts/presets.py --list           # 列出现有预设与默认值
python -c "import ast,pathlib;[ast.parse(p.read_text(encoding='utf-8'),filename=str(p)) for p in pathlib.Path('agent-video-driver').rglob('*.py')];print('syntax ok')"
python agent-video-driver/scripts/check_text.py
python agent-video-driver/scripts/check_text.py --from-source agent-video-driver/templates/scene_module.py --drawn-only   # 只体检上屏文本, 按键分组
python agent-video-driver/scripts/check_layout.py agent-video-driver/templates/scene_module.py --theme agent-video-driver/templates/theme.py   # 版面碰撞体检
python agent-video-driver/scripts/check_redaction.py --scan out --report temp/redaction.md   # 交付目录去敏反查
python agent-video-driver/scripts/psnr_check.py --frames temp/frames_proj --video out/成片.mp4   # 独立 PSNR 复测
python agent-video-driver/scripts/brightness.py --at 12 36 60 84 --ref temp/bg.png --md temp/qa/brightness.md   # 亮度多档量测, 判出不合格时退出码为 1
python agent-video-driver/scripts/style_lottery.py --check        # 牌堆两个来源是否一致
python agent-video-driver/scripts/new_project.py temp/smoke-vke --preset vke           # 预设起工程冒烟
python agent-video-driver/scripts/new_project.py temp/smoke-whatif --preset whatif     # 预设起工程冒烟
python agent-video-driver/scripts/sfx.py --list-synth             # 自产拟音名与缺省峰值
python agent-video-driver/scripts/perf_probe.py --repeat 3        # 单帧成本拆解
python agent-video-driver/scripts/perf_probe.py --sustained 240   # 持续负载单帧耗时 (撞功耗墙后与突发值不同, 工期与并行度用这个)
python agent-video-driver/scripts/perf_probe.py --hash            # 双渲染同帧哈希, 核确定性
python agent-video-driver/scripts/perf_probe.py --scene scene_module.py --seg 3 --frame 120 --hash   # 核工程里真正那一帧的确定性 (裸 --hash 核的是探针自造帧, 抓不到场景里的随机源)
python agent-video-driver/scripts/check_ink.py <帧.png> --blocks temp/qa/layout.json   # 文字墨迹覆盖率, 查"框里有没有字"
python agent-video-driver/scripts/qa.py temp/frames_proj --plan temp/plan.json --bg temp/bg.png   # 与纯背景差分, 查每帧都存在的静态叠加缺陷; 逐屏表带 p99 列并按 p95 与 p99 双档判偏暗
cd site && npm install          # 站点: 装依赖
cd site && npm run dev          # 站点: 本地预览 localhost:7878
cd site && npm run generate     # 站点: 构建到 site/.output/public/, 发布目录 site/dist/ 需手工镜像
cd site && npm run preview      # 站点: 预览构建产物
robocopy site\.output\public site\dist /MIR   # 站点: 把构建产物镜像到发布目录 site/dist/
python -m pytest -q tests       # 运行 tests/ 冒烟与静态测试套件
python -m compileall -q agent-video-driver/scripts   # 技能脚本编译检查
git log --oneline -20
git status --short
git diff --stat
```

> 以上带路径的技能脚本可以直接从仓库根运行; 工程内的等价命令 (在用户工作目录里) 是 `python scripts/audio_env.py audio/score.wav --fps 30 --bpm 100 --anchors 6` 与 `python scripts/sfx.py audio/cues.json audio/sfx.wav --duration 108`

> 开发期临时校验脚本不登记在本清单, 需要校验时按实际职责重写; 其中牌堆一致性校验已收进技能本体 (`style_lottery.py --check`).

> `temp/` 是被 git 忽略的临时工作区, 开发期的同类仓库克隆, 过程审计, 反馈记录与主题验证工程都落在这里, 不是交付产物, 也不写进 git.

## GitHub Actions 工作流

> 指工作目录下与 `.git/` 文件夹同时存在的 `.github/workflows/` 目录,用于储存 GitHub 远程仓库的规范化工作流配置文件。当用户明确指出项目有如下需求(或部分需求)时才允许启用(默认不启用):
>
> - 自动化构建并发布发行版(Releases): 在代码合并或打标签时,自动构建产物并创建/更新 Release,同时上传构建产物
> - 自动化触发部署(Deployments): 在特定条件(如推送到 `main` 分支)下,自动触发部署任务至指定环境(测试、预发布、生产),并回传部署状态
> - 自动化打包与托管软件包(Packages): 构建成功后,自动将项目打包为符合规范的格式(如 npm、Docker 镜像等),并推送至 GitHub Packages 进行版本管理
> - 自动化执行辅助脚本: 在构建或部署前后,自动执行脚本以动态调整目录结构,复制和移动文件,确保后续步骤运行环境正确
> - 自动化运行测试(单元/集成测试): 在代码推送或合并请求时,自动执行单元测试、集成测试,并生成测试报告;若测试失败则阻断后续构建和发布流程
> - 自动化代码质量检查(Lint 与安全扫描): 在构建前自动运行代码风格检查、静态分析以及依赖安全漏洞扫描,确保代码符合规范且无已知高危漏洞
> - 自动化生成变更日志与更新文档: 在 Release 发布时,自动根据 Conventional Commits 规范生成 `CHANGELOG.md`,并自动构建和部署项目文档(如 GitHub Pages)至指定分支
> - 自动化清理过期资源: 定期或每次发布后,自动删除不再使用的旧 Release 预发布版本、过期的包(Packages)版本或临时构建缓存,以节省存储空间
>
> 除通用辅助脚本外,由 GitHub Actions 工作流调用的脚本应该放在 `.github/scripts?/` 下,避免与项目的(辅助)脚本文件夹混淆

本仓库已启用三个工作流，均由用户明确要求后启用。

| 文件 | 触发 | 作用 |
|:---:|:---:|:---:|
| `build-site-and-deploy-as-pages.yml` | 推送到 `main` 且改动落在 `site/**` 或该工作流自身，或手动触发 | 装依赖、构建 `site/dist/`、部署到 GitHub Pages |
| `release-skill.yml` | Release 被 publish | 把根目录 `agent-video-driver/` 打成 `Agent-Video-Driver.SKILL-<tag_name>.zip`，上传到该 Release 的 assets |
| `python-tests.yml` | 推送到 `main` 或 PR 且改动落在 `agent-video-driver/scripts/**`, `agent-video-driver/references/**`, `agent-video-driver/templates/**`, `agent-video-driver/SKILL.md`, `tests/**`, `requirements.txt` 或该工作流自身; 或 Release 被 publish | 做编译检查并运行 pytest 套件, 失败即非零阻断 |

`release-skill.yml` 的约定（改动前先读本节）：

- 权限只需 `contents: write`（上传 Release assets），不要开 `pages` 或 `id-token`
- 打包范围是仓库根的 `agent-video-driver/` 目录，`find agent-video-driver ...` 产生的条目自带 `agent-video-driver/` 前缀，因此解压后可以整个目录拷进技能目录，与 README 的安装说明一致
- 排除 `__pycache__`、`*.pyc`、`.DS_Store` 与 `temp/`；条目路径自带前缀，不使用 `-printf '%P'`，避免压缩包里出现 `./` 或丢失顶层目录
- 打包时把仓库根 `LICENSE` 与 `COPYRIGHT` 拷入包内 `agent-video-driver/` 下 (再分发必备), 经临时目录暂存以保证条目前缀与技能目录一致
- 打包后自检: 压缩包非空, 且 `agent-video-driver/SKILL.md`, `agent-video-driver/LICENSE`, `agent-video-driver/COPYRIGHT` 都在包内; 任一不满足即失败, 避免发布空包, 缺入口或缺许可证的包
- 用 `gh release upload --clobber` 上传，允许失败后重跑；末尾把文件清单写进 job summary，并在日志里打印 SHA256
- 压缩包名直接使用 Release 的 tag name，形如 `Agent-Video-Driver.SKILL-<tag_name>.zip`；打包与上传两个步骤各自用 `${{ github.event.release.tag_name }}` 拼同一文件名
- 打包逻辑在本地用等价的 Python 脚本验证过：条目无 `./` 前缀、无 `__pycache__`、顶层目录只有 `agent-video-driver`。文件数随技能增删变化，改动技能目录后重新按本节的排除规则数一遍再更新这个数字
- 工作流另有 `concurrency: release-skill`（不取消进行中的运行）与 `timeout-minutes: 10`，重跑同一个 Release 靠 `--clobber` 覆盖，不新增文件

`build-site-and-deploy-as-pages.yml` 的约定（改动前先读本节）：

- 权限需要 `contents: read`、`pages: write`、`id-token: write`；构建与部署拆成两个 job，部署 job 依赖构建 job
- Node 版本由 `node-version-file: site/.nvmrc` 决定，不要写死 `node-version`。`actions/setup-node` 的 `node-version-file` 相对仓库根解析，所以必须写 `site/.nvmrc`
- 有 `site/package-lock.json` 时用 `npm ci`，没有时退回 `npm install`；`package-lock.json` 已入库，正常情况下走 `npm ci`
- 构建产物自检两项：`dist/index.html` 存在、`dist/.nojekyll` 存在（`github_pages` 预设通常已产出，缺失时脚本兜底 `touch` 出来，因为 Jekyll 会跳过以下划线开头的 `_nuxt/`，页面会丢样式与脚本）
- `upload-pages-artifact` 的 `path` 相对仓库根解析，必须写 `./site/dist/`，不能只写 `dist/`（`defaults.run.working-directory` 不影响 `uses` 步骤）
- 站点构建的 `baseURL` 自检：在 `dist/index.html` 里用 `grep -c 'Agent-Video-Driver.SKILL'` 断言命中次数大于 0，防止子路径前缀丢失导致线上白屏

`python-tests.yml` 的约定（改动前先读本节）：

- 触发：推送到 `main` 与 PR 仅当改动落在 `agent-video-driver/scripts/**`, `agent-video-driver/references/**`, `agent-video-driver/templates/**`, `agent-video-driver/SKILL.md`, `tests/**`, `requirements.txt` 或工作流自身; Release 被 publish 时也运行
- 权限只需 `contents: read`; `concurrency: python-tests` 且不取消进行中的运行; `timeout-minutes: 15`
- Python 版本写 `3.13`, 与 `SKILL.md` 的 verified-on 基线一致; 依赖从根目录 `requirements.txt` 安装
- 运行前安装系统依赖 `ffmpeg` 与 `fonts-noto-cjk`, 供 `check_env.py` 与 `fonts.py` 的字体探测; 缺必需字体时 `check_env.py` 退出码 1
- 步骤：先 `python -m compileall -q agent-video-driver/scripts`, 再 `python -m pytest -q tests`
- 与 `release-skill.yml` 相互独立：Release 打包不会等待本工作流完成, 不构成 Release 的强门禁
