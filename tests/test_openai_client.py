import unittest
from unittest.mock import Mock, patch

import requests

from openai_key_checker.openai_client import OpenAIKeyClient


class OpenAIKeyClientTests(unittest.TestCase):
    @patch("openai_key_checker.openai_client.requests.get")
    def test_check_key_maps_success_response(self, get_mock):
        response = Mock()
        response.status_code = 200
        response.headers = {
            "x-ratelimit-limit-requests": "100",
            "x-ratelimit-remaining-requests": "99",
            "x-ratelimit-reset-requests": "1s",
        }
        response.json.return_value = {"data": [{"id": "model-a"}, {"id": "model-b"}]}
        get_mock.return_value = response

        result = OpenAIKeyClient("http://local.test/v1/models", timeout=3).check_key("sk-test")

        self.assertEqual(result.status, "valid")
        self.assertEqual(result.http_code, 200)
        self.assertEqual(result.models_count, 2)
        self.assertEqual(result.limit, "100")
        get_mock.assert_called_once_with(
            "http://local.test/v1/models",
            headers={"Authorization": "Bearer sk-test"},
            timeout=3,
        )

    @patch("openai_key_checker.openai_client.requests.get")
    def test_check_key_maps_error_response(self, get_mock):
        response = Mock()
        response.status_code = 401
        response.headers = {}
        response.json.return_value = {"error": {"message": "invalid token"}}
        get_mock.return_value = response

        result = OpenAIKeyClient("http://local.test/v1/models").check_key("sk-test")

        self.assertEqual(result.status, "invalid")
        self.assertEqual(result.http_code, 401)
        self.assertEqual(result.error, "invalid token")

    @patch("openai_key_checker.openai_client.requests.get")
    def test_check_key_maps_network_error(self, get_mock):
        get_mock.side_effect = requests.Timeout("timeout")

        result = OpenAIKeyClient("http://local.test/v1/models").check_key("sk-test")

        self.assertEqual(result.status, "network_error")
        self.assertIsNone(result.http_code)
        self.assertIn("timeout", result.error)


if __name__ == "__main__":
    unittest.main()
