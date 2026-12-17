"""MUSE2API_FIRST_TOKEN_TIMEOUT 配置校验与边界测试。"""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

from config import Config, _env_float, _env_int  # noqa: E402


class FirstTokenTimeoutTests(unittest.TestCase):
    def _cfg(self, **env):
        with patch.dict(os.environ, env, clear=True):
            return Config()

    def test_defaults(self):
        cfg = self._cfg()
        self.assertEqual(cfg.first_token_timeout, 90)
        self.assertEqual(cfg.chat_timeout, 300)

    def test_invalid_falls_back_to_default(self):
        self.assertEqual(self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="abc").first_token_timeout, 90)

    def test_zero_and_negative_clamped_to_minimum(self):
        self.assertEqual(self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="0").first_token_timeout, 5)
        self.assertEqual(self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="-5").first_token_timeout, 5)

    def test_valid_value_used(self):
        self.assertEqual(self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="45").first_token_timeout, 45)

    def test_above_chat_timeout_is_clamped(self):
        cfg = self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="1000")
        self.assertEqual(cfg.first_token_timeout, 300)

    def test_above_explicit_chat_timeout_is_clamped(self):
        cfg = self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="200", MUSE2API_CHAT_TIMEOUT="100")
        self.assertEqual(cfg.chat_timeout, 100)
        self.assertEqual(cfg.first_token_timeout, 100)

    def test_invalid_chat_timeout_falls_back(self):
        cfg = self._cfg(MUSE2API_CHAT_TIMEOUT="abc")
        self.assertEqual(cfg.chat_timeout, 300)
        self.assertEqual(cfg.first_token_timeout, 90)

    def test_other_numeric_fields_are_safe(self):
        cfg = self._cfg(MUSE2API_CONCURRENCY="abc", MUSE2API_PORT="notaport",
                        MUSE2API_MIN_INTERVAL="xx")
        self.assertEqual(cfg.max_concurrency, 1)
        self.assertEqual(cfg.port, 18610)
        self.assertEqual(cfg.min_interval, 0.0)

    def test_env_helpers_clamp_and_fallback(self):
        with patch.dict(os.environ, {"X_TEST_INT": "7", "X_TEST_FLOAT": "1.5"}, clear=True):
            self.assertEqual(_env_int("X_TEST_INT", 1, 0, 10), 7)
            self.assertEqual(_env_int("X_TEST_INT", 1, 0, 5), 5)
            self.assertEqual(_env_float("X_TEST_FLOAT", 0.0, 0.0, 1.0), 1.0)
        with patch.dict(os.environ, {"X_TEST_INT": "oops", "X_TEST_FLOAT": ""}, clear=True):
            self.assertEqual(_env_int("X_TEST_INT", 3), 3)
            self.assertEqual(_env_float("X_TEST_FLOAT", 2.5), 2.5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
