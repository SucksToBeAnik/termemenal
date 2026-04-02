"""Model discovery and categorization from Ollama."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum, auto

import ollama
from rich.console import Console
from rich.table import Table

console = Console()

VISION_PATTERNS = re.compile(r"(vl|llava|qwen3-vl|vision)", re.IGNORECASE)
IMAGE_GEN_PATTERNS = re.compile(r"(flux|z-image|turbo)", re.IGNORECASE)
EMBEDDING_PATTERNS = re.compile(r"(embed|nomic-embed|bge-)", re.IGNORECASE)


class ModelCategory(Enum):
    VISION = auto()
    IMAGE_GEN = auto()
    TEXT = auto()
    EMBEDDING = auto()


@dataclass
class ModelInfo:
    name: str
    size_gb: float
    family: str
    category: ModelCategory
    raw_size: int = 0

    @property
    def display_name(self) -> str:
        return f"{self.name}  ({self.size_gb:.1f} GB, {self.family})"


@dataclass
class DiscoveredModels:
    vision: list[ModelInfo] = field(default_factory=list)
    image_gen: list[ModelInfo] = field(default_factory=list)
    text: list[ModelInfo] = field(default_factory=list)
    embedding: list[ModelInfo] = field(default_factory=list)

    @property
    def all_models(self) -> list[ModelInfo]:
        return self.vision + self.image_gen + self.text + self.embedding

    def has_required_models(self) -> tuple[bool, list[str]]:
        """Check if we have the minimum models needed for the pipeline."""
        missing = []
        if not self.text:
            missing.append("Text/Reasoning (e.g., llama3, qwen3, gemma3)")
        if not self.image_gen:
            missing.append("Image Generation (e.g., x/flux2-klein:4b, x/z-image-turbo)")
        return len(missing) == 0, missing


def _categorize(name: str) -> ModelCategory:
    if EMBEDDING_PATTERNS.search(name):
        return ModelCategory.EMBEDDING
    if VISION_PATTERNS.search(name):
        return ModelCategory.VISION
    if IMAGE_GEN_PATTERNS.search(name):
        return ModelCategory.IMAGE_GEN
    return ModelCategory.TEXT


def discover_models() -> DiscoveredModels:
    """Fetch all locally installed Ollama models and categorize them."""
    try:
        response = ollama.list()
    except Exception as e:
        console.print(f"[bold red]Error connecting to Ollama:[/] {e}")
        console.print(
            "\n[yellow]Make sure Ollama is running:[/] ollama serve"
        )
        raise SystemExit(1)

    if not response.models:
        console.print("[bold red]No models found![/]")
        console.print(
            "\n[yellow]Pull some models first:[/]\n"
            "  ollama pull qwen3:8b          # text/reasoning\n"
            "  ollama pull qwen3-vl:2b       # vision\n"
            "  ollama pull x/flux2-klein:4b  # image generation"
        )
        raise SystemExit(1)

    discovered = DiscoveredModels()

    for m in response.models:
        name = m.model
        size_bytes = m.size or 0
        size_gb = size_bytes / (1024**3)
        family = m.details.family if m.details and m.details.family else "unknown"
        category = _categorize(name)

        info = ModelInfo(
            name=name,
            size_gb=size_gb,
            family=family,
            category=category,
            raw_size=size_bytes,
        )

        match category:
            case ModelCategory.VISION:
                discovered.vision.append(info)
            case ModelCategory.IMAGE_GEN:
                discovered.image_gen.append(info)
            case ModelCategory.TEXT:
                discovered.text.append(info)
            case ModelCategory.EMBEDDING:
                discovered.embedding.append(info)

    return discovered


def display_models(models: DiscoveredModels) -> None:
    """Print a rich table of all discovered models."""
    table = Table(
        title="Discovered Ollama Models",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Category", style="cyan", width=12)
    table.add_column("Model", style="green")
    table.add_column("Size", justify="right", style="yellow")
    table.add_column("Family", style="blue")

    category_labels = {
        ModelCategory.VISION: "Vision",
        ModelCategory.IMAGE_GEN: "Image Gen",
        ModelCategory.TEXT: "Text/LLM",
        ModelCategory.EMBEDDING: "Embedding",
    }

    for model in models.all_models:
        table.add_row(
            category_labels[model.category],
            model.name,
            f"{model.size_gb:.1f} GB",
            model.family,
        )

    console.print()
    console.print(table)
    console.print()
