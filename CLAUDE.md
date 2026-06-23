# MediaMate for OpenClaw

UM Bachelor of Media Studies — MediaMate skill toolkit for poster audit/generation, reporting, storyboard, and media utilities. Skills are in SKILL.md files throughout this repo.

## How skills work here

Read the relevant SKILL.md before doing any task:
1. Read `SKILL.md` (top-level) — shared design rules, banned words, MCP setup
2. Read the pillar SKILL.md for the task type
3. Read the leaf SKILL.md for the specific subtask
4. Drop inputs in `assets/samples/`, outputs in `assets/outputs/`

## Available skills

| Skill | Invoke when | SKILL.md |
|---|---|---|
| **News Quality Report** | Student asks to audit/grade/review a news article they wrote | `reporting/news-quality/SKILL.md` |
| **Trend Report** | Student asks for a trend analysis or PR/comms brief on a topic | `reporting/trend/SKILL.md` |
| **Video Report** | Student asks to audit a video they produced | `reporting/video/SKILL.md` |
| **Poster Audit** | Student asks to audit/grade/review a poster they designed | `reporting/poster/SKILL.md` |
| **Poster Generation** | Student asks to create a new poster | `poster/generate/SKILL.md` |

## Setup (run once)

One venv for the whole repo:
```bash
bash setup.sh
```

This creates `.venv/` at the repo root with all dependencies. Run scripts with `.venv/bin/python3` or activate first with `source .venv/bin/activate`.

The video audit skill also uses the `video-toolkit` plugin (`~/.claude/skills/video-toolkit/`) which has its own separate venv — `setup.sh` will guide you through that step.

## Quick-start: Trend Report

Trigger phrases:
- "run a trend report on [topic]"
- "trend analysis on [topic]"
- "what's trending about [topic]"
- "PR brief on [topic]"
- "brief me on [topic] trend"

**What to do:**
1. Read `reporting/trend/SKILL.md` — follow its 7-step workflow exactly
2. Run `.venv/bin/python3 reporting/trend/analyze.py "<topic>" --days 7` for quantitative metrics
3. Use WebSearch to find 3 recent articles — qualitative context
4. Score 4 dimensions, compile `findings.json`
5. Run `.venv/bin/python3 reporting/trend/build_report.py findings.json output.html`
6. Open `output.html` in browser

## Quick-start: News Quality Report

Trigger phrases:
- "check my article"
- "audit my news"
- "grade my news writing"
- "review my article"
- "run news quality check on [file]"

**What to do:**
1. Read `reporting/news-quality/SKILL.md` — follow its 7-step workflow exactly
2. Run `.venv/bin/python3 reporting/news-quality/analyze.py <article.txt>` for quantitative metrics
3. Do qualitative analysis yourself (structure, tone, bias, claims via web search)
4. Compile `findings.json` using the schema in the SKILL.md
5. Run `.venv/bin/python3 reporting/news-quality/build_report.py findings.json output.html article.txt`
6. Open `output.html` in browser

## Writing rules (apply to all report text)

No: delve, leverage, unlock, robust, seamless, em-dash appositives, "it is worth noting", "in conclusion"
Plain, direct, active voice. Malaysian/SEA context where relevant.

## Python

Use `python3` not `python`. Scripts live in `reporting/<skill>/` and `utility/<tool>/`.

## Assets

- Inputs: `assets/samples/`
- Outputs: `assets/outputs/`
