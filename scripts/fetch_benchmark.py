#!/usr/bin/env python3
"""Live AI Video & Multimodal API Pricing Benchmark Engine.

Fetches live unauthenticated pricing from https://modelhub.cc/api/pricing (or an
offline JSON fixture via --input), computes transparent per-second, 5-second, and
10-second video costs (USD + CNY + VIP volume discount tiers), generates a
self-contained SVG bar chart, exports data/benchmark.json, and updates the marked
section inside README.md.

Zero third-party dependencies (Python 3.9+ standard library only).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape as xml_escape

DEFAULT_PRICING_API_URL = "https://modelhub.cc/api/pricing"
DEFAULT_MODELS_API_URL = "https://modelhub.cc/v1/models"
DEFAULT_CHART_EXCLUDED_PREFIXES: Tuple[str, ...] = ("kling",)
BENCHMARK_UTM = (
    "utm_source=pricing_benchmark"
    "&utm_medium=github_report"
    "&utm_campaign=2027q1"
)
MARKER_START = "<!-- BENCHMARK_TABLE:START -->"
MARKER_END = "<!-- BENCHMARK_TABLE:END -->"
SCHEMA_VERSION = "1.0"

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_COMPETITORS_PATH = REPO_ROOT / "data" / "competitors.json"
DEFAULT_OUTPUT_JSON_PATH = REPO_ROOT / "data" / "benchmark.json"
DEFAULT_OUTPUT_SVG_PATH = REPO_ROOT / "assets" / "video-pricing-chart.svg"
DEFAULT_README_PATH = REPO_ROOT / "README.md"


def with_utm(url: str, utm_query: str = BENCHMARK_UTM) -> str:
    """Append mandatory UTM attribution parameters to a ModelHub web URL."""
    parsed = urllib.parse.urlsplit(url)
    existing = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    extra = urllib.parse.parse_qsl(utm_query, keep_blank_values=True)
    existing_keys = {k for k, _ in existing}
    merged = list(existing) + [(k, v) for k, v in extra if k not in existing_keys]
    new_query = urllib.parse.urlencode(merged)
    return urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, new_query, parsed.fragment)
    )


def fetch_json_url(url: str, timeout: float = 20.0) -> Dict[str, Any]:
    """Fetch JSON over HTTPS using Python stdlib urllib."""
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "ai-video-api-pricing-benchmark/1.0 (+https://github.com/modelhub-cc/ai-video-api-pricing-benchmark)",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} fetching {url}: {exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error fetching {url}: {exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON returned from {url}: {exc}") from exc


def load_pricing_data(
    input_path: Optional[Path] = None,
    api_url: str = DEFAULT_PRICING_API_URL,
    timeout: float = 20.0,
) -> Dict[str, Any]:
    """Load pricing JSON from a local file or live public API."""
    if input_path is not None:
        return json.loads(input_path.read_text(encoding="utf-8"))
    return fetch_json_url(api_url, timeout=timeout)


def load_competitors_data(path: Path) -> Dict[str, Any]:
    """Load competitor reference metadata."""
    if not path.exists():
        return {"schema_version": "1.0", "providers": []}
    return json.loads(path.read_text(encoding="utf-8"))


def _currency_rates(pricing_data: Dict[str, Any]) -> Tuple[float, float, float, float]:
    """Return (cny_credits_per_unit, usd_credits_per_unit, cny_per_credit, usd_per_credit)."""
    currency = pricing_data.get("currency") or {}
    zh = currency.get("zh_cn") or {}
    intl = currency.get("international") or {}

    cny_cpu = float(zh.get("credits_per_unit") or 100.0)
    usd_cpu = float(intl.get("credits_per_unit") or 600.0)
    cny_per_cr = 1.0 / cny_cpu if cny_cpu > 0 else float(zh.get("unit_per_credit") or 0.01)
    usd_per_cr = 1.0 / usd_cpu if usd_cpu > 0 else float(intl.get("unit_per_credit") or (1.0 / 600.0))
    return cny_cpu, usd_cpu, cny_per_cr, usd_per_cr


def _round_num(value: float, digits: int = 4) -> float:
    return round(float(value), digits)


def _fmt_credits(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.2f}".rstrip("0").rstrip(".")


def _fmt_usd(val: float) -> str:
    if val == 0:
        return "$0.00"
    if val < 0.01:
        return f"${val:.4f}"
    if val < 0.1:
        return f"${val:.3f}"
    if val < 1.0 and abs(val * 100 - round(val * 100)) > 1e-6 and abs(val * 1000 - round(val * 1000)) < 1e-6:
        return f"${val:.3f}"
    q = Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"${q}"


def _fmt_cny(val: float) -> str:
    if val == 0:
        return "¥0.00"
    if val < 0.01:
        return f"¥{val:.4f}"
    if val < 0.1 and abs(val * 100 - round(val * 100)) > 1e-6:
        return f"¥{val:.3f}"
    q = Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"¥{q}"


def _resolution_sort_key(res: str) -> Tuple[int, str]:
    order = {
        "360p": 1,
        "480p": 2,
        "512p": 3,
        "720p": 4,
        "1080p": 5,
        "1k": 6,
        "1.5k": 7,
        "2k": 8,
        "3k": 9,
        "2160p": 10,
        "4k": 11,
        "8k": 12,
    }
    low = (res or "").lower()
    return (order.get(low, 99), low)


def _quality_sort_key(quality: str) -> Tuple[int, str]:
    order = {
        "default": 0,
        "low": 1,
        "medium": 2,
        "high": 3,
        "xhigh": 4,
        "max": 5,
    }
    low = (quality or "").lower()
    return (order.get(low, 99), low)


def _build_vip_discounts(
    pricing_data: Dict[str, Any],
) -> List[Dict[str, Any]]:
    raw_tiers = (pricing_data.get("monthly_tiered_discounts") or {}).get("tiers") or []
    tiers: List[Dict[str, Any]] = []
    for t in raw_tiers:
        rate = float(t.get("discount_rate") or 0.0)
        percent = int(t.get("discount_percent") or round(rate * 100))
        tiers.append(
            {
                "id": str(t.get("id", "")),
                "name": str(t.get("name", "")),
                "min_monthly_credits": int(t.get("min_monthly_credits") or 0),
                "max_monthly_credits": t.get("max_monthly_credits"),
                "discount_rate": rate,
                "discount_percent": percent,
            }
        )
    return tiers


def _discounted_map(
    base_credits: float,
    cny_per_cr: float,
    usd_per_cr: float,
    vip_tiers: List[Dict[str, Any]],
) -> Dict[str, Dict[str, float]]:
    out: Dict[str, Dict[str, float]] = {}
    for tier in vip_tiers:
        rate = tier["discount_rate"]
        if rate <= 0:
            continue
        mult = 1.0 - rate
        cr = base_credits * mult
        out[tier["id"]] = {
            "discount_percent": tier["discount_percent"],
            "credits": _round_num(cr, 2),
            "usd": _round_num(cr * usd_per_cr, 4),
            "cny": _round_num(cr * cny_per_cr, 4),
        }
    return out


def build_benchmark(
    pricing_data: Dict[str, Any],
    competitors_data: Dict[str, Any],
    generated_at: Optional[str] = None,
) -> Dict[str, Any]:
    """Transform live /api/pricing JSON into a structured benchmark snapshot."""
    cny_cpu, usd_cpu, cny_per_cr, usd_per_cr = _currency_rates(pricing_data)
    starter_cfg = pricing_data.get("free_starter_credits") or {}
    starter_credits = int(starter_cfg.get("credits") or 100)
    vip_tiers = _build_vip_discounts(pricing_data)
    source_updated_at = str(pricing_data.get("updated_at") or "")
    snapshot_ts = generated_at or source_updated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    raw_models = list(pricing_data.get("models") or [])
    video_models: List[Dict[str, Any]] = []
    image_models: List[Dict[str, Any]] = []
    audio_models: List[Dict[str, Any]] = []
    other_models: List[Dict[str, Any]] = []

    for model in raw_models:
        modality = str(model.get("modality") or "").lower()
        slug = str(model.get("slug") or "")
        name = str(model.get("name") or slug)
        raw_url = str(model.get("model_url") or f"https://modelhub.cc/models/{slug}")
        model_url = with_utm(raw_url)
        allow_free = bool(model.get("allow_free_trial", False))
        pricing = model.get("pricing") or {}
        specs = model.get("specs") or {}

        if modality == "video":
            min_dur = int(specs.get("min_duration") or 4)
            max_dur = int(specs.get("max_duration") or 15)
            tiers_out: List[Dict[str, Any]] = []
            seen_specs = set()
            for t in pricing.get("tiers") or []:
                spec = str(t.get("spec") or t.get("resolution") or "")
                res = str(t.get("resolution") or spec)
                if spec in seen_specs:
                    continue
                seen_specs.add(spec)
                cr_min = float(t.get("credits_min", t.get("credits", 0)))
                cr_max = float(t.get("credits_max", cr_min))
                usd_s_min = cr_min * usd_per_cr
                usd_s_max = cr_max * usd_per_cr
                cny_s_min = cr_min * cny_per_cr
                cny_s_max = cr_max * cny_per_cr

                cr_5s = cr_min * 5.0
                cr_10s = cr_min * 10.0
                tiers_out.append(
                    {
                        "spec": spec,
                        "resolution": res,
                        "credits_per_sec_min": _round_num(cr_min, 4),
                        "credits_per_sec_max": _round_num(cr_max, 4),
                        "usd_per_sec_min": _round_num(usd_s_min, 6),
                        "usd_per_sec_max": _round_num(usd_s_max, 6),
                        "cny_per_sec_min": _round_num(cny_s_min, 4),
                        "cny_per_sec_max": _round_num(cny_s_max, 4),
                        "clip_5s": {
                            "credits": _round_num(cr_5s, 2),
                            "usd": _round_num(cr_5s * usd_per_cr, 4),
                            "cny": _round_num(cr_5s * cny_per_cr, 4),
                            "vip": _discounted_map(cr_5s, cny_per_cr, usd_per_cr, vip_tiers),
                        },
                        "clip_10s": {
                            "credits": _round_num(cr_10s, 2),
                            "usd": _round_num(cr_10s * usd_per_cr, 4),
                            "cny": _round_num(cr_10s * cny_per_cr, 4),
                            "vip": _discounted_map(cr_10s, cny_per_cr, usd_per_cr, vip_tiers),
                        },
                    }
                )

            tiers_out.sort(key=lambda item: _resolution_sort_key(item["resolution"]))
            lowest_tier = min(tiers_out, key=lambda item: item["credits_per_sec_min"]) if tiers_out else None
            min_clip_credits = (
                _round_num(lowest_tier["credits_per_sec_min"] * min_dur, 2)
                if lowest_tier
                else None
            )
            fits_free = bool(
                allow_free
                and min_clip_credits is not None
                and min_clip_credits <= starter_credits
            )
            max_free_seconds = (
                min(max_dur, int(starter_credits // lowest_tier["credits_per_sec_min"]))
                if fits_free and lowest_tier and lowest_tier["credits_per_sec_min"] > 0
                else 0
            )
            video_models.append(
                {
                    "slug": slug,
                    "name": name,
                    "modality": "video",
                    "model_url": model_url,
                    "allow_free_trial": allow_free,
                    "fits_free_starter_credits": fits_free,
                    "min_duration_seconds": min_dur,
                    "max_duration_seconds": max_dur,
                    "max_free_starter_seconds": max_free_seconds,
                    "min_clip_credits": min_clip_credits,
                    "entry_resolution": lowest_tier["resolution"] if lowest_tier else None,
                    "entry_clip_5s_usd": lowest_tier["clip_5s"]["usd"] if lowest_tier else None,
                    "entry_clip_5s_cny": lowest_tier["clip_5s"]["cny"] if lowest_tier else None,
                    "entry_clip_5s_credits": lowest_tier["clip_5s"]["credits"] if lowest_tier else None,
                    "modes": list(specs.get("modes") or []),
                    "ratios": list(specs.get("ratios") or []),
                    "supports_generate_audio": bool(specs.get("supports_generate_audio", False)),
                    "tiers": tiers_out,
                }
            )

        elif modality == "image":
            tiers_out = []
            for t in pricing.get("tiers") or []:
                cr = float(t.get("credits", t.get("credits_min", 0)))
                tiers_out.append(
                    {
                        "spec": str(t.get("spec") or ""),
                        "resolution": str(t.get("resolution") or ""),
                        "quality": str(t.get("quality") or "default"),
                        "credits": _round_num(cr, 4),
                        "usd": _round_num(cr * usd_per_cr, 6),
                        "cny": _round_num(cr * cny_per_cr, 4),
                        "vip": _discounted_map(cr, cny_per_cr, usd_per_cr, vip_tiers),
                    }
                )
            tiers_out.sort(
                key=lambda item: (
                    _resolution_sort_key(item["resolution"]),
                    _quality_sort_key(item["quality"]),
                )
            )
            lowest = min(tiers_out, key=lambda item: item["credits"]) if tiers_out else None
            highest = max(tiers_out, key=lambda item: item["credits"]) if tiers_out else None
            free_images = (
                int(starter_credits // lowest["credits"])
                if allow_free and lowest and lowest["credits"] > 0
                else 0
            )
            image_models.append(
                {
                    "slug": slug,
                    "name": name,
                    "modality": "image",
                    "model_url": model_url,
                    "allow_free_trial": allow_free,
                    "fits_free_starter_credits": free_images > 0,
                    "max_free_starter_images": free_images,
                    "resolutions": list(specs.get("resolutions") or []),
                    "qualities": list(specs.get("qualities") or []),
                    "entry_spec": lowest["spec"] if lowest else None,
                    "entry_credits": lowest["credits"] if lowest else None,
                    "entry_usd": lowest["usd"] if lowest else None,
                    "entry_cny": lowest["cny"] if lowest else None,
                    "max_spec": highest["spec"] if highest else None,
                    "max_credits": highest["credits"] if highest else None,
                    "max_usd": highest["usd"] if highest else None,
                    "max_cny": highest["cny"] if highest else None,
                    "tiers": tiers_out,
                }
            )

        elif modality == "audio":
            tiers_out = []
            for t in pricing.get("tiers") or []:
                cr = float(t.get("credits", t.get("credits_min", 0)))
                cr_60s = cr * 60.0
                tiers_out.append(
                    {
                        "spec": str(t.get("spec") or ""),
                        "mode": str(t.get("mode") or t.get("spec") or ""),
                        "credits_per_sec": _round_num(cr, 4),
                        "usd_per_sec": _round_num(cr * usd_per_cr, 6),
                        "cny_per_sec": _round_num(cr * cny_per_cr, 4),
                        "per_minute": {
                            "credits": _round_num(cr_60s, 2),
                            "usd": _round_num(cr_60s * usd_per_cr, 4),
                            "cny": _round_num(cr_60s * cny_per_cr, 4),
                            "vip": _discounted_map(cr_60s, cny_per_cr, usd_per_cr, vip_tiers),
                        },
                    }
                )
            tiers_out.sort(key=lambda item: item["credits_per_sec"])
            lowest = tiers_out[0] if tiers_out else None
            audio_models.append(
                {
                    "slug": slug,
                    "name": name,
                    "modality": "audio",
                    "model_url": model_url,
                    "allow_free_trial": allow_free,
                    "fits_free_starter_credits": bool(allow_free and lowest is not None),
                    "max_duration_seconds": int(specs.get("max_duration_seconds") or 360),
                    "modes": list(specs.get("modes") or []),
                    "tiers": tiers_out,
                }
            )
        else:
            other_models.append(
                {
                    "slug": slug,
                    "name": name,
                    "modality": modality or "other",
                    "model_url": model_url,
                    "allow_free_trial": allow_free,
                    "pricing": pricing,
                }
            )

    video_models.sort(
        key=lambda m: (
            m["entry_clip_5s_credits"] if m["entry_clip_5s_credits"] is not None else 1e9,
            m["slug"],
        )
    )
    image_models.sort(
        key=lambda m: (
            m["entry_credits"] if m["entry_credits"] is not None else 1e9,
            m["slug"],
        )
    )

    # Summary highlights
    lowest_video = video_models[0] if video_models else None
    lowest_720p: Optional[Tuple[Dict[str, Any], Dict[str, Any]]] = None
    lowest_1080p: Optional[Tuple[Dict[str, Any], Dict[str, Any]]] = None
    for vm in video_models:
        for t in vm["tiers"]:
            res_low = t["resolution"].lower()
            if res_low == "720p":
                if lowest_720p is None or t["clip_5s"]["credits"] < lowest_720p[1]["clip_5s"]["credits"]:
                    lowest_720p = (vm, t)
            elif res_low == "1080p":
                if lowest_1080p is None or t["clip_5s"]["credits"] < lowest_1080p[1]["clip_5s"]["credits"]:
                    lowest_1080p = (vm, t)

    lowest_image = image_models[0] if image_models else None

    # Normalize competitor entries with UTM on ModelHub comparison links
    competitors_out: List[Dict[str, Any]] = []
    for p in competitors_data.get("providers") or []:
        comp_path = p.get("comparison_path")
        comp_url = with_utm(f"https://modelhub.cc{comp_path}") if comp_path else None
        numeric = p.get("numeric_price_usd_5s")
        source_url = p.get("source_url") or p.get("pricing_url")
        verified_at = p.get("verified_at") or competitors_data.get("verified_at")
        if numeric is not None and (not source_url or not verified_at):
            raise ValueError(
                f"Competitor '{p.get('name')}' has numeric_price_usd_5s without source_url and verified_at."
            )
        competitors_out.append(
            {
                "id": str(p.get("id") or ""),
                "name": str(p.get("name") or ""),
                "pricing_url": str(p.get("pricing_url") or ""),
                "comparison_url": comp_url,
                "billing_model": str(p.get("billing_model") or ""),
                "numeric_price_usd_5s": numeric,
                "price_display": (
                    _fmt_usd(float(numeric))
                    if numeric is not None
                    else str(p.get("price_display") or "Verify live on vendor pricing page")
                ),
                "source_url": source_url,
                "verified_at": verified_at,
                "methodology_notes": str(p.get("methodology_notes") or ""),
            }
        )

    counts = {
        "total": len(raw_models),
        "video": len(video_models),
        "image": len(image_models),
        "audio": len(audio_models),
    }
    if other_models:
        counts["other"] = len(other_models)

    summary: Dict[str, Any] = {
        "lowest_5s_video": (
            {
                "slug": lowest_video["slug"],
                "name": lowest_video["name"],
                "resolution": lowest_video["entry_resolution"],
                "credits": lowest_video["entry_clip_5s_credits"],
                "usd": lowest_video["entry_clip_5s_usd"],
                "cny": lowest_video["entry_clip_5s_cny"],
            }
            if lowest_video
            else None
        ),
        "lowest_5s_720p_video": (
            {
                "slug": lowest_720p[0]["slug"],
                "name": lowest_720p[0]["name"],
                "resolution": "720p",
                "credits": lowest_720p[1]["clip_5s"]["credits"],
                "usd": lowest_720p[1]["clip_5s"]["usd"],
                "cny": lowest_720p[1]["clip_5s"]["cny"],
            }
            if lowest_720p
            else None
        ),
        "lowest_5s_1080p_video": (
            {
                "slug": lowest_1080p[0]["slug"],
                "name": lowest_1080p[0]["name"],
                "resolution": "1080p",
                "credits": lowest_1080p[1]["clip_5s"]["credits"],
                "usd": lowest_1080p[1]["clip_5s"]["usd"],
                "cny": lowest_1080p[1]["clip_5s"]["cny"],
            }
            if lowest_1080p
            else None
        ),
        "lowest_image": (
            {
                "slug": lowest_image["slug"],
                "name": lowest_image["name"],
                "spec": lowest_image["entry_spec"],
                "credits": lowest_image["entry_credits"],
                "usd": lowest_image["entry_usd"],
                "cny": lowest_image["entry_cny"],
            }
            if lowest_image
            else None
        ),
        "free_starter_eligible_video_models": sum(
            1 for m in video_models if m["fits_free_starter_credits"]
        ),
        "free_starter_eligible_image_models": sum(
            1 for m in image_models if m["fits_free_starter_credits"]
        ),
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "service": str(pricing_data.get("service") or "ModelHub"),
        "generated_at": snapshot_ts,
        "source_updated_at": source_updated_at,
        "source_api_url": DEFAULT_PRICING_API_URL,
        "catalog_api_url": str(pricing_data.get("catalog_endpoint") or DEFAULT_MODELS_API_URL),
        "pricing_page_url": with_utm(str(pricing_data.get("pricing_page_url") or "https://modelhub.cc/pricing")),
        "quick_start_url": with_utm("https://modelhub.cc/quick-start"),
        "currency": {
            "cny_credits_per_unit": cny_cpu,
            "usd_credits_per_unit": usd_cpu,
            "cny_per_credit": _round_num(cny_per_cr, 6),
            "usd_per_credit": _round_num(usd_per_cr, 6),
            "zh_cn_note": str((pricing_data.get("currency") or {}).get("zh_cn", {}).get("note") or ""),
            "international_note": str(
                (pricing_data.get("currency") or {}).get("international", {}).get("note") or ""
            ),
        },
        "free_starter_credits": {
            "credits": starter_credits,
            "usd_equivalent": _round_num(starter_credits * usd_per_cr, 4),
            "cny_equivalent": _round_num(starter_credits * cny_per_cr, 4),
            "never_expires": bool(starter_cfg.get("never_expires", True)),
            "note": str(starter_cfg.get("note") or ""),
        },
        "monthly_tiered_discounts": {
            "period": str((pricing_data.get("monthly_tiered_discounts") or {}).get("period") or "calendar_month"),
            "timezone": str((pricing_data.get("monthly_tiered_discounts") or {}).get("timezone") or "Asia/Shanghai"),
            "tiers": vip_tiers,
        },
        "counts": counts,
        "summary": summary,
        "video_models": video_models,
        "image_models": image_models,
        "audio_models": audio_models,
        "competitors": competitors_out,
    }


def _parse_prefix_list(raw: Optional[str]) -> Tuple[str, ...]:
    """Parse a comma-separated list of model slug/name prefixes."""
    if not raw:
        return ()
    return tuple(part.strip().lower() for part in raw.split(",") if part.strip())


def _is_chart_excluded(model: Dict[str, Any], exclude_prefixes: Sequence[str]) -> bool:
    """Return True if a model matches any excluded slug/name prefix for SVG rendering."""
    if not exclude_prefixes:
        return False
    slug = str(model.get("slug") or "").strip().lower()
    name = str(model.get("name") or "").strip().lower()
    for prefix in exclude_prefixes:
        p = prefix.strip().lower()
        if p and (slug.startswith(p) or name.startswith(p)):
            return True
    return False


def generate_video_svg(
    benchmark: Dict[str, Any],
    exclude_prefixes: Sequence[str] = DEFAULT_CHART_EXCLUDED_PREFIXES,
) -> str:
    """Render a crisp, self-contained SVG bar chart of 5-second video costs (USD).

    By default excludes ``kling-*`` models from the public SVG chart so the asset
    can be attached directly to social threads; ``data/benchmark.json`` always
    retains the full live catalog from ``GET /api/pricing``.
    """
    video_models: List[Dict[str, Any]] = [
        vm
        for vm in (benchmark.get("video_models") or [])
        if not _is_chart_excluded(vm, exclude_prefixes)
    ]
    series_defs = [
        ("480p", "480p Draft", "#0ea5e9"),
        ("720p", "720p HD", "#4f46e5"),
        ("1080p", "1080p Full HD", "#0f766e"),
    ]

    rows: List[Tuple[Dict[str, Any], List[Tuple[str, str, float, float]]]] = []
    max_usd = 0.0
    for vm in video_models:
        tier_map = {t["resolution"].lower(): t for t in vm["tiers"]}
        bars: List[Tuple[str, str, float, float]] = []
        for res_key, _label, color in series_defs:
            t = tier_map.get(res_key)
            if t is not None:
                usd = float(t["clip_5s"]["usd"])
                cny = float(t["clip_5s"]["cny"])
                bars.append((res_key, color, usd, cny))
                if usd > max_usd:
                    max_usd = usd
        # Fallback if a future model only has non-480p/720p/1080p tiers
        if not bars and vm["tiers"]:
            t = vm["tiers"][0]
            usd = float(t["clip_5s"]["usd"])
            cny = float(t["clip_5s"]["cny"])
            bars.append((t["resolution"], "#6366f1", usd, cny))
            if usd > max_usd:
                max_usd = usd
        rows.append((vm, bars))

    # Axis max rounded up cleanly
    axis_max = max(0.5, math.ceil(max_usd * 4.0) / 4.0)

    width = 920
    left_pad = 195
    right_pad = 155
    plot_width = width - left_pad - right_pad
    top_header = 96
    bar_height = 14
    bar_gap = 4
    row_pad_y = 14

    row_heights: List[int] = []
    for _vm, bars in rows:
        n_bars = max(1, len(bars))
        row_h = n_bars * bar_height + (n_bars - 1) * bar_gap + row_pad_y
        row_heights.append(row_h)

    plot_height = sum(row_heights) + 12
    footer_height = 68
    height = top_header + plot_height + footer_height

    font_family = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    source_date = (benchmark.get("source_updated_at") or benchmark.get("generated_at") or "")[:10]
    video_count = len(rows)

    lines: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="ModelHub Live 5-Second AI Video API Pricing Benchmark">',
        "  <title>ModelHub Live 5-Second AI Video API Pricing Benchmark (USD &amp; CNY)</title>",
        "  <defs>",
        "    <style>",
        f"      .title {{ font: 700 18px {font_family}; fill: #0f172a; }}",
        f"      .subtitle {{ font: 400 12px {font_family}; fill: #475569; }}",
        f"      .legend {{ font: 600 11.5px {font_family}; fill: #334155; }}",
        f"      .model-name {{ font: 600 12.5px {font_family}; fill: #0f172a; }}",
        f"      .model-meta {{ font: 400 10.5px {font_family}; fill: #64748b; }}",
        f"      .bar-val {{ font: 600 11px {font_family}; fill: #1e293b; }}",
        f"      .axis-lbl {{ font: 500 11px {font_family}; fill: #64748b; }}",
        f"      .footer {{ font: 400 11px {font_family}; fill: #475569; }}",
        "    </style>",
        "  </defs>",
        f'  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="#ffffff" stroke="#d0d7de" />',
        f'  <text x="24" y="34" class="title">Live 5-Second AI Video API Pricing (USD &amp; CNY)</text>',
        f'  <text x="24" y="54" class="subtitle">{xml_escape(str(video_count))} live video models from GET modelhub.cc/api/pricing · Pay-as-you-go · 100 free starter credits · 100% auto-refund on failures</text>',
    ]

    # Legend
    legend_x = 24
    legend_y = 76
    for _res_key, label, color in series_defs:
        lines.append(
            f'  <rect x="{legend_x}" y="{legend_y - 10}" width="12" height="12" rx="3" fill="{color}" />'
        )
        lines.append(
            f'  <text x="{legend_x + 18}" y="{legend_y}" class="legend">{xml_escape(label)}</text>'
        )
        legend_x += 120
    lines.append(
        f'  <text x="{width - 24}" y="{legend_y}" text-anchor="end" class="axis-lbl">Snapshot: {xml_escape(source_date or "live")}</text>'
    )

    # Vertical gridlines
    grid_top = top_header - 6
    grid_bottom = top_header + plot_height - 4
    num_ticks = 5
    for i in range(num_ticks + 1):
        val = (axis_max / num_ticks) * i
        x = left_pad + (val / axis_max) * plot_width
        stroke = "#cbd5e1" if i == 0 else "#e2e8f0"
        dash = "" if i == 0 else ' stroke-dasharray="3 3"'
        lines.append(
            f'  <line x1="{x:.1f}" y1="{grid_top}" x2="{x:.1f}" y2="{grid_bottom}" stroke="{stroke}" stroke-width="1"{dash} />'
        )
        lines.append(
            f'  <text x="{x:.1f}" y="{grid_bottom + 16}" text-anchor="middle" class="axis-lbl">${val:.2f}</text>'
        )

    # Rows and bars
    curr_y = top_header
    for idx, ((vm, bars), row_h) in enumerate(zip(rows, row_heights)):
        if idx % 2 == 1:
            lines.append(
                f'  <rect x="16" y="{curr_y - 4}" width="{width - 32}" height="{row_h}" rx="6" fill="#f8fafc" />'
            )

        bars_block_h = len(bars) * bar_height + (len(bars) - 1) * bar_gap
        label_center_y = curr_y + (bars_block_h / 2.0)
        lines.append(
            f'  <text x="{left_pad - 14}" y="{label_center_y - 1:.1f}" text-anchor="end" class="model-name">{xml_escape(vm["name"])}</text>'
        )
        free_tag = "Free trial OK" if vm.get("fits_free_starter_credits") else "Top-up tier"
        meta_text = f'{vm["min_duration_seconds"]}-{vm["max_duration_seconds"]}s · {free_tag}'
        lines.append(
            f'  <text x="{left_pad - 14}" y="{label_center_y + 13:.1f}" text-anchor="end" class="model-meta">{xml_escape(meta_text)}</text>'
        )

        bar_y = curr_y + 2
        for res_key, color, usd, cny in bars:
            bar_w = max(3.0, (usd / axis_max) * plot_width)
            lines.append(
                f'  <rect x="{left_pad}" y="{bar_y}" width="{bar_w:.1f}" height="{bar_height}" rx="3" fill="{color}" />'
            )
            val_label = f"{res_key}: {_fmt_usd(usd)} ({_fmt_cny(cny)})"
            lines.append(
                f'  <text x="{left_pad + bar_w + 6:.1f}" y="{bar_y + 10.5:.1f}" class="bar-val">{xml_escape(val_label)}</text>'
            )
            bar_y += bar_height + bar_gap

        curr_y += row_h

    # Footer
    footer_y1 = height - 28
    footer_y2 = height - 12
    lines.append(
        f'  <text x="24" y="{footer_y1}" class="footer">Sorted by lowest 5-second clip cost (USD). Exchange: 600 credits = $1 USD (tax-excl.) | 100 credits = ¥1 CNY. 2K/4K tiers listed in README tables.</text>'
    )
    lines.append(
        f'  <text x="24" y="{footer_y2}" class="footer">Volume discounts: automatic 3% (VIP1) / 6% (VIP2) / 9% (VIP3) monthly tiers. Regenerate anytime with scripts/fetch_benchmark.py.</text>'
    )
    lines.append("</svg>\n")
    return "\n".join(lines)


def render_markdown_section(benchmark: Dict[str, Any]) -> str:
    """Render the auto-updated benchmark Markdown tables for README.md."""
    counts = benchmark.get("counts") or {}
    summary = benchmark.get("summary") or {}
    starter = benchmark.get("free_starter_credits") or {}
    vip_tiers = (benchmark.get("monthly_tiered_discounts") or {}).get("tiers") or []
    source_updated = benchmark.get("source_updated_at") or benchmark.get("generated_at") or "live"
    pricing_url = with_utm("https://modelhub.cc/pricing")
    calc_url = with_utm("https://modelhub.cc/tools/pricing-calculator")
    quickstart_url = with_utm("https://modelhub.cc/quick-start")

    out: List[str] = []
    out.append(
        f"> **Live Snapshot**: `{source_updated}` · **{counts.get('total', 0)} active models** "
        f"({counts.get('video', 0)} video, {counts.get('image', 0)} image, {counts.get('audio', 0)} audio) "
        f"fetched directly from unauthenticated `GET https://modelhub.cc/api/pricing`."
    )
    out.append("")

    # Snapshot highlights
    bullets: List[str] = []
    lv = summary.get("lowest_5s_video")
    if lv:
        bullets.append(
            f"- **Lowest 5s Video Clip**: `{lv['slug']}` ({lv['resolution']}) at **{_fmt_usd(lv['usd'])} / {_fmt_cny(lv['cny'])}** ({_fmt_credits(lv['credits'])} credits)"
        )
    l720 = summary.get("lowest_5s_720p_video")
    if l720:
        bullets.append(
            f"- **Lowest 5s 720p HD Clip**: `{l720['slug']}` at **{_fmt_usd(l720['usd'])} / {_fmt_cny(l720['cny'])}** ({_fmt_credits(l720['credits'])} credits)"
        )
    l1080 = summary.get("lowest_5s_1080p_video")
    if l1080:
        bullets.append(
            f"- **Lowest 5s 1080p Full HD Clip**: `{l1080['slug']}` at **{_fmt_usd(l1080['usd'])} / {_fmt_cny(l1080['cny'])}** ({_fmt_credits(l1080['credits'])} credits)"
        )
    li = summary.get("lowest_image")
    if li:
        bullets.append(
            f"- **Lowest Per-Image Rate**: `{li['slug']}` ({li['spec']}) at **{_fmt_usd(li['usd'])} / {_fmt_cny(li['cny'])}** ({_fmt_credits(li['credits'])} credits)"
        )
    bullets.append(
        f"- **Free Starter Credits**: **{starter.get('credits', 100)} never-expiring credits** "
        f"({_fmt_usd(starter.get('usd_equivalent', 0.1667))} / {_fmt_cny(starter.get('cny_equivalent', 1.0))}) "
        f"— runs **{summary.get('free_starter_eligible_video_models', 0)}/{counts.get('video', 0)} video models** "
        f"and **{summary.get('free_starter_eligible_image_models', 0)}/{counts.get('image', 0)} image models** immediately. "
        f"[Claim 100 Free Credits]({quickstart_url}) · [Interactive Calculator]({calc_url})"
    )
    out.extend(bullets)
    out.append("")

    # Video table
    out.append("### Video Generation Models (Per-Second, 5-Second & 10-Second Costs)")
    out.append("")
    out.append(
        "| Model | Resolution | Per Second (Credits / USD / CNY) | **5s Clip (USD / CNY)** | **10s Clip (USD / CNY)** | VIP3 (-9%) 5s USD | Duration | 100 Free Credits |"
    )
    out.append("|---|---|---|---|---|---|---|---|")
    for vm in benchmark.get("video_models") or []:
        dur_range = f"{vm['min_duration_seconds']}–{vm['max_duration_seconds']}s"
        free_note = (
            f"Yes (up to {vm['max_free_starter_seconds']}s @ {vm['entry_resolution']})"
            if vm["fits_free_starter_credits"]
            else "Top-up required"
        )
        for idx, tier in enumerate(vm["tiers"]):
            model_cell = f"[`{vm['slug']}`]({vm['model_url']})" if idx == 0 else "↳"
            cr_s = _fmt_credits(tier["credits_per_sec_min"])
            per_s = f"{cr_s} cr / {_fmt_usd(tier['usd_per_sec_min'])} / {_fmt_cny(tier['cny_per_sec_min'])}"
            c5 = tier["clip_5s"]
            c10 = tier["clip_10s"]
            clip_5s = f"**{_fmt_usd(c5['usd'])}** / {_fmt_cny(c5['cny'])} ({_fmt_credits(c5['credits'])} cr)"
            clip_10s = f"{_fmt_usd(c10['usd'])} / {_fmt_cny(c10['cny'])} ({_fmt_credits(c10['credits'])} cr)"
            vip3_usd = (
                _fmt_usd(c5["vip"]["vip3"]["usd"])
                if "vip3" in c5["vip"]
                else "-"
            )
            out.append(
                f"| {model_cell} | `{tier['resolution']}` | {per_s} | {clip_5s} | {clip_10s} | {vip3_usd} | {dur_range if idx == 0 else ''} | {free_note if idx == 0 else ''} |"
            )
    out.append("")

    # Image table
    out.append("### Image Generation Models (Per-Image Costs)")
    out.append("")
    out.append(
        "| Model | Entry Tier | Entry Cost (Credits / USD / CNY) | Highest Tier | Max Cost (USD / CNY) | Free 100-Credit Run |"
    )
    out.append("|---|---|---|---|---|---|")
    for im in benchmark.get("image_models") or []:
        entry_cost = (
            f"{_fmt_credits(im['entry_credits'])} cr / **{_fmt_usd(im['entry_usd'])}** / {_fmt_cny(im['entry_cny'])}"
            if im["entry_credits"] is not None
            else "-"
        )
        max_cost = (
            f"{_fmt_usd(im['max_usd'])} / {_fmt_cny(im['max_cny'])}"
            if im["max_credits"] is not None
            else "-"
        )
        free_note = (
            f"Up to {im['max_free_starter_images']} images"
            if im["max_free_starter_images"] > 0
            else "Top-up required"
        )
        out.append(
            f"| [`{im['slug']}`]({im['model_url']}) | `{im['entry_spec']}` | {entry_cost} | `{im['max_spec']}` | {max_cost} | {free_note} |"
        )
    out.append("")

    # Audio table
    out.append("### Audio Generation & Processing Models")
    out.append("")
    out.append("| Model | Mode | Per Second (Credits / USD / CNY) | Per Minute (USD / CNY) | Max Duration |")
    out.append("|---|---|---|---|---|")
    for am in benchmark.get("audio_models") or []:
        for idx, tier in enumerate(am["tiers"]):
            model_cell = f"[`{am['slug']}`]({am['model_url']})" if idx == 0 else "↳"
            per_s = f"{_fmt_credits(tier['credits_per_sec'])} cr / {_fmt_usd(tier['usd_per_sec'])} / {_fmt_cny(tier['cny_per_sec'])}"
            pm = tier["per_minute"]
            per_m = f"**{_fmt_usd(pm['usd'])}** / {_fmt_cny(pm['cny'])} ({_fmt_credits(pm['credits'])} cr)"
            dur = f"{am['max_duration_seconds']}s" if idx == 0 else ""
            out.append(f"| {model_cell} | `{tier['mode']}` | {per_s} | {per_m} | {dur} |")
    out.append("")

    # VIP monthly volume discount tiers
    if vip_tiers:
        out.append("### Automatic Monthly Volume Discounts (VIP Tiers)")
        out.append("")
        out.append("| Tier | Monthly Credit Spend (Asia/Shanghai) | Discount | Effective USD/600 cr Equivalent |")
        out.append("|---|---|---|---|")
        for vt in vip_tiers:
            min_c = f"{vt['min_monthly_credits']:,}"
            max_c = f"{vt['max_monthly_credits']:,}" if vt["max_monthly_credits"] is not None else "∞"
            eff = 1.0 - vt["discount_rate"]
            out.append(
                f"| **{vt['name']}** (`{vt['id']}`) | {min_c} – {max_c} credits | **{vt['discount_percent']}%** | ${eff:.2f} per 600 cr |"
            )
        out.append("")

    # Competitor reference table (strict zero-fabrication)
    competitors = benchmark.get("competitors") or []
    if competitors:
        out.append("### Cross-Provider Reference Index (Live Verification Links)")
        out.append("")
        out.append(
            "> **Strict Honesty Policy**: Competitor video API rates vary by model endpoint, resolution, audio toggle, and frequent pricing updates. "
            "Rather than publishing stale or estimated competitor numbers, this benchmark links directly to each provider's official pricing page for live verification alongside [ModelHub's live pricing]({pricing_url}).".format(
                pricing_url=pricing_url
            )
        )
        out.append("")
        out.append("| Provider | Billing Model | 5s Reference Price | Official Pricing | Comparison Guide |")
        out.append("|---|---|---|---|---|")
        for comp in competitors:
            if comp["numeric_price_usd_5s"] is not None:
                price_cell = f"**{comp['price_display']}** (verified {comp['verified_at']})"
            else:
                price_cell = f"[Verify live on vendor pricing page]({comp['pricing_url']})"
            official_cell = f"[Official Pricing]({comp['pricing_url']})"
            guide_cell = (
                f"[ModelHub vs {comp['name'].split(' ')[0]}]({comp['comparison_url']})"
                if comp.get("comparison_url")
                else "—"
            )
            out.append(
                f"| **{comp['name']}** | {comp['billing_model']} | {price_cell} | {official_cell} | {guide_cell} |"
            )
        out.append("")

    return "\n".join(out).strip()


def update_readme_markers(readme_path: Path, generated_markdown: str) -> bool:
    """Replace content between BENCHMARK_TABLE markers in README.md idempotently.

    Returns True if the file was modified, False if already up to date.
    """
    content = readme_path.read_text(encoding="utf-8")
    start_idx = content.find(MARKER_START)
    end_idx = content.find(MARKER_END)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise ValueError(
            f"{readme_path} must contain {MARKER_START} followed by {MARKER_END}."
        )
    before = content[: start_idx + len(MARKER_START)]
    after = content[end_idx:]
    updated = f"{before}\n\n{generated_markdown}\n\n{after}"
    if updated == content:
        return False
    readme_path.write_text(updated, encoding="utf-8")
    return True


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fetch live ModelHub AI Video & Multimodal pricing and regenerate benchmark outputs."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Optional local JSON file matching GET /api/pricing schema (for offline deterministic runs/tests).",
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_PRICING_API_URL,
        help=f"Live pricing API URL (default: {DEFAULT_PRICING_API_URL}).",
    )
    parser.add_argument(
        "--competitors",
        type=Path,
        default=DEFAULT_COMPETITORS_PATH,
        help="Path to competitors.json reference metadata.",
    )
    parser.add_argument(
        "--output-json",
        type=Path,
        default=DEFAULT_OUTPUT_JSON_PATH,
        help="Path to write machine-readable benchmark.json.",
    )
    parser.add_argument(
        "--output-svg",
        type=Path,
        default=DEFAULT_OUTPUT_SVG_PATH,
        help="Path to write video-pricing-chart.svg.",
    )
    parser.add_argument(
        "--readme",
        type=Path,
        default=DEFAULT_README_PATH,
        help="Path to README.md containing BENCHMARK_TABLE markers.",
    )
    parser.add_argument(
        "--no-readme",
        action="store_true",
        help="Skip updating README.md markers.",
    )
    parser.add_argument(
        "--chart-exclude-prefixes",
        default=",".join(DEFAULT_CHART_EXCLUDED_PREFIXES),
        help=(
            "Comma-separated model slug/name prefixes excluded from the SVG chart "
            "(default: 'kling' for social-media publishing compliance; pass '' to include all models). "
            "Does not affect data/benchmark.json."
        ),
    )
    parser.add_argument(
        "--generated-at",
        default=None,
        help="Optional ISO-8601 timestamp override for generated_at (defaults to source updated_at for determinism).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    pricing_data = load_pricing_data(input_path=args.input, api_url=args.api_url)
    competitors_data = load_competitors_data(args.competitors)

    benchmark = build_benchmark(
        pricing_data=pricing_data,
        competitors_data=competitors_data,
        generated_at=args.generated_at,
    )

    args.output_json.parent.mkdir(parents=True, exist_ok=True)
    args.output_json.write_text(
        json.dumps(benchmark, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    svg = generate_video_svg(
        benchmark,
        exclude_prefixes=_parse_prefix_list(args.chart_exclude_prefixes),
    )
    args.output_svg.parent.mkdir(parents=True, exist_ok=True)
    args.output_svg.write_text(svg, encoding="utf-8")

    readme_changed = False
    if not args.no_readme:
        md_section = render_markdown_section(benchmark)
        readme_changed = update_readme_markers(args.readme, md_section)

    counts = benchmark["counts"]
    lv = benchmark["summary"].get("lowest_5s_video") or {}
    print(
        f"Benchmark updated: {counts['total']} models "
        f"({counts['video']} video, {counts['image']} image, {counts['audio']} audio) | "
        f"lowest 5s video: {lv.get('slug', '-')} ({lv.get('resolution', '-')}) = "
        f"{_fmt_usd(lv.get('usd', 0.0))} / {_fmt_cny(lv.get('cny', 0.0))} | "
        f"README updated: {readme_changed}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
