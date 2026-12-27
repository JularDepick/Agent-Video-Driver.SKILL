<div align="center">

# Agent-Video-Driver.SKILL

[![Version](https://img.shields.io/badge/Version-0.3.0-green)](https://github.com/JularDepick/Agent-Video-Driver.SKILL/tree/v0.3.0)
[![Copyright](https://img.shields.io/badge/Copyright-JularDepick-0066AA)](./COPYRIGHT)
[![License](https://img.shields.io/badge/License-Apache--2.0-yellow)](./LICENSE)

[English](./README_en-US.md) |
[简体中文](./README.md)

</div>

---

## What's this?

A SKILL that enables your Agent to generate videos using script-based tools, without the need for video models.

It uses no stock library and no editing software. The picture is computed frame by frame in code, the score is synthesized in code, and FFmpeg does the final encoding. The look comes from motion design, so every frame is reproducible and every beat cut is verifiable.

It covers general content: explainers, product promos, data animations, intros and outros, year-in-review pieces.

The core artifact is [`agent-video-driver`](./agent-video-driver), a SKILL bundle you can drop into your skills directory.

## What it does

| Capability | Description |
|:---:|:---|
| Prompt scaffolding | One shared brief plus a seven-module prompt per stage (role / context / task / specs / style / avoid / check). Subagents receive only the brief and the current stage prompt, so their context stays clean |
| Content and compliance floor | Every fact traces to a source and is dropped otherwise, every asset license is checked by hand and credited, no AI-drawn faces and AI content is labelled, and the picture depends only on time with seeded randomness. Brand colours are measured rather than guessed, every number on screen is reconciled against the code, and source material carrying personal data goes through three-layer redaction with an auto-derived term blacklist |
| Copy and pacing | Opening grammar, a quantified reading-speed model for on-screen text, a characters-per-second diagnostic band (below 4 the screen is empty, above 16 nobody can finish it), information-density conservation (at most 9 units per screen, N x I x D held constant across a split), three-act proportions and retention steps, narrative through-lines, and key lines landing on the bar where the music changes energy |
| Beat sync | Three layers of alignment (structure, events, sound effects), a per-beat duty table inside each segment, and two complementary verification methods: whole-film motion peaks and per-anchor frame pairs |
| Picture engine | Supersampled anti-aliased canvas, easing and beat primitives, font size solved from a target width, cap-height alignment, tracking and per-glyph stagger, landing impact, glow and additive bloom, reusable UI components, external images (product shots, logos and UI screenshots, with rounded corners and a soft drop shadow), and a transition catalogue from hard cuts to mask-and-reveal and in/out-of-frame moves; overflow and overlap of container and image boxes have no automatic check and must be verified by hand, and the mask-reveal class of transitions has no automatic check either |
| 3D and print | Pure-Python 3D point-cloud rendering with hidden-line engraving; a print and riso route with paper stock, halftone screens, separations, multiply overprint and misregistration |
| Performance figures | A per-frame cost probe times one frame in four parts (Pillow vector and text, numpy post-processing, 3D point cloud, PNG write) and reports absolute milliseconds, their shares and an operator reference table; quotes are derived from your own measured complexity rather than the nominal figure, and the criteria for what to optimise and what to leave alone are written down |
| Ability limits | A boundary sheet split across picture, sound, data, language and delivery, each into "can do / can do with a workaround / cannot"; the intake sheet carries a mandatory gap declaration that walks it against every feature you asked for, and anything in the "cannot" column is put to you for a decision instead of being quietly downgraded |
| Look deck | 31 ready-to-apply looks; by default three visibly different candidates are written into the project as `STYLE_candidates.md` and handed to the user to pick from (reproducible, with an exclude list for the previous film; a single random draw is only the fallback when the user says "you decide"), and after the pick `--style <id> --write .` writes `STYLE.md`; the two deck tables are checked for matching ids, names and tone bands by `style_lottery.py --check` |
| Score engine | Orchestral and electronic voice libraries; arrangement is set bar by bar through an intent table (blank, drive, full, break, fall, out) so sections keep their own shape instead of cycling an orchestration table per cut; a warm mastering chain that includes oversampled true-peak limiting, and two low-memory routes: downsampled synthesis or chunked render with concat |
| Sound design and foley | The three layers are fixed in the storyboard as a sound design table (ambience, foley, music state); foley is synthesised in code (14 timbres with a peak table) and any cue can be replaced by user material; the script self-checks density, noise-whoosh count and the longest silences; no noise whooshes on transitions, about half the cuts left deliberately empty |
| Audio back into the picture | Per-frame RMS envelope, smoothed envelope, four band ratios and a per-bar curve exported frame-indexed, so scene elements can ride the music's real dynamics instead of only the beat grid; a frame-rate mismatch fails loudly; the same curve suggests the bars to anchor key lines on, so anchors are measured before they are pinned |
| User-supplied music | Beat-grid detection, seamless-loop search, bar-accurate cutting with the grid preserved, and a re-measure of the grid afterwards |
| Vision-free verification | Character-map composition checks (ink mode for bright scenes, gradient mode for line art), before/after frame comparison, a per-screen final check table before encoding (act number, p95 and p99 as the two-tier dark check, unique-colour count and saturation, with automatic blank-frame and flat-frame verdicts), a screen-to-act-to-scene-function lookup, contact sheets, GIF motion previews, brightness measurement with multi-input and markdown output, glyph inspection from the plan and scene source, a static layout check that tests real ink boxes pairwise for collisions and out-of-bounds (text calls only, not containers, so card overflow needs a separate look), an ink-coverage check that answers "is there actually text in this box", a difference against the bare background that catches defects present on every frame, redaction scanning, standalone PSNR re-measurement, and true peak measured back from the delivered file |
| Encoding | Frame encoding, mixdown, loudness normalisation, true-peak acceptance, stream and quality checks; bt709 colour tags and a fixed GOP written explicitly, with the tags and audio/video length re-read from the delivered file; two frame-integrity gates (a byte-size sweep of the frames directory before encoding, a check of the decoded frame count afterwards) that catch frames whose file exists but whose contents were never finished; the exit-code semantics are identical across both encoding routes (0 success / 2 usage error / 3 awaiting confirmation / 4 should block / 5 true-peak failure / 6 frame-integrity failure / 7 state mismatch / 8 encode or mix failure / 9 stream-info failure / 10 loudness failure / 11 PSNR failure / 130 interrupted), ready to be written into automated checks (full table: `EXIT_MEANING` in `agent-video-driver/scripts/video_conf.py`); long films take the batched route with resume, `--redo` for selected batches, a read-only progress front end that polls the state file, and pre-flight interception of frame holes and batch mismatches; optional hardware encoders, plus an encode-route benchmark that separates decode, filter and encode costs first |
| Process safety gates | Three confirmation sheets asked at the moment each answer is needed instead of one pass up front: the brief sheet (topic, audience, what the viewer takes away, words that must or must not appear, own material, duration band, aspect, fps, batching or not, author credit, delivery file name, output directory, delivery form, delivery language, additional deliverables, brand three questions, capability gap declaration), the coverage and structure sheet (sourced knowledge points, two or three coverage options with a structure skeleton, emphasis split, duration correction), and the look and score sheet (three candidate style images with a recommendation, score auditions, palette, BPM, confirmation mode); every item offers two to four named paths plus a recommendation, and nothing is silently defaulted; then a separate gate before the full render and before the final assembly; heavy steps probe cores, load, memory and disk first and run within the recommended limits instead of claiming every core; any node that needs a user decision hands over the artifact path before asking |
| Cross-platform fonts | Cross-platform detection for CJK and monospace fonts: environment-variable directory, fc-list and system font folders in three tiers, with a generated `FONT_PATH` snippet; parallel rendering spawns one process per frame range with the frames directory and count taken from the scene module |
| Aspect adaptivity | The rendering engine supports 16:9 / 9:16 / 1:1 presets plus custom even dimensions; component coordinates derive from the canvas short side, so portrait and square are fully composed layouts rather than crops; resource budgets scale with canvas area |
| Project scaffolding | One command to start a project: create the tree, copy the scripts in as a self-contained set, generate the skeletons (brief, stage prompt, the three confirmation sheets, screen script, storyboard, credits) and fill in the project-root `theme.py` (identity, time grid, canvas, palette, type and act table in one place, which the scene module reads first and falls back from if removed); `--aspect` sets the canvas, written into theme.py along with `--bpm --dur --fps`. The candidate style list is not generated at project start; it is written later in stage 3 by `style_lottery.py --write` |

## Workflow

```
0 probe -> 1 brief and prompts -> 2 content and copy -> 3 look and storyboard
  -> 4 score first -> 5 segmented render -> 6 per-screen final check -> 7 encode -> 8 objective acceptance
```

Each stage lands an inspectable artifact before the next one starts. The first three stages involve the user, either step by step, in a single confirmation pass, or hands-off (with every fork and its reason recorded in the storyboard).

The delivery checkpoints are never skipped: coverage and structure are chosen by the user first; three visibly different look candidates are each given one sample image of the same content with a topic-bound recommendation for the user to pick; the palette is decided by the user (pick from three to five hue directions, or give a primary colour); two or three eight-second score auditions pick the instrument palette; and a roughly ten-second opening preview with its audio track is handed over by path before the full render. Every checkpoint delivers the artifact before asking anything; a still frame cannot stand in for rhythm and transitions.

## Quick start

Open your agent in an empty directory and say:

```
Use the agent-video-driver skill to turn <your topic> into a <duration> video
```

The agent will first report the cost (tokens, intermediate frames, render time, machine load, exclusive use of the session) and ask for consent before probing the environment and writing the storyboard.
Before the full render, and again before the final assembly, it asks a second time and shows you the resource probe together with the limits it intends to use.

To walk through it by hand, run these from inside the skill directory:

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
powershell -ExecutionPolicy Bypass -File scripts\assemble.ps1 -Frames temp\frames_proj -Audio audio\score.wav -Out out\final.mp4 -ProbeOnly
powershell -ExecutionPolicy Bypass -File scripts\assemble.ps1 -Frames temp\frames_proj -Audio audio\score.wav -Out out\final.mp4 -ConfirmAssembly
python scripts/qa.py out/final.mp4 --plan temp/plan.json
```

`new_project.py` copies the scripts in as a self-contained set and generates the skeletons, so the rest runs from inside the project directory. When starting a project by hand, copy `script.md` and `scene_module.py` out of `templates/` before filling them in, as described in `templates/screen-script.md` and `templates/scene_module.py`.
On machines with only Windows PowerShell 5.1, never write `pwsh` (it does not exist there), and always pass `-ExecutionPolicy Bypass`, otherwise the default execution policy blocks unsigned scripts. Keep the `-File` form if you switch to `pwsh`.
For a long film, replace the last two commands with the batched route and watch progress in a second terminal:

```
python scripts/assemble_core.py --frames temp\frames_proj --audio audio\score.wav --out out\final.mp4 --batches 8 --preset medium --yes
python scripts/assemble_progress.py --watch
```

## Requirements

| Dependency | Used for | If missing |
|:---:|:---|:---|
| Python 3 | All scripts | Nothing runs |
| numpy | Background rendering, score synthesis, acceptance metrics | No rendering or synthesis |
| Pillow | Drawing and frame export | No rendering |
| FFmpeg and FFprobe | Encoding, mixdown, frame extraction, quality checks | No video output |
| CJK fonts | On-screen text | CJK glyphs render as tofu boxes |
| zstandard | Optional, token stats only | No cost caption in the end card |

The default route needs no browser, no Node.js and no stock library. `python scripts/check_env.py` reports item by item whether the current environment can run.

## Installation

Copy the [`agent-video-driver`](./agent-video-driver) directory at the repository root into your skills directory. Discovery depth is one level.

The skill has two layers: the general workflow binds no genre, and `templates/<id>/` holds optional video presets (bundled: `vke` slide-style explainer and `whatif` alternate-history map speculation). Start a project with `--preset <id>`; see `docs/how2new.template.md` to add one.

You can also download `Agent-Video-Driver.SKILL*.zip` from [Releases](https://github.com/JularDepick/Agent-Video-Driver.SKILL/releases); the `agent-video-driver/` it unpacks to is ready to use as is.

Or hand this line to any coding agent:

```
Install the agent-video-driver skill from https://github.com/JularDepick/Agent-Video-Driver.SKILL
```

## Audio analysis projects

`audio-analyse-project/` holds the BGM analysis assets associated with the video presets and is tracked in full with the main repository. The canonical BGM is stored once under the matching preset's `bgm/` directory. Use the links below for each project's project doc and user README (these project documents are currently available in Chinese only):

- VKE audio analysis project: [project doc (Agent)](./audio-analyse-project/vke/AGENTS.project.md) | [README (human)](./audio-analyse-project/vke/README.md)
- Whatif audio analysis project: [project doc (Agent)](./audio-analyse-project/whatif/AGENTS.project.md) | [README (human)](./audio-analyse-project/whatif/README.md)
- Guide for adding an audio analysis project: [how2new.audio-analyse-project.md](./audio-analyse-project/docs/how2new.audio-analyse-project.md)

## Repository layout

See [filename-mapping.md](./docs/filename-mapping.md) for the filename normalization map.

Repository:

```
Agent-Video-Driver.SKILL/
├── .github/                    # GitHub Actions workflows
├── site/                       # Project site, see site/README.md
├── agent-video-driver/         # Core artifact, the skill bundle
├── audio-analyse-project/      # Audio analysis projects, see links above
├── docs/                       # Version docs are not created by default (v*-*.md git-ignored); holds how2new.template.md (how to add a preset) and filename-mapping.md (filename map)
├── COPYRIGHT                   # Copyright file
├── LICENSE                     # License file
├── README.md                   # Chinese README
└── README_en-US.md             # English README
```

Inside the skill:

```
agent-video-driver/
├── SKILL.md                    # Entry: consent gates, nine-stage workflow, content floor, engineering rules, acceptance
├── references/                 # Deeper documents, read on demand
├── scripts/                    # Scripts to reuse or copy
└── templates/                  # General skeletons plus presets: top level is general, <id>/ are video presets, preset-skeleton/ is the preset starter
```

Section ten of `SKILL.md` carries the reading order for the reference documents. Only that table defines the order, so no file name carries a number.

## What it cannot do

Both the picture and the score are computed in code, and that single decision caps the ability surface at both ends. Confirm these before you commission a piece:

| Cannot do | Concretely |
|:---:|:---|
| Drawing something that looks like a thing | People and characters, live-action footage, hand-drawn brush texture or watercolour, web or DOM rendering, real 3D material rendering, particle systems and fluid simulation |
| Photo montages | Single images work (product shots, logos, UI screenshots), but there is no album organisation, Ken Burns moves or photo-to-photo transition choreography |
| Any genre of music | The score covers two timbre families, orchestral and keyboard-electronic; rock, jazz, chiptune and world music are out of reach. Bring your own track and it will be cut bar by bar, with tempo and pitch shifting |
| Feeding it data files | No CSV or JSON reader, so chart data has to be written into the scene module; no live data binding either |
| Every language | The font table has no Arabic or Devanagari candidates and no vertical typesetting; Chinese and Latin mix fine |
| Delivering an editable project | You get a finished film, not an AE / PR / Figma project |

Three more things work but need a detour: silent-loop delivery (the encode scripts have no switch to drop the audio track), hard subtitles (the subtitle stream has to be added by hand), and custom fonts (edit theme.py in the project root yourself).

Three more blind spots arrive with external images: image boxes get no automatic overflow or overlap check (the layout check only looks at text), text inside a pasted screenshot or photo is not covered by the redaction scan (it only sweeps text files), and the act of pasting leaves no trace (licensing and credits rely on credits.md and the storyboard).

The full matrix lives in `references/limits.md` inside the skill. Before starting, the agent walks it item by item as item 17 of the intake sheet, and anything that lands in the "cannot" column is raised with you first instead of being quietly downgraded into something else.

## Design tradeoffs

- **Code-rendered rather than generative**: the picture and the score are computed, so the same frame renders identically every time, beat cuts are quantifiable, and a change is a parameter change. The cost is a bounded visual range, unsuited to live-action footage or on-camera people
- **Score first**: fixing the music fixes the timeline, so picture cuts follow score cuts and no post-hoc alignment is needed
- **The look is offered as candidates, not decided for you**: the engine can make very different films but left to itself keeps making its loudest one, so by default three visibly different candidates are drawn from the deck, each rendered on the same content with a topic-bound recommendation for you to pick from, and more than half the deck is quiet; a single random draw is only the fallback when you say "you decide"
- **Verification without vision**: most agents cannot see what they rendered, so acceptance rests on quantifiable substitutes, and the agent states plainly that the look still needs human review
- **No external dependencies**: Python standard library plus numpy plus Pillow plus FFmpeg. Offline, version-controlled, no surprises

## Copyright

Copyright &copy; 2026 JularDepick

See [COPYRIGHT](./COPYRIGHT) for details.

## License

This repository uses the [Apache-2.0](./LICENSE) license.

## Links

- Open-source local-first conversational AI video editor with a multi-track timeline: https://github.com/0xsline/OpenChatCut/
- An agent-director skill library of 43 film styles, each with a purely code-made short film, plus directing and technique guides: https://github.com/lemomo-ai/lemo-opuscar/
- Agent video skill with two visual styles, one each: https://github.com/tuzhechen2005/opus-video-skills/
- Best-practice skill library for the Remotion video framework: https://github.com/buainoai/remotion-skills/
- Agent skill that renders motion-graphic films from pure code: https://github.com/HRuiCcc/RuiC-motion-reel/
- Agent skill that turns one topic into a knowledge explainer video: https://github.com/Win-Hao/knowledge-video/

## Iteration notes

The skill in this project is iterated by an Agent, and the workflows and design ideas of the repositories under [#Links](#links) were studied along the way, with iterative "measure, feedback, refine" passes across multiple real productions.
