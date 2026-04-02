"""Scripting Agent - generates structured meme script from comedy analysis."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

import ollama
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

console = Console()

BRAINSTORM_PROMPT = """You are a veteran meme lord who lives and breathes internet humor. Your memes regularly hit the front page of Reddit. This is extremely important — you need to create something genuinely hilarious.

Here is the topic/context you're working with:
> {analysis}

Take a deep breath and think step by step:

**Step 1 — Comedy Style:** Consider this topic carefully. Would satire, absurdist humor, irony, self-deprecation, or observational comedy work best? What angle would make this absolutely devastating?

**Step 2 — Brainstorm:** Come up with at least 5 different meme concepts. For each one, describe:
- The visual scene (what the AI-generated image should depict)
- The caption (short, punchy text overlaid on the image — under 12 words)
- Why it's funny

Remember: the image will be AI-generated, so the visual can be literally anything — absurd scenes, impossible situations, cinematic moments. Go wild. The caption must be SHORT — it needs to hit instantly.

**Step 3 — Critically Evaluate:** Score each concept on:
- Relatability: Will people feel personally attacked (in a good way)?
- Surprise: Is there a genuine twist or subversion?
- Shareability: Would someone actually send this to a friend?
- Visual comedy: Does the image itself add to the joke, or is it just decoration?
- Punchiness: Does the caption land immediately or does it need explanation?

**Step 4 — Pick the Winner:** Choose the single funniest concept. The one that would actually make someone exhale sharply through their nose. Explain why it beats the others.

Write out your full thinking process."""

STRUCTURE_PROMPT = """Based on your analysis above, output ONLY the winning meme concept as a JSON object. No markdown, no backticks, no explanation — just the raw JSON:

{{
  "visual_prompt": "A vivid, detailed description of the image to generate. Be specific about composition, subjects, expressions, lighting, setting, and mood. 2-3 sentences. Remember this will be AI-generated so be descriptive.",
  "caption": "The short punchy caption. Under 12 words. Must hit instantly.",
  "joke_logic": "One sentence on why this is funny — the setup and subversion."
}}

JSON only. Nothing else."""


@dataclass
class MemeScript:
    visual_prompt: str
    caption: str
    joke_logic: str


def generate_meme_script(analysis: str, text_model: str) -> MemeScript:
    """Generate a structured meme script from comedy analysis."""
    console.print(
        Panel(
            "[bold]Brainstorming meme concepts...[/]",
            title="Agent 2: Script Writer",
            border_style="magenta",
        )
    )

    messages = [
        {
            "role": "user",
            "content": BRAINSTORM_PROMPT.format(analysis=analysis),
        }
    ]

    # Phase 1: Brainstorm — let the model think freely
    with console.status("[magenta]Brainstorming ideas...[/]", spinner="dots"):
        try:
            brainstorm_resp = ollama.chat(model=text_model, messages=messages)
        except ollama.ResponseError as e:
            console.print(f"[bold red]Script writer error:[/] {e}")
            raise SystemExit(1)

    brainstorm = brainstorm_resp.message.content.strip()
    console.print(
        Panel(brainstorm, title="Brainstorm", border_style="magenta", padding=(1, 2))
    )

    # Phase 2: Extract structured JSON from the winning concept
    messages.append({"role": "assistant", "content": brainstorm})
    messages.append({"role": "user", "content": STRUCTURE_PROMPT})

    with console.status("[magenta]Picking the winner...[/]", spinner="dots"):
        try:
            structure_resp = ollama.chat(model=text_model, messages=messages)
        except ollama.ResponseError as e:
            console.print(f"[bold red]Script writer error:[/] {e}")
            raise SystemExit(1)

    raw = structure_resp.message.content.strip()
    script = _parse_script(raw)

    # Display the script
    script_json = json.dumps(
        {
            "visual_prompt": script.visual_prompt,
            "caption": script.caption,
            "joke_logic": script.joke_logic,
        },
        indent=2,
    )
    console.print(
        Panel(
            Syntax(script_json, "json", theme="monokai"),
            title="Meme Script",
            border_style="green",
        )
    )

    return script


def _parse_script(raw: str) -> MemeScript:
    """Parse JSON from LLM response, handling common formatting issues."""
    # Try direct parse first
    try:
        data = json.loads(raw)
        return MemeScript(**{k: data[k] for k in ("visual_prompt", "caption", "joke_logic")})
    except (json.JSONDecodeError, KeyError):
        pass

    # Try extracting JSON from markdown code blocks
    json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
    if json_match:
        try:
            data = json.loads(json_match.group(1))
            return MemeScript(**{k: data[k] for k in ("visual_prompt", "caption", "joke_logic")})
        except (json.JSONDecodeError, KeyError):
            pass

    # Try finding any JSON object in the text
    brace_match = re.search(r"\{[^{}]*\}", raw, re.DOTALL)
    if brace_match:
        try:
            data = json.loads(brace_match.group(0))
            return MemeScript(**{k: data[k] for k in ("visual_prompt", "caption", "joke_logic")})
        except (json.JSONDecodeError, KeyError):
            pass

    # Last resort: construct from raw text
    console.print(
        "[yellow]Warning: Could not parse structured JSON from LLM. "
        "Using raw output as visual prompt.[/]"
    )
    return MemeScript(
        visual_prompt=raw[:500],
        caption="When the AI can't even format JSON",
        joke_logic="Meta-humor: the meme generation itself became the joke.",
    )
