"""Regression tests for the Water Radar scoring engine and search task builder.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

import json
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import score  # noqa: E402
import search  # noqa: E402

CONFIG = score.load_config(str(ROOT))
SCORE_SCRIPT = ROOT / "scripts" / "score.py"


def run_score_cli(args=(), payload=""):
    return subprocess.run(
        [sys.executable, str(SCORE_SCRIPT), *args],
        input=payload,
        capture_output=True,
        encoding="utf-8",
        cwd=str(ROOT),
    )


class SignalStrengthTests(unittest.TestCase):
    def test_amount_with_wan_unit(self):
        self.assertEqual(score.score_signal_strength("项目预算 200.84万元"), 15)

    def test_amount_with_yi_unit(self):
        self.assertEqual(score.score_signal_strength("总投资 213.99亿"), 15)
        self.assertEqual(score.score_signal_strength("总投资 5 亿"), 15)

    def test_standard_ids(self):
        for text in ("GB/T 50095", "SL/T865-2026", "CJ/T 123-2024", "GB 50015-2019"):
            with self.subTest(text=text):
                self.assertEqual(score.score_signal_strength(text), 20)

    def test_patent_id(self):
        self.assertEqual(score.score_signal_strength("专利号 CN121787874A"), 15)

    def test_stock_code(self):
        self.assertEqual(score.score_signal_strength("600168.SH"), 10)

    def test_breakthrough_terms(self):
        for term in ("首个", "首次", "最大", "典型"):
            with self.subTest(term=term):
                self.assertEqual(score.score_signal_strength(term), 20)

    def test_cap_is_25(self):
        self.assertEqual(score.score_signal_strength("200.84万元 全国首个"), 25)

    def test_year_is_not_a_stock_code(self):
        self.assertEqual(score.score_signal_strength("AI 2024 大会"), 0)


class OtherDimensionTests(unittest.TestCase):
    def test_actionability_tiers(self):
        self.assertEqual(score.score_actionability("某市水务工程招标公告", CONFIG), 30)
        self.assertEqual(score.score_actionability("政策标准", CONFIG), 25)
        self.assertEqual(score.score_actionability("签约合作", CONFIG), 20)
        self.assertEqual(score.score_actionability("融资投资", CONFIG), 15)
        self.assertEqual(score.score_actionability("行业观察", CONFIG), 0)

    def test_domain_match(self):
        self.assertEqual(score.score_domain_match("智慧水务 数字孪生 供水管网", CONFIG), 10)
        self.assertEqual(score.score_domain_match("智慧水务", CONFIG), 6)
        self.assertEqual(score.score_domain_match("无关文本", CONFIG), 2)

    def test_noise_excluded(self):
        self.assertTrue(score.is_noise("某公司招聘启事", CONFIG))
        self.assertFalse(score.is_noise("某市水务工程招标公告", CONFIG))
        result = score.score_item({"title": "某公司招聘启事", "summary": ""}, CONFIG)
        self.assertTrue(result["noise"])
        self.assertEqual(result["score"], 0)

    def test_recency_bands(self):
        now = datetime.now(timezone.utc)
        self.assertEqual(score.score_recency(now - timedelta(hours=2)), 20)
        self.assertEqual(score.score_recency(now - timedelta(hours=30)), 14)
        self.assertEqual(score.score_recency(now - timedelta(hours=100)), 8)
        self.assertEqual(score.score_recency(now - timedelta(days=30)), 0)
        self.assertEqual(score.score_recency(None), 0)

    def test_score_breakdown_sums_to_total(self):
        item = {
            "title": "某市智慧水务项目招标公告",
            "summary": "项目预算 200.84万元，采用数字孪生 平台",
            "url": "https://example.com/a",
            "source": "中国招标网",
            "date": datetime.now(timezone.utc).isoformat(),
        }
        result = score.score_item(item, CONFIG)
        self.assertFalse(result["noise"])
        self.assertEqual(result["score"], round(sum(result["score_breakdown"].values()), 1))


class RobustnessTests(unittest.TestCase):
    def test_parse_date_rejects_non_string(self):
        self.assertIsNone(score.parse_date(123))
        self.assertIsNone(score.parse_date(None))
        self.assertIsNone(score.parse_date("not a date"))

    def test_verifiability_handles_null_source(self):
        self.assertIsInstance(score.score_verifiability("普通文本", {"source": None}), float)

    def test_score_item_handles_null_fields(self):
        result = score.score_item({"title": None, "summary": None}, CONFIG)
        self.assertIn("score", result)


class CliTests(unittest.TestCase):
    def test_non_array_input_gets_a_clear_error(self):
        proc = run_score_cli(payload="{}")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("JSON array", proc.stderr)

    def test_non_object_item_gets_a_clear_error(self):
        proc = run_score_cli(payload=json.dumps([1]))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("index 0", proc.stderr)

    def test_threshold_flag_overrides_profile(self):
        payload = json.dumps([{
            "title": "某市智慧水务项目招标公告",
            "summary": "项目预算 200.84万元",
            "url": "https://example.com/a",
            "source": "中国招标网",
            "date": datetime.now(timezone.utc).isoformat(),
        }])
        low = json.loads(run_score_cli(["--threshold", "0"], payload).stdout)
        high = json.loads(run_score_cli(["--threshold", "101"], payload).stdout)
        self.assertEqual(len(low), 1)
        self.assertEqual(len(high), 0)

    def test_dedupe_collapses_duplicate_urls(self):
        item = {
            "title": "某市智慧水务项目招标公告",
            "summary": "项目预算 200.84万元",
            "url": "https://example.com/a?utm_source=feed",
            "source": "中国招标网",
            "date": datetime.now(timezone.utc).isoformat(),
        }
        duplicate = dict(item, url="https://example.com/a/")
        payload = json.dumps([item, duplicate])
        plain = json.loads(run_score_cli(["--threshold", "0"], payload).stdout)
        deduped = json.loads(run_score_cli(["--threshold", "0", "--dedupe"], payload).stdout)
        self.assertEqual(len(plain), 2)
        self.assertEqual(len(deduped), 1)

    def test_stats_are_written_to_stderr(self):
        payload = json.dumps([{
            "title": "某市智慧水务项目招标公告",
            "summary": "项目预算 200.84万元",
            "url": "https://example.com/a",
            "source": "中国招标网",
            "date": datetime.now(timezone.utc).isoformat(),
        }])
        proc = run_score_cli(["--threshold", "0", "--stats"], payload)
        self.assertEqual(proc.returncode, 0)
        self.assertIn("total=1", proc.stderr)
        self.assertIn("passed=1", proc.stderr)


class SearchTaskTests(unittest.TestCase):
    def test_generates_one_task_per_configured_query(self):
        tasks = search.generate_search_tasks(CONFIG)
        expected = sum(len(layer.get("queries", [])) for layer in CONFIG["sources"].values())
        self.assertEqual(len(tasks), expected)
        self.assertEqual({task["layer"] for task in tasks}, set(CONFIG["sources"]))
        for task in tasks:
            self.assertEqual(
                set(task), {"layer", "query", "time_range", "max_results", "lang"}
            )

    def test_lang_is_detected_from_query(self):
        tasks = search.generate_search_tasks(CONFIG)
        by_query = {task["query"]: task for task in tasks}
        self.assertEqual(by_query["水利部 政策 标准 最新"]["lang"], "zh")
        self.assertEqual(by_query["water smart meter leak detection"]["lang"], "en")


if __name__ == "__main__":
    unittest.main()
