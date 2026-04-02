"""termemenal: Multi-agent meme creation pipeline powered by Ollama."""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

from agents.discovery import discover_models, display_models
from agents.selector import select_models
from agents.context_analyzer import analyze_context
from agents.script_writer import generate_meme_script
from agents.vibe_stylist import apply_vibe
from agents.reviewer import review_meme
from agents.image_gen import generate_image
from agents.preview import preview_and_save

app = typer.Typer(
    name="termemenal",
    help="termemenal — Multi-agent meme creation pipeline powered by local Ollama models.",
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console()

BANNER = r"""
 _                                             _
| |_ ___ _ __ _ __ ___  ___ _ __ ___   ___ _ __   __ _| |
| __/ _ \ '__| '_ ` _ \/ _ \ '_ ` _ \ / _ \ '_ \ / _` | |
| ||  __/ |  | | | | | |  __/ | | | | |  __/ | | | (_| | |
 \__\___|_|  |_| |_| |_|\___|_| |_| |_|\___|_| |_|\__,_|_|
"""


@app.command()
def generate(
    image: Optional[str] = typer.Option(
        None,
        "--image",
        "-i",
        help="Path to an input image for vision-based meme generation.",
    ),
    text: Optional[str] = typer.Option(
        None,
        "--text",
        "-t",
        help="Text context/idea to generate a meme from.",
    ),
    style: Optional[str] = typer.Option(
        None,
        "--style",
        "-s",
        help="Vibe style: vintage, pixel, or ghibli. (Interactive if omitted.)",
    ),
    skip_review: bool = typer.Option(
        False,
        "--skip-review",
        help="Skip the meme review/critique step.",
    ),
) -> None:
    """Generate a meme using the multi-agent pipeline."""
    # Validate input
    if not image and not text:
        console.print(
            "[bold red]Error:[/] Provide at least one input.\n"
            "  --image/-i  Path to an image\n"
            "  --text/-t   Text idea or context\n\n"
            "[dim]Example: termemenal generate --text 'When the code works on first try'[/]"
        )
        raise typer.Exit(1)

    # Validate style early if provided
    valid_styles = {"vintage", "pixel", "ghibli"}
    if style:
        if style.lower() not in valid_styles:
            console.print(
                f"[bold red]Invalid style '{style}'.[/] "
                f"Choose from: {', '.join(valid_styles)}"
            )
            raise typer.Exit(1)
        style = style.lower()

    # Banner
    console.print(f"[bold magenta]{BANNER}[/]")
    console.print(
        Panel(
            "[bold]Multi-Agent Meme Creation Pipeline[/]",
            border_style="magenta",
            padding=(0, 2),
        )
    )

    # Phase 1: Model Discovery
    console.print("\n[bold cyan]Phase 1: Model Discovery[/]")
    models = discover_models()
    display_models(models)

    # Check for minimum required models
    has_required, missing = models.has_required_models()
    if not has_required:
        console.print("[bold yellow]Warning: Missing model categories:[/]")
        for m in missing:
            console.print(f"  [yellow]- {m}[/]")
        console.print()

    # Phase 2: Model Selection (pass style so selector can skip the prompt)
    console.print("[bold cyan]Phase 2: Model Selection[/]")
    has_image_input = image is not None
    selection = select_models(models, has_image_input, preset_style=style)

    # Phase 3: Pipeline Execution
    console.print("\n[bold cyan]Phase 3: Pipeline Execution[/]\n")

    # Step 1: Context Analysis
    analysis = analyze_context(
        image_path=image,
        text=text,
        vision_model=selection.vision_model,
    )

    # Step 2: Script Writing
    script = generate_meme_script(analysis, selection.text_model)

    # Step 3: Vibe Styling
    styled_prompt = apply_vibe(script.visual_prompt, selection.vibe_style)

    # Step 4: Review (optional)
    if not skip_review:
        review = review_meme(
            caption=script.caption,
            visual_prompt=styled_prompt,
            joke_logic=script.joke_logic,
            text_model=selection.text_model,
        )

    # Step 5: Image Generation
    image_data = generate_image(styled_prompt, selection.image_gen_model)

    # Step 6: Preview & Save
    console.print("\n[bold cyan]Phase 4: Output[/]\n")
    output_path = preview_and_save(
        image_data=image_data,
        caption=script.caption,
        vibe_style=selection.vibe_style,
    )

    # Final summary
    console.print()
    summary_parts = [
        f"[bold]Caption:[/] {script.caption}",
        f"[bold]Style:[/] {selection.vibe_style}",
        f"[bold]Text Model:[/] {selection.text_model}",
    ]
    if selection.vision_model and image:
        summary_parts.append(f"[bold]Vision Model:[/] {selection.vision_model}")
    summary_parts.append(f"[bold]Image Model:[/] {selection.image_gen_model}")
    if output_path:
        summary_parts.append(f"[bold]Output:[/] {output_path}")
    if not skip_review:
        summary_parts.append(f"[bold]Score:[/] {review.score}/10")

    console.print(
        Panel(
            "\n".join(summary_parts),
            title="Meme Complete!",
            border_style="bold green",
        )
    )


@app.command()
def models() -> None:
    """List all available Ollama models and their categories."""
    discovered = discover_models()
    display_models(discovered)

    _, missing = discovered.has_required_models()
    if missing:
        console.print("[bold yellow]Missing for full pipeline:[/]")
        for m in missing:
            console.print(f"  [yellow]- {m}[/]")
    else:
        console.print("[bold green]All model categories available![/]")


if __name__ == "__main__":
    app()
