---
name: modelhub-video-pipeline
description: Estimate costs and render multi-shot AI video storyboards (Seedance 2.6 Flash, HappyWan, Kling 4.5 Preview) via ModelHub using zero-dependency Python stdlib scripts. Works without an API key for live cost estimation.
---

# ModelHub Video Pipeline Skill

Use this skill when the user wants to plan a multi-shot AI video storyboard, calculate exact live video API costs in credits/USD/CNY, check what fits inside ModelHub's 100 free starter credits, or execute a multi-shot render pipeline.

## Workflow

1. **Draft or edit a storyboard JSON** (use `sample_storyboard.json` as the template):
   - Required fields per shot: `id`, `model`, `prompt`.
   - Recommended fields: `resolution`, `duration`, `ratio`, `functionMode`, `generate_audio`.
   - Optional reference assets: `image_file_1..N`, `video_file_1..N`, `audio_file_1..N` (public HTTPS URLs).
   - For `kling-4.5-preview`, always use `480p` or `1080p` and `"functionMode": "first_last_frames"`.

2. **Always run live cost estimation first (no API key needed)**:
   ```bash
   python3 starters/claude-code-video-pipeline/pipeline.py --storyboard <path> --estimate --json
   ```
   - Report per-shot and total credits, USD, CNY, and free starter credit fit.
   - If `MODELHUB_API_KEY` is unset, share the [ModelHub Quick Start](https://modelhub.cc/quick-start?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video) link so the user can claim 100 never-expiring free starter credits.

3. **Execute live rendering only after user confirmation** (requires `MODELHUB_API_KEY`):
   ```bash
   python3 starters/claude-code-video-pipeline/pipeline.py --storyboard <path> --run --output-dir ./output --json
   ```
   - Submits to `POST https://modelhub.cc/v1/videos/generations` and polls `GET https://modelhub.cc/v1/videos/tasks/{taskId}` with exponential backoff.
   - Saves rendered clips and `./output/manifest.json`.
   - On HTTP `402` (exit code `3`), stop immediately and surface [ModelHub Pricing](https://modelhub.cc/pricing?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video).
