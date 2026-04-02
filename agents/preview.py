"""Terminal preview and file saving for generated memes."""

from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from rich.console import Console
from rich.panel import Panel

console = Console()

OUTPUT_DIR = Path("./generated_memes")


def preview_and_save(
    image_data: bytes | None,
    caption: str,
    vibe_style: str,
) -> Path | None:
    """Add caption to image, save to disk, and preview in terminal."""
    if image_data is None:
        console.print(
            Panel(
                f"[bold red]Image generation failed.[/]\n\n"
                f"[bold white]Your meme caption was:[/]\n"
                f'[italic green]"{caption}"[/]\n\n'
                f"[yellow]Try running again, or check that your image model is working.[/]",
                title="Generation Failed",
                border_style="red",
            )
        )
        return None

    # Load and add caption
    try:
        img = Image.open(io.BytesIO(image_data))
    except Exception as e:
        console.print(f"[bold red]Failed to load generated image:[/] {e}")
        return _save_text_meme(caption, vibe_style)

    img = _add_caption(img, caption)

    # Save
    output_path = _save_image(img, vibe_style)

    # Preview in terminal
    _terminal_preview(output_path)

    return output_path


def _add_caption(img: Image.Image, caption: str) -> Image.Image:
    """Add meme caption text to the bottom of the image."""
    width, height = img.size
    # Create a bar at the bottom for the caption
    bar_height = max(60, height // 8)
    new_height = height + bar_height

    new_img = Image.new("RGB", (width, new_height), (0, 0, 0))
    new_img.paste(img, (0, 0))

    draw = ImageDraw.Draw(new_img)

    # Try to load a good font, fall back to default
    font_size = max(16, bar_height // 3)
    font = _get_font(font_size)

    # Center the caption text
    bbox = draw.textbbox((0, 0), caption, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # Wrap text if too wide
    if text_width > width - 20:
        caption = _wrap_text(caption, draw, font, width - 20)
        bbox = draw.textbbox((0, 0), caption, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

    x = (width - text_width) // 2
    y = height + (bar_height - text_height) // 2

    # Draw text with outline for readability
    outline_color = (0, 0, 0)
    for dx in (-2, 0, 2):
        for dy in (-2, 0, 2):
            if dx != 0 or dy != 0:
                draw.text((x + dx, y + dy), caption, font=font, fill=outline_color)
    draw.text((x, y), caption, font=font, fill=(255, 255, 255))

    return new_img


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Try loading a system font, fall back to default."""
    font_paths = [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNSMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ]
    for path in font_paths:
        try:
            return ImageFont.truetype(path, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


def _wrap_text(
    text: str,
    draw: ImageDraw.ImageDraw,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> str:
    """Simple word-wrap for caption text."""
    words = text.split()
    lines: list[str] = []
    current_line: list[str] = []

    for word in words:
        test_line = " ".join(current_line + [word])
        bbox = draw.textbbox((0, 0), test_line, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
            current_line = [word]
    if current_line:
        lines.append(" ".join(current_line))

    return "\n".join(lines)


def _save_image(img: Image.Image, vibe_style: str) -> Path:
    """Save the meme image to the output directory."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"meme_{vibe_style}_{timestamp}.png"
    path = OUTPUT_DIR / filename
    img.save(str(path))
    console.print(f"[bold green]Saved:[/] {path}")
    return path


def _save_text_meme(caption: str, vibe_style: str) -> Path:
    """Save a text-only meme (just the caption in a file)."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"meme_{vibe_style}_{timestamp}.txt"
    path = OUTPUT_DIR / filename
    path.write_text(f"MEME CAPTION:\n{caption}\n\nStyle: {vibe_style}\n")
    console.print(f"[bold green]Saved (text-only):[/] {path}")
    return path


def _terminal_preview(image_path: Path) -> None:
    """Render image in terminal using chafa, timg, or fallback."""
    console.print()

    # These tools output ANSI/sixel escape sequences that must go directly
    # to the terminal — capturing and re-printing through Rich mangles them.

    if shutil.which("chafa"):
        try:
            result = subprocess.run(
                ["chafa", "--scale", "max", "--fit-width", str(image_path)],
                timeout=30,
            )
            if result.returncode == 0:
                return
        except (subprocess.TimeoutExpired, OSError):
            pass

    if shutil.which("timg"):
        try:
            result = subprocess.run(
                ["timg", "--fit-width", str(image_path)],
                timeout=30,
            )
            if result.returncode == 0:
                return
        except (subprocess.TimeoutExpired, OSError):
            pass

    if shutil.which("imgcat"):
        try:
            result = subprocess.run(["imgcat", str(image_path)], timeout=30)
            if result.returncode == 0:
                return
        except (subprocess.TimeoutExpired, OSError):
            pass

    # Fallback: show file info
    try:
        img = Image.open(str(image_path))
        w, h = img.size
        size_kb = image_path.stat().st_size / 1024
        console.print(
            Panel(
                f"[bold]Image saved but no terminal viewer found.[/]\n\n"
                f"  File: {image_path}\n"
                f"  Size: {w}x{h} ({size_kb:.0f} KB)\n\n"
                f"[yellow]Install a terminal image viewer for inline preview:[/]\n"
                f"  brew install chafa    # best quality\n"
                f"  brew install timg     # alternative",
                title="Preview Unavailable",
                border_style="yellow",
            )
        )
    except Exception:
        console.print(f"[dim]Image saved to: {image_path}[/]")
