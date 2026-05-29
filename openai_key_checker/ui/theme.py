import tkinter as tk
from tkinter import ttk


COLORS = {
    "bg": "#f6f8fb",
    "panel": "#ffffff",
    "border": "#d9e2ec",
    "text": "#102033",
    "muted": "#637083",
    "primary": "#1f6feb",
    "primary_active": "#185abc",
    "valid": "#0f8a4b",
    "invalid": "#bf3b3b",
    "warning": "#9a6700",
}


def apply_theme(root: tk.Tk) -> dict[str, str]:
    root.configure(bg=COLORS["bg"])
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=("Segoe UI", 10), background=COLORS["bg"])
    style.configure("App.TFrame", background=COLORS["bg"])
    style.configure("Panel.TFrame", background=COLORS["panel"])
    style.configure(
        "Title.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["text"],
        font=("Segoe UI Semibold", 20),
    )
    style.configure(
        "Subtitle.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["muted"],
        font=("Segoe UI", 10),
    )
    style.configure(
        "PanelTitle.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["text"],
        font=("Segoe UI Semibold", 11),
    )
    style.configure(
        "Muted.TLabel",
        background=COLORS["panel"],
        foreground=COLORS["muted"],
    )
    style.configure(
        "Status.TLabel",
        background=COLORS["bg"],
        foreground=COLORS["muted"],
    )
    style.configure(
        "Primary.TButton",
        background=COLORS["primary"],
        foreground="#ffffff",
        bordercolor=COLORS["primary"],
        focusthickness=0,
        padding=(14, 9),
        font=("Segoe UI Semibold", 10),
    )
    style.map(
        "Primary.TButton",
        background=[("active", COLORS["primary_active"])],
        foreground=[("disabled", "#d7dde8")],
    )
    style.configure("Action.TButton", padding=(12, 8))
    style.configure(
        "Danger.TButton",
        background="#fff1f2",
        foreground="#b42318",
        bordercolor="#fecdd3",
        padding=(10, 8),
    )
    style.map("Danger.TButton", background=[("active", "#ffe4e6")])
    style.configure(
        "Treeview",
        rowheight=34,
        fieldbackground=COLORS["panel"],
        background=COLORS["panel"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
    )
    style.configure(
        "Treeview.Heading",
        background="#eef3f8",
        foreground=COLORS["text"],
        font=("Segoe UI Semibold", 9),
        padding=(8, 8),
    )
    style.map("Treeview", background=[("selected", "#dbeafe")])
    return COLORS

