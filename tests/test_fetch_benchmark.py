"""Unit tests for scripts/fetch_benchmark.py and benchmark artifacts."""

from __future__ import annotations

import copy
import json
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import fetch_benchmark  # noqa: E402

FIXTURE_PATH = REPO_ROOT / "tests" / "fixtures" / "sample_pricing.json"
COMPETITORS_PATH = REPO_ROOT / "data" / "competitors.json"
REQUIRED_UTM = "utm_source=pricing_benchmark&utm_medium=github_report&utm_campaign=2027q1"


class TestFetchBenchmark(unittest.TestCase):
    def setUp(self) -> None:
        self.pricing = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
        self.competitors = json.loads(COMPETITORS_PATH.read_text(encoding="utf-8"))

    def test_build_benchmark_parses_all_modalities_and_calculates_clips_and_vip(self) -> None:
        bench = fetch_benchmark.build_benchmark(self.pricing, self.competitors)
        self.assertEqual(bench["counts"], {"total": 7, "video": 4, "image": 2, "audio": 1})

        # Lowest 5s video should be seedance-2.6-flash @ 480p (12 cr/s -> 60 cr = $0.10 / ¥0.60)
        lv = bench["summary"]["lowest_5s_video"]
        self.assertEqual(lv["slug"], "seedance-2.6-flash")
        self.assertEqual(lv["resolution"], "480p")
        self.assertEqual(lv["credits"], 60.0)
        self.assertAlmostEqual(lv["usd"], 0.1, places=4)
        self.assertAlmostEqual(lv["cny"], 0.6, places=4)

        # Verify 5s, 10s, and VIP 3%/6%/9% discount math on seedance-2.6-flash 480p
        flash = next(m for m in bench["video_models"] if m["slug"] == "seedance-2.6-flash")
        tier_480 = next(t for t in flash["tiers"] if t["resolution"] == "480p")
        self.assertEqual(tier_480["clip_5s"]["credits"], 60.0)
        self.assertEqual(tier_480["clip_10s"]["credits"], 120.0)
        self.assertAlmostEqual(tier_480["clip_10s"]["usd"], 0.2, places=4)
        self.assertAlmostEqual(tier_480["clip_10s"]["cny"], 1.2, places=4)
        self.assertAlmostEqual(tier_480["clip_5s"]["vip"]["vip1"]["credits"], 58.2, places=2)
        self.assertAlmostEqual(tier_480["clip_5s"]["vip"]["vip2"]["credits"], 56.4, places=2)
        self.assertAlmostEqual(tier_480["clip_5s"]["vip"]["vip3"]["credits"], 54.6, places=2)
        self.assertTrue(flash["fits_free_starter_credits"])
        self.assertEqual(flash["max_free_starter_seconds"], 8)  # 100 // 12 = 8s

        # Seedance 2.6 has allow_free_trial=False
        flagship = next(m for m in bench["video_models"] if m["slug"] == "seedance-2.6")
        self.assertFalse(flagship["fits_free_starter_credits"])

        # Image and audio calculations
        gpt_img = next(m for m in bench["image_models"] if m["slug"] == "gpt-image-2")
        self.assertEqual(gpt_img["entry_credits"], 5.0)
        self.assertEqual(gpt_img["max_free_starter_images"], 20)

        audio = bench["audio_models"][0]
        tts = next(t for t in audio["tiers"] if t["mode"] == "tts")
        self.assertEqual(tts["per_minute"]["credits"], 30.0)
        self.assertAlmostEqual(tts["per_minute"]["usd"], 0.05, places=4)

    def test_dynamic_model_addition_is_not_hardcoded(self) -> None:
        modified = copy.deepcopy(self.pricing)
        modified["models"].append(
            {
                "slug": "future-video-model-x",
                "name": "Future Video Model X",
                "modality": "video",
                "unit": "second",
                "model_url": "https://modelhub.cc/models/future-video-model-x",
                "allow_free_trial": True,
                "pricing": {
                    "kind": "per_second",
                    "unit": "second",
                    "tiers": [{"spec": "720p", "resolution": "720p", "credits_min": 6, "credits_max": 6}],
                },
                "specs": {"resolutions": ["720p"], "min_duration": 4, "max_duration": 20},
            }
        )
        bench = fetch_benchmark.build_benchmark(modified, self.competitors)
        self.assertEqual(bench["counts"]["video"], 5)
        self.assertEqual(bench["summary"]["lowest_5s_video"]["slug"], "future-video-model-x")
        self.assertEqual(bench["summary"]["lowest_5s_video"]["credits"], 30.0)

    def test_generate_video_svg_is_valid_self_contained_xml(self) -> None:
        bench = fetch_benchmark.build_benchmark(self.pricing, self.competitors)
        # Full benchmark JSON retains kling-4.5-preview dynamically
        self.assertIn("kling-4.5-preview", [m["slug"] for m in bench["video_models"]])

        # Default SVG excludes kling-* for social-media publishing compliance
        svg = fetch_benchmark.generate_video_svg(bench)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        width = int(root.attrib["width"])
        height = int(root.attrib["height"])
        self.assertEqual(root.attrib["viewBox"], f"0 0 {width} {height}")
        self.assertGreater(height, 200)

        self.assertNotIn("kling", svg.lower())
        self.assertNotIn("openai 兼容", svg.lower())
        self.assertIn("Seedance 2.6 Flash", svg)
        self.assertIn("HappyWan", svg)
        self.assertIn("Seedance 2.6", svg)
        self.assertIn("3 live video models", svg)
        self.assertIn("$0.10", svg)
        # No external fonts, stylesheets, or CDN URLs (xmlns is standard XML namespace)
        svg_without_xmlns = svg.replace("http://www.w3.org/2000/svg", "")
        self.assertNotIn("http://", svg_without_xmlns)
        self.assertNotIn("https://", svg_without_xmlns)

        # Explicitly disabling exclusions includes Kling 4.5 Preview again
        svg_all = fetch_benchmark.generate_video_svg(bench, exclude_prefixes=())
        self.assertIn("Kling 4.5 Preview", svg_all)
        self.assertIn("4 live video models", svg_all)

    def test_committed_svg_excludes_kling_and_renders_live_models(self) -> None:
        svg_path = REPO_ROOT / "assets" / "video-pricing-chart.svg"
        svg = svg_path.read_text(encoding="utf-8")
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        width = int(root.attrib["width"])
        height = int(root.attrib["height"])
        self.assertEqual(root.attrib["viewBox"], f"0 0 {width} {height}")
        self.assertGreater(width, 600)
        self.assertGreater(height, 400)

        self.assertNotIn("kling", svg.lower())
        self.assertNotIn("openai 兼容", svg.lower())
        for expected_label in (
            "Seedance 2.6 Flash",
            "Seedance 2.0 Mini",
            "HappyWan",
            "HappyWan Prime",
            "Seedance 2.6",
            "$0.10",
        ):
            self.assertIn(expected_label, svg)

    def test_update_readme_markers_is_idempotent(self) -> None:
        bench = fetch_benchmark.build_benchmark(self.pricing, self.competitors)
        md = fetch_benchmark.render_markdown_section(bench)

        with tempfile.TemporaryDirectory() as tmpdir:
            readme = Path(tmpdir) / "README.md"
            readme.write_text(
                f"# Title\n\n{fetch_benchmark.MARKER_START}\nold\n{fetch_benchmark.MARKER_END}\n\nFooter\n",
                encoding="utf-8",
            )
            changed_first = fetch_benchmark.update_readme_markers(readme, md)
            content_after_first = readme.read_text(encoding="utf-8")
            changed_second = fetch_benchmark.update_readme_markers(readme, md)
            content_after_second = readme.read_text(encoding="utf-8")

            self.assertTrue(changed_first)
            self.assertFalse(changed_second)
            self.assertEqual(content_after_first, content_after_second)
            self.assertIn("seedance-2.6-flash", content_after_first)
            self.assertIn("Verify live on vendor pricing page", content_after_first)
            self.assertIn(REQUIRED_UTM, content_after_first)

    def test_cli_offline_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            out_json = tmp / "benchmark.json"
            out_svg = tmp / "chart.svg"
            out_readme = tmp / "README.md"
            out_readme.write_text(
                f"Header\n{fetch_benchmark.MARKER_START}\n{fetch_benchmark.MARKER_END}\n",
                encoding="utf-8",
            )
            rc = fetch_benchmark.main(
                [
                    "--input",
                    str(FIXTURE_PATH),
                    "--competitors",
                    str(COMPETITORS_PATH),
                    "--output-json",
                    str(out_json),
                    "--output-svg",
                    str(out_svg),
                    "--readme",
                    str(out_readme),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue(out_json.exists())
            self.assertTrue(out_svg.exists())
            parsed = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(parsed["counts"]["total"], 7)
            ET.fromstring(out_svg.read_text(encoding="utf-8"))

    def test_competitor_honesty_policy_enforced(self) -> None:
        bad_competitors = {
            "providers": [
                {
                    "id": "bad",
                    "name": "BadVendor",
                    "pricing_url": "https://example.com/pricing",
                    "numeric_price_usd_5s": 0.42,
                    "source_url": "",
                    "verified_at": "",
                }
            ]
        }
        with self.assertRaises(ValueError):
            fetch_benchmark.build_benchmark(self.pricing, bad_competitors)

        # Committed competitors.json must have verified URLs and zero unverified numeric guesses
        for p in self.competitors["providers"]:
            self.assertTrue(p["pricing_url"].startswith("https://"))
            if p["numeric_price_usd_5s"] is not None:
                self.assertTrue(p.get("source_url"))
                self.assertTrue(p.get("verified_at"))

    def test_root_readme_utm_attribution_on_all_modelhub_web_links(self) -> None:
        readme_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        # Extract markdown link targets pointing to modelhub.cc
        link_targets = re.findall(r"\]\((https://modelhub\.cc[^)]+)\)", readme_text)
        self.assertGreater(len(link_targets), 0, "Expected ModelHub links in root README.md")
        for url in link_targets:
            if "/api/pricing" in url or "/v1/models" in url:
                continue
            self.assertIn(
                "utm_source=pricing_benchmark",
                url,
                f"Missing utm_source=pricing_benchmark in README link: {url}",
            )
            self.assertIn(
                "utm_medium=github_report",
                url,
                f"Missing utm_medium=github_report in README link: {url}",
            )
            self.assertIn(
                "utm_campaign=2027q1",
                url,
                f"Missing utm_campaign=2027q1 in README link: {url}",
            )


if __name__ == "__main__":
    unittest.main()
