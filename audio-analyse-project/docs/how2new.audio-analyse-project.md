# 如何新增一个 BGM 音频分析工程

本文件是 `audio-analyse-project/` 下新增 BGM 音频分析工程的接入规范。目标只有一条: **新增一首 BGM 或一个视频预设的配套音频分析工程时, 只新增 `audio-analyse-project/<id>/` 并复用 `audio-analyse-project/scripts/` 的通用工具, 不复制通用实现, 不重复提交 BGM, 不影响已有音频分析工程。**

视频模板的新增规范见 [how2new.template.md](../../docs/how2new.template.md); 两者配套使用, 视频模板提供体裁背景, 音频分析工程提供 BGM 证据与卡点使用依据。

## 一, 先判断该不该新建音频分析工程

满足以下条件时新建:

- 主技能包中已经有对应视频预设 `agent-video-driver/templates/<id>/`, 或明确要为一个持续复用的 BGM 建立分析资产
- 需要沉淀可复现的音频测量, 话题与卡点调研, 分段标注和使用指南
- 音频分析会持续迭代, 且有独立于其他 BGM 的结论与报告

不该新建的情形:

- 只是临时分析一段音频, 没有可复用的报告或脚本成果: 放到 `temp/` 跑完即可
- 只是给已有 BGM 改一段文案或换一张图表: 更新已有工程的 `docs/` 与 `analysis/`
- 通用能力缺失导致每个工程都要重复写同一套代码: 先补 `audio-analyse-project/scripts/`, 不在工程内复制

## 二, 目录与命名

音频分析工程目录: `audio-analyse-project/<id>/`, `<id>` 用小写字母, 数字与连字符, 并与对应视频预设目录名一致。所有文件名使用英文小写 kebab-case 或 snake_case, 不出现中文文件名, 空格和前导序号; 文档正文可以保持中文。文档的阅读顺序不靠文件名编号表达, 而是在 `README.md` 等索引性文档中用有序链接导读。

统一结构如下:

```text
audio-analyse-project/<id>/
├── .gitignore                 # 本工程忽略规则, 不污染根目录 .gitignore
├── AGENTS.md                  # 共享开发协作守则
├── AGENTS.project.md          # 本工程私有项目信息文档
├── README.md                  # 面向人类用户的资产导航与有序链接, 含规范 BGM 相对链接
├── analysis/                  # 解析脚本生成并入库的中间数据与图表
│   ├── README.md              # 数据清单, 字段说明, 格式与复现口径
│   ├── research/              # 话题调研底稿(纯文本, 非脚本产物)
│   └── figures/               # 语义命名的图表(可选)
├── docs/
│   ├── audio-rhythm-analysis.md
│   ├── douyin-topic-research.md
│   ├── bgm-beat-sync-patterns.md
│   ├── beat-annotations-and-segments.md
│   └── usage-guide.md
├── scripts/
│   ├── README.md              # 本工程脚本清单与复现说明
│   └── <project-specific>.py  # 只放本工程专属脚本
├── release/                   # 可选打包输出, git 忽略
└── temp/                      # 解码 PCM 缓存与临时产物, git 忽略
```

- 文档文件名不加前导编号, 五个主题可以按音频特点调整英文文件名; 阅读顺序由 README 的有序链接表达
- `analysis/` 必须收录解析脚本生成并可复现的中间数据, 至少覆盖特征表, 节拍网格, 事件或分段统计与汇总 JSON; 图表放 `analysis/figures/`; 当前工程缺少的文件必须重跑解析脚本补齐, 不得用虚构数据占位
- `docs/` 的每个关键数值和表格必须能追溯到 `analysis/` 中某个数据文件与生成脚本
- `release/` 与 `temp/` 不提交, 由工程 `.gitignore` 忽略
- `AGENTS.md` 系列文档随主工程仓库完整入库, 不得加入忽略列表

## 三, 分析环节与中间数据格式规范

