import threading
import time
import unittest

from openai_key_checker.models import CheckResult
from openai_key_checker.scanner import KeyScanner


class FakeClient:
    def __init__(self):
        self.started = threading.Event()
        self.release_first = threading.Event()
        self.calls = []
        self.lock = threading.Lock()

    def check_key(self, key: str) -> CheckResult:
        with self.lock:
            self.calls.append(key)
            is_first = len(self.calls) == 1
        if is_first:
            self.started.set()
            self.release_first.wait(timeout=2)
        return CheckResult("invalid", 401, None, "", "", "", "test")


class FakeStorage:
    def save_result(self, _key: str, result: CheckResult) -> tuple[str | None, str]:
        return "unknown", result.status


class KeyScannerTests(unittest.TestCase):
    def test_add_keys_extends_running_scan_queue(self):
        client = FakeClient()
        done = threading.Event()
        progress = []

        scanner = KeyScanner(
            storage=FakeStorage(),
            client=client,
            on_progress=lambda *args: progress.append(args),
            on_done=lambda _stopped: done.set(),
        )

        self.assertTrue(scanner.start(["sk-first"], workers=1))
        self.assertTrue(client.started.wait(timeout=2))
        self.assertTrue(scanner.add_keys(["sk-second"], workers=1))
        client.release_first.set()

        self.assertTrue(done.wait(timeout=3))
        time.sleep(0.05)
        self.assertEqual(client.calls, ["sk-first", "sk-second"])
        self.assertEqual(progress[-1][0:2], (2, 2))


if __name__ == "__main__":
    unittest.main()
