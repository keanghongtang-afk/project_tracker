"""Tracker — a styled Tkinter desktop app that scans the Web Project folder
and shows each project's completion percentage.

Run with:  python main.py
"""

import tkinter as tk
from pathlib import Path
from tkinter import ttk
from tkinter import messagebox
from dotenv import load_dotenv
import os

import overrides
from scanner import Project, scan_projects
load_dotenv()

# ---- theme ------------------------------------------------------------

COLORS = {
    "bg": "#9696fb",
    "surface": "#202073",
    "surface_alt": "#02086C",
    "primary": "#005ff8",
    "secondary": "#f38ba8",
    "text": "#4b5fa1",
    "text_dim": "#a6adc8",
    "border": "#45475a",
    "success": "#a6e3a1",
    "warning": "#f9e2af",
    "danger": "#f38ba8",
}

FONTS = {
    "title": ("Segoe UI", 22, "bold"),
    "heading": ("Segoe UI", 14, "bold"),
    "body": ("Segoe UI", 11),
    "small": ("Segoe UI", 9),
    "mono": ("Consolas", 10),
}


def _completion_color(pct: float) -> str:
    if pct >= 75:
        return COLORS["success"]
    if pct >= 40:
        return COLORS["warning"]
    if pct > 0:
        return COLORS["secondary"]
    return COLORS["text_dim"]


# ---- app --------------------------------------------------------------


