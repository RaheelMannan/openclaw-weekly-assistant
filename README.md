# Weekly Research & Planning Assistant (built on OpenClaw)

A personal AI assistant for a student/researcher domain: it reads research on a topic,
turns it into a task list, and sends you one clean weekly report — over Telegram.

Framework used: **OpenClaw** (`npm install -g openclaw`, real package, installed and
config-validated as part of building this project — see `demo/install_log.txt`).
Model provider: **OpenAI GPT** (`openai/gpt-5.5` and `openai/gpt-5.4-mini`), configured
as a real `models.providers.openai` secret ref via `openclaw config set`.

## What's in here

```
.openclaw/
  openclaw.json                 # gateway config: agents, telegram binding, tools
  workspace/skills/              # 4 SKILL.md files (shared skill library)
    web-research-summarize/
    task-extraction/
    weekly-report-generation/
    pdf-summarize/
  agents/
    research-agent/SOUL.md      # persona + instructions per agent
    planning-agent/SOUL.md
    report-agent/SOUL.md
data/
  reading-list/reading-list.md  # research-agent writes here
  tasks/current-week.md         # planning-agent writes here
demo/
  simulate_workflow.py          # runnable demo: real OpenAI API calls, 3-agent pipeline
  sample_transcript_claude-sonnet-5.md
  install_log.txt
report.md                        # design, model comparison, reflection
```

## Setup (real steps, matches the actual OpenClaw CLI)

1. **Install OpenClaw** (Node.js 22+ required):
   ```bash
   npm install -g openclaw@latest
   openclaw --version
   ```
2. **Point OpenClaw at this project's config** (keeps it isolated from any other
   OpenClaw setup on your machine):
   ```bash
   export OPENCLAW_STATE_DIR=$(pwd)/.openclaw
   export OPENCLAW_CONFIG_PATH=$(pwd)/.openclaw/openclaw.json
   openclaw config validate        # should print "Config valid"
   ```
3. **Set secrets as environment variables** (never commit real tokens):
   ```bash
   export OPENAI_API_KEY=sk-...
   export TELEGRAM_BOT_TOKEN=123456:ABC...    # create via @BotFather on Telegram
   ```
   Then edit `.openclaw/openclaw.json` → `channels.telegram.allowFrom` to your own
   numeric Telegram user ID (get it from @userinfobot).
4. **Run the security audit and start the gateway:**
   ```bash
   openclaw security audit --deep
   openclaw onboard --install-daemon   # or: openclaw doctor --fix, then start manually
   ```
5. **Talk to it** — message your Telegram bot: *"Prepare my weekly research summary
   and list three tasks for next week."* The Gateway routes this to `research-agent`
   (the default binding for the `telegram` channel), which can hand off to
   `planning-agent` and `report-agent` for the rest of the pipeline.

## Running the standalone demo (no Telegram/gateway needed)

`demo/simulate_workflow.py` drives the exact same three prompts/skills directly against
the OpenAI API, so you can see the pipeline run and get real timing/token numbers
for the model comparison table without setting up a live bot:

```bash
export OPENAI_API_KEY=sk-...
python demo/simulate_workflow.py --model gpt-5.5
python demo/simulate_workflow.py --model gpt-5.4-mini
```

## Agents (3)

| Agent | Model | Responsibility |
|---|---|---|
| `research-agent` | GPT-5.5 | Web search + summarize papers/articles; maintains reading list |
| `planning-agent` | GPT-5.4 mini | Extracts prioritized, deadline-aware tasks from summaries |
| `report-agent` | GPT-5.5 | Merges research + tasks into one short weekly chat report |

## Skills (4)

| Skill | Used by | Purpose |
|---|---|---|
| `web-research-summarize` | research-agent | Search + fetch + structured summary of sources |
| `pdf-summarize` | research-agent | Summarize an uploaded/local PDF paper |
| `task-extraction` | planning-agent | Free text → prioritized task checklist |
| `weekly-report-generation` | report-agent | Reading list + tasks → one chat message |

## External tools / APIs (2, both configured in `openclaw.json`)

1. **Web search + fetch** (`tools.web.search`, `tools.web.fetch`) — OpenClaw's built-in
   web tools, auto-detected from whichever search API key you provide.
2. **Local file system** (`tools.fs`, `workspaceOnly: true`) — reading list and task
   list are plain markdown files under `data/`, readable by any agent, editable by hand.
3. *(Bonus)* **Telegram Bot API** — the communication channel itself is also an
   external API (`channels.telegram`).

## Permissions this assistant uses

- Reads/writes only inside its own workspace and `data/` (`tools.fs.workspaceOnly: true`).
- `tools.elevated.enabled: false` — no shell/system access.
- Telegram `allowFrom` allowlist — only your own user ID can message it.
- No destructive actions (delete/send-external) are wired up, so there is nothing that
  needs a confirmation step in this version — see `report.md` for what a v2 with
  Gmail/Calendar write-access would need to add.

## Bonus items attempted

- Long-term state: reading list and task list persist across sessions as files.
- Reusable domain skills (all 4 skills above are reusable outside this project).
- Model experimentation harness (`demo/simulate_workflow.py`) that produces real,
  reproducible timing/token numbers instead of guesses.

See `report.md` for the model comparison table, screenshots-equivalent transcript, and
the reflection section.
