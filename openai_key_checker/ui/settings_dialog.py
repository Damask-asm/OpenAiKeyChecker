import tkinter as tk
from tkinter import messagebox, ttk


class SettingsDialog:
    def __init__(
        self,
        parent: tk.Tk,
        api_url: str,
        workers: int,
        timeout: int,
        on_save,
    ):
        self.parent = parent
        self.on_save = on_save
        self.api_url_var = tk.StringVar(value=api_url)
        self.workers_var = tk.IntVar(value=workers)
        self.timeout_var = tk.IntVar(value=timeout)

        self.window = tk.Toplevel(parent)
        self.window.title("Настройки проверки")
        self.window.geometry("560x360")
        self.window.minsize(500, 330)
        self.window.resizable(True, False)
        self.window.transient(parent)
        self.window.grab_set()

        self._build()
        self._center()

    def _build(self) -> None:
        root = ttk.Frame(self.window, style="Panel.TFrame", padding=18)
        root.pack(fill=tk.BOTH, expand=True)
        root.grid_columnconfigure(0, weight=1)

        ttk.Label(root, text="URL сервера проверки", style="PanelTitle.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        self.api_url_entry = ttk.Entry(root, textvariable=self.api_url_var)
        self.api_url_entry.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(6, 14),
        )
        self._attach_url_entry_menu()

        ttk.Label(root, text="Количество потоков", style="PanelTitle.TLabel").grid(
            row=2,
            column=0,
            sticky="w",
        )
        ttk.Spinbox(
            root,
            from_=1,
            to=1000000,
            textvariable=self.workers_var,
            width=8,
            justify=tk.CENTER,
        ).grid(row=3, column=0, sticky="w", pady=(6, 18))

        ttk.Label(root, text="Таймаут запроса, секунд", style="PanelTitle.TLabel").grid(
            row=4,
            column=0,
            sticky="w",
        )
        ttk.Spinbox(
            root,
            from_=1,
            to=3600,
            textvariable=self.timeout_var,
            width=8,
            justify=tk.CENTER,
        ).grid(row=5, column=0, sticky="w", pady=(6, 14))

        ttk.Label(
            root,
            text=(
                "Рекомендация: 10-50 потоков для обычной проверки, 15-30 секунд таймаут. "
                "Слишком много потоков может упереться в лимиты сервера, сеть или SQLite."
            ),
            style="Muted.TLabel",
            wraplength=500,
        ).grid(row=6, column=0, sticky="ew", pady=(0, 16))

        buttons = ttk.Frame(root, style="Panel.TFrame")
        buttons.grid(row=7, column=0, sticky="ew")
        ttk.Button(
            buttons,
            text="Сохранить",
            style="Primary.TButton",
            command=self._save,
        ).pack(side=tk.RIGHT)
        ttk.Button(
            buttons,
            text="Отмена",
            style="Action.TButton",
            command=self.window.destroy,
        ).pack(side=tk.RIGHT, padx=(0, 8))

    def _attach_url_entry_menu(self) -> None:
        self.url_entry_menu = tk.Menu(self.window, tearoff=False)
        self.url_entry_menu.add_command(label="Вырезать", command=lambda: self._entry_event("<<Cut>>"))
        self.url_entry_menu.add_command(label="Копировать", command=lambda: self._entry_event("<<Copy>>"))
        self.url_entry_menu.add_command(label="Вставить", command=lambda: self._entry_event("<<Paste>>"))
        self.url_entry_menu.add_separator()
        self.url_entry_menu.add_command(label="Выделить все", command=self._select_url)

        self.api_url_entry.bind("<Button-3>", self._show_url_entry_menu)
        self.api_url_entry.bind("<Control-a>", self._select_url)
        self.api_url_entry.bind("<Control-A>", self._select_url)
        self.api_url_entry.bind("<Control-c>", lambda _event: self._entry_event("<<Copy>>"))
        self.api_url_entry.bind("<Control-C>", lambda _event: self._entry_event("<<Copy>>"))
        self.api_url_entry.bind("<Control-v>", lambda _event: self._entry_event("<<Paste>>"))
        self.api_url_entry.bind("<Control-V>", lambda _event: self._entry_event("<<Paste>>"))
        self.api_url_entry.bind("<Control-x>", lambda _event: self._entry_event("<<Cut>>"))
        self.api_url_entry.bind("<Control-X>", lambda _event: self._entry_event("<<Cut>>"))

    def _show_url_entry_menu(self, event: tk.Event) -> str:
        self.api_url_entry.focus_set()
        self.url_entry_menu.tk_popup(event.x_root, event.y_root)
        self.url_entry_menu.grab_release()
        return "break"

    def _entry_event(self, sequence: str) -> str:
        self.api_url_entry.event_generate(sequence)
        return "break"

    def _select_url(self, _event=None) -> str:
        self.api_url_entry.focus_set()
        self.api_url_entry.selection_range(0, tk.END)
        self.api_url_entry.icursor(tk.END)
        return "break"

    def _save(self) -> None:
        api_url = self.api_url_var.get().strip()
        if not api_url:
            messagebox.showwarning(
                "Не указан сервер",
                "Укажите URL сервера проверки.",
                parent=self.window,
            )
            return
        try:
            workers = max(1, self.workers_var.get())
            timeout = max(1, self.timeout_var.get())
        except tk.TclError:
            messagebox.showwarning(
                "Некорректные настройки",
                "Количество потоков и таймаут должны быть целыми числами.",
                parent=self.window,
            )
            return

        if workers > 100 or timeout < 5 or timeout > 120:
            confirmed = messagebox.askyesno(
                "Проверьте нагрузку",
                (
                    "Рекомендуемые значения: 10-50 потоков и 15-30 секунд таймаут.\n\n"
                    f"Сейчас указано: потоков {workers}, таймаут {timeout} сек.\n"
                    "Слишком агрессивные настройки могут вызвать лимиты сервера, "
                    "сетевые ошибки или сильную нагрузку на приложение.\n\n"
                    "Сохранить эти значения?"
                ),
                parent=self.window,
            )
            if not confirmed:
                return

        self.on_save(api_url, workers, timeout)
        self.window.destroy()

    def _center(self) -> None:
        self.window.update_idletasks()
        x = self.parent.winfo_rootx() + (self.parent.winfo_width() - self.window.winfo_width()) // 2
        y = self.parent.winfo_rooty() + (self.parent.winfo_height() - self.window.winfo_height()) // 2
        self.window.geometry(f"+{max(x, 0)}+{max(y, 0)}")
