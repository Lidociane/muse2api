"""MUSE2API_FIRST_TOKEN_TIMEOUT 配置校验、边界与 engine 阈值测试。"""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

import engine  # noqa: E402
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

    def test_config_value_not_shrunk_by_chat_timeout(self):
        cfg = self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="1000")
        self.assertEqual(cfg.first_token_timeout, 1000)
        cfg = self._cfg(MUSE2API_FIRST_TOKEN_TIMEOUT="200", MUSE2API_CHAT_TIMEOUT="100")
        self.assertEqual(cfg.first_token_timeout, 200)
        self.assertEqual(cfg.chat_timeout, 100)

    def test_small_chat_timeout_keeps_config_min(self):
        cfg = self._cfg(MUSE2API_CHAT_TIMEOUT="3")
        self.assertEqual(cfg.chat_timeout, 3)
        self.assertEqual(cfg.first_token_timeout, 90)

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

    def test_nonfinite_float_values_fall_back(self):
        cfg = self._cfg(MUSE2API_MIN_INTERVAL="inf", MUSE2API_PACING_MIN="nan",
                        MUSE2API_PACING_MAX="-inf")
        self.assertEqual(cfg.min_interval, 0.0)
        self.assertEqual(cfg.pacing_min, 0.8)
        self.assertEqual(cfg.pacing_max, 2.4)

    def test_env_helpers_clamp_and_fallback(self):
        with patch.dict(os.environ, {"X_TEST_INT": "7", "X_TEST_FLOAT": "1.5"}, clear=True):
            self.assertEqual(_env_int("X_TEST_INT", 1, 0, 10), 7)
            self.assertEqual(_env_int("X_TEST_INT", 1, 0, 5), 5)
            self.assertEqual(_env_float("X_TEST_FLOAT", 0.0, 0.0, 1.0), 1.0)
        with patch.dict(os.environ, {"X_TEST_INT": "oops", "X_TEST_FLOAT": ""}, clear=True):
            self.assertEqual(_env_int("X_TEST_INT", 3), 3)
            self.assertEqual(_env_float("X_TEST_FLOAT", 2.5), 2.5)
        for bad in ("inf", "-inf", "nan"):
            with patch.dict(os.environ, {"X_TEST_FLOAT": bad}, clear=True):
                self.assertEqual(_env_float("X_TEST_FLOAT", 2.5), 2.5)

    def test_engine_effective_first_token_matrix(self):
        self.assertEqual(engine._effective_first_token_timeout(None, 300), 90.0)
        self.assertEqual(engine._effective_first_token_timeout(90, 10), 10.0)
        self.assertEqual(engine._effective_first_token_timeout(90, 1), 1.0)
        self.assertEqual(engine._effective_first_token_timeout(5, 300), 5.0)
        self.assertEqual(engine._effective_first_token_timeout(200, 100), 100.0)
        self.assertEqual(engine._effective_first_token_timeout("inf", 300), 90.0)
        self.assertEqual(engine._effective_first_token_timeout("abc", 300), 90.0)
        self.assertEqual(engine._effective_first_token_timeout(90, 0), 0.0)
        self.assertEqual(engine._effective_first_token_timeout(90, -5), 0.0)
        self.assertEqual(engine._effective_first_token_timeout(90, "oops"), 0.0)

    def test_vm_connect_limit_always_before_first_token_deadline(self):
        for cap in (0.5, 1.0, 5.0, 10.0, 90.0, 300.0):
            vm = engine._vm_connect_limit(cap)
            self.assertLess(vm, cap)
            self.assertGreaterEqual(vm, 0.0)
        self.assertEqual(engine._vm_connect_limit(90.0), 67.5)
        self.assertEqual(engine._vm_connect_limit(10.0), 9.0)
        self.assertEqual(engine._vm_connect_limit(1.0), 0.9)


if __name__ == "__main__":
    unittest.main(verbosity=2)
