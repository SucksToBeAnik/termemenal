"""Image Generation Agent - generates images with progress display."""

from __future__ import annotations

import base64
import json
import time
from threading import Event, Thread

import httpx
import ollama
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
)

console = Console()

OLLAMA_HOST = "http://localhost:11434"


def generate_image(prompt: str, model: str) -> bytes | None:
    """Generate an image using the selected model with progress display."""
    console.print(
        Panel(
            f"[bold]Generating image with {model}...[/]\n"
            f"[dim]Prompt: {prompt[:150]}{'...' if len(prompt) > 150 else ''}[/]",
            title="Agent 5: Image Generator",
            border_style="blue",
        )
    )

    # Check model availability
    try:
        ollama.show(model)
    except ollama.ResponseError as e:
        error_msg = str(e).lower()
        if "not found" in error_msg:
            console.print(
                f"[bold red]Model '{model}' not found![/]\n"
                f"[yellow]Pull it first:[/] ollama pull {model}"
            )
        else:
            console.print(f"[bold red]Model error:[/] {e}")
        return None

    # Use the REST API directly — image models return `image` (singular)
    # in the response JSON, which the Python SDK doesn't expose properly.
    image_data = None
    done_event = Event()
    result_holder: dict[str, bytes | None | Exception] = {"data": None}

    def _do_generate() -> None:
        try:
            resp = httpx.post(
                f"{OLLAMA_HOST}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False},
                timeout=600.0,
            )
            if not resp.is_success:
                result_holder["data"] = Exception(
                    f"Ollama returned {resp.status_code}: {resp.text[:300]}"
                )
                return

            data = resp.json()
            raw_image = data.get("image") or data.get("images", [None])[0]
            if raw_image:
                result_holder["data"] = base64.b64decode(raw_image)
            else:
                result_holder["data"] = None
        except Exception as e:
            result_holder["data"] = e
        finally:
            done_event.set()

    # Run generation in a thread so we can animate the progress bar
    thread = Thread(target=_do_generate, daemon=True)

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]Generating..."),
            BarColumn(bar_width=40),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console,
        ) as progress:
            task = progress.add_task("Generating image", total=100)
            thread.start()

            # Animate progress while waiting for the generation to complete
            pct = 0
            while not done_event.is_set():
                done_event.wait(timeout=0.5)
                if not done_event.is_set() and pct < 95:
                    # Slow ramp: fast at start, slows as it approaches 95%
                    remaining = 95 - pct
                    pct += max(1, remaining // 20)
                    progress.update(task, completed=pct)

            progress.update(task, completed=100)

    except KeyboardInterrupt:
        console.print("\n[yellow]Generation cancelled.[/]")
        return None

    thread.join(timeout=5)

    # Check result
    result = result_holder["data"]
    if isinstance(result, Exception):
        _handle_generation_error(result, model, str(result).lower())
        return None

    image_data = result
    if image_data:
        console.print("[bold green]Image generated successfully![/]")
    else:
        console.print(
            "[bold yellow]No image data received.[/]\n"
            f"[yellow]The model '{model}' may not support image generation.[/]\n"
            "[dim]Tip: Ensure you're using an image-capable model "
            "(e.g. x/flux2-klein:4b or x/z-image-turbo).[/]"
        )

    return image_data


def _handle_generation_error(e: Exception, model: str, error_msg: str) -> None:
    """Provide helpful error messages for common generation failures."""
    if "out of memory" in error_msg or "vram" in error_msg or "memory" in error_msg:
        try:
            info = ollama.show(model)
            size_gb = 0
            if hasattr(info, "size"):
                size_gb = info.size / (1024**3)
            console.print(
                f"[bold red]Out of memory![/]\n"
                f"[yellow]Model '{model}' requires ~{size_gb:.0f}GB VRAM.[/]\n"
                "[yellow]Try a smaller model variant or close other applications.[/]\n"
                "[dim]Tip: Try 'x/flux2-klein:4b' for a lighter option.[/]"
            )
        except Exception:
            console.print(
                f"[bold red]Out of memory![/]\n"
                f"[yellow]'{model}' needs more VRAM than available.[/]\n"
                "[dim]Tip: Try pulling a smaller variant.[/]"
            )
    elif "not found" in error_msg:
        console.print(
            f"[bold red]Model '{model}' not found![/]\n"
            f"[yellow]Pull it:[/] ollama pull {model}"
        )
    elif "connection" in error_msg or "refused" in error_msg:
        console.print(
            f"[bold red]Cannot connect to Ollama![/]\n"
            "[yellow]Make sure Ollama is running:[/] ollama serve"
        )
    else:
        console.print(f"[bold red]Generation failed:[/] {e}")