基本音频分析工程必须形成可重跑, 可校验, 可追溯的完整闭环。每个环节都要有明确输入, 明确产出与固定落盘位置, 不允许跳过环节或只在终端留数。

| 环节 | 必备输入 | 必备产出 | 落盘位置 |
|:---:|:---:|:---:|:---:|
| 音频预处理 | 规范 BGM | 单声道低频 PCM, 原始采样率立体声 PCM 或等价解码缓存, 源文件哈希 | 仅 `temp/`, 不提交 |
| 特征提取 | 解码 PCM | 频带能量, 通量与包络特征表, 帧率元数据 | `analysis/` |
| 节拍网格 | 特征或瞬态包络 | BPM, 拍或八分周期, 网格原点, 逐格时间序列 | `analysis/` |
| 事件与分段 | 包络与网格 | 逐拍或逐格鼓点事件表, 分段统计, 状态段或关键事件 | `analysis/` |
| 图表产出 | 特征与分段 | 结构总览, 节奏型, 关键段落放大等 PNG 图表 | `analysis/figures/` |
| 报告与校验 | 上述数据 | `docs/` 报告, `analysis/README.md` 数据清单, 审计与文档校验通过 | `docs/`, `analysis/` |

中间数据统一遵守以下格式要求:

- 命名: 数据文件使用英文小写 snake_case, 如 `beat_eighths.csv`, `rms10ms.npz`, `sections.json`; 图表使用英文小写 kebab-case, 如 `overview.png`, `zoom-bars-9-12.png`; 全部文件名不出现中文, 空格与前导编号, 图表顺序靠 README 链接表达
- 数据清单: `analysis/README.md` 必须存在, 用表格逐文件登记 `文件 | 生成脚本 | 格式 | 规模 | 关键字段 | 单位或口径 | 对应文档`; 缺失数据时写待补齐清单并注明生成命令, 不用空文件冒充
- CSV: UTF-8 无 BOM, LF 换行, 逗号分隔, 首行字段名, 每行列数一致, 无空行; 时间字段统一用秒并在字段名体现 `_s` 或 `t`, 按时间或索引升序; 数值小数位固定且前后一致
- JSON: UTF-8 无 BOM, 2 空格缩进, `ensure_ascii=False`, 末尾换行, 禁止 NaN 与 Infinity; 顶层为对象或数组, 键名使用英文 snake_case, 时间键带 `_s`, 每层结构在 `analysis/README.md` 写明
- NPZ 与 NPY: 只存数值或字符串数组, 不得存 object 数组; 键名使用英文 snake_case, 形状与帧率或单位写入数据清单; 单数组文件使用 `.npy` 扩展名, 不得出现 `.npz.npy` 这类双扩展名
- PNG: 只放 `analysis/figures/`, 坐标轴标明单位, 文件名语义化且不带 `fig01` 之类前导编号
- 调研底稿: 非脚本生成的检索笔记放 `analysis/research/`, 使用英文小写 kebab-case 文件名, 并在 `analysis/README.md` 单独登记
- 复现落盘: 解析脚本应直接把可复现的入库数据写入 `analysis/`; `temp/` 只放可重建的 PCM 缓存与临时文件; 脚本失败或缺失输出时先修好环境重跑, 不留旧数据冒充新结果
- 机器校验: 在新增或修改工程后运行 `python3 audio-analyse-project/scripts/analysis_audit.py audio-analyse-project/<id>`, 检查命名, 编码, CSV 列数, JSON 合法性, NPY 或 NPZ 结构与数据清单是否存在

## 四, 七步接入

