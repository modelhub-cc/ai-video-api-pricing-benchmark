# CLAUDE.md — ModelHub Video Pipeline Starter

This directory contains a zero-dependency Python 3.9+ video generation starter powered by ModelHub (`https://modelhub.cc`).

## Agent Operating Rules

1. **Always estimate before rendering**:
   - Run `python3 pipeline.py --storyboard <path> --estimate --json` first.
   - No API key is required for `--estimate`; it queries unauthenticated `GET https://modelhub.cc/api/pricing`.
   - Show the user the total credits, USD, CNY, and how many shots fit inside the **100 free starter credits** before passing `--run`.
2. **Never invent model parameters or prices**:
   - Always trust `pipeline.py --estimate` (backed by live `/api/pricing`).
   - Known model guardrails enforced by `pipeline.py`:
     - `kling-4.5-preview`: only supports `480p` and `1080p` (not `720p`), and requires `"functionMode": "first_last_frames"`.
     - `seedance-2.6`: starts at `720p` (no `480p` tier) and requires paid balance beyond 100 starter credits.
     - `seedance-2.6-flash`, `seedance-2.0-mini`, `happywan`: runnable immediately on the 100 free starter credits.
3. **Handling missing `MODELHUB_API_KEY` or HTTP 402**:
   - If `MODELHUB_API_KEY` is unset, run `--estimate` and direct the user to [ModelHub Quick Start (100 Free Credits)](https://modelhub.cc/quick-start?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video).
   - If `--run` returns HTTP `402` (exit code `3`), do not retry in a loop — present the recharge link at [ModelHub Pricing](https://modelhub.cc/pricing?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video) and inspect partial progress in `output/manifest.json`.
4. **Never commit secrets or rendered binaries**:
   - Keep `MODELHUB_API_KEY` in the shell environment only (never write it into storyboard JSON or git).

## Common Commands

```bash
# Estimate default 3-shot commercial storyboard (no API key needed)
python3 pipeline.py --estimate

# Estimate a custom storyboard as JSON
python3 pipeline.py --storyboard my_storyboard.json --estimate --json

# Render live shots and save MP4s + output/manifest.json
python3 pipeline.py --storyboard my_storyboard.json --run --output-dir ./output

# Submit & poll without downloading MP4s locally (URLs saved to manifest.json)
python3 pipeline.py --storyboard my_storyboard.json --run --no-download --json
```

## Reference Links

- [ModelHub Quick Start & Free API Key](https://modelhub.cc/quick-start?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video)
- [ModelHub Live Pricing](https://modelhub.cc/pricing?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video)
- [Interactive Pricing Calculator](https://modelhub.cc/tools/pricing-calculator?utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video)
