import tkinter as tk
from tkinter import messagebox, ttk


class SettingsDialog:
    def __init__(
        self,
        parent: tk.Tk,
        api_url: str,
        workers: int,
        on_save,
    ):
        self.parent = parent
        self.on_save = on_save
        self.api_url_var = tk.StringVar(value=api_url)
        self.workers_var = tk.IntVar(value=workers)

        self.window = tk.Toplevel(parent)
        self.window.title("Настройки проверки")
        self.window.geometry("520x220")
        self.window.minsize(460, 200)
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
        ttk.Entry(root, textvariable=self.api_url_var).grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(6, 14),
        )

        ttk.Label(root, text="Количество потоков", style="PanelTitle.TLabel").grid(
            row=2,
            column=0,
            sticky="w",
        )
        ttk.Spinbox(
            root,
            from_=1,
            to=1000,
            textvariable=self.workers_var,
            width=8,
            justify=tk.CENTER,
        ).grid(row=3, column=0, sticky="w", pady=(6, 18))

        buttons = ttk.Frame(root, style="Panel.TFrame")
        buttons.grid(row=4, column=0, sticky="ew")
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

    def _save(self) -> None:
        api_url = self.api_url_var.get().strip()
        if not api_url:
            messagebox.showwarning(
                "Не указан сервер",
                "Укажите URL сервера проверки.",
                parent=self.window,
            )
            return
        workers = max(1, min(16, self.workers_var.get()))
        self.on_save(api_url, workers)
        self.window.destroy()

    def _center(self) -> None:
        self.window.update_idletasks()
        x = self.parent.winfo_rootx() + (self.parent.winfo_width() - self.window.winfo_width()) // 2
        y = self.parent.winfo_rooty() + (self.parent.winfo_height() - self.window.winfo_height()) // 2
        self.window.geometry(f"+{max(x, 0)}+{max(y, 0)}")

