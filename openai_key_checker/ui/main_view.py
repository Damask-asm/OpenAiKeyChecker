import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from ..config import APP_TITLE, DISCLAIMER_TEXT
from ..models import KeyRecord


class MainView:
    def __init__(self, root: tk.Tk, colors: dict[str, str], callbacks: dict[str, Callable]):
        self.root = root
        self.colors = colors
        self.callbacks = callbacks

        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Готово")
        self.total_var = tk.StringVar(value="0")
        self.valid_var = tk.StringVar(value="0")
        self.invalid_var = tk.StringVar(value="0")
        self.unknown_var = tk.StringVar(value="0")
        self.progress_var = tk.DoubleVar(value=0)

        self._build()
        self._build_menu()

    def _build_menu(self) -> None:
        menu = tk.Menu(self.root)
        settings_menu = tk.Menu(menu, tearoff=False)
        settings_menu.add_command(
            label="Параметры проверки...",
            command=self.callbacks["open_settings"],
        )
        menu.add_cascade(label="Настройки", menu=settings_menu)

        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(
            label="Проверить обновления...",
            command=self.callbacks["check_updates"],
        )
        help_menu.add_command(
            label="О программе...",
            command=self.callbacks["show_about"],
        )
        menu.add_cascade(label="Справка", menu=help_menu)
        self.root.config(menu=menu)

    def _build(self) -> None:
        root_frame = ttk.Frame(self.root, style="App.TFrame", padding=18)
        root_frame.pack(fill=tk.BOTH, expand=True)
        root_frame.grid_columnconfigure(0, weight=1)
        root_frame.grid_rowconfigure(1, weight=1)

        header = ttk.Frame(root_frame, style="App.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text=APP_TITLE, style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text=DISCLAIMER_TEXT,
            style="Subtitle.TLabel",
        ).pack(anchor="w", pady=(2, 0))

        body = ttk.PanedWindow(root_frame, orient=tk.HORIZONTAL)
        body.grid(row=1, column=0, sticky="nsew")

        left = ttk.Frame(body, style="Panel.TFrame", padding=16)
        right = ttk.Frame(body, style="Panel.TFrame", padding=16)
        body.add(left, weight=1)
        body.add(right, weight=3)

        self._build_import_panel(left)
        self._build_table_panel(right)

        footer = ttk.Frame(root_frame, style="App.TFrame")
        footer.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        footer.grid_columnconfigure(0, weight=1)
        ttk.Label(footer, textvariable=self.status_var, style="Status.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self.progress = ttk.Progressbar(
            footer,
            variable=self.progress_var,
            maximum=100,
            mode="determinate",
        )
        self.progress.grid(row=1, column=0, sticky="ew", pady=(6, 0))

    def _build_import_panel(self, parent: ttk.Frame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(2, weight=1)

        ttk.Label(parent, text="Локальная база тестируемых ключей", style="PanelTitle.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        ttk.Label(
            parent,
            text="Добавляйте только собственные ключи или тестовые значения для своих серверов.",
            style="Muted.TLabel",
            wraplength=320,
        ).grid(row=1, column=0, sticky="ew", pady=(4, 12))

        text_frame = tk.Frame(parent, bg=self.colors["border"], padx=1, pady=1)
        text_frame.grid(row=2, column=0, sticky="nsew")
        text_frame.grid_columnconfigure(0, weight=1)
        text_frame.grid_rowconfigure(0, weight=1)
        self.keys_text = tk.Text(
            text_frame,
            height=8,
            width=42,
            relief=tk.FLAT,
            borderwidth=0,
            padx=12,
            pady=12,
            wrap="none",
            font=("Cascadia Mono", 10),
            bg="#fbfdff",
            fg=self.colors["text"],
            insertbackground=self.colors["primary"],
        )
        keys_scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.keys_text.yview)
        self.keys_text.configure(yscrollcommand=keys_scroll.set)
        self.keys_text.grid(row=0, column=0, sticky="nsew")
        keys_scroll.grid(row=0, column=1, sticky="ns")

        ttk.Button(
            parent,
            text="Добавить в локальную базу",
            style="Action.TButton",
            command=self.callbacks["add_keys"],
        ).grid(row=3, column=0, sticky="ew", pady=(12, 0))
        ttk.Button(
            parent,
            text="Добавить и проверить на указанном сервере",
            style="Primary.TButton",
            command=self.callbacks["scan_pasted"],
        ).grid(row=4, column=0, sticky="ew", pady=(8, 0))
        self.scan_all_button = ttk.Button(
            parent,
            text="Проверить локальную базу",
            style="Action.TButton",
            command=self.callbacks["scan_all"],
        )
        self.scan_all_button.grid(row=5, column=0, sticky="ew", pady=(8, 0))
        self.scan_unchecked_button = ttk.Button(
            parent,
            text="Проверить непроверенные",
            style="Action.TButton",
            command=self.callbacks["scan_unchecked"],
        )
        self.scan_unchecked_button.grid(row=6, column=0, sticky="ew", pady=(8, 0))

    def _build_table_panel(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent, style="Panel.TFrame")
        top.pack(fill=tk.X)
        ttk.Label(top, text="Результаты проверки собственных ключей", style="PanelTitle.TLabel").pack(side=tk.LEFT)

        self.search_var.trace_add("write", lambda *_: self.callbacks["render_table"]())
        search = ttk.Entry(top, textvariable=self.search_var, width=28)
        search.pack(side=tk.RIGHT)
        ttk.Label(top, text="Поиск", style="Muted.TLabel").pack(side=tk.RIGHT, padx=(0, 8))

        stats_row = ttk.Frame(parent, style="Panel.TFrame")
        stats_row.pack(fill=tk.X, pady=(12, 0))
        stats_row.grid_columnconfigure(0, weight=1)

        stats = ttk.Frame(stats_row, style="Panel.TFrame")
        stats.grid(row=0, column=0, sticky="w")
        for label, var in (
            ("Всего", self.total_var),
            ("Рабочие", self.valid_var),
            ("Ошибки", self.invalid_var),
            ("Не проверены", self.unknown_var),
        ):
            self._stat_block(stats, label, var).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Button(
            stats_row,
            text="Мастер генерации тестовых ключей",
            style="Primary.TButton",
            command=self.callbacks["open_generator"],
        ).grid(row=0, column=1, sticky="e")

        cleanup = ttk.Frame(parent, style="Panel.TFrame")
        cleanup.pack(fill=tk.X, pady=(12, 14))
        cleanup.grid_columnconfigure(0, weight=1)
        cleanup.grid_columnconfigure(1, weight=1)
        ttk.Button(
            cleanup,
            text="Очистить отклоненные записи",
            style="Danger.TButton",
            command=self.callbacks["delete_invalid"],
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(
            cleanup,
            text="Очистить локальную базу",
            style="Danger.TButton",
            command=self.callbacks["clear_database"],
        ).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        table_frame = tk.Frame(parent, bg=self.colors["border"], padx=1, pady=1)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = (
            "id",
            "key",
            "status",
            "http_code",
            "models",
            "limit",
            "remaining",
            "reset",
            "last_checked",
            "error",
        )
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        y_scroll = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        headings = {
            "id": "ID",
            "key": "Ключ",
            "status": "Результат",
            "http_code": "HTTP",
            "models": "Модели",
            "limit": "Лимит",
            "remaining": "Остаток",
            "reset": "Сброс",
            "last_checked": "Проверен",
            "error": "Ошибка",
        }
        widths = {
            "id": 56,
            "key": 185,
            "status": 120,
            "http_code": 70,
            "models": 76,
            "limit": 90,
            "remaining": 90,
            "reset": 120,
            "last_checked": 150,
            "error": 280,
        }
        for column in columns:
            self.tree.heading(
                column,
                text=headings[column],
                command=lambda c=column: self.callbacks["sort_by"](c),
            )
            self.tree.column(column, width=widths[column], anchor="w", stretch=column == "error")

        self.tree.tag_configure("valid", foreground=self.colors["valid"])
        self.tree.tag_configure("invalid", foreground=self.colors["invalid"])
        self.tree.tag_configure("network_error", foreground=self.colors["warning"])
        self.tree.tag_configure("unknown", foreground=self.colors["muted"])
        self.tree.bind("<Double-1>", self.callbacks["copy_selected"])
        self.tree.bind("<Button-3>", self._show_row_menu)
        self.tree.bind("<Menu>", self._show_keyboard_menu)
        self._build_row_menu()

    def _stat_block(self, parent: ttk.Frame, label: str, var: tk.StringVar) -> tk.Frame:
        frame = tk.Frame(
            parent,
            bg="#f8fafc",
            highlightbackground=self.colors["border"],
            highlightthickness=1,
        )
        tk.Label(
            frame,
            text=label,
            bg="#f8fafc",
            fg=self.colors["muted"],
            font=("Segoe UI", 9),
        ).pack(anchor="w", padx=12, pady=(8, 0))
        tk.Label(
            frame,
            textvariable=var,
            bg="#f8fafc",
            fg=self.colors["text"],
            font=("Segoe UI Semibold", 18),
        ).pack(anchor="w", padx=12, pady=(0, 8))
        return frame

    def _build_row_menu(self) -> None:
        self.row_menu = tk.Menu(self.root, tearoff=False)
        self.row_menu.add_command(
            label="Скопировать ключ",
            command=self.callbacks["copy_selected"],
        )
        self.row_menu.add_command(
            label="Перепроверить ключ",
            command=self.callbacks["recheck_selected"],
        )
        self.row_menu.add_separator()
        self.row_menu.add_command(
            label="Удалить",
            command=self.callbacks["delete_selected"],
        )

    def _show_row_menu(self, event: tk.Event) -> None:
        row_item = self.tree.identify_row(event.y)
        if not row_item:
            return
        self.tree.selection_set(row_item)
        self.tree.focus(row_item)
        self.row_menu.tk_popup(event.x_root, event.y_root)

    def _show_keyboard_menu(self, _event: tk.Event) -> None:
        item = self.tree.focus()
        if not item:
            return
        bbox = self.tree.bbox(item)
        if not bbox:
            return
        x, y, _width, height = bbox
        self.row_menu.tk_popup(
            self.tree.winfo_rootx() + x + 12,
            self.tree.winfo_rooty() + y + height,
        )

    def input_text(self) -> str:
        return self.keys_text.get("1.0", tk.END)

    def clear_input(self) -> None:
        self.keys_text.delete("1.0", tk.END)

    def selected_row_id(self) -> int | None:
        item = self.tree.focus()
        if not item:
            return None
        values = self.tree.item(item)["values"]
        if not values:
            return None
        return int(values[0])

    def set_status(self, text: str) -> None:
        self.status_var.set(text)

    def set_progress(self, completed: int, total: int) -> None:
        if total <= 0:
            self.progress_var.set(0)
            return
        self.progress_var.set(min(100, max(0, completed / total * 100)))

    def set_scanning_state(self, is_scanning: bool) -> None:
        if is_scanning:
            self.scan_all_button.configure(
                text="Остановить проверку",
                command=self.callbacks["stop_scan"],
                style="Danger.TButton",
                state=tk.NORMAL,
            )
            self.scan_unchecked_button.configure(state=tk.DISABLED)
        else:
            self.scan_all_button.configure(
                text="Проверить локальную базу",
                command=self.callbacks["scan_all"],
                style="Action.TButton",
                state=tk.NORMAL,
            )
            self.scan_unchecked_button.configure(state=tk.NORMAL)

    def disable_scan_button(self) -> None:
        self.scan_all_button.configure(state=tk.DISABLED)
        self.scan_unchecked_button.configure(state=tk.DISABLED)

    def update_stats(self, records: list[KeyRecord]) -> None:
        total = len(records)
        valid = sum(1 for record in records if record.status == "valid")
        invalid = sum(1 for record in records if record.status in {"invalid", "network_error"})
        unknown = total - valid - invalid
        self.update_stats_counts(total, valid, invalid, unknown)

    def update_stats_counts(self, total: int, valid: int, invalid: int, unknown: int) -> None:
        self.total_var.set(str(total))
        self.valid_var.set(str(valid))
        self.invalid_var.set(str(invalid))
        self.unknown_var.set(str(unknown))

    def render_table(self, records: list[KeyRecord]) -> None:
        query = self.search_var.get().strip().lower()
        for item in self.tree.get_children():
            self.tree.delete(item)

        for record in records:
            values = (
                record.id,
                record.key_mask,
                record.status or "unknown",
                record.http_code if record.http_code is not None else "",
                record.models_count if record.models_count is not None else "",
                record.rate_limit_requests or "",
                record.rate_remaining_requests or "",
                record.rate_reset_requests or "",
                record.last_checked or "",
                record.error or "",
            )
            if query and query not in " ".join(map(str, values)).lower():
                continue
            tag = record.status if record.status in {"valid", "invalid", "network_error"} else "unknown"
            self.tree.insert("", tk.END, values=values, tags=(tag,))
