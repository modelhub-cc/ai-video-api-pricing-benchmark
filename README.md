# AI Video & Multimodal API Pricing Benchmark + Claude Code Video Workflow Starter

[![Live Pricing Data](https://img.shields.io/badge/Live%20Data-modelhub.cc%2Fapi%2Fpricing-4f46e5)](https://modelhub.cc/pricing?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)
[![Python 3.9+ Stdlib Only](https://img.shields.io/badge/Python-3.9%2B%20Stdlib%20Only-0ea5e9)](#quick-start-regenerate-the-benchmark)
[![Free Starter Credits](https://img.shields.io/badge/Free%20Starter%20Credits-100%20Never--Expiring-0f766e)](https://modelhub.cc/quick-start?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)
[![License: MIT](https://img.shields.io/badge/License-MIT-334155)](LICENSE)

> **Live, zero-fabrication AI Video, Image & Audio API pricing benchmark** (Seedance 2.6/2.5/2.0, Kling 4.5 Preview, HappyWan, GPT Image 2.6/2.5/2, Seedream 5.5, Nano Banana 3/2, Seed Audio 1.5 — with live verification links for fal.ai, Replicate, Kie.ai, WaveSpeedAI, PiAPI, and Volcengine Ark) **plus a zero-dependency Claude Code / AI Agent video production pipeline starter**.

- **Zero hardcoded prices**: Every number below is generated directly from live unauthenticated `GET https://modelhub.cc/api/pricing` (and catalog `GET https://modelhub.cc/v1/models`).
- **Zero subscription & zero risk**: Pay-as-you-go credits (`1 USD = 600 credits` tax-excl. / `100 credits = ¥1 CNY`), **100 never-expiring free starter credits** on signup, automatic **3% / 6% / 9% monthly VIP volume discounts**, and **100% automatic credit refunds** on failed or moderation-blocked jobs.
- **Quick Links**: [Live Pricing Page](https://modelhub.cc/pricing?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) · [API Quick Start (100 Free Credits)](https://modelhub.cc/quick-start?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) · [Interactive Pricing Calculator](https://modelhub.cc/tools/pricing-calculator?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) · [中文简介](#中文简介)

---

## Live 5-Second AI Video API Pricing Chart

![ModelHub Live 5-Second AI Video API Pricing Benchmark](assets/video-pricing-chart.svg)

---

## Live Multimodal API Pricing Tables

<!-- BENCHMARK_TABLE:START -->

> **Live Snapshot**: `2026-12-30T02:18:14.802Z` · **19 active models** (10 video, 8 image, 1 audio) fetched directly from unauthenticated `GET https://modelhub.cc/api/pricing`.

- **Lowest 5s Video Clip**: `seedance-2.6-flash` (480p) at **$0.10 / ¥0.60** (60 credits)
- **Lowest 5s 720p HD Clip**: `seedance-2.0-mini` at **$0.125 / ¥0.75** (75 credits)
- **Lowest 5s 1080p Full HD Clip**: `seedance-2.0-mini` at **$0.325 / ¥1.95** (195 credits)
- **Lowest Per-Image Rate**: `gpt-image-2` (1k/low) at **$0.0083 / ¥0.05** (5 credits)
- **Free Starter Credits**: **100 never-expiring credits** ($0.17 / ¥1.00) — runs **6/10 video models** and **8/8 image models** immediately. [Claim 100 Free Credits](https://modelhub.cc/quick-start?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) · [Interactive Calculator](https://modelhub.cc/tools/pricing-calculator?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)

### Video Generation Models (Per-Second, 5-Second & 10-Second Costs)

| Model | Resolution | Per Second (Credits / USD / CNY) | **5s Clip (USD / CNY)** | **10s Clip (USD / CNY)** | VIP3 (-9%) 5s USD | Duration | 100 Free Credits |
|---|---|---|---|---|---|---|---|
| [`seedance-2.6-flash`](https://modelhub.cc/models/seedance-2.6-flash?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 12 cr / $0.020 / ¥0.12 | **$0.10** / ¥0.60 (60 cr) | $0.20 / ¥1.20 (120 cr) | $0.091 | 4–30s | Yes (up to 8s @ 480p) |
| ↳ | `720p` | 18 cr / $0.030 / ¥0.18 | **$0.15** / ¥0.90 (90 cr) | $0.30 / ¥1.80 (180 cr) | $0.14 |  |  |
| ↳ | `1080p` | 47 cr / $0.078 / ¥0.47 | **$0.39** / ¥2.35 (235 cr) | $0.78 / ¥4.70 (470 cr) | $0.36 |  |  |
| [`seedance-2.0-mini`](https://modelhub.cc/models/seedance-2.0-mini?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 15 cr / $0.025 / ¥0.15 | **$0.125** / ¥0.75 (75 cr) | $0.25 / ¥1.50 (150 cr) | $0.11 | 4–15s | Yes (up to 6s @ 480p) |
| ↳ | `720p` | 15 cr / $0.025 / ¥0.15 | **$0.125** / ¥0.75 (75 cr) | $0.25 / ¥1.50 (150 cr) | $0.11 |  |  |
| ↳ | `1080p` | 39 cr / $0.065 / ¥0.39 | **$0.325** / ¥1.95 (195 cr) | $0.65 / ¥3.90 (390 cr) | $0.30 |  |  |
| ↳ | `2k` | 49 cr / $0.082 / ¥0.49 | **$0.41** / ¥2.45 (245 cr) | $0.82 / ¥4.90 (490 cr) | $0.37 |  |  |
| ↳ | `4k` | 69 cr / $0.115 / ¥0.69 | **$0.575** / ¥3.45 (345 cr) | $1.15 / ¥6.90 (690 cr) | $0.52 |  |  |
| [`happywan`](https://modelhub.cc/models/happywan?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 18 cr / $0.030 / ¥0.18 | **$0.15** / ¥0.90 (90 cr) | $0.30 / ¥1.80 (180 cr) | $0.14 | 4–45s | Yes (up to 5s @ 480p) |
| ↳ | `720p` | 28 cr / $0.047 / ¥0.28 | **$0.23** / ¥1.40 (140 cr) | $0.47 / ¥2.80 (280 cr) | $0.21 |  |  |
| ↳ | `1080p` | 65 cr / $0.11 / ¥0.65 | **$0.54** / ¥3.25 (325 cr) | $1.08 / ¥6.50 (650 cr) | $0.49 |  |  |
| [`seedance-2.0-fast`](https://modelhub.cc/models/seedance-2.0-fast?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 21 cr / $0.035 / ¥0.21 | **$0.175** / ¥1.05 (105 cr) | $0.35 / ¥2.10 (210 cr) | $0.16 | 4–15s | Yes (up to 4s @ 480p) |
| ↳ | `720p` | 25 cr / $0.042 / ¥0.25 | **$0.21** / ¥1.25 (125 cr) | $0.42 / ¥2.50 (250 cr) | $0.19 |  |  |
| ↳ | `1080p` | 49 cr / $0.082 / ¥0.49 | **$0.41** / ¥2.45 (245 cr) | $0.82 / ¥4.90 (490 cr) | $0.37 |  |  |
| ↳ | `2k` | 69 cr / $0.115 / ¥0.69 | **$0.575** / ¥3.45 (345 cr) | $1.15 / ¥6.90 (690 cr) | $0.52 |  |  |
| ↳ | `4k` | 89 cr / $0.15 / ¥0.89 | **$0.74** / ¥4.45 (445 cr) | $1.48 / ¥8.90 (890 cr) | $0.67 |  |  |
| [`seedance-2.5-flash`](https://modelhub.cc/models/seedance-2.5-flash?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 22 cr / $0.037 / ¥0.22 | **$0.18** / ¥1.10 (110 cr) | $0.37 / ¥2.20 (220 cr) | $0.17 | 4–30s | Yes (up to 4s @ 480p) |
| ↳ | `720p` | 28 cr / $0.047 / ¥0.28 | **$0.23** / ¥1.40 (140 cr) | $0.47 / ¥2.80 (280 cr) | $0.21 |  |  |
| [`happywan-prime`](https://modelhub.cc/models/happywan-prime?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 25 cr / $0.042 / ¥0.25 | **$0.21** / ¥1.25 (125 cr) | $0.42 / ¥2.50 (250 cr) | $0.19 | 4–45s | Yes (up to 4s @ 480p) |
| ↳ | `720p` | 40 cr / $0.067 / ¥0.40 | **$0.33** / ¥2.00 (200 cr) | $0.67 / ¥4.00 (400 cr) | $0.30 |  |  |
| ↳ | `1080p` | 85 cr / $0.14 / ¥0.85 | **$0.71** / ¥4.25 (425 cr) | $1.42 / ¥8.50 (850 cr) | $0.64 |  |  |
| [`seedance-2.0`](https://modelhub.cc/models/seedance-2.0?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 27 cr / $0.045 / ¥0.27 | **$0.225** / ¥1.35 (135 cr) | $0.45 / ¥2.70 (270 cr) | $0.20 | 4–15s | Top-up required |
| ↳ | `720p` | 30 cr / $0.050 / ¥0.30 | **$0.25** / ¥1.50 (150 cr) | $0.50 / ¥3.00 (300 cr) | $0.23 |  |  |
| ↳ | `1080p` | 100 cr / $0.17 / ¥1.00 | **$0.83** / ¥5.00 (500 cr) | $1.67 / ¥10.00 (1000 cr) | $0.76 |  |  |
| ↳ | `2160p` | 250 cr / $0.42 / ¥2.50 | **$2.08** / ¥12.50 (1250 cr) | $4.17 / ¥25.00 (2500 cr) | $1.90 |  |  |
| ↳ | `4k` | 250 cr / $0.42 / ¥2.50 | **$2.08** / ¥12.50 (1250 cr) | $4.17 / ¥25.00 (2500 cr) | $1.90 |  |  |
| [`kling-4.5-preview`](https://modelhub.cc/models/kling-4.5-preview?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 28 cr / $0.047 / ¥0.28 | **$0.23** / ¥1.40 (140 cr) | $0.47 / ¥2.80 (280 cr) | $0.21 | 4–45s | Top-up required |
| ↳ | `1080p` | 80 cr / $0.13 / ¥0.80 | **$0.67** / ¥4.00 (400 cr) | $1.33 / ¥8.00 (800 cr) | $0.61 |  |  |
| [`seedance-2.5`](https://modelhub.cc/models/seedance-2.5?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `480p` | 36 cr / $0.060 / ¥0.36 | **$0.30** / ¥1.80 (180 cr) | $0.60 / ¥3.60 (360 cr) | $0.273 | 4–30s | Top-up required |
| ↳ | `720p` | 44 cr / $0.073 / ¥0.44 | **$0.37** / ¥2.20 (220 cr) | $0.73 / ¥4.40 (440 cr) | $0.33 |  |  |
| ↳ | `1080p` | 115 cr / $0.19 / ¥1.15 | **$0.96** / ¥5.75 (575 cr) | $1.92 / ¥11.50 (1150 cr) | $0.87 |  |  |
| ↳ | `4k` | 260 cr / $0.43 / ¥2.60 | **$2.17** / ¥13.00 (1300 cr) | $4.33 / ¥26.00 (2600 cr) | $1.97 |  |  |
| [`seedance-2.6`](https://modelhub.cc/models/seedance-2.6?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `720p` | 39 cr / $0.065 / ¥0.39 | **$0.325** / ¥1.95 (195 cr) | $0.65 / ¥3.90 (390 cr) | $0.30 | 4–30s | Top-up required |
| ↳ | `1080p` | 165 cr / $0.275 / ¥1.65 | **$1.38** / ¥8.25 (825 cr) | $2.75 / ¥16.50 (1650 cr) | $1.25 |  |  |
| ↳ | `4k` | 235 cr / $0.39 / ¥2.35 | **$1.96** / ¥11.75 (1175 cr) | $3.92 / ¥23.50 (2350 cr) | $1.78 |  |  |

### Image Generation Models (Per-Image Costs)

| Model | Entry Tier | Entry Cost (Credits / USD / CNY) | Highest Tier | Max Cost (USD / CNY) | Free 100-Credit Run |
|---|---|---|---|---|---|
| [`gpt-image-2`](https://modelhub.cc/models/gpt-image-2?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `1k/low` | 5 cr / **$0.0083** / ¥0.05 | `4k/high` | $0.050 / ¥0.30 | Up to 20 images |
| [`gpt-image-2.5-flare`](https://modelhub.cc/models/gpt-image-2.5-flare?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `1k/low` | 9 cr / **$0.015** / ¥0.09 | `4k/max` | $0.20 / ¥1.20 | Up to 11 images |
| [`gpt-image-2.5-sunburst`](https://modelhub.cc/models/gpt-image-2.5-sunburst?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `1k/low` | 9 cr / **$0.015** / ¥0.09 | `4k/max` | $0.20 / ¥1.20 | Up to 11 images |
| [`seedream-5.5`](https://modelhub.cc/models/seedream-5.5?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `1.5k` | 9 cr / **$0.015** / ¥0.09 | `3k` | $0.050 / ¥0.30 | Up to 11 images |
| [`nano-banana-2`](https://modelhub.cc/models/nano-banana-2?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `512p` | 10 cr / **$0.017** / ¥0.10 | `4k` | $0.067 / ¥0.40 | Up to 10 images |
| [`gpt-image-2.6-flare`](https://modelhub.cc/models/gpt-image-2.6-flare?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `1k/low` | 12 cr / **$0.020** / ¥0.12 | `4k/max` | $0.23 / ¥1.40 | Up to 8 images |
| [`gpt-image-2.6-sunburst`](https://modelhub.cc/models/gpt-image-2.6-sunburst?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `1k/low` | 12 cr / **$0.020** / ¥0.12 | `4k/max` | $0.23 / ¥1.40 | Up to 8 images |
| [`nano-banana-3`](https://modelhub.cc/models/nano-banana-3?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `1k` | 26 cr / **$0.043** / ¥0.26 | `8k` | $0.37 / ¥2.20 | Up to 3 images |

### Audio Generation & Processing Models

| Model | Mode | Per Second (Credits / USD / CNY) | Per Minute (USD / CNY) | Max Duration |
|---|---|---|---|---|
| [`seed-audio-1.5`](https://modelhub.cc/models/seed-audio-1.5?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) | `audio_separation` | 0.2 cr / $0.0003 / ¥0.0020 | **$0.020** / ¥0.12 (12 cr) | 360s |
| ↳ | `omni_dubbing_audio` | 0.5 cr / $0.0008 / ¥0.0050 | **$0.050** / ¥0.30 (30 cr) |  |
| ↳ | `tts` | 0.5 cr / $0.0008 / ¥0.0050 | **$0.050** / ¥0.30 (30 cr) |  |
| ↳ | `video_translation` | 2 cr / $0.0033 / ¥0.02 | **$0.20** / ¥1.20 (120 cr) |  |
| ↳ | `omni_dubbing_video` | 2.4 cr / $0.0040 / ¥0.024 | **$0.24** / ¥1.44 (144 cr) |  |

### Automatic Monthly Volume Discounts (VIP Tiers)

| Tier | Monthly Credit Spend (Asia/Shanghai) | Discount | Effective USD/600 cr Equivalent |
|---|---|---|---|
| **普通** (`normal`) | 0 – 99,999 credits | **0%** | $1.00 per 600 cr |
| **VIP1** (`vip1`) | 100,000 – 999,999 credits | **3%** | $0.97 per 600 cr |
| **VIP2** (`vip2`) | 1,000,000 – 9,999,999 credits | **6%** | $0.94 per 600 cr |
| **VIP3** (`vip3`) | 10,000,000 – ∞ credits | **9%** | $0.91 per 600 cr |

### Cross-Provider Reference Index (Live Verification Links)

> **Strict Honesty Policy**: Competitor video API rates vary by model endpoint, resolution, audio toggle, and frequent pricing updates. Rather than publishing stale or estimated competitor numbers, this benchmark links directly to each provider's official pricing page for live verification alongside [ModelHub's live pricing](https://modelhub.cc/pricing?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1).

| Provider | Billing Model | 5s Reference Price | Official Pricing | Comparison Guide |
|---|---|---|---|---|
| **fal.ai** | Pay-per-output / per-second by model endpoint (varies by model, resolution, and audio flag) | [Verify live on vendor pricing page](https://fal.ai/pricing) | [Official Pricing](https://fal.ai/pricing) | [ModelHub vs fal.ai](https://modelhub.cc/compare/modelhub-vs-fal-ai?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) |
| **Replicate** | Per-second GPU hardware billing or model-specific per-output pricing | [Verify live on vendor pricing page](https://replicate.com/pricing) | [Official Pricing](https://replicate.com/pricing) | [ModelHub vs Replicate](https://modelhub.cc/compare/modelhub-vs-replicate?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) |
| **Kie.ai** | Prepaid credit packages with model-specific credit rates | [Verify live on vendor pricing page](https://kie.ai/pricing) | [Official Pricing](https://kie.ai/pricing) | [ModelHub vs Kie.ai](https://modelhub.cc/compare/modelhub-vs-kie-ai?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) |
| **WaveSpeedAI** | Pay-as-you-go per-model / per-second inference billing | [Verify live on vendor pricing page](https://wavespeed.ai/pricing) | [Official Pricing](https://wavespeed.ai/pricing) | — |
| **PiAPI** | Pay-as-you-go credits or workspace hosting tiers | [Verify live on vendor pricing page](https://piapi.ai/pricing) | [Official Pricing](https://piapi.ai/pricing) | [ModelHub vs PiAPI](https://modelhub.cc/compare/modelhub-vs-piapi?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) |
| **Volcengine Ark (Official Seedance)** | Direct enterprise cloud billing in CNY (token-based / per-generation tiers) | [Verify live on vendor pricing page](https://www.volcengine.com/pricing) | [Official Pricing](https://www.volcengine.com/pricing) | [ModelHub vs Volcengine](https://modelhub.cc/compare/modelhub-vs-volcengine-ark?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) |

<!-- BENCHMARK_TABLE:END -->

---

## Methodology & Data Provenance

1. **Primary Data Source**: `scripts/fetch_benchmark.py` queries ModelHub's public unauthenticated JSON endpoint `GET https://modelhub.cc/api/pricing` (using Python 3.9+ standard library `urllib` with zero third-party packages).
2. **Exact Clip Math**:
   - Video costs are computed from exact `credits_per_second * duration` (5-second and 10-second reference clips) using the exchange rates reported by the API (`600 credits = $1 USD` tax-exclusive international prepaid packages; `100 credits = ¥1 CNY` prepaid packages).
   - Automatic monthly VIP volume discounts (`VIP1 -3%`, `VIP2 -6%`, `VIP3 -9%`) are calculated dynamically from `monthly_tiered_discounts.tiers` in the live payload.
   - Free starter eligibility checks both `allow_free_trial` and whether the model's shortest clip fits within the `100` never-expiring starter credits.
3. **Strict Zero-Fabrication Competitor Policy**:
   - Competitor entries live in [`data/competitors.json`](data/competitors.json).
   - A numeric competitor price is **never** guessed or estimated. Unless directly verified from a publicly accessible official pricing page/API with an explicit `source_url` and `verified_at` timestamp, the numeric field stays `null` and renders a direct `Verify live on vendor pricing page` link.
4. **Weekly Automated Refresh**:
   - `.github/workflows/refresh-benchmark.yml` runs every Monday (`02:00 UTC`) and via manual `workflow_dispatch`, regenerating `data/benchmark.json`, `assets/video-pricing-chart.svg`, and this `README.md` via Pull Request whenever live pricing changes.

---

## Quick Start: Regenerate the Benchmark

Requires **Python 3.9+** only — no `pip install`, no API key required:

```bash
# Fetch live pricing from https://modelhub.cc/api/pricing and regenerate JSON, SVG, and README
python3 scripts/fetch_benchmark.py

# Deterministic offline run against the test fixture
python3 scripts/fetch_benchmark.py \
  --input tests/fixtures/sample_pricing.json \
  --output-json /tmp/benchmark.json \
  --output-svg /tmp/chart.svg \
  --no-readme

# Run the full unit test suite (zero third-party test deps)
python3 -m unittest discover -s tests -v
```

Generated artifacts:
- [`data/benchmark.json`](data/benchmark.json) — clean machine-readable JSON snapshot (schema v1.0) with 5s/10s costs, VIP discounts, and summary stats.
- [`assets/video-pricing-chart.svg`](assets/video-pricing-chart.svg) — self-contained SVG horizontal bar chart (no external fonts or CDN dependencies).

---

## Claude Code / AI Agent Video Workflow Starter

Want to turn a structured storyboard JSON into real rendered AI video clips right from **Claude Code, Cursor, Codex, or any terminal agent**?

Check out [`starters/claude-code-video-pipeline/`](starters/claude-code-video-pipeline/):

- **Works out-of-the-box without an API key**: Running `pipeline.py` without `MODELHUB_API_KEY` automatically enters **Cost Estimator / Dry-Run mode**, fetching live unauthenticated pricing from `GET https://modelhub.cc/api/pricing`, computing exact credits/USD/CNY for every shot in `sample_storyboard.json` (`seedance-2.6-flash`, `happywan`, `kling-4.5-preview`), and showing how many shots fit inside the **100 free starter credits**.
- **One flag to render live**: Set `MODELHUB_API_KEY` and pass `--run` to submit jobs to `POST https://modelhub.cc/v1/videos/generations`, poll `GET https://modelhub.cc/v1/videos/tasks/{taskId}` with exponential backoff, download clips, and write a structured `manifest.json`.
- **Agent-native instructions included**: Comes with [`CLAUDE.md`](starters/claude-code-video-pipeline/CLAUDE.md) and [`SKILL.md`](starters/claude-code-video-pipeline/SKILL.md).

```bash
# 1. Free unauthenticated cost estimate (no API key needed)
python3 starters/claude-code-video-pipeline/pipeline.py --estimate

# 2. Live render once you grab your free API key (100 starter credits)
export MODELHUB_API_KEY="pk_your_modelhub_api_key"
python3 starters/claude-code-video-pipeline/pipeline.py --run
```

See the full starter guide in [`starters/claude-code-video-pipeline/README.md`](starters/claude-code-video-pipeline/README.md).

---

## Official ModelHub Ecosystem Repositories

- [`modelhub-cc/modelhub-mcp-server`](https://github.com/modelhub-cc/modelhub-mcp-server) — Official ModelHub MCP Server for Claude Desktop, Cursor, and MCP clients with zero-auth live pricing tools.
- [`modelhub-cc/modelhub-agent-skill`](https://github.com/modelhub-cc/modelhub-agent-skill) — Official zero-dependency Agent Skill (`SKILL.md` + Python CLI) for Seedance, Seedream, GPT Image, Nano Banana, and Seed Audio.
- [`modelhub-cc/ComfyUI-ModelHub-Seedance`](https://github.com/modelhub-cc/ComfyUI-ModelHub-Seedance) — Official ComfyUI custom nodes for Seedance 2.0 / 2.5 / 2.6 video generation.

Helpful ModelHub resources:
- [ModelHub Live Pricing](https://modelhub.cc/pricing?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)
- [API Quick Start & 100 Free Credits](https://modelhub.cc/quick-start?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)
- [Seedance API Relay Overview](https://modelhub.cc/seedance-api?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)
- [OpenAI SDK Media Compatibility Guide](https://modelhub.cc/integrations/openai-sdk?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)
- [Volcengine Ark Zero-Rewrite Migration Guide](https://modelhub.cc/integrations/volcengine-ark?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)

---

## 中文简介

本项目是 **AI 视频与多模态 API 实时价格基准测试 + Claude Code 视频工作流 Starter**，全部脚本基于 Python 3.9+ 标准库编写（零第三方依赖）：

- **实时透明价格**：通过公开免鉴权接口 `GET https://modelhub.cc/api/pricing` 实时拉取 ModelHub 全量视频、图像与音频模型单价，自动换算每秒、5 秒与 10 秒成片的 **美元 (USD)** 与 **人民币 (CNY)** 成本（`100 积分 = ¥1` / `$1 = 600 积分`），以及月度消费自动触发的 **VIP1 (3%) / VIP2 (6%) / VIP3 (9%)** 阶梯折扣。
- **零门槛体验**：无月费订阅、积分永久有效、失败或审核拦截 **100% 自动退还积分**，新用户注册即送 **100 永久免费体验积分** — [立即查看实时价格](https://modelhub.cc/pricing?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1) · [快速开始获取 API Key](https://modelhub.cc/quick-start?utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1)。
- **Claude Code 视频流水线模板**：[`starters/claude-code-video-pipeline/`](starters/claude-code-video-pipeline/) 支持无 Key 自动预估分镜成本，配置 `MODELHUB_API_KEY` 后一键提交视频生成、指数退避轮询并导出 `manifest.json`。

---

## License

MIT License — see [LICENSE](LICENSE). ModelHub is an independent third-party API gateway and is not affiliated with ByteDance, Volcengine, OpenAI, or Google.
