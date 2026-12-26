import os
import unittest
from unittest import mock

import config
from modules.access import password_ok


class PasswordTests(unittest.TestCase):
    def test_no_password_configured_allows_everyone(self):
        self.assertTrue(password_ok("", ""))
        self.assertTrue(password_ok("anything", ""))

    def test_right_and_wrong_password(self):
        self.assertTrue(password_ok("open sesame", "open sesame"))
        self.assertFalse(password_ok("open sesame ", "open sesame"))
        self.assertFalse(password_ok("", "open sesame"))

    def test_non_ascii_password_does_not_crash(self):
        self.assertTrue(password_ok("पासवर्ड1", "पासवर्ड1"))
        self.assertFalse(password_ok("पासवर्ड2", "पासवर्ड1"))


class SettingTests(unittest.TestCase):
    def test_environment_value_wins(self):
        with mock.patch.dict(os.environ, {"NX_TEST_SETTING": "from-env"}):
            self.assertEqual(config._setting("NX_TEST_SETTING", "fallback"), "from-env")

    def test_default_when_nothing_is_set(self):
        os.environ.pop("NX_TEST_MISSING", None)
        self.assertEqual(config._setting("NX_TEST_MISSING", "fallback"), "fallback")
        self.assertEqual(config._setting("NX_TEST_MISSING"), "")

    def test_streamlit_secret_is_used_when_environment_is_empty(self):
        os.environ.pop("NX_TEST_SECRET", None)
        fake = mock.MagicMock()
        fake.secrets.get.return_value = "from-secrets"
        with mock.patch.dict("sys.modules", {"streamlit": fake}):
            self.assertEqual(config._setting("NX_TEST_SECRET", "x"), "from-secrets")


if __name__ == "__main__":
    unittest.main()