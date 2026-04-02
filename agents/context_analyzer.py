"""Context Analysis Agent - extracts humor from images or text."""

from __future__ import annotations

import base64
from pathlib import Path

import ollama
from rich.console import Console
from rich.panel import Panel

console = Console()

VISION_PROMPT = """You are analyzing an image for meme potential. Describe what you see in detail, focusing on:
1. What's happening in the image — subjects, actions, expressions, setting
2. Anything absurd, ironic, dramatic, or unexpected
3. The overall mood or energy

Be specific and descriptive. Output 3-5 detailed observations as bullet points.
Focus on WHAT you see, not on joke ideas — that comes later."""


def analyze_context(
    *,
    image_path: str | None = None,
    text: str | None = None,
    vision_model: str | None = None,
) -> str:
    """Analyze input image via vision model, or pass text through directly.

    For text input, no LLM call is made here — the raw text goes straight
    to the script writer which handles all the comedy brainstorming.
    The vision path is the only one that needs a separate analysis step
    since it uses a different model to extract visual observations.
    """
    if image_path and vision_model:
        console.print(
            Panel(
                "[bold]Analyzing image for meme potential...[/]",
                title="Agent 1: Context Analyzer",
                border_style="cyan",
            )
        )
        return _analyze_image(image_path, vision_model)
    elif image_path and not vision_model:
        console.print(
            "[yellow]No vision model available. "
            "Using text context instead.[/]"
        )
        return text or f"An image from: {image_path}"
    elif text:
        return text
    else:
        console.print("[bold red]No input provided![/] Use --image or --text.")
        raise SystemExit(1)


def _analyze_image(image_path: str, model: str) -> str:
    """Use a vision model to analyze an image."""
    path = Path(image_path)
    if not path.exists():
        console.print(f"[bold red]Image not found:[/] {image_path}")
        raise SystemExit(1)

    suffix = path.suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}:
        console.print(
            f"[bold red]Unsupported image format:[/] {suffix}\n"
            "Supported: png, jpg, jpeg, gif, webp, bmp"
        )
        raise SystemExit(1)

    image_data = base64.b64encode(path.read_bytes()).decode("utf-8")

    with console.status("[cyan]Vision model analyzing image...[/]", spinner="dots"):
        try:
            response = ollama.chat(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": VISION_PROMPT,
                        "images": [image_data],
                    }
                ],
            )
        except ollama.ResponseError as e:
            console.print(f"[bold red]Vision model error:[/] {e}")
            console.print(
                f"[yellow]Tip:[/] Make sure '{model}' supports image input."
            )
            raise SystemExit(1)

    result = response.message.content
    console.print(Panel(result, title="Observations", border_style="green"))
    return result


