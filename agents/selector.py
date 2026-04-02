"""Interactive model selection UI using questionary."""

from __future__ import annotations

from dataclasses import dataclass

import questionary
from questionary import Style
from rich.console import Console

from agents.discovery import DiscoveredModels, ModelInfo

console = Console()

STYLE = Style(
    [
        ("qmark", "fg:yellow bold"),
        ("question", "fg:cyan bold"),
        ("answer", "fg:green bold"),
        ("pointer", "fg:yellow bold"),
        ("highlighted", "fg:green bold"),
        ("selected", "fg:green"),
        ("separator", "fg:magenta"),
        ("instruction", "fg:white"),
    ]
)


@dataclass
class ModelSelection:
    vision_model: str | None
    image_gen_model: str | None
    text_model: str
    vibe_style: str


def _make_choices(models: list[ModelInfo]) -> list[questionary.Choice]:
    return [
        questionary.Choice(title=m.display_name, value=m.name) for m in models
    ]


def select_models(
    models: DiscoveredModels,
    has_image_input: bool,
    preset_style: str | None = None,
) -> ModelSelection:
    """Run interactive model selection prompts."""
    console.print("[bold cyan]--- Model Selection ---[/]\n")

    # Text model (required)
    if len(models.text) == 1:
        text_model = models.text[0].name
        console.print(f"[green]Text Model (auto-selected):[/] {text_model}")
    elif models.text:
        text_model = questionary.select(
            "Select your Text/Reasoning Model:",
            choices=_make_choices(models.text),
            style=STYLE,
        ).ask()
        if text_model is None:
            raise SystemExit(0)
    else:
        console.print(
            "[bold red]No text models found![/] Pull one:\n"
            "  ollama pull qwen3:8b\n"
            "  ollama pull gemma3:1b"
        )
        raise SystemExit(1)

    # Vision model (only if image input provided)
    vision_model = None
    if has_image_input:
        if models.vision:
            if len(models.vision) == 1:
                vision_model = models.vision[0].name
                console.print(f"[green]Vision Model (auto-selected):[/] {vision_model}")
            else:
                vision_model = questionary.select(
                    "Select your Vision Model:",
                    choices=_make_choices(models.vision),
                    style=STYLE,
                ).ask()
                if vision_model is None:
                    raise SystemExit(0)
        else:
            console.print(
                "[yellow]No vision models found.[/] "
                "Falling back to text-only analysis.\n"
                "  Tip: ollama pull qwen3-vl:2b"
            )

    # Image gen model (required)
    if len(models.image_gen) == 1:
        image_gen_model = models.image_gen[0].name
        console.print(f"[green]Image Gen Model (auto-selected):[/] {image_gen_model}")
    elif models.image_gen:
        image_gen_model = questionary.select(
            "Select your Image Generator:",
            choices=_make_choices(models.image_gen),
            style=STYLE,
        ).ask()
        if image_gen_model is None:
            raise SystemExit(0)
    else:
        console.print(
            "[bold red]No image generation models found![/]\n"
            "An image model is required. Pull one:\n"
            "  ollama pull x/flux2-klein:4b"
        )
        raise SystemExit(1)

    # Vibe style — skip prompt if already provided via CLI
    if preset_style:
        vibe_style = preset_style
        console.print(f"[green]Vibe Style (from --style):[/] {vibe_style}")
    else:
        vibe_style = questionary.select(
            "Choose your Vibe Style:",
            choices=[
                questionary.Choice(
                    title="Vintage  (90s VHS, low bitrate, scanlines)",
                    value="vintage",
                ),
                questionary.Choice(
                    title="Pixel    (16-bit console art, dithering)",
                    value="pixel",
                ),
                questionary.Choice(
                    title="Ghibli   (Soft watercolor, hand-drawn anime)",
                    value="ghibli",
                ),
            ],
            style=STYLE,
        ).ask()
        if vibe_style is None:
            raise SystemExit(0)

    console.print()
    return ModelSelection(
        vision_model=vision_model,
        image_gen_model=image_gen_model,
        text_model=text_model,
        vibe_style=vibe_style,
    )
