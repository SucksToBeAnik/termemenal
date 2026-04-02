# termemenal

A multi-agent meme creation pipeline that runs entirely on your local machine using [Ollama](https://ollama.com). Feed it an image or a text idea, pick your vibe, and watch a squad of AI agents roast, script, style, and generate a meme for you — right in your terminal.

```
 _                                             _
| |_ ___ _ __ _ __ ___  ___ _ __ ___   ___ _ __   __ _| |
| __/ _ \ '__| '_ ` _ \/ _ \ '_ ` _ \ / _ \ '_ \ / _` | |
| ||  __/ |  | | | | | |  __/ | | | | |  __/ | | | (_| | |
 \__\___|_|  |_| |_| |_|\___|_| |_| |_|\___|_| |_|\__,_|_|
```

## How It Works

The pipeline runs through 5 specialized agents:

| # | Agent | Role |
|---|-------|------|
| 1 | **Context Analyzer** | Uses a vision model to extract funny observations from an image, or a text model to expand a text idea into joke material |
| 2 | **Script Writer** | Generates a structured meme script — visual prompt, caption, and joke logic |
| 3 | **Vibe Stylist** | Injects an aesthetic modifier (vintage, pixel, or ghibli) into the visual prompt |
| 4 | **Meme Critic** | Reviews the joke and gives it a score out of 10 with a witty comment |
| 5 | **Image Generator** | Generates the final meme image using a local image model |

The output is saved to `./generated_memes/` and previewed directly in your terminal.

## Requirements

- **Python** 3.12+
- **[Ollama](https://ollama.com)** installed and running (`ollama serve`)
- **[uv](https://docs.astral.sh/uv/)** (recommended) or pip

### Ollama Models

You need a **text model** and an **image generation model** pulled locally. A vision model is optional but enables image-based meme input.

```bash
# Text / Reasoning (required)
ollama pull qwen3:8b

# Image Generation (required)
ollama pull x/flux2-klein:4b

# Vision (optional — needed for --image input)
ollama pull qwen3-vl:2b
```

### Terminal Image Preview (optional)

To see generated images inline in your terminal, install one of:

```bash
brew install chafa   # recommended — best quality
brew install timg    # alternative
```

Without these, the image is still saved to disk — you just won't get the inline preview.

## Installation

```bash
git clone https://github.com/your-username/termemenal.git
cd termemenal
uv sync
```

## Usage

### List available models

See what Ollama models you have and how they're categorized:

```bash
uv run python main.py models
```

```
                Discovered Ollama Models
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━┓
┃ Category   ┃ Model            ┃   Size ┃ Family  ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━┩
│ Vision     │ qwen3-vl:2b      │ 1.8 GB │ qwen3vl │
│ Image Gen  │ x/flux2-klein:4b │ 5.3 GB │ unknown │
│ Text/LLM   │ qwen3:8b         │ 4.9 GB │ qwen3   │
└────────────┴──────────────────┴────────┴─────────┘
```

### Generate a meme from text

```bash
uv run python main.py generate --text "When the code works on first try"
```

### Generate a meme from an image

```bash
uv run python main.py generate --image funny_photo.jpg
```

### Combine both

```bash
uv run python main.py generate --image cat.png --text "This cat has seen things"
```

### Pre-select a vibe style

Skip the interactive style prompt by passing `--style`:

```bash
uv run python main.py generate -t "Monday meetings" --style ghibli
```

Available styles:

| Style | Aesthetic |
|-------|-----------|
| `vintage` | 90s VHS, low bitrate, CRT scanlines, warm retro grading |
| `pixel` | 16-bit console art, dithering, sprite-like characters |
| `ghibli` | Soft watercolor, hand-drawn anime, cinematic lighting |

### Skip the review step

```bash
uv run python main.py generate -t "AI taking over" --skip-review
```

### Full options

```
Usage: main.py generate [OPTIONS]

Options:
  -i, --image TEXT       Path to an input image for vision-based meme generation
  -t, --text TEXT        Text context/idea to generate a meme from
  -s, --style TEXT       Vibe style: vintage, pixel, or ghibli
  --skip-review          Skip the meme review/critique step
  --help                 Show this message and exit
```

## Project Structure

```
termemenal/
├── main.py                    # CLI entry point (typer)
├── agents/
│   ├── __init__.py
│   ├── discovery.py           # Model fetching & categorization
│   ├── selector.py            # Interactive model selection UI
│   ├── context_analyzer.py    # Agent 1: Vision/text analysis
│   ├── script_writer.py       # Agent 2: Meme script generation
│   ├── vibe_stylist.py        # Agent 3: Style injection
│   ├── reviewer.py            # Agent 4: Joke critique & scoring
│   ├── image_gen.py           # Agent 5: Image generation w/ progress
│   └── preview.py             # Terminal preview & file saving
├── generated_memes/           # Output directory (auto-created)
├── pyproject.toml
└── uv.lock
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Error connecting to Ollama` | Make sure Ollama is running: `ollama serve` |
| `No models found` | Pull the required models (see above) |
| `No image generation models found` | An image model is required: `ollama pull x/flux2-klein:4b` |
| Out of memory during generation | Close other apps or try a smaller model variant |
| Image saved but no preview | Install `chafa` or `timg` for inline terminal rendering |
| Vision model not working with `--image` | Ensure the model supports vision (look for "vl" or "llava" in the name) |

## License

MIT
