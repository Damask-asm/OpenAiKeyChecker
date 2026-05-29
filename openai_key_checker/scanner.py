import queue
import threading
import time
from collections.abc import Callable

from .openai_client import OpenAIKeyClient
from .storage import KeyStorage


ProgressCallback = Callable[[int, int], None]
DoneCallback = Callable[[bool], None]


class KeyScanner:
    def __init__(
        self,
        storage: KeyStorage,
        client: OpenAIKeyClient,
        on_progress: ProgressCallback,
        on_done: DoneCallback,
    ):
        self.storage = storage
        self.client = client
        self.on_progress = on_progress
        self.on_done = on_done
        self._queue: queue.Queue[str] = queue.Queue()
        self._active_lock = threading.Lock()
        self._active = 0
        self._total = 0
        self._completed = 0
        self._stop_event = threading.Event()

    def start(self, keys: list[str], workers: int) -> bool:
        with self._active_lock:
            if self._active > 0:
                return False

        self._stop_event.clear()
        self._drain_queue()
        self._total = len(keys)
        self._completed = 0
        for key in keys:
            self._queue.put(key)

        worker_count = max(1, min(workers, len(keys)))
        with self._active_lock:
            self._active = worker_count

        for _ in range(worker_count):
            threading.Thread(target=self._worker, daemon=True).start()
        return True

    def stop(self) -> None:
        self._stop_event.set()

    def is_running(self) -> bool:
        with self._active_lock:
            return self._active > 0

    def _worker(self) -> None:
        while not self._stop_event.is_set():
            try:
                key = self._queue.get_nowait()
            except queue.Empty:
                break

            result = self.client.check_key(key)
            self.storage.save_result(key, result)
            with self._active_lock:
                self._completed += 1
                completed = self._completed
            self.on_progress(completed, self._total)
            self._queue.task_done()
            time.sleep(0.35)

        is_done = False
        with self._active_lock:
            self._active -= 1
            is_done = self._active == 0
        if is_done:
            self.on_done(self._stop_event.is_set())

    def _drain_queue(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                return
