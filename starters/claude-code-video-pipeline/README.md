# Claude Code / AI Agent Video Workflow Starter (ModelHub)

Turn a JSON storyboard into rendered AI video clips directly from **Claude Code, Cursor, Codex, or any terminal agent** — with **Python 3.9+ standard library only** (zero `pip install`) and **automatic unauthenticated cost estimation** before you spend a single credit.

- **Get 100 Free Starter Credits (no card, never expires)**: [ModelHub Quick Start](https://modelhub.cc/quick-start?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video)
- **Live Model Pricing & Calculator**: [ModelHub Pricing](https://modelhub.cc/pricing?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video) · [Interactive Calculator](https://modelhub.cc/tools/pricing-calculator?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video)
- **100% Auto-Refund Guarantee**: Failed, timed-out, or moderation-blocked jobs are automatically refunded.

---

## Quick Start

### 1. Run Free Cost Estimator (No API Key Required)

Even without `MODELHUB_API_KEY`, `pipeline.py` automatically falls back to live unauthenticated pricing from `GET https://modelhub.cc/api/pricing`:

```bash
python3 starters/claude-code-video-pipeline/pipeline.py --estimate
```

What it shows:
- Exact per-shot and total **credits, USD, and CNY** for [`sample_storyboard.json`](sample_storyboard.json) (`seedance-2.6-flash`, `happywan`, `kling-4.5-preview`).
- How many shots fit sequentially and individually inside the **100 free starter credits**.
- Model parameter validation (e.g., catches unsupported resolutions like `720p` on `kling-4.5-preview` before hitting the API).

Pass `--json` for structured agent output:

```bash
python3 starters/claude-code-video-pipeline/pipeline.py --estimate --json
```

### 2. Render Live Video Clips

1. Claim 100 never-expiring free starter credits and create an API key at [ModelHub Quick Start](https://modelhub.cc/quick-start?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video).
2. Export your API key and run with `--run`:

```bash
export MODELHUB_API_KEY="pk_your_modelhub_api_key"
python3 starters/claude-code-video-pipeline/pipeline.py --run --output-dir ./output
```

Under the hood, `--run`:
1. Validates every shot against live `/api/pricing` specs.
2. Submits each shot to `POST https://modelhub.cc/v1/videos/generations`.
3. Polls `GET https://modelhub.cc/v1/videos/tasks/{taskId}` with exponential backoff (`3s` → `15s` cap).
4. Downloads rendered `.mp4` files and writes `./output/manifest.json`.
5. Handles HTTP `402` (insufficient credits) cleanly with a direct recharge link to [ModelHub Pricing](https://modelhub.cc/pricing?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video).

---

## Storyboard JSON Schema

See [`sample_storyboard.json`](sample_storyboard.json) for a ready-to-run 3-shot commercial product teaser:

```json
{
  "project": "aurora-desk-lamp-launch-teaser",
  "shots": [
    {
      "id": "shot-01-hero-reveal",
      "title": "Hero Desk Lamp Reveal",
      "model": "seedance-2.6-flash",
      "resolution": "480p",
      "duration": 4,
      "ratio": "16:9",
      "functionMode": "omni_reference",
      "generate_audio": true,
      "prompt": "Slow macro dolly-in on a brushed-aluminum minimalist smart desk lamp..."
    }
  ]
}
```

Optional numbered reference fields (`image_file_1..N`, `video_file_1..N`, `audio_file_1..N`) are passed straight through to `POST /v1/videos/generations` for `omni_reference` or `first_last_frames` workflows.

---

## Using with Claude Code / Cursor / Codex

- **Claude Code**: Open this folder — [`CLAUDE.md`](CLAUDE.md) teaches Claude Code how to draft storyboards, estimate costs before spending credits, enforce model guardrails, and run the pipeline.
- **Agent Skills**: Drop [`SKILL.md`](SKILL.md) into your skills directory so any SKILL.md-compatible coding agent can operate the pipeline out of the box.

## Model Links

- [`seedance-2.6-flash`](https://modelhub.cc/models/seedance-2.6-flash?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video) — Fast Seedance 2.6 generation (480p/720p/1080p, 4–30s)
- [`happywan`](https://modelhub.cc/models/happywan?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video) — Value text/image-to-video (480p/720p/1080p, 4–45s)
- [`kling-4.5-preview`](https://modelhub.cc/models/kling-4.5-preview?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video) — Extended 4–45s video (480p draft / 1080p HD, `first_last_frames`)
- [Browse all live models](https://modelhub.cc/models?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video)
