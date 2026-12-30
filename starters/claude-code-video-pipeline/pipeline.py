#!/usr/bin/env python3
"""Claude Code / AI Agent End-to-End Video Workflow Starter (ModelHub).

Zero third-party dependencies (Python 3.9+ standard library only).

Modes:
  1. Cost Estimator / Dry-Run (`--estimate` / `--dry-run`, or automatic fallback
     whenever MODELHUB_API_KEY is unset):
     Calls unauthenticated GET https://modelhub.cc/api/pricing to compute exact
     per-shot and total credits, USD, and CNY, plus 100-free-starter-credit fit.
  2. Live Video Generation (`--run` with MODELHUB_API_KEY set):
     Validates shots against live specs, submits tasks to
     POST https://modelhub.cc/v1/videos/generations, polls
     GET https://modelhub.cc/v1/videos/tasks/{taskId} with exponential backoff,
     downloads completed MP4 outputs, and writes a structured manifest.json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

DEFAULT_BASE_URL = "https://modelhub.cc"
STARTER_UTM = (
    "utm_source=workflow_starter"
    "&utm_medium=github"
    "&utm_campaign=claude_code_video"
)
QUICK_START_URL = f"https://modelhub.cc/quick-start?{STARTER_UTM}"
REGISTER_URL = f"https://modelhub.cc/register?{STARTER_UTM}"
PRICING_URL = f"https://modelhub.cc/pricing?{STARTER_UTM}"

TERMINAL_STATUSES = {
    "completed",
    "succeeded",
    "success",
    "failed",
    "error",
    "cancelled",
    "canceled",
}
SUCCESS_STATUSES = {"completed", "succeeded", "success"}

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_STORYBOARD_PATH = SCRIPT_DIR / "sample_storyboard.json"
DEFAULT_OUTPUT_DIR = SCRIPT_DIR / "output"


class PipelineError(Exception):
    """Structured pipeline error with exit code and optional HTTP status."""

    def __init__(
        self,
        message: str,
        exit_code: int = 1,
        http_status: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.exit_code = exit_code
        self.http_status = http_status
        self.details = details or {}


def with_utm(url: str, utm_query: str = STARTER_UTM) -> str:
    """Append workflow starter UTM parameters to a ModelHub web URL."""
    parsed = urllib.parse.urlsplit(url)
    existing = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    extra = urllib.parse.parse_qsl(utm_query, keep_blank_values=True)
    existing_keys = {k for k, _ in existing}
    merged = list(existing) + [(k, v) for k, v in extra if k not in existing_keys]
    return urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(merged), parsed.fragment)
    )


def _normalize_origin(base_url: str) -> str:
    cleaned = (base_url or DEFAULT_BASE_URL).strip().rstrip("/")
    for suffix in ("/v1", "/api"):
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
    return cleaned


def http_json(
    method: str,
    url: str,
    api_key: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    timeout: float = 30.0,
) -> Dict[str, Any]:
    """Perform an HTTP JSON request using Python stdlib urllib."""
    headers = {
        "Accept": "application/json",
        "User-Agent": "modelhub-claude-code-video-starter/1.0",
    }
    data_bytes: Optional[bytes] = None
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data_bytes = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body.strip() else {}
    except urllib.error.HTTPError as exc:
        raw_err = ""
        parsed_err: Dict[str, Any] = {}
        try:
            raw_err = exc.read().decode("utf-8", errors="replace")
            parsed_err = json.loads(raw_err) if raw_err.strip().startswith("{") else {}
        except Exception:
            parsed_err = {}

        err_msg = _extract_error_message(parsed_err, raw_err, exc.reason)
        if exc.code == 402 or (
            exc.code == 429 and "insufficient_quota" in (raw_err.lower() + err_msg.lower())
        ):
            raise PipelineError(
                f"Insufficient ModelHub credits (HTTP {exc.code}): {err_msg}\n"
                f"Recharge prepaid credits (no subscription, never expire, 100% auto-refund on failures):\n"
                f"  {PRICING_URL}",
                exit_code=3,
                http_status=exc.code,
                details={"response": parsed_err or raw_err, "pricing_url": PRICING_URL},
            ) from exc
        if exc.code == 401:
            raise PipelineError(
                f"Authentication failed (HTTP 401): {err_msg}\n"
                f"Verify MODELHUB_API_KEY or create a key with 100 free starter credits:\n"
                f"  {QUICK_START_URL}",
                exit_code=2,
                http_status=401,
                details={"response": parsed_err or raw_err, "quick_start_url": QUICK_START_URL},
            ) from exc
        raise PipelineError(
            f"HTTP {exc.code} calling {method} {url}: {err_msg}",
            exit_code=1,
            http_status=exc.code,
            details={"response": parsed_err or raw_err},
        ) from exc
    except urllib.error.URLError as exc:
        raise PipelineError(f"Network error calling {url}: {exc.reason}", exit_code=1) from exc
    except json.JSONDecodeError as exc:
        raise PipelineError(f"Invalid JSON from {url}: {exc}", exit_code=1) from exc


def _extract_error_message(parsed: Dict[str, Any], raw: str, fallback: Any) -> str:
    err = parsed.get("error")
    if isinstance(err, dict) and err.get("message"):
        return str(err["message"])
    if isinstance(err, str) and err:
        return err
    if parsed.get("message"):
        return str(parsed["message"])
    if raw.strip():
        return raw.strip()[:300]
    return str(fallback)


def load_pricing(
    origin: str,
    pricing_file: Optional[Path] = None,
    requester: Callable[..., Dict[str, Any]] = http_json,
) -> Dict[str, Any]:
    """Load live unauthenticated pricing from GET /api/pricing or an offline file."""
    if pricing_file is not None:
        return json.loads(pricing_file.read_text(encoding="utf-8"))
    return requester("GET", f"{origin}/api/pricing")


def load_storyboard(path: Path) -> Dict[str, Any]:
    """Read and minimally validate a storyboard JSON file."""
    if not path.exists():
        raise PipelineError(f"Storyboard file not found: {path}", exit_code=1)
    data = json.loads(path.read_text(encoding="utf-8"))
    shots = data.get("shots")
    if not isinstance(shots, list) or not shots:
        raise PipelineError(
            f"Storyboard {path} must contain a non-empty 'shots' array.",
            exit_code=1,
        )
    return data


def _currency_factors(pricing_data: Dict[str, Any]) -> Tuple[float, float]:
    currency = pricing_data.get("currency") or {}
    zh = currency.get("zh_cn") or {}
    intl = currency.get("international") or {}
    cny_cpu = float(zh.get("credits_per_unit") or 100.0)
    usd_cpu = float(intl.get("credits_per_unit") or 600.0)
    return (1.0 / cny_cpu, 1.0 / usd_cpu)


def estimate_storyboard(
    storyboard: Dict[str, Any],
    pricing_data: Dict[str, Any],
) -> Dict[str, Any]:
    """Validate storyboard shots against live pricing and calculate exact costs."""
    cny_per_cr, usd_per_cr = _currency_factors(pricing_data)
    starter_credits = int((pricing_data.get("free_starter_credits") or {}).get("credits") or 100)

    models_by_slug: Dict[str, Dict[str, Any]] = {}
    for m in pricing_data.get("models") or []:
        slug = str(m.get("slug") or "").lower()
        if slug:
            models_by_slug[slug] = m

    shot_estimates: List[Dict[str, Any]] = []
    total_credits = 0.0
    total_duration = 0
    cumulative_credits = 0.0
    sequential_free_shots = 0
    sequential_blocked = False
    individual_free_shots = 0

    for idx, shot in enumerate(storyboard["shots"], start=1):
        shot_id = str(shot.get("id") or f"shot-{idx:02d}")
        model_slug = str(shot.get("model") or "").strip().lower()
        prompt = str(shot.get("prompt") or "").strip()
        if not model_slug:
            raise PipelineError(f"Shot '{shot_id}' is missing required 'model'.", exit_code=1)
        if not prompt:
            raise PipelineError(f"Shot '{shot_id}' is missing required 'prompt'.", exit_code=1)

        model = models_by_slug.get(model_slug)
        if model is None:
            valid_videos = [
                str(m.get("slug"))
                for m in (pricing_data.get("models") or [])
                if str(m.get("modality")).lower() == "video"
            ]
            raise PipelineError(
                f"Shot '{shot_id}' uses unknown model '{model_slug}'. "
                f"Active video models: {', '.join(valid_videos)}",
                exit_code=1,
            )
        if str(model.get("modality")).lower() != "video":
            raise PipelineError(
                f"Shot '{shot_id}' model '{model_slug}' has modality '{model.get('modality')}', expected 'video'.",
                exit_code=1,
            )

        specs = model.get("specs") or {}
        tiers = (model.get("pricing") or {}).get("tiers") or []
        req_res = str(shot.get("resolution") or "").strip().lower()
        tier = None
        if req_res:
            for t in tiers:
                if str(t.get("resolution") or t.get("spec") or "").lower() == req_res:
                    tier = t
                    break
            if tier is None:
                valid_res = [str(t.get("resolution") or t.get("spec")) for t in tiers]
                raise PipelineError(
                    f"Shot '{shot_id}': resolution '{shot.get('resolution')}' is not supported by "
                    f"'{model_slug}'. Valid resolutions: {', '.join(valid_res)}",
                    exit_code=1,
                )
        else:
            if not tiers:
                raise PipelineError(f"No pricing tiers found for '{model_slug}'.", exit_code=1)
            tier = min(tiers, key=lambda t: float(t.get("credits_min", 1e9)))

        min_dur = int(specs.get("min_duration") or 4)
        max_dur = int(specs.get("max_duration") or 30)
        duration = int(shot.get("duration") if shot.get("duration") is not None else min_dur)
        if duration < min_dur or duration > max_dur:
            raise PipelineError(
                f"Shot '{shot_id}': duration {duration}s is out of range for '{model_slug}' "
                f"({min_dur}-{max_dur}s).",
                exit_code=1,
            )

        allowed_modes = [str(m) for m in (specs.get("modes") or [])]
        func_mode = shot.get("functionMode")
        if model_slug == "kling-4.5-preview":
            if func_mode and func_mode != "first_last_frames":
                raise PipelineError(
                    f"Shot '{shot_id}': kling-4.5-preview requires functionMode='first_last_frames'.",
                    exit_code=1,
                )
            func_mode = "first_last_frames"
        elif func_mode and allowed_modes and func_mode not in allowed_modes:
            raise PipelineError(
                f"Shot '{shot_id}': functionMode '{func_mode}' is not supported by '{model_slug}'. "
                f"Allowed: {', '.join(allowed_modes)}",
                exit_code=1,
            )

        rate_cr = float(tier.get("credits_min", tier.get("credits", 0)))
        shot_credits = round(rate_cr * duration, 2)
        shot_usd = round(shot_credits * usd_per_cr, 4)
        shot_cny = round(shot_credits * cny_per_cr, 4)

        allow_free = bool(model.get("allow_free_trial", False))
        fits_individually = bool(allow_free and shot_credits <= starter_credits)
        if fits_individually:
            individual_free_shots += 1

        if not sequential_blocked and allow_free and (cumulative_credits + shot_credits) <= starter_credits:
            cumulative_credits += shot_credits
            sequential_free_shots += 1
            fits_sequentially = True
        else:
            sequential_blocked = True
            fits_sequentially = False

        total_credits += shot_credits
        total_duration += duration
        shot_estimates.append(
            {
                "id": shot_id,
                "title": str(shot.get("title") or shot_id),
                "model": model["slug"],
                "resolution": str(tier.get("resolution") or tier.get("spec")),
                "duration_seconds": duration,
                "ratio": str(shot.get("ratio") or "16:9"),
                "functionMode": func_mode,
                "credits_per_sec": rate_cr,
                "estimated_credits": shot_credits,
                "estimated_usd": shot_usd,
                "estimated_cny": shot_cny,
                "allow_free_trial": allow_free,
                "fits_individually_in_free_credits": fits_individually,
                "fits_sequentially_in_free_credits": fits_sequentially,
                "model_url": with_utm(str(model.get("model_url") or f"https://modelhub.cc/models/{model['slug']}")),
            }
        )

    total_credits = round(total_credits, 2)
    total_usd = round(total_credits * usd_per_cr, 4)
    total_cny = round(total_credits * cny_per_cr, 4)
    shortfall = max(0.0, round(total_credits - starter_credits, 2))

    return {
        "project": str(storyboard.get("project") or "untitled-video-project"),
        "description": str(storyboard.get("description") or ""),
        "pricing_updated_at": str(pricing_data.get("updated_at") or ""),
        "free_starter_credits": starter_credits,
        "shot_count": len(shot_estimates),
        "total_duration_seconds": total_duration,
        "total_credits": total_credits,
        "total_usd": total_usd,
        "total_cny": total_cny,
        "sequential_shots_in_free_credits": sequential_free_shots,
        "individual_shots_in_free_credits": individual_free_shots,
        "credits_remaining_after_sequential_free": round(max(0.0, starter_credits - cumulative_credits), 2),
        "additional_credits_needed_for_full_run": shortfall,
        "quick_start_url": QUICK_START_URL,
        "register_url": REGISTER_URL,
        "pricing_url": PRICING_URL,
        "shots": shot_estimates,
    }


def format_estimate_text(
    estimate: Dict[str, Any],
    api_key_present: bool,
    run_requested_without_key: bool = False,
) -> str:
    """Format a clean human- and agent-readable cost estimate summary."""
    lines: List[str] = []
    if run_requested_without_key:
        lines.append("MODELHUB_API_KEY is not set — cannot execute live `--run` yet.")
        lines.append("Falling back to unauthenticated live cost estimate from GET https://modelhub.cc/api/pricing:")
        lines.append("")
    elif not api_key_present:
        lines.append("MODELHUB_API_KEY is not set — running in free unauthenticated Cost Estimator / Dry-Run mode.")
        lines.append("")

    lines.append(f"Project: {estimate['project']}")
    if estimate.get("pricing_updated_at"):
        lines.append(f"Live Pricing Snapshot: {estimate['pricing_updated_at']}")
    lines.append("")

    header = f"{'SHOT':<24} {'MODEL':<20} {'SPEC':<10} {'CREDITS':>9} {'USD':>9} {'CNY':>9}  FREE 100 CR"
    lines.append(header)
    lines.append("-" * len(header))
    for s in estimate["shots"]:
        spec = f"{s['resolution']}/{s['duration_seconds']}s"
        free_lbl = "YES" if s["fits_individually_in_free_credits"] else "Top-up"
        lines.append(
            f"{s['id']:<24} {s['model']:<20} {spec:<10} "
            f"{s['estimated_credits']:>9.1f} ${s['estimated_usd']:>8.4f} ¥{s['estimated_cny']:>8.2f}  {free_lbl}"
        )
    lines.append("-" * len(header))
    lines.append(
        f"{'TOTAL':<24} {str(estimate['shot_count']) + ' shots':<20} "
        f"{str(estimate['total_duration_seconds']) + 's':<10} "
        f"{estimate['total_credits']:>9.1f} ${estimate['total_usd']:>8.4f} ¥{estimate['total_cny']:>8.2f}"
    )
    lines.append("")

    starter = estimate["free_starter_credits"]
    seq = estimate["sequential_shots_in_free_credits"]
    indiv = estimate["individual_shots_in_free_credits"]
    total_shots = estimate["shot_count"]
    lines.append(f"100 Free Starter Credits Analysis ({starter} never-expiring starter credits):")
    lines.append(
        f"  - Sequential fit: {seq}/{total_shots} shot(s) run sequentially inside {starter} free credits "
        f"({estimate['credits_remaining_after_sequential_free']:.0f} credits left after shot {seq})."
    )
    lines.append(
        f"  - Individual eligibility: {indiv}/{total_shots} shot(s) fit individually inside {starter} free credits."
    )
    if estimate["additional_credits_needed_for_full_run"] > 0:
        lines.append(
            f"  - Full storyboard requires +{estimate['additional_credits_needed_for_full_run']:.0f} additional credits "
            f"beyond free starter credits (100% auto-refund on failed or moderation-blocked jobs)."
        )
    else:
        lines.append("  - Entire storyboard fits inside the free starter credits!")

    lines.append("")
    if not api_key_present:
        lines.append("Next step — get your free API key (100 never-expiring starter credits, no card required):")
        lines.append(f"  Quick Start & Key: {estimate['quick_start_url']}")
        lines.append(f"  Live Pricing:      {estimate['pricing_url']}")
        lines.append("")
        lines.append("Then run live video generation:")
        lines.append('  export MODELHUB_API_KEY="pk_your_modelhub_api_key"')
        lines.append("  python3 starters/claude-code-video-pipeline/pipeline.py --run")
    else:
        lines.append("Ready to render live:")
        lines.append("  python3 starters/claude-code-video-pipeline/pipeline.py --run")
        lines.append(f"  Pricing & Top-Up: {estimate['pricing_url']}")
    return "\n".join(lines)


def _extract_task_id(resp: Dict[str, Any]) -> Optional[str]:
    for key in ("task_id", "taskId", "id"):
        if resp.get(key):
            return str(resp[key])
    data = resp.get("data")
    if isinstance(data, dict):
        for key in ("task_id", "taskId", "id"):
            if data.get(key):
                return str(data[key])
    return None


def _extract_status(resp: Dict[str, Any]) -> str:
    if resp.get("status"):
        return str(resp["status"]).lower()
    data = resp.get("data")
    if isinstance(data, dict) and data.get("status"):
        return str(data["status"]).lower()
    return "unknown"


def _extract_video_url(resp: Dict[str, Any]) -> Optional[str]:
    for key in ("video_url", "url"):
        val = resp.get(key)
        if isinstance(val, str) and val.startswith("http"):
            return val
    for container_key in ("output", "outputs", "content", "result", "data"):
        container = resp.get(container_key)
        if isinstance(container, dict):
            found = _extract_video_url(container)
            if found:
                return found
        elif isinstance(container, list):
            for item in container:
                if isinstance(item, str) and item.startswith("http"):
                    return item
                if isinstance(item, dict):
                    found = _extract_video_url(item)
                    if found:
                        return found
    return None


def build_video_payload(shot: Dict[str, Any]) -> Dict[str, Any]:
    """Build a ModelHub POST /v1/videos/generations JSON payload from a shot spec."""
    model = str(shot["model"]).strip()
    payload: Dict[str, Any] = {
        "model": model,
        "prompt": str(shot["prompt"]).strip(),
    }
    if shot.get("ratio"):
        payload["ratio"] = str(shot["ratio"])
    if shot.get("resolution"):
        payload["resolution"] = str(shot["resolution"])
    if shot.get("duration") is not None:
        payload["duration"] = int(shot["duration"])
    if shot.get("functionMode"):
        payload["functionMode"] = str(shot["functionMode"])
    elif model.lower() == "kling-4.5-preview":
        payload["functionMode"] = "first_last_frames"
    if "generate_audio" in shot and shot["generate_audio"] is not None:
        payload["generate_audio"] = bool(shot["generate_audio"])

    # Pass through numbered reference asset fields (image_file_1..N, video_file_1..N, audio_file_1..N)
    for key, val in shot.items():
        if val and (
            key.startswith("image_file_")
            or key.startswith("video_file_")
            or key.startswith("audio_file_")
        ):
            payload[key] = str(val)
    return payload


def poll_video_task(
    origin: str,
    api_key: str,
    task_id: str,
    poll_interval: float = 3.0,
    max_poll_interval: float = 15.0,
    timeout: float = 600.0,
    requester: Callable[..., Dict[str, Any]] = http_json,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
    quiet: bool = False,
) -> Dict[str, Any]:
    """Poll GET /v1/videos/tasks/{taskId} with exponential backoff until terminal status."""
    endpoint = f"{origin}/v1/videos/tasks/{urllib.parse.quote(task_id, safe='')}"
    deadline = monotonic_fn() + timeout
    delay = max(0.5, float(poll_interval))
    max_delay = max(delay, float(max_poll_interval))

    while True:
        state = requester("GET", endpoint, api_key=api_key)
        status = _extract_status(state)
        if status in TERMINAL_STATUSES:
            return state
        if monotonic_fn() >= deadline:
            raise PipelineError(
                f"Timed out after {timeout:.0f}s waiting for video task {task_id} (last status: {status}).",
                exit_code=1,
                details={"task_id": task_id, "last_status": status, "last_response": state},
            )
        if not quiet:
            print(f"  [{task_id}] status={status} — next check in {delay:.1f}s", file=sys.stderr)
        sleep_fn(delay)
        delay = min(max_delay, round(delay * 1.5, 2))


def download_file(url: str, dest: Path, timeout: float = 120.0) -> Path:
    """Download a rendered video URL to disk using stdlib urllib."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "modelhub-claude-code-video-starter/1.0"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        dest.write_bytes(resp.read())
    return dest


