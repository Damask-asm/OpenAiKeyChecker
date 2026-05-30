import threading
import tkinter as tk
import webbrowser
from tkinter import messagebox, simpledialog

import pyperclip

from .config import (
    APP_ICON_PATH,
    APP_MIN_SIZE,
    APP_TITLE,
    DB_PATH,
    DEFAULT_API_URL,
    DEFAULT_REQUEST_TIMEOUT,
    DISCLAIMER_TEXT,
)
from .crypto import make_fernet
from .models import KeyRecord
from .openai_client import OpenAIKeyClient
from .scanner import KeyScanner
from .storage import KeyStorage
from .ui.dialogs import confirm_database_file_delete, show_about_dialog, show_invalid_password_dialog
from .ui.generator_window import KeyGeneratorWindow
from .ui.main_view import MainView
from .ui.settings_dialog import SettingsDialog
from .ui.theme import apply_theme
from .update_checker import UpdateInfo, check_for_updates
from .version import APP_VERSION


KEY_PREFIXES = ("sk-", "sess-", "sk-proj-")


class KeyCheckerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry(f"{APP_MIN_SIZE[0]}x{APP_MIN_SIZE[1]}")
        self.root.minsize(*APP_MIN_SIZE)
        self._set_window_icon()

        self.storage = self._open_storage()
        self.scanner = KeyScanner(
            storage=self.storage,
            client=OpenAIKeyClient(),
            on_progress=self._thread_progress,
            on_done=self._thread_done,
        )
        self.records: list[KeyRecord] = []
        self.sort_column = "id"
        self.sort_reverse = True
        self.colors = apply_theme(self.root)
        self.generator_window: KeyGeneratorWindow | None = None
        self.settings_window: SettingsDialog | None = None
        self.api_url = self.storage.get_setting("api_url", DEFAULT_API_URL)
        self.workers_count = self._load_workers_count()
        self.request_timeout = self._load_request_timeout()
        self._progress_lock = threading.Lock()
        self._progress_after_id: str | None = None
        self._pending_progress: tuple[int, int] | None = None
        self._pending_status_changes: list[tuple[str | None, str]] = []
        self._live_counts: list[int] | None = None

        self.view = MainView(self.root, self.colors, self._view_callbacks())
        self.refresh()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(1500, self.check_updates_on_startup)

    def _view_callbacks(self) -> dict:
        return {
            "add_keys": self.add_keys,
            "scan_pasted": self.scan_pasted,
            "open_settings": self.open_settings,
            "open_generator": self.open_generator,
            "check_updates": self.check_updates_manually,
            "show_about": self.show_about,
            "scan_all": self.scan_all,
            "scan_unchecked": self.scan_unchecked,
            "stop_scan": self.stop_scan,
            "delete_selected": self.delete_selected,
            "delete_invalid": self.delete_invalid_keys,
            "clear_database": self.clear_database,
            "render_table": self.render_table,
            "sort_by": self.sort_by,
            "copy_selected": self.copy_selected_key,
            "recheck_selected": self.recheck_selected_key,
        }

    def _open_storage(self) -> KeyStorage:
        while True:
            password = simpledialog.askstring(
                "Мастер-пароль",
                "Введите мастер-пароль для локального шифрования ключей:",
                show="*",
                parent=self.root,
            )
            if not password:
                raise SystemExit("Master password is required")

            storage = KeyStorage(DB_PATH, make_fernet(password))
            if storage.can_decrypt_existing_keys():
                return storage

            storage.close()
            action = show_invalid_password_dialog(self.root)
            if action == "retry":
                continue
            if action == "delete":
                if confirm_database_file_delete(self.root):
                    DB_PATH.unlink(missing_ok=True)
                    return KeyStorage(DB_PATH, make_fernet(password))
                continue
            raise SystemExit("Master password validation cancelled")

    def _set_window_icon(self) -> None:
        if APP_ICON_PATH.exists():
            try:
                self.root.iconbitmap(str(APP_ICON_PATH))
            except tk.TclError:
                pass

    def _load_workers_count(self) -> int:
        raw_value = self.storage.get_setting("workers_count", "4")
        try:
            return max(1, int(raw_value))
        except ValueError:
            return 4

    def _load_request_timeout(self) -> int:
        raw_value = self.storage.get_setting("request_timeout", str(DEFAULT_REQUEST_TIMEOUT))
        try:
            return max(1, int(raw_value))
        except ValueError:
            return DEFAULT_REQUEST_TIMEOUT

    def parse_text_keys(self) -> list[str]:
        keys = []
        seen = set()
        for line in self.view.input_text().splitlines():
            key = line.strip()
            if not key or key in seen or not key.startswith(KEY_PREFIXES):
                continue
            seen.add(key)
            keys.append(key)
        return keys

    def add_keys(self) -> None:
        keys = self.parse_text_keys()
        if not keys:
            messagebox.showwarning("Нет ключей", "Не найдено строк с API-ключами.")
            return

        added = self.storage.add_keys(keys)
        self.refresh()
        self.view.set_status(f"Добавлено записей в локальную базу: {added}")

    def scan_pasted(self) -> None:
        keys = self.parse_text_keys()
        if not keys:
            messagebox.showwarning("Нет ключей", "Не найдено строк с API-ключами.")
            return

        self.storage.add_keys(keys)
        if self.start_scan(keys):
            self.view.clear_input()

    def open_settings(self) -> None:
        if self.settings_window and self.settings_window.window.winfo_exists():
            self.settings_window.window.lift()
            self.settings_window.window.focus_force()
            return
        self.settings_window = SettingsDialog(
            parent=self.root,
            api_url=self.api_url,
            workers=self.workers_count,
            timeout=self.request_timeout,
            on_save=self.save_settings,
        )

    def save_settings(self, api_url: str, workers_count: int, request_timeout: int) -> None:
        self.api_url = api_url
        self.workers_count = workers_count
        self.request_timeout = request_timeout
        self.storage.save_settings(
            {
                "api_url": self.api_url,
                "workers_count": str(self.workers_count),
                "request_timeout": str(self.request_timeout),
            }
        )
        self.view.set_status("Настройки проверки сохранены")

    def show_about(self) -> None:
        show_about_dialog(self.root)

    def check_updates_on_startup(self) -> None:
        self._check_updates(show_no_update=False)

    def check_updates_manually(self) -> None:
        self._check_updates(show_no_update=True)

    def _check_updates(self, show_no_update: bool) -> None:
        self.view.set_status("Проверяю обновления...")
        threading.Thread(
            target=self._check_updates_worker,
            args=(show_no_update,),
            daemon=True,
        ).start()

    def _check_updates_worker(self, show_no_update: bool) -> None:
        info = check_for_updates(APP_VERSION)
        self.root.after(0, self._handle_update_result, info, show_no_update)

    def _handle_update_result(self, info: UpdateInfo, show_no_update: bool) -> None:
        self.view.set_status(info.message)
        if info.available:
            target_url = info.asset_url or info.release_url
            if messagebox.askyesno(
                "Доступно обновление",
                (
                    f"Доступна новая версия {info.latest_version}.\n"
                    f"Текущая версия: {info.current_version}.\n\n"
                    "Открыть страницу скачивания?"
                ),
            ):
                webbrowser.open(target_url)
        elif show_no_update:
            messagebox.showinfo("Проверка обновлений", info.message)

    def open_generator(self) -> None:
        if self.generator_window and self.generator_window.window.winfo_exists():
            self.generator_window.window.lift()
            self.generator_window.window.focus_force()
            return
        if not messagebox.askokcancel(
            "Предупреждение о тестовой генерации",
            "Мастер генерирует только тестовые строки для проверки работоспособности "
            "собственных серверов и учебных стендов.\n\n"
            f"{DISCLAIMER_TEXT}",
        ):
            return
        self.generator_window = KeyGeneratorWindow(
            parent=self.root,
            colors=self.colors,
            on_scan=self.add_generated_keys_and_scan,
        )

    def add_generated_keys_and_scan(self, keys: list[str]) -> bool:
        if not keys:
            messagebox.showwarning("Нет ключей", "Нет ключей для добавления.")
            return False
        added_keys = self.storage.add_new_keys(keys)
        if not added_keys:
            messagebox.showinfo("Нет новых ключей", "Все сгенерированные ключи уже есть в базе.")
            return False

        if self.scanner.is_running():
            if self.add_keys_to_running_scan(added_keys):
                self.view.set_status(
                    f"Добавлено в БД и текущую очередь проверки: {len(added_keys)}"
                )
                return True
            messagebox.showinfo(
                "Проверка останавливается",
                "Сейчас проверка останавливается. Запустите проверку новых ключей повторно.",
            )
            return False

        self.refresh()
        return self.start_scan(added_keys)

    def scan_all(self) -> None:
        keys = [key for _, key in self.storage.all_keys()]
        if not keys:
            messagebox.showwarning("База пуста", "В базе нет ключей для проверки.")
            return
        self.start_scan(keys)

    def scan_unchecked(self) -> None:
        keys = [key for _, key in self.storage.unchecked_keys()]
        if not keys:
            messagebox.showinfo(
                "Нет непроверенных записей",
                "В локальной базе нет записей со статусом unknown.",
            )
            return
        self.start_scan(keys)

    def start_scan(self, keys: list[str]) -> bool:
        api_url = self.api_url
        if not api_url:
            messagebox.showwarning("Не указан сервер", "Укажите URL сервера проверки.")
            return False
        self._configure_scanner_client()
        workers = self.workers_count
        if not self.scanner.start(keys, workers):
            messagebox.showinfo("Проверка уже идет", "Дождитесь завершения текущей проверки.")
            return False

        self.view.set_scanning_state(True)
        total, valid, invalid, unknown = self.storage.status_counts()
        self._live_counts = [total, valid, invalid, unknown]
        self.view.update_stats_counts(total, valid, invalid, unknown)
        self.view.set_progress(0, len(keys))
        self.view.set_status(f"Проверка запущена: {len(keys)} записей, сервер: {api_url}")
        return True

    def add_keys_to_running_scan(self, keys: list[str]) -> bool:
        self._configure_scanner_client()
        if self._live_counts is None:
            self._live_counts = list(self.storage.status_counts())
        else:
            self._live_counts[0] += len(keys)
            self._live_counts[3] += len(keys)
        self.view.update_stats_counts(*self._live_counts)
        added = self.scanner.add_keys(keys, self.workers_count)
        if not added:
            return False
        return True

    def _configure_scanner_client(self) -> None:
        self.scanner.client.api_url = self.api_url
        self.scanner.client.timeout = self.request_timeout

    def stop_scan(self) -> None:
        if not self.scanner.is_running():
            self.view.set_scanning_state(False)
            return

        self.scanner.stop()
        self.view.disable_scan_button()
        self.view.set_status("Останавливаю проверку: текущие запросы завершатся, новые не начнутся")

    def refresh(self) -> None:
        self.records = self.storage.all_records()
        self.view.update_stats(self.records)
        self.render_table()

    def render_table(self) -> None:
        self.view.render_table(self._sorted_records(self.records))

    def _sorted_records(self, records: list[KeyRecord]) -> list[KeyRecord]:
        attr = {
            "key": "key_mask",
            "models": "models_count",
            "limit": "rate_limit_requests",
            "remaining": "rate_remaining_requests",
            "reset": "rate_reset_requests",
        }.get(self.sort_column, self.sort_column)

        def sort_value(record: KeyRecord):
            value = getattr(record, attr)
            if value is None:
                return -1
            return value

        return sorted(records, key=sort_value, reverse=self.sort_reverse)

    def sort_by(self, column: str) -> None:
        if self.sort_column == column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = column == "id"
        self.render_table()

    def copy_selected_key(self, _event=None) -> None:
        row_id = self.view.selected_row_id()
        if row_id is None:
            return

        key = self.storage.key_by_id(row_id)
        if not key:
            messagebox.showerror(
                "Не удалось расшифровать ключ",
                "Ключ не расшифровывается текущим мастер-паролем.",
            )
            return

        pyperclip.copy(key)
        self.view.set_status("Ключ скопирован в буфер обмена")

    def recheck_selected_key(self) -> None:
        row_id = self.view.selected_row_id()
        if row_id is None:
            messagebox.showwarning("Ничего не выбрано", "Выберите ключ в таблице.")
            return

        key = self.storage.key_by_id(row_id)
        if not key:
            messagebox.showerror("Ошибка", "Не удалось расшифровать выбранный ключ.")
            return
        self.start_scan([key])

    def delete_selected(self) -> None:
        row_id = self.view.selected_row_id()
        if row_id is None:
            messagebox.showwarning("Ничего не выбрано", "Выберите ключ в таблице.")
            return

        if not messagebox.askyesno("Удалить ключ", "Удалить выбранный ключ из локальной базы?"):
            return

        self.storage.delete(row_id)
        self.refresh()
        self.view.set_status(f"Запись #{row_id} удалена")

    def delete_invalid_keys(self) -> None:
        invalid_count = sum(1 for record in self.records if record.status == "invalid")
        if invalid_count == 0:
            messagebox.showinfo("Нечего очищать", "В базе нет ключей со статусом invalid.")
            return

        confirmed = messagebox.askyesno(
            "Очистить отклоненные записи",
            f"Удалить все записи со статусом invalid? Будет удалено: {invalid_count}.",
        )
        if not confirmed:
            return

        deleted = self.storage.delete_invalid()
        self.refresh()
        self.view.set_status(f"Удалено отклоненных записей: {deleted}")

    def clear_database(self) -> None:
        total = len(self.records)
        if total == 0:
            messagebox.showinfo("База пуста", "В базе нет ключей для удаления.")
            return

        first_confirmed = messagebox.askyesno(
            "Очистить локальную базу",
            f"Удалить все ключи из локальной базы? Сейчас записей: {total}.",
        )
        if not first_confirmed:
            return

        second_confirmed = messagebox.askyesno(
            "Подтвердите очистку",
            "Это действие нельзя отменить. Точно очистить всю базу ключей?",
        )
        if not second_confirmed:
            return

        deleted = self.storage.clear()
        self.refresh()
        self.view.set_status(f"База очищена, удалено записей: {deleted}")

    def _thread_progress(
        self,
        completed: int,
        total: int,
        previous_status: str | None,
        new_status: str,
    ) -> None:
        with self._progress_lock:
            self._pending_progress = (completed, total)
            self._pending_status_changes.append((previous_status, new_status))
            if self._progress_after_id is not None:
                return
            self._progress_after_id = self.root.after(100, self._flush_progress)

    def _flush_progress(self) -> None:
        with self._progress_lock:
            progress = self._pending_progress
            status_changes = self._pending_status_changes
            self._pending_progress = None
            self._pending_status_changes = []
            self._progress_after_id = None
        if progress is None:
            return

        completed, total = progress
        self._apply_status_changes(status_changes)
        remaining = max(0, total - completed)
        self.view.set_progress(completed, total)
        self.view.set_status(f"Проверено {completed}/{total}, осталось: {remaining}")

    def _apply_status_changes(self, changes: list[tuple[str | None, str]]) -> None:
        if not changes:
            return
        if self._live_counts is None:
            self._live_counts = list(self.storage.status_counts())

        for previous_status, new_status in changes:
            previous_bucket = self._status_bucket(previous_status)
            new_bucket = self._status_bucket(new_status)
            if previous_bucket == new_bucket:
                continue
            if previous_bucket is None:
                self._live_counts[0] += 1
            else:
                self._live_counts[previous_bucket] = max(0, self._live_counts[previous_bucket] - 1)
            if new_bucket is not None:
                self._live_counts[new_bucket] += 1

        self.view.update_stats_counts(*self._live_counts)

    def _status_bucket(self, status: str | None) -> int | None:
        if status == "valid":
            return 1
        if status in {"invalid", "network_error"}:
            return 2
        if status is None:
            return None
        return 3

    def _thread_done(self, stopped: bool) -> None:
        self.root.after(0, self._on_done, stopped)

    def _on_done(self, stopped: bool) -> None:
        with self._progress_lock:
            self._pending_progress = None
            self._pending_status_changes = []
            self._progress_after_id = None
        self._live_counts = None
        self.refresh()
        self.view.set_scanning_state(False)
        if not stopped:
            self.view.set_progress(1, 1)
        self.view.set_status("Проверка остановлена" if stopped else "Проверка завершена")

    def close(self) -> None:
        self.storage.close()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    KeyCheckerApp(root)
    root.mainloop()
