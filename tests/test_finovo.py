"""Run with: python -m unittest discover tests"""
import os
import unittest
from unittest import mock

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import numpy as np
import pandas as pd

import config
from services.stock_prediction_engine import StockPredictionEngine


def prices(days=700, seed=1):
    rng = np.random.default_rng(seed)
    close = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, days))), index=pd.bdate_range("2024-01-01", periods=days))
    return pd.DataFrame({"Close": close, "High": close * 1.01, "Low": close * 0.99, "Volume": rng.integers(1000, 5000, days)})


class ModelTest(unittest.TestCase):
    def predict(self, data):
        engine = StockPredictionEngine()
        return engine._ml_predict(data, engine._calculate_all_indicators(data))

    def test_random_prices_cannot_be_predicted(self):
        """If the model saw future prices, it would score far above 50% on pure noise."""
        scores = [self.predict(prices(seed=seed))[1]["accuracy"] for seed in range(5)]
        self.assertLess(np.mean(scores), 65)

    def test_short_history_gives_a_neutral_answer(self):
        self.assertEqual(self.predict(prices(days=230)), (50.0, None))


class PriceLoadingTest(unittest.TestCase):
    @mock.patch("services.stock_prediction_engine.time.sleep")
    @mock.patch("services.stock_prediction_engine.yf.Ticker")
    def test_one_failed_answer_from_yahoo_is_tried_again(self, ticker, _sleep):
        ticker.return_value.history.side_effect = [ConnectionError("busy"), prices(days=60)]
        self.assertEqual(len(StockPredictionEngine()._fetch_stock_data("TCS")), 60)


class LoginSecretTest(unittest.TestCase):
    def test_a_public_server_needs_a_secret(self):
        with mock.patch.dict(os.environ, {"RENDER": "true", "JWT_SECRET": ""}):
            self.assertRaises(RuntimeError, config.get_jwt_secret)


if __name__ == "__main__":
    unittest.main()
