import tkinter as tk
import webbrowser
from tkinter import messagebox

from ..config import AUTHOR_GITHUB, AUTHOR_NAME, AUTHOR_SITE, DISCLAIMER_TEXT
from ..version import APP_VERSION


def show_invalid_password_dialog(root: tk.Tk) -> str:
    dialog = tk.Toplevel(root)
    dialog.title("Неверный мастер-пароль")
    dialog.configure(bg="#ffffff")
    dialog.resizable(False, False)
    dialog.transient(root)
    dialog.grab_set()

    result = tk.StringVar(value="exit")
    frame = tk.Frame(dialog, bg="#ffffff", padx=22, pady=20)
    frame.pack(fill=tk.BOTH, expand=True)

    tk.Label(
        frame,
        text="Мастер-пароль не подходит",
        bg="#ffffff",
        fg="#102033",
        font=("Segoe UI Semibold", 13),
    ).pack(anchor="w")
    tk.Label(
        frame,
        text=(
            "Текущая база данных была зашифрована другим паролем. "
            "Введите пароль снова, удалите локальную базу или выйдите из приложения."
        ),
        bg="#ffffff",
        fg="#637083",
        font=("Segoe UI", 10),
        justify=tk.LEFT,
        wraplength=430,
    ).pack(anchor="w", pady=(8, 18))

    buttons = tk.Frame(frame, bg="#ffffff")
    buttons.pack(fill=tk.X)

    def choose(value: str) -> None:
        result.set(value)
        dialog.destroy()

    tk.Button(
        buttons,
        text="Повторить ввод пароля",
        command=lambda: choose("retry"),
        bg="#1f6feb",
        fg="#ffffff",
        activebackground="#185abc",
        activeforeground="#ffffff",
        relief=tk.FLAT,
        padx=14,
        pady=8,
        font=("Segoe UI Semibold", 10),
    ).pack(side=tk.LEFT)
    tk.Button(
        buttons,
        text="Удалить базу данных",
        command=lambda: choose("delete"),
        bg="#dc2626",
        fg="#ffffff",
        activebackground="#b91c1c",
        activeforeground="#ffffff",
        relief=tk.FLAT,
        padx=14,
        pady=8,
        font=("Segoe UI Semibold", 10),
    ).pack(side=tk.LEFT, padx=(8, 0))
    tk.Button(
        buttons,
        text="Выйти из приложения",
        command=lambda: choose("exit"),
        bg="#eef3f8",
        fg="#102033",
        activebackground="#d9e2ec",
        relief=tk.FLAT,
        padx=14,
        pady=8,
        font=("Segoe UI", 10),
    ).pack(side=tk.RIGHT)

    dialog.protocol("WM_DELETE_WINDOW", lambda: choose("exit"))
    dialog.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - dialog.winfo_width()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - dialog.winfo_height()) // 2
    dialog.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    root.wait_window(dialog)
    return result.get()


def confirm_database_file_delete(root: tk.Tk) -> bool:
    return messagebox.askyesno(
        "Удалить базу данных",
        "Удалить файл openai_keys.sqlite3? Все сохраненные ключи будут потеряны.",
        parent=root,
    )


def show_about_dialog(root: tk.Tk) -> None:
    dialog = tk.Toplevel(root)
    dialog.title("О программе")
    dialog.configure(bg="#ffffff")
    dialog.resizable(False, False)
    dialog.transient(root)
    dialog.grab_set()

    frame = tk.Frame(dialog, bg="#ffffff", padx=22, pady=20)
    frame.pack(fill=tk.BOTH, expand=True)

    tk.Label(
        frame,
        text="Учебный валидатор API-ключей",
        bg="#ffffff",
        fg="#102033",
        font=("Segoe UI Semibold", 14),
    ).pack(anchor="w")
    tk.Label(
        frame,
        text=f"Версия: {APP_VERSION}",
        bg="#ffffff",
        fg="#637083",
        font=("Segoe UI", 10),
    ).pack(anchor="w", pady=(6, 0))
    tk.Label(
        frame,
        text=f"Создатель: {AUTHOR_NAME}",
        bg="#ffffff",
        fg="#102033",
        font=("Segoe UI", 10),
    ).pack(anchor="w", pady=(12, 0))
    tk.Label(
        frame,
        text=DISCLAIMER_TEXT,
        bg="#ffffff",
        fg="#637083",
        font=("Segoe UI", 10),
        justify=tk.LEFT,
        wraplength=430,
    ).pack(anchor="w", pady=(12, 16))

    buttons = tk.Frame(frame, bg="#ffffff")
    buttons.pack(fill=tk.X)
    tk.Button(
        buttons,
        text="GitHub",
        command=lambda: webbrowser.open(AUTHOR_GITHUB),
        bg="#eef3f8",
        fg="#102033",
        activebackground="#d9e2ec",
        relief=tk.FLAT,
        padx=14,
        pady=8,
    ).pack(side=tk.LEFT)
    tk.Button(
        buttons,
        text="Сайт",
        command=lambda: webbrowser.open(AUTHOR_SITE),
        bg="#eef3f8",
        fg="#102033",
        activebackground="#d9e2ec",
        relief=tk.FLAT,
        padx=14,
        pady=8,
    ).pack(side=tk.LEFT, padx=(8, 0))
    tk.Button(
        buttons,
        text="Закрыть",
        command=dialog.destroy,
        bg="#1f6feb",
        fg="#ffffff",
        activebackground="#185abc",
        activeforeground="#ffffff",
        relief=tk.FLAT,
        padx=14,
        pady=8,
    ).pack(side=tk.RIGHT)

    dialog.update_idletasks()
    x = root.winfo_rootx() + (root.winfo_width() - dialog.winfo_width()) // 2
    y = root.winfo_rooty() + (root.winfo_height() - dialog.winfo_height()) // 2
    dialog.geometry(f"+{max(x, 0)}+{max(y, 0)}")
    root.wait_window(dialog)