def run_storyboard(
    storyboard: Dict[str, Any],
    estimate: Dict[str, Any],
    origin: str,
    api_key: str,
    output_dir: Path,
    poll_interval: float = 3.0,
    max_poll_interval: float = 15.0,
    timeout: float = 600.0,
    download: bool = True,
    as_json: bool = False,
    requester: Callable[..., Dict[str, Any]] = http_json,
    downloader: Callable[[str, Path], Path] = download_file,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
) -> Tuple[Dict[str, Any], int]:
    """Execute storyboard shots sequentially against ModelHub /v1/videos/generations."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "project": estimate["project"],
        "started_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "origin": origin,
        "pricing_url": PRICING_URL,
        "quick_start_url": QUICK_START_URL,
        "estimate": estimate,
        "results": [],
    }
    manifest_path = output_dir / "manifest.json"
    exit_code = 0

    for idx, shot in enumerate(storyboard["shots"]):
        shot_est = estimate["shots"][idx]
        shot_id = shot_est["id"]
        payload = build_video_payload(shot)
        if not as_json:
            print(
                f"[{idx + 1}/{len(storyboard['shots'])}] Submitting {shot_id} "
                f"({payload['model']} {payload.get('resolution', '')} {payload.get('duration', '')}s)...",
                file=sys.stderr,
            )

        try:
            submit_resp = requester(
                "POST",
                f"{origin}/v1/videos/generations",
                api_key=api_key,
                payload=payload,
            )
            task_id = _extract_task_id(submit_resp)
            if not task_id:
                raise PipelineError(
                    f"No task_id returned when submitting shot '{shot_id}': {submit_resp}",
                    exit_code=1,
                )
            final_state = poll_video_task(
                origin=origin,
                api_key=api_key,
                task_id=task_id,
                poll_interval=poll_interval,
                max_poll_interval=max_poll_interval,
                timeout=timeout,
                requester=requester,
                sleep_fn=sleep_fn,
                monotonic_fn=monotonic_fn,
                quiet=as_json,
            )
            status = _extract_status(final_state)
            video_url = _extract_video_url(final_state)
            local_file: Optional[str] = None
            if status in SUCCESS_STATUSES and video_url and download:
                target = output_dir / f"{shot_id}.mp4"
                downloader(video_url, target)
                local_file = str(target)

            record = {
                "shot_id": shot_id,
                "model": payload["model"],
                "task_id": task_id,
                "status": status,
                "video_url": video_url,
                "local_file": local_file,
                "estimated_credits": shot_est["estimated_credits"],
                "response": final_state,
            }
            manifest["results"].append(record)
            if status not in SUCCESS_STATUSES:
                exit_code = 1
        except PipelineError as exc:
            manifest["results"].append(
                {
                    "shot_id": shot_id,
                    "model": payload["model"],
                    "status": "insufficient_credits" if exc.exit_code == 3 else "error",
                    "http_status": exc.http_status,
                    "error": str(exc),
                }
            )
            manifest["completed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            raise

    manifest["completed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest, exit_code


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ModelHub Claude Code Video Pipeline Starter (cost estimator + live video renderer)."
    )
    parser.add_argument(
        "--storyboard",
        type=Path,
        default=DEFAULT_STORYBOARD_PATH,
        help=f"Path to storyboard JSON (default: {DEFAULT_STORYBOARD_PATH.name}).",
    )
    parser.add_argument(
        "--pricing-file",
        type=Path,
        default=None,
        help="Optional local pricing JSON file (for offline tests instead of GET /api/pricing).",
    )
    parser.add_argument(
        "--estimate",
        "--dry-run",
        dest="estimate",
        action="store_true",
        help="Estimate storyboard cost via unauthenticated GET /api/pricing without submitting jobs.",
    )
    parser.add_argument(
        "--run",
        action="store_true",
        help="Submit storyboard shots to ModelHub /v1/videos/generations (requires MODELHUB_API_KEY).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory to write downloaded MP4s and manifest.json.",
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("MODELHUB_BASE_URL", DEFAULT_BASE_URL),
        help=f"ModelHub API origin (default: {DEFAULT_BASE_URL}).",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=3.0,
        help="Initial polling interval in seconds (default: 3.0).",
    )
    parser.add_argument(
        "--max-poll-interval",
        type=float,
        default=15.0,
        help="Maximum polling interval for exponential backoff in seconds (default: 15.0).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=600.0,
        help="Per-shot polling timeout in seconds (default: 600).",
    )
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="Do not download MP4 files locally; only record video URLs in manifest.json.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    origin = _normalize_origin(args.base_url)
    api_key = os.environ.get("MODELHUB_API_KEY", "").strip()

    try:
        storyboard = load_storyboard(args.storyboard)
        pricing_data = load_pricing(origin=origin, pricing_file=args.pricing_file)
        estimate = estimate_storyboard(storyboard, pricing_data)

        # Estimate / Dry-Run mode OR automatic fallback when MODELHUB_API_KEY is unset
        if args.estimate or not args.run or not api_key:
            run_without_key = bool(args.run and not api_key and not args.estimate)
            if args.json:
                out = {
                    "mode": "estimate_fallback" if run_without_key else "estimate",
                    "api_key_configured": bool(api_key),
                    "estimate": estimate,
                }
                if run_without_key:
                    out["error"] = (
                        "MODELHUB_API_KEY is not set. Register for 100 free starter credits at "
                        f"{QUICK_START_URL}"
                    )
                print(json.dumps(out, indent=2, ensure_ascii=False))
            else:
                print(
                    format_estimate_text(
                        estimate=estimate,
                        api_key_present=bool(api_key),
                        run_requested_without_key=run_without_key,
                    )
                )
            return 2 if run_without_key else 0

        # Authenticated live execution mode
        manifest, exit_code = run_storyboard(
            storyboard=storyboard,
            estimate=estimate,
            origin=origin,
            api_key=api_key,
            output_dir=args.output_dir,
            poll_interval=args.poll_interval,
            max_poll_interval=args.max_poll_interval,
            timeout=args.timeout,
            download=not args.no_download,
            as_json=args.json,
        )
        if args.json:
            print(json.dumps(manifest, indent=2, ensure_ascii=False))
        else:
            ok = sum(1 for r in manifest["results"] if r.get("status") in SUCCESS_STATUSES)
            print(
                f"Finished {ok}/{len(manifest['results'])} shots. Manifest saved to: {manifest['manifest_path']}"
            )
        return exit_code

    except PipelineError as exc:
        if args.json:
            print(
                json.dumps(
                    {
                        "error": str(exc),
                        "http_status": exc.http_status,
                        "details": exc.details,
                    },
                    indent=2,
                    ensure_ascii=False,
                )
            )
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