class App:
    """Main application window."""
    PATH = os.getenv("ROOT")
    print(PATH)
    PROJECTS_ROOT = Path(PATH)

    def __init__(self, title: str = "Tracker", width: int = 1000, height: int = 640):
        self.root = tk.Tk()
        self.root.title(title)
        self.root.geometry(f"{width}x{height}")
        self.root.minsize(720, 460)
        self.root.configure(bg=COLORS["bg"])

        self.projects: list[Project] = []
        self._row_widgets: dict[str, dict] = {}  # project name -> widgets

        self._configure_styles()
        self._build_layout()
        self._center_window(width, height)
        self.refresh_projects()

    # ---- styling -------------------------------------------------------

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        elif "clam" in style.theme_names():
            style.theme_use("clam")

        style.configure("App.TFrame", background=COLORS["bg"])
        style.configure("Surface.TFrame", background=COLORS["surface"])
        style.configure("SurfaceAlt.TFrame", background=COLORS["surface_alt"])

        style.configure(
            "App.TLabel", background=COLORS["bg"],
            foreground=COLORS["text"], font=FONTS["body"],
        )
        style.configure(
            "Surface.TLabel", background=COLORS["surface"],
            foreground=COLORS["text"], font=FONTS["body"],
        )
        style.configure(
            "SurfaceAlt.TLabel", background=COLORS["surface_alt"],
            foreground=COLORS["text"], font=FONTS["body"],
        )
        style.configure(
            "Title.TLabel", background=COLORS["bg"],
            foreground=COLORS["text"], font=FONTS["title"],
        )
        style.configure(
            "Heading.TLabel", background=COLORS["surface"],
            foreground=COLORS["text"], font=FONTS["heading"],
        )
        style.configure(
            "HeadingAlt.TLabel", background=COLORS["surface_alt"],
            foreground=COLORS["text"], font=FONTS["heading"],
        )
        style.configure(
            "Dim.TLabel", background=COLORS["surface"],
            foreground=COLORS["text_dim"], font=FONTS["small"],
        )
        style.configure(
            "DimAlt.TLabel", background=COLORS["surface_alt"],
            foreground=COLORS["text_dim"], font=FONTS["small"],
        )

        style.configure(
            "Primary.TButton", background=COLORS["primary"],
            foreground="#1e1e2e", font=FONTS["heading"],
            padding=(18, 10), borderwidth=0,
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#b4befe"), ("disabled", COLORS["border"])],
        )
        style.configure(
            "Ghost.TButton", background=COLORS["surface_alt"],
            foreground=COLORS["text"], font=FONTS["body"],
            padding=(10, 6), borderwidth=0,
        )
        style.map("Ghost.TButton", background=[("active", COLORS["border"])])
        style.configure(
            "Sidebar.TButton", background=COLORS["surface"],
            foreground=COLORS["text"], font=FONTS["body"],
            padding=(14, 10), borderwidth=0, anchor="w",
        )
        style.map(
            "Sidebar.TButton",
            background=[("active", COLORS["surface_alt"])],
        )
        style.configure(
            "SidebarSelected.TButton", background=COLORS["primary"],
            foreground="#1e1e2e", font=FONTS["heading"],
            padding=(14, 10), borderwidth=0, anchor="w",
        )
        style.map(
            "SidebarSelected.TButton",
            background=[("active", "#b4befe")],
        )

        style.configure(
            "App.Horizontal.TProgressbar",
            background=COLORS["primary"],
            troughcolor=COLORS["surface_alt"],
            bordercolor=COLORS["border"],
            lightcolor=COLORS["primary"],
            darkcolor=COLORS["primary"],
            thickness=10,
        )

        style.configure(
            "App.TCheckbutton",
            background=COLORS["bg"],
            foreground=COLORS["text"],
            font=FONTS["body"],
        )
        style.map(
            "App.TCheckbutton",
            background=[("active", COLORS["bg"])],
            foreground=[("disabled", COLORS["text_dim"])],
        )
        style.configure(
            "Surface.TCheckbutton",
            background=COLORS["surface"],
            foreground=COLORS["text"],
            font=FONTS["body"],
        )
        style.map(
            "Surface.TCheckbutton",
            background=[("active", COLORS["surface"])],
            foreground=[("disabled", COLORS["text_dim"])],
        )

    # ---- layout --------------------------------------------------------

    def _build_layout(self) -> None:
        outer = ttk.Frame(self.root, style="App.TFrame", padding=20)
        outer.pack(fill="both", expand=True)

        # Header
        header = ttk.Frame(outer, style="App.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="Tracker", style="Title.TLabel").pack(side="left")
        self.subtitle = ttk.Label(
            header, text="Scanning Web Project…", style="App.TLabel",
            foreground=COLORS["text_dim"],
        )
        self.subtitle.pack(side="left", padx=(12, 0))

        ttk.Button(
            header, text="Refresh", style="Primary.TButton",
            command=self.refresh_projects,
        ).pack(side="right")

        # Body
        body = ttk.Frame(outer, style="App.TFrame")
        body.pack(fill="both", expand=True, pady=(18, 0))

        # Sidebar
        sidebar = ttk.Frame(body, style="Surface.TFrame", padding=14)
        sidebar.pack(side="left", fill="y")
        ttk.Label(sidebar, text="Projects", style="Heading.TLabel").pack(anchor="w")
        ttk.Separator(sidebar).pack(fill="x", pady=8)

        sidebar_scroll_frame = ttk.Frame(sidebar, style="Surface.TFrame")
        sidebar_scroll_frame.pack(fill="both", expand=True)

        self.sidebar_canvas = tk.Canvas(
            sidebar_scroll_frame,
            bg=COLORS["surface"], highlightthickness=0, bd=0, width=240,
        )
        self.sidebar_scrollbar = ttk.Scrollbar(
            sidebar_scroll_frame, orient="vertical",
            command=self.sidebar_canvas.yview,
        )
        self.sidebar_canvas.configure(yscrollcommand=self.sidebar_scrollbar.set)
        self.sidebar_scrollbar.pack(side="right", fill="y")
        self.sidebar_canvas.pack(side="left", fill="both", expand=True)

        self.sidebar_inner = ttk.Frame(self.sidebar_canvas, style="Surface.TFrame")
        self.sidebar_window_id = self.sidebar_canvas.create_window(
            (0, 0), window=self.sidebar_inner, anchor="nw",
        )
        self.sidebar_inner.bind(
            "<Configure>",
            lambda *_: self.sidebar_canvas.configure(
                scrollregion=self.sidebar_canvas.bbox("all"),
            ),
        )
        self.sidebar_canvas.bind(
            "<Configure>",
            lambda event: self.sidebar_canvas.itemconfigure(
                self.sidebar_window_id, width=event.width,
            ),
        )
        self.sidebar_canvas.bind_all(
            "<MouseWheel>",
            lambda e: self.sidebar_canvas.yview_scroll(
                int(-1 * (e.delta / 120)), "units",
            ),
        )

        # Main detail area — wrapped in a scrollable canvas so long notes
        # or many signals don't push content off-screen.
        detail_holder = ttk.Frame(body, style="Surface.TFrame")
        detail_holder.pack(side="left", fill="both", expand=True, padx=(16, 0))

        self._detail_canvas = tk.Canvas(
            detail_holder, bg=COLORS["surface"],
            highlightthickness=0, bd=0,
        )
        self._detail_scroll = ttk.Scrollbar(
            detail_holder, orient="vertical",
            command=self._detail_canvas.yview,
        )
        self._detail_canvas.configure(yscrollcommand=self._detail_scroll.set)
        self._detail_scroll.pack(side="right", fill="y")
        self._detail_canvas.pack(side="left", fill="both", expand=True)

        main = ttk.Frame(self._detail_canvas, style="Surface.TFrame", padding=20)
        self._detail_window_id = self._detail_canvas.create_window(
            (0, 0), window=main, anchor="nw",
        )
        main.bind(
            "<Configure>",
            lambda *_: self._detail_canvas.configure(
                scrollregion=self._detail_canvas.bbox("all"),
            ),
        )
        self._detail_canvas.bind(
            "<Configure>",
            lambda e: self._detail_canvas.itemconfigure(
                self._detail_window_id, width=e.width,
            ),
        )
        # Mouse-wheel scrolling, but only while the pointer is over the
        # detail panel — otherwise the sidebar steals the wheel events.
        self._detail_canvas.bind(
            "<Enter>",
            lambda *_: self._detail_canvas.bind_all(
                "<MouseWheel>",
                lambda ev: self._detail_canvas.yview_scroll(
                    int(-1 * (ev.delta / 120)), "units",
                ),
            ),
        )
        self._detail_canvas.bind(
            "<Leave>",
            lambda *_: self._detail_canvas.unbind_all("<MouseWheel>"),
        )

        self.detail_title = ttk.Label(
            main, text="Select a project", style="Heading.TLabel",
        )
        self.detail_title.pack(anchor="w")

        self.edit_btn = ttk.Button(
            main, text="Edit", style="Ghost.TButton",
            command=self._open_edit_dialog, state="disabled",
        )
        self.edit_btn.pack(anchor="e", pady=(0, 8))

        self.detail_path = ttk.Label(
            main, text="", style="Dim.TLabel", font=FONTS["mono"],
        )
        self.detail_path.pack(anchor="w", pady=(2, 12))

        # Completion block
        self.pct_label = ttk.Label(
            main, text="—", style="Heading.TLabel",
        )
        self.pct_label.pack(anchor="w")
        self.progress = ttk.Progressbar(
            main, style="App.Horizontal.TProgressbar",
            orient="horizontal", mode="determinate", maximum=100,
        )
        self.progress.pack(fill="x", pady=(6, 14))

        self.stats_label = ttk.Label(
            main, text="", style="Surface.TLabel",
            foreground=COLORS["text_dim"],
        )
        self.stats_label.pack(anchor="w")

        # Notes block
        ttk.Label(main, text="Notes", style="Heading.TLabel").pack(
            anchor="w", pady=(18, 4),
        )
        self.notes_text = tk.Text(
            main, height=8, wrap="word",
            bg=COLORS["surface_alt"], fg=COLORS["text"],
            insertbackground=COLORS["text"],
            relief="flat", bd=0, padx=10, pady=10,
            font=FONTS["body"], state="disabled",
        )
        self.notes_text.pack(fill="x", pady=(0, 12))

        # Signals
        ttk.Label(main, text="Detected signals", style="Heading.TLabel").pack(
            anchor="w",
        )
        self.signals_label = ttk.Label(
            main, text="", style="Surface.TLabel",
            foreground=COLORS["text_dim"], wraplength=520, justify="left",
        )
        self.signals_label.pack(anchor="w", pady=(4, 0))

        # Status bar
        self.status = tk.StringVar(value="Ready.")
        status_bar = ttk.Frame(outer, style="App.TFrame")
        status_bar.pack(fill="x", pady=(18, 0))
        ttk.Separator(status_bar).pack(fill="x", pady=(0, 8))
        ttk.Label(
            status_bar, textvariable=self.status, style="App.TLabel",
            foreground=COLORS["text_dim"],
        ).pack(side="left")

    # ---- project list --------------------------------------------------

    def refresh_projects(self) -> None:
        # Clear sidebar widgets
        for child in self.sidebar_inner.winfo_children():
            child.destroy()
        self._row_widgets.clear()

        scanned = scan_projects(self.PROJECTS_ROOT)
        self.projects = overrides.apply_overrides(scanned)
        self.subtitle.configure(
            text=f"{len(self.projects)} projects found in Web Project",
        )

        if not self.projects:
            ttk.Label(
                self.sidebar_inner,
                text="No projects found.",
                style="Dim.TLabel",
            ).pack(padx=4, pady=4)
            self.status.set(f"Root not found: {self.PROJECTS_ROOT}")
            self._clear_detail()
            return

        for project in self.projects:
            self._add_sidebar_row(project)

        # Auto-select the first project so the panel isn't empty.
        self._select_project(self.projects[0].name)
        self.status.set("Refreshed.")

    def _add_sidebar_row(self, project: Project) -> None:
        btn = ttk.Button(
            self.sidebar_inner,
            text=f"  {project.name}",
            style="Sidebar.TButton",
            command=lambda n=project.name: self._select_project(n),
        )
        btn.pack(fill="x", pady=2)
        self._row_widgets[project.name] = {"button": btn}

    def _select_project(self, name: str) -> None:
        # Reset previous selection
        for n, widgets in self._row_widgets.items():
            widgets["button"].configure(
                style="SidebarSelected.TButton" if n == name else "Sidebar.TButton",
            )

        project = next((p for p in self.projects if p.name == name), None)
        if not project:
            return

        pct = project.completion
        color = _completion_color(pct)

        self.detail_title.configure(text=project.name)
        self.detail_path.configure(text=str(project.path))
        self.pct_label.configure(text=f"{pct:.1f}%   ({project.status_label})")
        try:
            self.pct_label.configure(foreground=color)
        except tk.TclError:
            pass
        self.progress["value"] = pct

        stats_parts = []
        if project.planned_tasks:
            stats_parts.append(
                f"Tasks: {project.completed_tasks} / {project.planned_tasks} checked"
            )
        else:
            stats_parts.append("Tasks: no planning doc with checkboxes")
        stats_parts.append(f"Signals: {len(project.signals)}")
        self.stats_label.configure(text="  •  ".join(stats_parts))

        self._set_notes(project)
        self._set_signals(project)
        self.edit_btn.configure(state="normal")
        self.status.set(f"Showing {project.name} — {pct:.1f}%")

    def _open_edit_dialog(self) -> None:
        # Find the currently selected project.
        project = None
        for n, widgets in self._row_widgets.items():
            if widgets["button"]["style"] == "SidebarSelected.TButton":
                project = next((p for p in self.projects if p.name == n), None)
                break
        if not project:
            return

        EditDialog(self.root, project, self._on_edit_saved)

    def _on_edit_saved(self, name: str) -> None:
        # Re-scan with overrides applied and re-select.
        self.refresh_projects()
        self._select_project(name)
        self.status.set(f"Saved edit for {name}")

    def _clear_detail(self) -> None:
        self.detail_title.configure(text="Select a project")
        self.detail_path.configure(text="")
        self.pct_label.configure(text="—")
        self.progress["value"] = 0
        self.stats_label.configure(text="")
        self._set_notes_text("")
        self.signals_label.configure(text="")

    def _set_notes(self, project: Project) -> None:
        lines = [f"# {project.name}", ""]
        if project.notes:
            lines.extend(f"• {n}" for n in project.notes)
        else:
            lines.append("• No planning documents found.")
        self._set_notes_text("\n".join(lines))

    def _set_notes_text(self, text: str) -> None:
        self.notes_text.configure(state="normal")
        self.notes_text.delete("1.0", "end")
        self.notes_text.insert("1.0", text)
        self.notes_text.configure(state="disabled")

    def _set_signals(self, project: Project) -> None:
        if not project.signals:
            self.signals_label.configure(text="No implementation signals detected.")
            return
        text = "  •  ".join(project.signals)
        self.signals_label.configure(text=text)

    # ---- helpers -------------------------------------------------------

    def _center_window(self, width: int, height: int) -> None:
        self.root.update_idletasks()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def run(self) -> None:
        self.root.mainloop()


# ---- edit dialog ------------------------------------------------------


class EditDialog:
    """Modal dialog for editing a project's completion / signals / notes.

    On Save, the values are passed to ``overrides.set_override`` and the
    callback is invoked with the project name so the main window can
    re-scan + re-select.
    """

    def __init__(
        self,
        parent: tk.Misc,
        project: Project,
        on_saved: callable,
    ):
        self.project = project
        self.on_saved = on_saved
        self._checkbox_vars: dict[str, tk.BooleanVar] = {}

        self.win = tk.Toplevel(parent)
        self.win.title(f"Edit — {project.name}")
        self.win.configure(bg=COLORS["bg"])
        self.win.transient(parent)
        self.win.grab_set()
        # Allow resize so the user can grow it when there are many signals.
        self.win.minsize(420, 480)
        self.win.resizable(True, True)

        # Center over parent; cap height to ~80% of screen so it never
        # spills off the monitor.
        self.win.update_idletasks()
        w, h = 520, 620
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        screen_h = self.win.winfo_screenheight()
        max_h = max(520, int(screen_h * 0.85))
        h = min(h, max_h)
        x = px + (pw - w) // 2
        y = max(20, py + (ph - h) // 2)
        self.win.geometry(f"{w}x{h}+{x}+{y}")

        # Outer holds: scrollable body (top) + pinned button row (bottom).
        outer = ttk.Frame(self.win, style="App.TFrame")
        outer.pack(fill="both", expand=True)

        body_holder = ttk.Frame(outer, style="App.TFrame")
        body_holder.pack(fill="both", expand=True, padx=20, pady=(20, 0))

        self._body_canvas = tk.Canvas(
            body_holder, bg=COLORS["bg"], highlightthickness=0, bd=0,
        )
        self._body_scroll = ttk.Scrollbar(
            body_holder, orient="vertical",
            command=self._body_canvas.yview,
        )
        self._body_canvas.configure(yscrollcommand=self._body_scroll.set)
        self._body_scroll.pack(side="right", fill="y")
        self._body_canvas.pack(side="left", fill="both", expand=True)

        self._body_inner = ttk.Frame(self._body_canvas, style="App.TFrame")
        self._body_window_id = self._body_canvas.create_window(
            (0, 0), window=self._body_inner, anchor="nw",
        )
        self._body_inner.bind(
            "<Configure>",
            lambda *_: self._body_canvas.configure(
                scrollregion=self._body_canvas.bbox("all"),
            ),
        )
        self._body_canvas.bind(
            "<Configure>",
            lambda e: self._body_canvas.itemconfigure(
                self._body_window_id, width=e.width,
            ),
        )
        self._body_canvas.bind_all(
            "<MouseWheel>",
            lambda e: self._body_canvas.yview_scroll(
                int(-1 * (e.delta / 120)), "units",
            ),
        )
        # Make sure only the dialog scrolls when the mouse is over it —
        # release the global binding when the dialog is gone.
        self.win.bind(
            "<Destroy>",
            lambda *_: self._body_canvas.unbind_all("<MouseWheel>"),
            add="+",
        )

        body = self._body_inner  # all controls go here

        ttk.Label(body, text=project.name, style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            body, text=str(project.path), style="App.TLabel",
            foreground=COLORS["text_dim"], font=FONTS["mono"],
        ).pack(anchor="w", pady=(2, 16))

        # Completion override
        ttk.Label(body, text="Completion (%)", style="Heading.TLabel").pack(
            anchor="w",
        )
        pct_row = ttk.Frame(body, style="App.TFrame")
        pct_row.pack(fill="x", pady=(4, 4))
        current = project.completion
        self.pct_var = tk.StringVar(
            value="" if project.completion_override is None else f"{current:.1f}",
        )
        self.pct_entry = ttk.Entry(
            pct_row, textvariable=self.pct_var, width=10,
        )
        self.pct_entry.pack(side="left")
        ttk.Label(
            pct_row,
            text=f"  (scanned: {current:.1f}% — leave blank to use scanned value)",
            style="App.TLabel", foreground=COLORS["text_dim"],
        ).pack(side="left")
        self.auto_status = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            pct_row, text="Auto", variable=self.auto_status,
            style="App.TCheckbutton",
            command=self._toggle_auto_status,
        ).pack(side="right")

        # Status label
        ttk.Label(body, text="Status label", style="Heading.TLabel").pack(
            anchor="w", pady=(12, 0),
        )
        self.status_var = tk.StringVar(value=project.status_label)
        self.status_entry = ttk.Entry(body, textvariable=self.status_var)
        self.status_entry.pack(fill="x", pady=(4, 0))

        # Hidden signals
        ttk.Label(
            body, text="Hide signals (uncheck to hide)", style="Heading.TLabel",
        ).pack(anchor="w", pady=(16, 4))
        signals_frame = ttk.Frame(body, style="Surface.TFrame", padding=8)
        signals_frame.pack(fill="x")
        if not project.signals:
            ttk.Label(
                signals_frame, text="(no signals)", style="Surface.TLabel",
                foreground=COLORS["text_dim"],
            ).pack(anchor="w")
        else:
            # Get the *raw* signals (pre-override) so the user can re-show
            # ones they previously hid.
            raw_scanned = next(
                (p for p in scan_projects(App.PROJECTS_ROOT) if p.name == project.name),
                None,
            )
            raw_signals = raw_scanned.signals if raw_scanned else project.signals
            for s in raw_signals:
                var = tk.BooleanVar(value=s in project.signals)
                self._checkbox_vars[s] = var
                ttk.Checkbutton(
                    signals_frame, text=s, variable=var,
                    style="Surface.TCheckbutton",
                ).pack(anchor="w")

        # Notes
        ttk.Label(body, text="Notes (one per line)", style="Heading.TLabel").pack(
            anchor="w", pady=(16, 4),
        )
        existing_notes = list(project.notes)
        if project.completion_override is not None:
            existing_notes.append(f"[manual override: {current:.1f}%]")
        self.notes_text = tk.Text(
            body, height=4, wrap="word",
            bg=COLORS["surface"], fg=COLORS["text"],
            insertbackground=COLORS["text"],
            relief="flat", bd=0, padx=10, pady=8,
            font=FONTS["body"],
        )
        self.notes_text.pack(fill="x", pady=(0, 0))
        self.notes_text.insert("1.0", "\n".join(existing_notes))

        # ---- pinned button row (always visible at the bottom) ----
        button_bar = ttk.Frame(outer, style="App.TFrame")
        button_bar.pack(fill="x", side="bottom", padx=20, pady=(8, 16))

        ttk.Separator(button_bar).pack(fill="x", pady=(0, 12))

        btns = ttk.Frame(button_bar, style="App.TFrame")
        btns.pack(fill="x")

        ttk.Button(
            btns, text="Reset", style="Ghost.TButton", command=self._reset,
        ).pack(side="left")
        ttk.Button(
            btns, text="Cancel", style="Ghost.TButton", command=self.win.destroy,
        ).pack(side="right")
        # Save is the primary action — explicitly enable it so it's
        # visibly clickable (some Tk themes show disabled buttons greyed
        # out and easy to miss).
        self.save_btn = ttk.Button(
            btns, text="Save", style="Primary.TButton", command=self._save,
        )
        self.save_btn.state(["!disabled"])
        self.save_btn.pack(side="right", padx=(0, 8))

        self._toggle_auto_status()

        # Enter inside the percentage field triggers Save; Escape cancels.
        self.win.bind("<Return>", lambda *_: self._save())
        self.win.bind("<Escape>", lambda *_: self.win.destroy())

    # ---- internals -----------------------------------------------------

    def _toggle_auto_status(self) -> None:
        if self.auto_status.get():
            self.pct_var.set("")
            self.status_var.set("")
            self.pct_entry.state(["disabled"])
            self.status_entry.state(["disabled"])
        else:
            self.pct_entry.state(["!disabled"])
            self.status_entry.state(["!disabled"])

    def _parse_pct(self) -> float | None:
        raw = self.pct_var.get().strip()
        if not raw or self.auto_status.get():
            return None
        try:
            return float(raw)
        except ValueError:
            return None

    def _save(self) -> None:
        pct = self._parse_pct()
        status = self.status_var.get().strip()

        # Validate percentage
        if self.pct_var.get().strip() and pct is None:
            messagebox.showerror(
                "Invalid percentage",
                "Enter a number between 0 and 100, or leave blank.",
                parent=self.win,
            )
            return
        if pct is not None and not (0 <= pct <= 100):
            messagebox.showerror(
                "Out of range",
                "Completion must be between 0 and 100.",
                parent=self.win,
            )
            return

        # Hidden signals: a signal is hidden when its checkbox is unchecked.
        raw_signals = list(self._checkbox_vars.keys())
        hidden = [s for s in raw_signals if not self._checkbox_vars[s].get()]

        # Notes: free-form, one per line. Strip blank lines.
        notes_raw = self.notes_text.get("1.0", "end").splitlines()
        notes = [n.strip() for n in notes_raw if n.strip()]

        override: dict = {}
        if pct is not None:
            override["completion"] = pct
        if status:
            override["status_label"] = status
        if hidden:
            override["hidden_signals"] = hidden
        if notes:
            override["notes"] = notes

        overrides.set_override(self.project.name, override)
        self.on_saved(self.project.name)
        self.win.destroy()

    def _reset(self) -> None:
        if not tk.messagebox.askyesno(
            "Reset override",
            f"Discard all manual edits for '{self.project.name}'?",
            parent=self.win,
        ):
            return
        overrides.clear_override(self.project.name)
        self.on_saved(self.project.name)
        self.win.destroy()


if __name__ == "__main__":
    App().run()
