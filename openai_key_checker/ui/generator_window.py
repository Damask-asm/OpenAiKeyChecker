import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from ..config import DISCLAIMER_TEXT
from ..key_generator import generate_new_keys, generate_old_keys


class KeyGeneratorWindow:
    def __init__(
        self,
        parent: tk.Tk,
        colors: dict[str, str],
        on_scan: Callable[[list[str]], bool],
    ):
        self.parent = parent
        self.colors = colors
        self.on_scan = on_scan
        self.count_var = tk.IntVar(value=10)

        self.window = tk.Toplevel(parent)
        self.window.title("Мастер генерации тестовых ключей")
        self.window.geometry("960x560")
        self.window.minsize(820, 460)
        self.window.configure(bg=colors["bg"])
        self.window.transient(parent)

        self._build()
        self._center()

    def _build(self) -> None:
        root = ttk.Frame(self.window, style="App.TFrame", padding=16)
        root.pack(fill=tk.BOTH, expand=True)
        root.grid_columnconfigure(1, weight=1)
        root.grid_rowconfigure(1, weight=1)

        disclaimer = ttk.Label(
            root,
            text=(
                "Генерация предназначена только для тестирования работоспособности "
                f"собственных серверов. {DISCLAIMER_TEXT}"
            ),
            style="Subtitle.TLabel",
            wraplength=860,
        )
        disclaimer.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        left = ttk.Frame(root, style="Panel.TFrame", padding=16)
        right = ttk.Frame(root, style="Panel.TFrame", padding=16)
        left.grid(row=1, column=0, sticky="ns", padx=(0, 12))
        right.grid(row=1, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        self._build_controls(left)
        self._build_output(right)

    def _build_controls(self, parent: ttk.Frame) -> None:
        parent.grid_columnconfigure(0, weight=1)

        ttk.Label(parent, text="Количество", style="PanelTitle.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )
        ttk.Spinbox(
            parent,
            from_=1,
            to=100000,
            textvariable=self.count_var,
            width=14,
            justify=tk.CENTER,
        ).grid(row=1, column=0, sticky="ew", pady=(8, 14))

        steps = (-1000, -100, -10, 10, 100, 1000)
        step_grid = ttk.Frame(parent, style="Panel.TFrame")
        step_grid.grid(row=2, column=0, sticky="ew")
        step_grid.grid_columnconfigure(0, weight=1)
        step_grid.grid_columnconfigure(1, weight=1)
        for index, step in enumerate(steps):
            ttk.Button(
                step_grid,
                text=f"{step:+d}",
                style="Action.TButton",
                command=lambda value=step: self._change_count(value),
            ).grid(
                row=index // 2,
                column=index % 2,
                sticky="ew",
                padx=(0, 6) if index % 2 == 0 else (6, 0),
                pady=(0, 8),
            )

        ttk.Separator(parent, orient=tk.HORIZONTAL).grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(8, 14),
        )
        ttk.Button(
            parent,
            text="Сгенерировать тестовые строки старого формата",
            style="Action.TButton",
            command=lambda: self._generate("old"),
        ).grid(row=4, column=0, sticky="ew")
        ttk.Button(
            parent,
            text="Сгенерировать тестовые строки нового формата",
            style="Primary.TButton",
            command=lambda: self._generate("new"),
        ).grid(row=5, column=0, sticky="ew", pady=(8, 0))
        ttk.Button(
            parent,
            text="Добавить в локальную БД и проверить",
            style="Danger.TButton",
            command=self._add_and_scan,
        ).grid(row=6, column=0, sticky="ew", pady=(18, 0))

    def _build_output(self, parent: ttk.Frame) -> None:
        ttk.Label(parent, text="Сгенерированные тестовые строки", style="PanelTitle.TLabel").grid(
            row=0,
            column=0,
            sticky="w",
        )

        frame = tk.Frame(parent, bg=self.colors["border"], padx=1, pady=1)
        frame.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        self.output = tk.Text(
            frame,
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
        y_scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.output.yview)
        x_scroll = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self.output.xview)
        self.output.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.output.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

    def _change_count(self, delta: int) -> None:
        self.count_var.set(max(1, self.count_var.get() + delta))

    def _generate(self, kind: str) -> None:
        count = max(1, self.count_var.get())
        keys = generate_old_keys(count) if kind == "old" else generate_new_keys(count)
        self.output.delete("1.0", tk.END)
        self.output.insert("1.0", "\n".join(keys))

    def _add_and_scan(self) -> None:
        keys = self.generated_keys()
        if not keys:
            messagebox.showwarning(
                "Нет ключей",
                "Сначала сгенерируйте ключи.",
                parent=self.window,
            )
            return
        if self.on_scan(keys):
            self.window.destroy()

    def generated_keys(self) -> list[str]:
        keys = []
        seen = set()
        for line in self.output.get("1.0", tk.END).splitlines():
            key = line.strip()
            if not key or key in seen:
                continue
            seen.add(key)
            keys.append(key)
        return keys

    def _center(self) -> None:
        self.window.update_idletasks()
        x = self.parent.winfo_rootx() + (self.parent.winfo_width() - self.window.winfo_width()) // 2
        y = self.parent.winfo_rooty() + (self.parent.winfo_height() - self.window.winfo_height()) // 2
        self.window.geometry(f"+{max(x, 0)}+{max(y, 0)}")