1. 建立目录: 新建 `audio-analyse-project/<id>/`, 放入共享的 `AGENTS.md`, 按本工程实际情况编写 `AGENTS.project.md`
2. 放置规范 BGM: 将原始音频放入主技能包的 `agent-video-driver/templates/<id>/bgm/`; 音频分析工程内允许在 `audio/` 保留本地 MP3 副本, 但必须被工程 `.gitignore` 忽略
3. 编写 `.gitignore`: 至少忽略 `audio/`, `*.mp3`, `temp/`, `release/`, `__pycache__/`, `*.py[cod]`; 不要忽略 `AGENTS.md` 或 `AGENTS.project.md`
4. 编写分析流程: 工程专属脚本放 `scripts/`, 通用解码, 特征, 节拍拟合, 文档校验与打包逻辑调用 `audio-analyse-project/scripts/`; 脚本默认通过 `resolve_preset_bgm()` 解析模板 BGM, 并支持 `BGM_SRC` 覆盖
5. 产出数据与报告: 在 `analysis/` 保存解析脚本直接生成的 CSV, JSON, NPZ 或 NPY 与 `analysis/figures/` 图表, 按第三节格式填写 `analysis/README.md` 数据清单并运行 `analysis_audit.py`; 在 `docs/` 按推荐阅读顺序写齐音频节奏分析, 话题调研, 同类视频规律, 逐拍分段标注和使用指南, 每个关键数据都能回溯到 `analysis/`
6. 编写导航: `README.md` 写明工程结构, 报告导航, 关键结论, 复现命令, 版权说明, 并用相对路径链接规范 BGM, 例如 `../../agent-video-driver/templates/<id>/bgm/<file>.mp3`; 在 `scripts/README.md` 登记工程脚本
7. 接入主工程披露: 在主工程 `AGENTS.project.md` 的全局说明与目录树中登记本工程; 在主工程 `README.md` 与 `README_en-US.md` 用链接导读到本工程的 `AGENTS.project.md` 与 `README.md`, 不完整复制内部细节

## 五, 音频与 BGM 规则

- 同一首 BGM 在仓库提交内容里只保留一份规范原件, 位置是 `agent-video-driver/templates/<id>/bgm/`
- 音频分析工程内允许在 `audio/` 放置本地 MP3 音频文件; 本工程的 `.gitignore` 必须忽略 `audio/` 与 `*.mp3`, 保证这些本地副本不入库
- 各工程 `README.md` 必须包含指向规范 BGM 的相对路径链接; 链接从 `audio-analyse-project/<id>/README.md` 出发, 使用 `../../agent-video-driver/templates/<id>/bgm/<file>.mp3`
- 规范路径解析统一使用共享 `audio_io.resolve_preset_bgm(project_root, preset, filename, env_var="BGM_SRC")`, 不硬编码绝对路径
- 资产包需要携带音频时由打包脚本在 `release/` 暂存阶段复制并校验哈希, `audio/` 原始工作目录仍保持忽略
- BGM 版权归原权利人; 报告和使用指南中写明来源与合规提示, 不声称原创

## 六, 通用工具复用边界

通用工具集中在 `audio-analyse-project/scripts/`, 使用说明见 [scripts/README.md](../scripts/README.md)。

- `audio_io.py`: 解码, 读取, ffprobe 探测, 文件哈希, 模板 BGM 路径解析
- `audio_features.py`: STFT, 能量与频带, 频谱通量, Mel 起音, 节拍候选, 网格打分
- `beat_grid.py`: 峰检测, 圆周统计定相, 线性回归精修, 节拍网格生成
- `doc_lint.py`: 文档标点, emoji, 禁忌词与表格格式校验
- `artifact_zip.py`: 资产包暂存, zip 构建与清单校验
- `analysis_audit.py`: 分析工程命名, 编码, CSV, JSON, NPY 或 NPZ 与数据清单审计

边界约束:

- 通用模块只放跨工程稳定复用的算法与工具, 不写死某一首歌的 BPM, 段落边界, 时长或文件名
- 音频分析工程实例的 `scripts/` 只放本工程专属脚本, 不得存放或复制与 [`../scripts/`](../scripts/README.md) 同名的通用脚本副本; 工程脚本需要通用能力时通过相对路径导入共享模块
- 每个音频分析工程的 `README.md` 与 `AGENTS.project.md` 必须用相对路径链接导读共享脚本总览 [`../scripts/README.md`](../scripts/README.md) 以及本工程实际使用的共享模块, 不把通用源码或完整接口文档抄进工程文档
- 某首歌的段落划分, 固定阈值, 图表标题和报告模板留在该工程的 `scripts/` 与 `docs/`
- 工程脚本复用共享模块时按 `scripts/README.md` 的导入顺序查找 `../../scripts` 与打包后的 `scripts/shared/`
- 通用工具升级后, 运行受影响工程的语法检查, 文档校验与可用的完整流水线, 确认输出未退化
- 新增通用工具或改变公共接口时, 同步更新 `audio-analyse-project/scripts/README.md` 与本文件

