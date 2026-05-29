import unittest
from unittest.mock import Mock, patch

import requests

from openai_key_checker.update_checker import check_for_updates


class UpdateCheckerTests(unittest.TestCase):
    def test_dev_version_does_not_call_github(self):
        result = check_for_updates("dev")

        self.assertFalse(result.available)
        self.assertIn("dev", result.message)

    @patch("openai_key_checker.update_checker.requests.get")
    def test_reports_available_update(self, get_mock):
        response = Mock()
        response.json.return_value = {
            "tag_name": "v1.2.0",
            "html_url": "https://github.com/Damask-asm/OpenAiKeyChecker/releases/tag/v1.2.0",
            "assets": [
                {
                    "name": "OpenAiKeyChecker-windows-x64-v1.2.0.zip",
                    "browser_download_url": "https://example.test/app.zip",
                }
            ],
        }
        response.raise_for_status.return_value = None
        get_mock.return_value = response

        result = check_for_updates("1.1.0")

        self.assertTrue(result.available)
        self.assertEqual(result.latest_version, "1.2.0")
        self.assertEqual(result.asset_url, "https://example.test/app.zip")

    @patch("openai_key_checker.update_checker.requests.get")
    def test_reports_current_version_as_actual(self, get_mock):
        response = Mock()
        response.json.return_value = {
            "tag_name": "v1.2",
            "html_url": "https://github.com/Damask-asm/OpenAiKeyChecker/releases/tag/v1.2.0",
            "assets": [],
        }
        response.raise_for_status.return_value = None
        get_mock.return_value = response

        result = check_for_updates("1.2.0")

        self.assertFalse(result.available)
        self.assertIn("актуальная", result.message)

    @patch("openai_key_checker.update_checker.requests.get")
    def test_network_error_returns_message(self, get_mock):
        get_mock.side_effect = requests.Timeout("timeout")

        result = check_for_updates("1.0.0")

        self.assertFalse(result.available)
        self.assertIn("Не удалось", result.message)


if __name__ == "__main__":
    unittest.main()
