"""Vibe Stylist - injects aesthetic modifiers into visual prompts."""

from __future__ import annotations

from enum import Enum

from rich.console import Console
from rich.panel import Panel

console = Console()


class VibeStyle(str, Enum):
    VINTAGE = "vintage"
    PIXEL = "pixel"
    GHIBLI = "ghibli"


STYLE_MODIFIERS = {
    VibeStyle.VINTAGE: (
        "90s VHS aesthetic, low bitrate compression artifacts, CRT scanlines, "
        "nostalgic warm color grading, slightly washed out colors, retro TV static overlay, "
        "grainy film texture, 4:3 aspect ratio feel"
    ),
    VibeStyle.PIXEL: (
        "16-bit pixel art style, retro console graphics, limited color palette, "
        "visible dithering patterns, chunky pixels, SNES-era aesthetic, "
        "clean pixel edges, sprite-like characters"
    ),
    VibeStyle.GHIBLI: (
        "Studio Ghibli inspired, soft watercolor textures, hand-drawn anime style, "
        "cinematic lighting with warm golden tones, lush detailed backgrounds, "
        "gentle pastel colors, Hayao Miyazaki aesthetic, dreamy atmosphere"
    ),
}

STYLE_EMOJI = {
    VibeStyle.VINTAGE: "vintage",
    VibeStyle.PIXEL: "pixel",
    VibeStyle.GHIBLI: "ghibli",
}


def apply_vibe(visual_prompt: str, style: str) -> str:
    """Inject aesthetic modifiers into a visual prompt."""
    vibe = VibeStyle(style)
    modifier = STYLE_MODIFIERS[vibe]
    styled = f"{visual_prompt}. Style: {modifier}"

    console.print(
        Panel(
            f"[bold]Vibe:[/] {STYLE_EMOJI[vibe]}\n\n"
            f"[dim]{styled[:200]}{'...' if len(styled) > 200 else ''}[/]",
            title="Vibe Stylist",
            border_style="yellow",
        )
    )

    return styled
