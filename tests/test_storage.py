import tempfile
import unittest
from pathlib import Path

from openai_key_checker.crypto import make_fernet
from openai_key_checker.models import CheckResult
from openai_key_checker.storage import KeyStorage


class KeyStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.sqlite3"
        self.storage = KeyStorage(self.db_path, make_fernet("test-password"))

    def tearDown(self):
        self.storage.close()
        self.temp_dir.cleanup()

    def test_add_keys_deduplicates_by_hash_and_masks_values(self):
        added = self.storage.add_keys(["sk-test-key-000001", "sk-test-key-000001"])

        records = self.storage.all_records()
        self.assertEqual(added, 1)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].key_mask, "sk-test-...000001")

    def test_add_new_keys_returns_only_inserted_values(self):
        first = self.storage.add_new_keys(["sk-test-key-000001", "sk-test-key-000002"])
        second = self.storage.add_new_keys(["sk-test-key-000001", "sk-test-key-000003"])

        self.assertEqual(first, ["sk-test-key-000001", "sk-test-key-000002"])
        self.assertEqual(second, ["sk-test-key-000003"])

    def test_save_result_updates_existing_record(self):
        key = "sk-test-key-000002"
        self.storage.add_keys([key])

        previous_status, new_status = self.storage.save_result(
            key,
            CheckResult(
                status="valid",
                http_code=200,
                models_count=2,
                limit="100",
                remaining="99",
                reset="1s",
                error="",
            ),
        )

        self.assertEqual(previous_status, "unknown")
        self.assertEqual(new_status, "valid")
        record = self.storage.all_records()[0]
        self.assertEqual(record.status, "valid")
        self.assertEqual(record.http_code, 200)
        self.assertEqual(record.models_count, 2)
        self.assertEqual(record.rate_limit_requests, "100")

    def test_settings_are_persisted_in_database(self):
        self.storage.save_settings(
            {
                "api_url": "http://localhost:9000/v1/models",
                "workers_count": "8",
                "request_timeout": "30",
            }
        )

        self.assertEqual(
            self.storage.get_setting("api_url", "fallback"),
            "http://localhost:9000/v1/models",
        )
        self.assertEqual(self.storage.get_setting("workers_count", "4"), "8")
        self.assertEqual(self.storage.get_setting("request_timeout", "15"), "30")

    def test_delete_invalid_and_clear_return_deleted_counts(self):
        self.storage.add_keys(["sk-invalid-000001", "sk-valid-000001"])
        self.storage.save_result(
            "sk-invalid-000001",
            CheckResult("invalid", 401, None, "", "", "", "bad key"),
        )
        self.storage.save_result(
            "sk-valid-000001",
            CheckResult("valid", 200, 1, "", "", "", ""),
        )

        self.assertEqual(self.storage.delete_invalid(), 1)
        self.assertEqual(len(self.storage.all_records()), 1)
        self.assertEqual(self.storage.clear(), 1)
        self.assertEqual(self.storage.all_records(), [])

    def test_status_counts_returns_aggregated_values(self):
        self.storage.add_keys(
            [
                "sk-valid-000001",
                "sk-invalid-000001",
                "sk-network-000001",
                "sk-unknown-000001",
            ]
        )
        self.storage.save_result(
            "sk-valid-000001",
            CheckResult("valid", 200, 1, "", "", "", ""),
        )
        self.storage.save_result(
            "sk-invalid-000001",
            CheckResult("invalid", 401, None, "", "", "", "bad key"),
        )
        self.storage.save_result(
            "sk-network-000001",
            CheckResult("network_error", None, None, "", "", "", "timeout"),
        )

        self.assertEqual(self.storage.status_counts(), (4, 1, 2, 1))

    def test_unchecked_keys_returns_only_unknown_records(self):
        self.storage.add_keys(
            [
                "sk-valid-000001",
                "sk-invalid-000001",
                "sk-unknown-000001",
            ]
        )
        self.storage.save_result(
            "sk-valid-000001",
            CheckResult("valid", 200, 1, "", "", "", ""),
        )
        self.storage.save_result(
            "sk-invalid-000001",
            CheckResult("invalid", 401, None, "", "", "", "bad key"),
        )

        self.assertEqual(
            self.storage.unchecked_keys(),
            [(3, "sk-unknown-000001")],
        )


if __name__ == "__main__":
    unittest.main()
