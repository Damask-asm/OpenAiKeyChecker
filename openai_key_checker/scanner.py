import queue
import threading
from collections.abc import Callable

from .openai_client import OpenAIKeyClient
from .storage import KeyStorage


ProgressCallback = Callable[[int, int, str | None, str], None]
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

        self._start_workers(worker_count)
        return True

    def add_keys(self, keys: list[str], workers: int) -> bool:
        if not keys:
            return False
        with self._active_lock:
            if self._active <= 0 or self._stop_event.is_set():
                return False
            self._total += len(keys)
            for key in keys:
                self._queue.put(key)
            active = self._active

        worker_target = max(1, min(workers, self._total))
        extra_workers = max(1, worker_target - active)
        if extra_workers:
            with self._active_lock:
                if self._active <= 0 or self._stop_event.is_set():
                    return True
                self._active += extra_workers
            self._start_workers(extra_workers)
        return True

    def stop(self) -> None:
        self._stop_event.set()

    def is_running(self) -> bool:
        with self._active_lock:
            return self._active > 0

    def _worker(self) -> None:
        while not self._stop_event.is_set():
            try:
                key = self._queue.get(timeout=0.5)
            except queue.Empty:
                break

            result = self.client.check_key(key)
            previous_status, new_status = self.storage.save_result(key, result)
            with self._active_lock:
                self._completed += 1
                completed = self._completed
            self.on_progress(completed, self._total, previous_status, new_status)
            self._queue.task_done()

        is_done = False
        with self._active_lock:
            self._active -= 1
            is_done = self._active == 0
        if is_done:
            self.on_done(self._stop_event.is_set())

    def _start_workers(self, count: int) -> None:
        for _ in range(count):
            threading.Thread(target=self._worker, daemon=True).start()

    def _drain_queue(self) -> None:
        while True:
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except queue.Empty:
                return
