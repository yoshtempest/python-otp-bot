"""Importação única do Tkinter, com mensagem útil quando ele falta."""

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from tkinter.scrolledtext import ScrolledText
except ImportError as exc:  # WSL costuma vir sem Tkinter
    raise SystemExit(
        "Tkinter não está instalado neste Python.\n"
        "Windows: reinstale o Python marcando 'tcl/tk and IDLE'.\n"
        "WSL: sudo apt install python3-tk (e use WSLg para abrir a janela)."
    ) from exc

__all__ = ["ScrolledText", "filedialog", "messagebox", "tk", "ttk"]
