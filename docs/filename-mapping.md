# 文件名称映射表

记录一般性文件名称规范化前后的路径对应关系。本次审计覆盖仓库内全部已跟踪文件与目录, 按文件类型统一使用英文小写: 文档与资产使用 kebab-case, Python 与 Shell 使用 snake_case, 不出现空格, 中文与前导编号。

| 旧文件路径 | 新文件路径 | 规范化说明 |
|:---:|:---:|:---:|
| `agent-video-driver/scripts/cutmusic.py` | `agent-video-driver/scripts/cut_music.py` | Python 复合词改为 snake_case |
| `agent-video-driver/scripts/fontpaths.py` | `agent-video-driver/scripts/font_paths.py` | Python 复合词改为 snake_case |
| `agent-video-driver/scripts/gifpreview.py` | `agent-video-driver/scripts/gif_preview.py` | Python 复合词改为 snake_case |
| `agent-video-driver/scripts/imgnp.py` | `agent-video-driver/scripts/img_np.py` | Python 复合缩写改为 snake_case |
| `agent-video-driver/scripts/printkit.py` | `agent-video-driver/scripts/print_kit.py` | Python 复合词改为 snake_case |
| `agent-video-driver/scripts/videoconf.py` | `agent-video-driver/scripts/video_conf.py` | Python 复合词改为 snake_case |
| `agent-video-driver/templates/vke/bgm/WeNever.mp3` | `agent-video-driver/templates/vke/bgm/we-never.mp3` | BGM 资产改为小写 kebab-case |
| `agent-video-driver/templates/whatif/bgm/ELECTROSOULS.mp3` | `agent-video-driver/templates/whatif/bgm/electrosouls.mp3` | BGM 资产改为小写 |
| `agent-video-driver/templates/whatif/map_timeline.md` | `agent-video-driver/templates/whatif/map-timeline.md` | Markdown 文档统一为 kebab-case |
| `audio-analyse-project/vke/analysis/figures/zoom-bars9-12.png` | `audio-analyse-project/vke/analysis/figures/zoom-bars-9-12.png` | 图表名补连字符, 保持 kebab-case |
| `audio-analyse-project/vke/docs/wenever-beat-segments.md` | `audio-analyse-project/vke/docs/we-never-beat-segments.md` | 文档名拆分曲名复合词 |
| `audio-analyse-project/vke/docs/wenever-usage-guide.md` | `audio-analyse-project/vke/docs/we-never-usage-guide.md` | 文档名拆分曲名复合词 |
| `audio-analyse-project/vke/audio/WeNever.mp3` | `audio-analyse-project/vke/audio/we-never.mp3` | 本地忽略副本同步改名 |
| `audio-analyse-project/whatif/audio/ELECTROSOULS.mp3` | `audio-analyse-project/whatif/audio/electrosouls.mp3` | 本地忽略副本同步改名 |

## 派生命名同步

- vke 资产包名与压缩包名由 `vke-wenever-bgm-package-v1.0.0` 改为 `vke-we-never-bgm-package-v1.0.0`。
- vke 分析脚本的临时解码缓存名由 `WeNever_44k_mono.wav` 改为 `we-never-44k-mono.wav`。

## 全量审计后的保留边界

- `README.md`, `README_en-US.md` 与 `AGENTS.md`, `AGENTS.project.md` 系列文件名保持不变。
- `SKILL.md`, `LICENSE`, `COPYRIGHT`, `.gitignore`, `.nvmrc` 等约定入口文件名保持不变。
- `agent-video-driver/templates/preset-skeleton/`, `preset.md`, `genre.md`, `arrange.txt`, `theme.py`, `scene_module.py` 等模板契约文件名保持不变。
- `docs/how2new.template.md` 与 `audio-analyse-project/docs/how2new.audio-analyse-project.md` 作为既有规范入口文件名保持不变。
- `site/` 下的 Nuxt, Vue, TypeScript 文件遵循框架约定, 例如 `app.vue`, `pages/index.vue`, `components/*.vue`, `composables/use*.ts`, `package.json`, `nuxt.config.ts`, `version.ts`。
- 其余已审计文件均满足对应类型的小写 kebab-case 或 snake_case 规则, 包括 `.github/workflows/*.yml`, `agent-video-driver/references/*.md`, `agent-video-driver/scripts/*.py`, `agent-video-driver/templates/**`, `audio-analyse-project/**` 与 `site/resource/**`。