"""Reviewer Agent - critiques the meme joke with a score and commentary."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

import ollama
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()

REVIEW_PROMPT = """You are a professional meme critic and comedy judge. Review this meme concept:

Caption: {caption}
Visual Description: {visual_prompt}
Joke Logic: {joke_logic}

Rate this meme and respond with ONLY a valid JSON object (no markdown, no backticks):
{{
  "score": <number 1-10>,
  "comment": "Your witty judge's critique in 2-3 sentences. Be honest but entertaining."
}}

Scoring guide:
- 1-3: Cringe, forced, or nonsensical
- 4-5: Meh, seen better on Facebook
- 6-7: Solid, would upvote on Reddit
- 8-9: Gold, saving this one
- 10: Legendary, internet history material

JSON only. No other text."""


@dataclass
class ReviewResult:
    score: int
    comment: str


def review_meme(
    caption: str,
    visual_prompt: str,
    joke_logic: str,
    text_model: str,
) -> ReviewResult:
    """Have a text model critique the meme concept."""
    console.print(
        Panel(
            "[bold]Reviewing meme quality...[/]",
            title="Agent 4: Meme Critic",
            border_style="red",
        )
    )

    with console.status("[red]Judge is deliberating...[/]", spinner="dots"):
        try:
            response = ollama.chat(
                model=text_model,
                messages=[
                    {
                        "role": "user",
                        "content": REVIEW_PROMPT.format(
                            caption=caption,
                            visual_prompt=visual_prompt,
                            joke_logic=joke_logic,
                        ),
                    }
                ],
            )
        except ollama.ResponseError as e:
            console.print(f"[bold red]Reviewer error:[/] {e}")
            return ReviewResult(score=0, comment=f"Review failed: {e}")

    raw = response.message.content.strip()
    result = _parse_review(raw)
    _display_review(result)
    return result


def _parse_review(raw: str) -> ReviewResult:
    """Parse review JSON from LLM response."""
    for attempt_text in [raw, *_extract_json_candidates(raw)]:
        try:
            data = json.loads(attempt_text)
            score = int(data.get("score", 5))
            score = max(1, min(10, score))
            comment = str(data.get("comment", "No comment provided."))
            return ReviewResult(score=score, comment=comment)
        except (json.JSONDecodeError, ValueError, TypeError):
            continue

    # Fallback: try to find a number and use rest as comment
    nums = re.findall(r"\b(\d{1,2})\b", raw)
    score = int(nums[0]) if nums else 5
    score = max(1, min(10, score))
    return ReviewResult(score=score, comment=raw[:200])


def _extract_json_candidates(text: str) -> list[str]:
    """Extract possible JSON strings from text."""
    candidates = []
    # From code blocks
    for m in re.finditer(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL):
        candidates.append(m.group(1))
    # Any braced object
    for m in re.finditer(r"\{[^{}]*\}", text, re.DOTALL):
        candidates.append(m.group(0))
    return candidates


def _display_review(result: ReviewResult) -> None:
    """Display the review with a visual score bar."""
    score = result.score
    if score >= 8:
        color = "green"
        verdict = "FIRE"
    elif score >= 6:
        color = "yellow"
        verdict = "SOLID"
    elif score >= 4:
        color = "white"
        verdict = "MID"
    else:
        color = "red"
        verdict = "OOF"

    filled = "█" * score
    empty = "░" * (10 - score)
    bar = f"[{color}]{filled}[/]{empty}"

    review_text = Text()
    review_text.append(f"\n  Score: {score}/10  ", style=f"bold {color}")
    review_text.append(f"[{verdict}]\n\n", style=f"bold {color}")

    console.print(
        Panel(
            f"  {bar}  {score}/10  [{color}][{verdict}][/{color}]\n\n"
            f"  [italic]{result.comment}[/]",
            title="Judge's Verdict",
            border_style=color,
        )
    )
