import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from src import briefing, coingecko, move_context


def _chart():
    start = int(datetime(2026, 12, 4, tzinfo=timezone.utc).timestamp() * 1000)
    prices = []
    volumes = []
    for hour in range(25):
        price = 100.0 - (10.0 * hour / 24.0)
        prices.append([start + hour * 3600_000, price])
        volumes.append([start + hour * 3600_000, 100.0 + hour * 10.0])
    return {"prices": prices, "total_volumes": volumes}


class MoveContextTests(unittest.TestCase):
    def test_summary_is_deterministic(self):
        context = move_context.summarize_market_chart(_chart())
        self.assertIsNotNone(context)
        self.assertAlmostEqual(context["net_change_pct"], -10.0)
        self.assertEqual(context["onset_at"].hour, 6)
        self.assertAlmostEqual(context["range_pct"], 11.111, places=3)
        self.assertGreater(context["volume_trend"]["change_pct"], 0)

    def test_briefing_renders_context_only_when_present(self):
        context = move_context.summarize_market_chart(_chart())
        market = {
            "current_price": 90.0,
            "price_change_percentage_1h_in_currency": -1.0,
            "price_change_percentage_24h_in_currency": -10.0,
            "price_change_percentage_7d_in_currency": -12.0,
            "total_volume": 123456,
            "market_cap": 1000000,
        }
        row = {"symbol": "TEST", "market": market,
               "alerts": [{"rule": "BIG_MOVE_24H", "detail": "test"}],
               "move_context": context}
        rendered = briefing.render_markdown(
            [row], datetime(2026, 12, 4, tzinfo=timezone.utc))
        self.assertIn("Move context (CoinGecko Pro `market_chart`, 24h)", rendered)
        self.assertIn("Sustained move marker", rendered)

        row.pop("move_context")
        rendered = briefing.render_markdown(
            [row], datetime(2026, 12, 4, tzinfo=timezone.utc))
        self.assertNotIn("Move context", rendered)


class ProGateTests(unittest.TestCase):
    def test_no_key_means_no_pro(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(coingecko.has_api_key())
            self.assertFalse(coingecko.pro_api_enabled())

    def test_key_without_tier_is_pro_and_demo_is_not(self):
        with patch.dict(os.environ, {"COINGECKO_API_KEY": "test-only"}, clear=True):
            self.assertTrue(coingecko.pro_api_enabled())
        with patch.dict(os.environ, {
                "COINGECKO_API_KEY": "test-only",
                "COINGECKO_API_TIER": "demo"}, clear=True):
            self.assertTrue(coingecko.has_api_key())
            self.assertFalse(coingecko.pro_api_enabled())


if __name__ == "__main__":
    unittest.main()
