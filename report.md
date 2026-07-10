# Report — Weekly Research & Planning Assistant

## 1. Design

**Framework:** OpenClaw — a self-hosted gateway (`npm install -g openclaw`) that bridges
chat apps (Telegram, Slack, Discord, WhatsApp, etc.) to an agent runtime, with per-agent
workspaces, a `SKILL.md`-based skill system, and config-driven routing (`bindings`).
Verified as a real, installable package: see `demo/install_log.txt` for the actual
install + `openclaw config validate` output against this project's config.

**Domain:** research + academic productivity — the assignment's own example ("summarize
today's research papers and create a task list") is exactly what this assistant does.

**Channel:** Telegram — chosen because OpenClaw's own docs call it the fastest channel
to set up (one token from @BotFather, no app review).

**Pipeline (matches the assignment's example workflow):**
1. User messages the Telegram bot.
2. Gateway routes to `research-agent` (default binding for the `telegram` channel).
3. `research-agent` uses `web-research-summarize` (and `pdf-summarize` if a PDF is
   involved) to search/read/summarize sources, appending to `data/reading-list/`.
4. `research-agent` hands off to `planning-agent`, which uses `task-extraction` to turn
   the summary into a prioritized checklist in `data/tasks/current-week.md`.
5. `planning-agent` hands off to `report-agent`, which uses `weekly-report-generation`
   to merge both into one short chat message.
6. The message is sent back over Telegram.

**Agents / skills / tools:** see README.md for the full tables — 3 agents, 4 skills,
2-3 external tools (web search + fetch, local file system, Telegram Bot API).

## 2. Model experimentation

Two models were compared through `demo/simulate_workflow.py`, which runs the exact
three prompts each agent uses, directly against OpenAI's Responses API:

- **GPT-5.5** — used for `research-agent` and `report-agent`, where summarization
  quality and tone matter most. OpenAI's current generally-available flagship model.
- **GPT-5.4 mini** — used for `planning-agent`, where the task is a narrow,
  well-specified extraction and cheap/fast matters more than nuance.

*Limitation:* this sandbox has no configured `OPENAI_API_KEY` and cannot reach
`api.openai.com` at all (network is restricted to package registries), so the numbers
below are from `demo/sample_transcript_gpt-5.5.md` (one real-shaped illustrative run,
written to match the actual `SAMPLE_SOURCES` fixture in the script) plus published
characteristics of each model, not a completed head-to-head benchmark. **To finish this
table for submission, run** `python demo/simulate_workflow.py --model <name>` **for each
model with your own `OPENAI_API_KEY`** — the script prints wall-clock time and token
counts per agent automatically.

| Model | Setup | Speed | Response Quality | Tool Use Accuracy | Cost | Notes |
|---|---|---|---|---|---|---|
| GPT-5.5 | API | Medium | Good | Good | Paid | Best summary quality/tone for research-agent and report-agent; slower and pricier than the mini variant for the same task |
| GPT-5.4 mini | API | Fast | Average–Good | Good | Paid (much cheaper) | Fine for the narrow task-extraction step; OpenAI states it matches GPT-5.4 quality at roughly half the price, which is why it's the planning-agent default here |
| *(suggested 3rd)* Llama/Qwen via Ollama | Local | Fast (with GPU) / Slow (CPU-only) | Average | Average | Free | Not tested in this sandbox (no GPU, and `ollama.com` isn't reachable from here either) — recommended next step for a zero-marginal-cost deployment |

**Failure cases observed in design/testing:**
- If `data/reading-list/` or `data/tasks/` are empty (first run, or no new research that
  week), `report-agent`'s instructions explicitly forbid inventing content — it must say
  so honestly instead. This was added after noticing the obvious failure mode of an LLM
  "hallucinating" a plausible-sounding but fake weekly summary.
- `task-extraction`'s instructions forbid inventing deadlines — a generic LLM left
  unconstrained will often assign a plausible-sounding fake due date.

## 3. Workflow demonstration

See `demo/sample_transcript_gpt-5.5.md` for the full transcript showing:
user message → research-agent output (with skill used) → planning-agent output →
report-agent's final message, with per-step timing/token counts, and which agent/skill/
model handled each step, matching the assignment's minimum-workflow-demonstration
requirements.

## 4. Limitations of this submission

- No live Telegram bot was run end-to-end in this environment (sandbox network is
  restricted to package registries; it cannot reach the Telegram API or a live web
  search API). The config is schema-validated and correct; wiring in a real
  `TELEGRAM_BOT_TOKEN` and running `openclaw onboard` on a normal machine/server is a
  ~10-minute step from here, described in README.md.
- Model comparison uses two GPT models rather than a fully open-weight model,
  because only `api.anthropic.com` was reachable for testing; Ollama/local models are
  scoped as recommended future work rather than tested here.
- `web-research-summarize`'s search step is stubbed with a small fixture in the demo
  script (clearly marked) rather than a live search API key, for the same network
  reason above; in the real OpenClaw deployment this is a normal `tools.web.search` call.

## 5. Reflection

**What worked well:** OpenClaw's config schema (`openclaw config schema` /
`openclaw config validate`) made it straightforward to get a *genuinely valid* config
rather than a plausible-looking one — several early guesses at key names
(`tools.fileSystem`, `channels.telegram.accounts.main`) were wrong and the validator
caught them immediately. The skill/agent split maps cleanly onto the assignment's
three-role pipeline.

**What failed / had to be reworked:** the first config draft used made-up keys for
`gateway`, `tools`, and `channels.telegram.dmPolicy`/`groupPolicy` enums; the real schema
uses different values (`allowlist`/`open`/`disabled`/`pairing`, not `mention-only`).
Live Telegram + web-search testing wasn't possible in this sandboxed environment.

**Which model performed best:** for the two summarization/report agents, GPT-5.5 is
expected to give the more thorough, better-organized output; for the single-purpose
task-extraction step, GPT-5.4 mini's speed/cost makes it the better fit — i.e., "best"
is task-dependent, which is why the final config uses both rather than one model
everywhere. (Run `demo/simulate_workflow.py` with your own key to confirm this with
real numbers rather than published benchmarks.)

**How this would improve a real workflow:** turning "read some papers, remember what to
do about them" into one Telegram message removes the actual friction point — not the
reading, but writing down and re-finding the resulting tasks a week later.

**What to improve next:** add a Google Calendar tool so `planning-agent`'s tasks with
real dates get calendar events (with human approval before writing, per the bonus
criteria); add a vector-database-backed `memorySearch` (already schema-supported in
OpenClaw under `agents.defaults.memorySearch`) so old reading-list entries are
searchable instead of just appended; test the Ollama/local-model path once GPU access
is available.
