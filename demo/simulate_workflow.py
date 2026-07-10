"""
Weekly Research Workflow — standalone demo of the 3-agent pipeline, using
OpenAI's GPT models (matches this project's openclaw.json, which points
research-agent/report-agent at "openai/gpt-5.5" and planning-agent at the
cheaper "openai/gpt-5.4-mini").

Usage:
    export OPENAI_API_KEY=sk-...
    python simulate_workflow.py --model gpt-5.5
    python simulate_workflow.py --model gpt-5.4-mini

Uses OpenAI's Responses API (POST /v1/responses), the current recommended
endpoint for GPT-5.x models; Chat Completions still works as a legacy path
if you'd rather swap `call_gpt()` for that shape.

Note: the "web search" step below uses a small fixture of sample article
snippets (SAMPLE_SOURCES) instead of a live web search API. This mirrors
what the research-agent would receive back from OpenClaw's
tools.web.search / tools.web.fetch tool calls in a real deployment —
swap `fetch_sources()` for a real search call to go live.
"""

import argparse
import json
import time
import urllib.request

API_URL = "https://api.openai.com/v1/responses"

USER_MESSAGE = "Prepare my weekly research summary and list three tasks for next week."

SAMPLE_SOURCES = [
    {
        "title": "Small On-Device Language Models: A 2026 Survey",
        "source": "arXiv preprint",
        "date": "2026-06-30",
        "url": "https://arxiv.org/abs/xxxx.xxxxx",
        "snippet": (
            "Surveys sub-3B parameter models for on-device use, reporting that "
            "quantization-aware training closes most of the gap to fp16 baselines "
            "on reasoning benchmarks, while latency on mid-range phones drops "
            "roughly 40% versus 2025 models. The authors flag evaluation leakage "
            "as an open concern across the surveyed benchmarks."
        ),
    },
    {
        "title": "Agentic Tool-Use Failures in Long-Horizon Tasks",
        "source": "Conference paper",
        "date": "2026-06-25",
        "url": "https://example-conf.org/paper123",
        "snippet": (
            "Studies 500 multi-step agent runs and finds most failures come from "
            "premature task-completion claims rather than tool-call errors "
            "themselves, and that adding an explicit verification step before "
            "the final answer cuts failure rate by about a third."
        ),
    },
]

SYSTEM_PROMPTS = {
    "research-agent": (
        "You are the Research Agent for a personal assistant. Summarize the "
        "given sources: 1-sentence why-it-matters, 3 key findings, 1 open "
        "question, per source. Be concise and skeptical; do not invent facts "
        "not present in the source text."
    ),
    "planning-agent": (
        "You are the Planning Agent. Read the research summary below and "
        "extract 3 concrete, prioritized tasks for next week. Do not invent "
        "deadlines that are not stated or clearly implied. Output as a short "
        "checklist with priority (High/Medium/Low)."
    ),
    "report-agent": (
        "You are the Report Agent. Combine the research summary and the task "
        "list into ONE short chat message (<250 words): a 2-3 sentence plain "
        "overview (no headers), a 'What I read' section, and a 'Your tasks' "
        "section. This is a Telegram message, not a document."
    ),
}


def call_gpt(model, system, user_content, api_key):
    body = json.dumps(
        {"model": model, "instructions": system, "input": user_content}
    ).encode()
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={
            "content-type": "application/json",
            "authorization": f"Bearer {api_key}",
        },
    )
    t0 = time.time()
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read())
    elapsed = time.time() - t0
    text = data.get("output_text")
    if not text:
        chunks = []
        for item in data.get("output", []):
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    chunks.append(c.get("text", ""))
        text = "".join(chunks)
    usage = data.get("usage", {})
    return text, elapsed, usage


def fetch_sources():
    # Swap this for a real tools.web.search + tools.web.fetch call in production.
    return SAMPLE_SOURCES


def run(model, api_key):
    print(f"\n=== Running weekly workflow with model: {model} ===")
    print(f"[Telegram] User -> assistant: {USER_MESSAGE}\n")

    sources = fetch_sources()
    sources_text = "\n\n".join(
        f"Title: {s['title']} ({s['source']}, {s['date']})\n{s['snippet']}\nURL: {s['url']}"
        for s in sources
    )

    print("[Gateway] Routed to research-agent (skill: web-research-summarize)")
    research_out, t1, u1 = call_gpt(model, SYSTEM_PROMPTS["research-agent"], sources_text, api_key)
    print(research_out)
    print(f"-- {t1:.2f}s, tokens in/out: {u1.get('input_tokens')}/{u1.get('output_tokens')}\n")

    print("[Gateway] Handed off to planning-agent (skill: task-extraction)")
    planning_out, t2, u2 = call_gpt(model, SYSTEM_PROMPTS["planning-agent"], research_out, api_key)
    print(planning_out)
    print(f"-- {t2:.2f}s, tokens in/out: {u2.get('input_tokens')}/{u2.get('output_tokens')}\n")

    print("[Gateway] Handed off to report-agent (skill: weekly-report-generation)")
    combined = f"RESEARCH SUMMARY:\n{research_out}\n\nTASK LIST:\n{planning_out}"
    report_out, t3, u3 = call_gpt(model, SYSTEM_PROMPTS["report-agent"], combined, api_key)
    print(f"[Telegram] assistant -> User:\n{report_out}\n")
    print(f"-- {t3:.2f}s, tokens in/out: {u3.get('input_tokens')}/{u3.get('output_tokens')}\n")

    total_time = t1 + t2 + t3
    total_tokens = sum((u.get("input_tokens", 0) + u.get("output_tokens", 0)) for u in (u1, u2, u3))
    print(f"=== TOTALS for {model}: {total_time:.2f}s wall time, {total_tokens} tokens ===\n")
    return {"model": model, "total_time_s": round(total_time, 2), "total_tokens": total_tokens}


if __name__ == "__main__":
    import os

    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="e.g. gpt-5.5 or gpt-5.4-mini")
    args = parser.parse_args()
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise SystemExit("Set OPENAI_API_KEY first.")
    run(args.model, key)
