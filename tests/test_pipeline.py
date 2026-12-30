"""Unit tests for starters/claude-code-video-pipeline/pipeline.py."""

from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
STARTER_DIR = REPO_ROOT / "starters" / "claude-code-video-pipeline"
sys.path.insert(0, str(STARTER_DIR))

import pipeline  # noqa: E402

FIXTURE_PATH = REPO_ROOT / "tests" / "fixtures" / "sample_pricing.json"
SAMPLE_STORYBOARD = STARTER_DIR / "sample_storyboard.json"
REQUIRED_UTM = "utm_source=workflow_starter&utm_medium=github&utm_campaign=claude_code_video"


class TestVideoPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.pricing = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        self.storyboard = json.loads(SAMPLE_STORYBOARD.read_text(encoding="utf-8"))

    def test_estimate_storyboard_math_and_free_credits(self) -> None:
        est = pipeline.estimate_storyboard(self.storyboard, self.pricing)
        self.assertEqual(est["shot_count"], 3)
        self.assertEqual(est["total_duration_seconds"], 13)
        # 4*12 (48) + 4*18 (72) + 5*28 (140) = 260 credits
        self.assertEqual(est["total_credits"], 260.0)
        self.assertAlmostEqual(est["total_usd"], 260.0 / 600.0, places=4)
        self.assertAlmostEqual(est["total_cny"], 2.6, places=4)
        # Sequential: shot 1 (48 cr) fits; shot 1 + shot 2 (120 cr) exceeds 100
        self.assertEqual(est["sequential_shots_in_free_credits"], 1)
        self.assertEqual(est["credits_remaining_after_sequential_free"], 52.0)
        # Individually: shot 1 (48) and shot 2 (72) each fit inside 100 cr
        self.assertEqual(est["individual_shots_in_free_credits"], 2)
        self.assertIn(REQUIRED_UTM, est["quick_start_url"])
        self.assertIn(REQUIRED_UTM, est["pricing_url"])

    def test_cli_estimate_and_unauthenticated_fallback(self) -> None:
        env = {k: v for k, v in os.environ.items() if k != "MODELHUB_API_KEY"}
        with mock.patch.dict(os.environ, env, clear=True):
            # 1) Explicit --estimate exits 0 and includes UTM quick-start URL
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = pipeline.main(
                    [
                        "--storyboard",
                        str(SAMPLE_STORYBOARD),
                        "--pricing-file",
                        str(FIXTURE_PATH),
                        "--estimate",
                    ]
                )
            output = buf.getvalue()
            self.assertEqual(rc, 0)
            self.assertIn("260.0", output)
            self.assertIn(REQUIRED_UTM, output)
            self.assertIn("1/3 shot(s) run sequentially", output)

            # 2) Default invocation without key falls back to estimate and exits 0
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                rc2 = pipeline.main(
                    [
                        "--storyboard",
                        str(SAMPLE_STORYBOARD),
                        "--pricing-file",
                        str(FIXTURE_PATH),
                        "--json",
                    ]
                )
            self.assertEqual(rc2, 0)
            data2 = json.loads(buf2.getvalue())
            self.assertEqual(data2["mode"], "estimate")
            self.assertFalse(data2["api_key_configured"])
            self.assertEqual(data2["estimate"]["total_credits"], 260.0)

            # 3) Explicit --run without key prints estimate + UTM guidance and exits 2
            buf3 = io.StringIO()
            with redirect_stdout(buf3):
                rc3 = pipeline.main(
                    [
                        "--storyboard",
                        str(SAMPLE_STORYBOARD),
                        "--pricing-file",
                        str(FIXTURE_PATH),
                        "--run",
                    ]
                )
            out3 = buf3.getvalue()
            self.assertEqual(rc3, 2)
            self.assertIn("MODELHUB_API_KEY is not set", out3)
            self.assertIn(REQUIRED_UTM, out3)

    def test_validation_guards_kling_resolution_and_mode(self) -> None:
        bad_res = {
            "project": "bad-kling-res",
            "shots": [
                {
                    "id": "s1",
                    "model": "kling-4.5-preview",
                    "resolution": "720p",
                    "duration": 5,
                    "prompt": "Test shot",
                }
            ],
        }
        with self.assertRaises(pipeline.PipelineError) as ctx:
            pipeline.estimate_storyboard(bad_res, self.pricing)
        self.assertIn("not supported", str(ctx.exception))

        bad_mode = {
            "project": "bad-kling-mode",
            "shots": [
                {
                    "id": "s1",
                    "model": "kling-4.5-preview",
                    "resolution": "480p",
                    "duration": 5,
                    "functionMode": "omni_reference",
                    "prompt": "Test shot",
                }
            ],
        }
        with self.assertRaises(pipeline.PipelineError) as ctx2:
            pipeline.estimate_storyboard(bad_mode, self.pricing)
        self.assertIn("first_last_frames", str(ctx2.exception))

    def test_run_storyboard_submits_polls_with_backoff_and_writes_manifest(self) -> None:
        mini_board = {
            "project": "mock-run",
            "shots": [self.storyboard["shots"][0]],
        }
        est = pipeline.estimate_storyboard(mini_board, self.pricing)

        calls = []
        poll_responses = [
            {"task_id": "vid_123", "status": "queued"},
            {"task_id": "vid_123", "status": "running"},
            {
                "task_id": "vid_123",
                "status": "completed",
                "output": {"video_url": "https://cdn.example.com/vid_123.mp4"},
            },
        ]

        def fake_requester(method: str, url: str, api_key: str = None, payload=None):
            calls.append((method, url, api_key, payload))
            if method == "POST":
                return {"task_id": "vid_123", "status": "queued"}
            return poll_responses.pop(0)

        sleeps = []

        def fake_downloader(url: str, dest: Path) -> Path:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"fake-mp4-bytes")
            return dest

        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "out"
            manifest, rc = pipeline.run_storyboard(
                storyboard=mini_board,
                estimate=est,
                origin="https://modelhub.cc",
                api_key="pk_test_key",
                output_dir=out_dir,
                poll_interval=2.0,
                max_poll_interval=10.0,
                timeout=60.0,
                download=True,
                as_json=True,
                requester=fake_requester,
                downloader=fake_downloader,
                sleep_fn=sleeps.append,
                monotonic_fn=lambda: 0.0,
            )

            self.assertEqual(rc, 0)
            # Verify endpoint paths match live ModelHub REST spec
            self.assertEqual(calls[0][0], "POST")
            self.assertEqual(calls[0][1], "https://modelhub.cc/v1/videos/generations")
            self.assertEqual(calls[1][0], "GET")
            self.assertEqual(calls[1][1], "https://modelhub.cc/v1/videos/tasks/vid_123")
            # Exponential backoff: 2.0 -> 3.0
            self.assertEqual(sleeps, [2.0, 3.0])

            manifest_path = out_dir / "manifest.json"
            self.assertTrue(manifest_path.exists())
            saved = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["results"][0]["status"], "completed")
            self.assertTrue((out_dir / "shot-01-hero-reveal.mp4").exists())

    def test_http_402_insufficient_credits_handled_cleanly(self) -> None:
        err_body = io.BytesIO(b'{"error":{"message":"Insufficient credits"}}')
        http_err = urllib.error.HTTPError(
            url="https://modelhub.cc/v1/videos/generations",
            code=402,
            msg="Payment Required",
            hdrs={},
            fp=err_body,
        )
        with mock.patch("urllib.request.urlopen", side_effect=http_err):
            with self.assertRaises(pipeline.PipelineError) as ctx:
                pipeline.http_json(
                    "POST",
                    "https://modelhub.cc/v1/videos/generations",
                    api_key="pk_test",
                    payload={"model": "seedance-2.6-flash", "prompt": "test"},
                )
        self.assertEqual(ctx.exception.exit_code, 3)
        self.assertEqual(ctx.exception.http_status, 402)
        self.assertIn(REQUIRED_UTM, str(ctx.exception))
        self.assertIn("https://modelhub.cc/pricing", str(ctx.exception))

    def test_starter_docs_utm_attribution(self) -> None:
        for fname in ("README.md", "CLAUDE.md", "SKILL.md"):
            text = (STARTER_DIR / fname).read_text(encoding="utf-8")
            urls = re.findall(r"\]\((https://modelhub\.cc[^)]+)\)", text)
            self.assertGreater(len(urls), 0, f"Expected ModelHub web links in {fname}")
            for url in urls:
                if "/api/pricing" in url or "/v1/" in url:
                    continue
                self.assertIn(
                    REQUIRED_UTM,
                    url,
                    f"Missing required starter UTM in {fname}: {url}",
                )


if __name__ == "__main__":
    unittest.main()