## 七, 验收清单

在新增工程目录下逐条检查:

- 目录结构与第二节一致, 文件名无中文, 无空格, 无前导编号
- `.gitignore` 忽略 `audio/`, `*.mp3`, `temp/`, `release/`; `git check-ignore` 能命中工程内本地 MP3, `git status` 能看到 `AGENTS.md` 与 `AGENTS.project.md`
- 规范 BGM 存在于 `agent-video-driver/templates/<id>/bgm/`, 仓库提交内容中无重复 MP3, `README.md` 相对链接目标存在
- `analysis/` 含解析脚本生成并入库的中间数据文件与 `analysis/README.md` 数据清单, 覆盖特征表, 节拍网格, 事件或分段统计与汇总 JSON; 缺失项须重跑补齐或写清待补齐清单, 不得用虚构数据填充
- 中间数据符合第三节格式: 命名规范, CSV 为 UTF-8 无 BOM 且列数一致, JSON 合法且 2 空格缩进, NPY 与 NPZ 无 object 数组, 图表在 `analysis/figures/` 且无前导编号
- `python3 ../scripts/analysis_audit.py .` 从工程根目录执行通过
- `README.md` 的工程结构, 有序链接导读, 复现命令与实际文件一致; `AGENTS.project.md` 的目录结构与项目信息同步
- 工程脚本语法检查通过, 关键脚本可运行并产出预期数据或图表
- `python3 scripts/lint_docs.py` 或共享 `doc_lint.py` 检查通过
- 主工程 `AGENTS.project.md` 与双语 `README.md` 已登记该工程的链接导读

## 八, 反模式

- 在音频分析工程内复制一份 `audio_features.py` 或 `beat_lint.py` 再改: 通用升级后多份分叉, 应把通用能力上移到 `audio-analyse-project/scripts/`
- 把 MP3, WAV 或 `temp/` 中间数据提交进仓库: 同一 BGM 出现多个副本, 仓库体积膨胀; 本地 MP3 允许存在但必须由本工程 `.gitignore` 忽略
- 用前导编号给文档文件名排序: 顺序应写在索引性文档的有序链接里, 文件名保持稳定语义
- 默认用忽略 `AGENTS.md` 的通用模板 `.gitignore`: 守则与项目信息文档会丢失版本记录
- 使用中文文件名或带空格的路径: 跨平台脚本和链接容易失效
- 只改工程文件却不更新主工程 `AGENTS.project.md` 与 README 链接: 主工程无法发现新的音频分析工程
- 在通用模块里写 `if preset == "<id>"` 的分支: 预设耦合进通用层, 新增第二首 BGM 时失控
- 在 README 中宣称不存在的 zip 或数据文件: 交付时容易出现断链

## 九, 更新已有音频分析工程或通用工具的边界

- 只更新某一首 BGM 的结论或图表: 只动该工程的 `docs/`, `analysis/` 与专属脚本, 重跑该工程验收
- 更新共享算法或工具: 动 `audio-analyse-project/scripts/`, 同时更新其 README, 并对所有受影响工程跑语法检查, 文档校验与可用的分析回归
- 新增共享能力时先在共享目录实现并写文档, 再由工程接入, 不在工程内先复制一份再倒推
- 修改目录命名或结构时, 同步更新本文件, 主工程 `AGENTS.project.md`, 双语 README 以及相关相对链接
- 提交时保持单个 commit 只包含某一个音频分析工程或只包含主工程内容, 不混合多个工程变更