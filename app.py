import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from typing import Optional

import database as db
from models import (Material, Tool, CuttingProfile, LaserMaterial, LaserProfile,
                    JTECH_LASERS, LASER_OPERATIONS, LASER_THICKNESSES)
from defaults import OPERATIONS
from advisor import Advisor
from laser_defaults import get_laser_settings

# ---------------------------------------------------------------------------
# Color palette and fonts
# ---------------------------------------------------------------------------
BG       = "#1c1c1c"
PANEL    = "#242424"
CARD     = "#2d2d2d"
ACCENT   = "#4a7fa5"
ACCENT2  = "#7aaabf"
LASER_A  = "#b07030"
LASER_A2 = "#c89060"
TEXT     = "#e0e0e0"
SUBTEXT  = "#767676"
SUCCESS  = "#4a7a4a"
WARN     = "#907828"
ERR      = "#8a3232"
ENTRY_BG = "#161616"
BORDER   = "#3a3a3a"
SEL_ROW  = "#2a4a62"
ROW_ODD  = "#222222"
ROW_EVEN = "#1e1e1e"

FH1    = ("Segoe UI", 14, "bold")
FH2    = ("Segoe UI", 11, "bold")
FBODY  = ("Segoe UI", 10)
FMONO  = ("Consolas", 10)
FSMALL = ("Segoe UI", 9)
FLBL   = ("Segoe UI", 10, "bold")
FCAPS  = ("Segoe UI", 8)


def _style(root: tk.Tk):
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT,
                 fieldbackground=ENTRY_BG, troughcolor=PANEL,
                 selectbackground=ACCENT, selectforeground=TEXT, font=FBODY)
    s.configure("TFrame",    background=BG)
    s.configure("TLabel",    background=BG, foreground=TEXT, font=FBODY)
    s.configure("TEntry",    fieldbackground=ENTRY_BG, foreground=TEXT,
                insertcolor=TEXT, bordercolor=BORDER, relief="flat")
    s.configure("TCombobox", fieldbackground=ENTRY_BG, foreground=TEXT,
                selectbackground=ACCENT, arrowcolor=SUBTEXT)
    s.map("TCombobox",
          fieldbackground=[("readonly", ENTRY_BG)],
          foreground=[("readonly", TEXT)],
          selectbackground=[("readonly", ACCENT)])
    s.configure("TNotebook",     background=PANEL, borderwidth=0)
    s.configure("TNotebook.Tab", background=PANEL, foreground=SUBTEXT,
                padding=[14, 7], font=FBODY)
    s.map("TNotebook.Tab",
          background=[("selected", CARD)],
          foreground=[("selected", ACCENT2)])
    s.configure("Laser.TNotebook.Tab", background=PANEL, foreground=SUBTEXT,
                padding=[14, 7], font=FBODY)
    s.map("Laser.TNotebook.Tab",
          background=[("selected", CARD)],
          foreground=[("selected", LASER_A2)])
    s.configure("Treeview", background=ROW_ODD, foreground=TEXT,
                fieldbackground=ROW_ODD, rowheight=26, borderwidth=0, font=FBODY)
    s.configure("Treeview.Heading", background=CARD, foreground=ACCENT2,
                font=FLBL, relief="flat")
    s.map("Treeview",
          background=[("selected", SEL_ROW)],
          foreground=[("selected", TEXT)])
    s.configure("TScrollbar", background=PANEL, troughcolor=BG,
                arrowcolor=SUBTEXT, borderwidth=0)
    s.configure("TSeparator", background=BORDER)

    for name, bg, fg, hov in [
        ("Accent",    ACCENT,  "#ffffff", "#3a6a8a"),
        ("Laser",     LASER_A, "#ffffff", "#905a20"),
        ("Secondary", CARD,    TEXT,      BORDER),
        ("Danger",    ERR,     "#ffffff", "#6a2222"),
        ("Good",      SUCCESS, "#ffffff", "#3a5a3a"),
        ("Warn",      WARN,    "#ffffff", "#705a18"),
        ("Poor",      ERR,     "#ffffff", "#6a2222"),
    ]:
        s.configure(f"{name}.TButton", background=bg, foreground=fg,
                    font=FLBL, relief="flat", borderwidth=0, padding=[10, 6])
        s.map(f"{name}.TButton",
              background=[("active", hov), ("pressed", hov)])


def _lbl(p, t, **kw):  return ttk.Label(p, text=t, **kw)
def _sep(p):           return ttk.Separator(p, orient="horizontal")
def _btn(p, t, c, st="Accent.TButton"): return ttk.Button(p, text=t, command=c, style=st)


# ---------------------------------------------------------------------------
# Thin color bar used to distinguish CNC vs Laser mode at a glance
# ---------------------------------------------------------------------------
def _mode_bar(parent, color: str) -> tk.Frame:
    bar = tk.Frame(parent, bg=color, height=3)
    bar.pack(fill="x", side="top")
    return bar


# ===========================================================================
# CNC TABS
# ===========================================================================

class CNCAdvisorTab(tk.Frame):
    def __init__(self, parent, advisor: Advisor):
        super().__init__(parent, bg=BG)
        self.advisor = advisor
        self._materials: list[Material] = []
        self._tools: list[Tool] = []
        self._operations = OPERATIONS
        self._result: Optional[CuttingProfile] = None
        self._build()
        self.refresh()

    def _build(self):
        _mode_bar(self, ACCENT)

        # ── Left input panel ────────────────────────────────────────
        left = tk.Frame(self, bg=BG, padx=20, pady=16)
        left.pack(side="left", fill="y")

        _lbl(left, "CNC FEED & SPEED ADVISOR",
             font=FH1, foreground=ACCENT2).pack(anchor="w", pady=(0, 2))
        _lbl(left, "Select material, tool, and operation, then generate.",
             foreground=SUBTEXT, font=FSMALL).pack(anchor="w", pady=(0, 12))

        def combo_row(label, varattr, cbattr, w=36):
            _lbl(left, label, font=FLBL).pack(anchor="w")
            var = tk.StringVar(); setattr(self, varattr, var)
            cb = ttk.Combobox(left, textvariable=var, state="readonly", width=w)
            setattr(self, cbattr, cb)
            cb.pack(anchor="w", pady=(2, 10))
            return cb

        combo_row("Material",     "_mat_var",  "_mat_cb").bind(
            "<<ComboboxSelected>>", lambda _: self._on_mat())
        combo_row("Cutting Tool", "_tool_var", "_tool_cb")
        combo_row("Operation",    "_op_var",   "_op_cb")

        self._op_cb["values"] = [op.name for op in self._operations]
        self._op_cb.current(0)

        self._cons = tk.BooleanVar(value=False)
        tk.Checkbutton(left, text="  Conservative / First-Run Mode",
                       variable=self._cons, bg=BG, fg=TEXT,
                       selectcolor=CARD, activebackground=BG,
                       font=FBODY).pack(anchor="w", pady=(0, 14))

        _btn(left, "Generate Recommendation", self._generate).pack(
            anchor="w", ipady=4)

        _sep(left).pack(fill="x", pady=12)

        # Material info card
        self._mat_card = tk.Frame(left, bg=CARD, padx=12, pady=10)
        self._mat_info = _lbl(self._mat_card, "", foreground=SUBTEXT,
                               wraplength=280, justify="left", font=FSMALL,
                               background=CARD)
        self._mat_info.pack()

        # Save / rate (hidden until result generated)
        self._save_frame = tk.Frame(left, bg=BG)
        _lbl(self._save_frame, "RATE & SAVE THIS RUN",
             font=FLBL, foreground=ACCENT2).pack(anchor="w")
        _lbl(self._save_frame,
             "Ratings are stored locally. The next time you generate\n"
             "settings for this same combination, past rated runs\n"
             "appear as reference hints in the results panel.",
             foreground=SUBTEXT, font=FSMALL, justify="left",
             wraplength=290).pack(anchor="w", pady=(3, 8))
        br = tk.Frame(self._save_frame, bg=BG); br.pack(anchor="w", pady=(0, 2))
        for rating, label, sty in [
            ("good",       "Good",        "Good.TButton"),
            ("acceptable", "Acceptable",  "Warn.TButton"),
            ("poor",       "Poor",        "Poor.TButton"),
        ]:
            _btn(br, label, lambda r=rating: self._save_rated(r), sty).pack(
                side="left", padx=(0, 6))
        _lbl(self._save_frame, "Notes:", foreground=SUBTEXT, font=FSMALL).pack(
            anchor="w", pady=(10, 2))
        self._notes = tk.Text(self._save_frame, height=3, width=38,
                              bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT,
                              relief="flat", font=FBODY)
        self._notes.pack(anchor="w")

        # ── Right results panel ──────────────────────────────────────
        right = tk.Frame(self, bg=PANEL, padx=22, pady=18)
        right.pack(side="right", fill="both", expand=True)
        _lbl(right, "RECOMMENDED PARAMETERS", font=FH2,
             background=PANEL, foreground=ACCENT2).pack(anchor="w", pady=(0, 12))

        self._rframe = tk.Frame(right, bg=PANEL)
        self._rframe.pack(fill="both", expand=True)
        self._show_placeholder()

    def _show_placeholder(self):
        for w in self._rframe.winfo_children(): w.destroy()
        _lbl(self._rframe,
             "Select material, tool, and operation\nthen press Generate.",
             foreground=SUBTEXT, background=PANEL,
             font=("Segoe UI", 12), justify="center").pack(expand=True, pady=60)

    def refresh(self):
        prev_mat  = self._mat_var.get()
        prev_tool = self._tool_var.get()

        self._materials = db.get_all_materials()
        self._tools     = db.get_all_tools()
        mat_names  = [m.name for m in self._materials]
        tool_names = [t.display_name for t in self._tools]
        self._mat_cb["values"]  = mat_names
        self._tool_cb["values"] = tool_names

        if prev_mat in mat_names:
            self._mat_cb.current(mat_names.index(prev_mat))
        elif self._materials:
            self._mat_cb.current(0)
        self._on_mat()

        if prev_tool in tool_names:
            self._tool_cb.current(tool_names.index(prev_tool))
        elif self._tools:
            self._tool_cb.current(0)

    def _on_mat(self):
        i = self._mat_cb.current()
        if i < 0 or i >= len(self._materials): return
        m = self._materials[i]
        self._mat_info.configure(
            text=f"Category: {m.category.title()}   Hardness: {m.hardness}/10\n"
                 f"SFM: {m.sfm_min:.0f} - {m.sfm_max:.0f}   Chip load x{m.chipload_factor:.2f}\n"
                 + (m.notes if m.notes else ""))
        self._mat_card.pack(anchor="w", fill="x", pady=(0, 4))

    def _generate(self):
        mi, ti, oi = (self._mat_cb.current(), self._tool_cb.current(),
                      self._op_cb.current())
        if any(x < 0 for x in (mi, ti, oi)):
            messagebox.showwarning("Incomplete Selection",
                                   "Please select a material, tool, and operation.")
            return
        mat, tool, op = self._materials[mi], self._tools[ti], self._operations[oi]
        try:
            res = self.advisor.recommend(mat, tool, op, mat.id, tool.id,
                                         self._cons.get())
        except Exception as e:
            messagebox.showerror("Advisor Error", str(e)); return

        self._result = res.profile
        self._build_result(res)
        self._save_frame.pack(anchor="w", fill="x", pady=(8, 0))
        self._notes.delete("1.0", "end")

    def _build_result(self, res):
        for w in self._rframe.winfo_children(): w.destroy()
        p = res.profile

        # Four parameter cards
        params = [
            ("Spindle Speed", f"{p.spindle_speed:,.0f}", "RPM",  ACCENT2),
            ("Feed Rate",     f"{p.feed_rate:.1f}",      "IPM",  "#7aaabf"),
            ("Depth of Cut",  f'{p.depth_of_cut:.4f}"',  "",     "#7a9e7a"),
            ("Stepover",      f'{p.stepover:.4f}"',       "",     "#9e9a7a"),
        ]
        g = tk.Frame(self._rframe, bg=PANEL); g.pack(fill="x", pady=(0, 10))
        for col, (lname, val, unit, clr) in enumerate(params):
            c = tk.Frame(g, bg=CARD, padx=14, pady=10)
            c.grid(row=0, column=col, padx=4, pady=2, sticky="nsew")
            g.columnconfigure(col, weight=1)
            _lbl(c, lname.upper(), background=CARD,
                 foreground=SUBTEXT, font=FCAPS).pack(anchor="w")
            _lbl(c, val, background=CARD, foreground=clr,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(2, 0))
            if unit:
                _lbl(c, unit, background=CARD,
                     foreground=SUBTEXT, font=FCAPS).pack(anchor="w")

        # Metadata row
        lo_rpm, hi_rpm = res.spindle_range()
        lo_f, hi_f     = res.feed_range()
        _lbl(self._rframe,
             f"SFM: {res.sfm_used:.0f}     Chip load: {res.chipload_used:.5f}\"     "
             f"RPM range: {lo_rpm:,} - {hi_rpm:,}     Feed range: {lo_f:.1f} - {hi_f:.1f} IPM",
             background=PANEL, foreground=SUBTEXT, font=FSMALL).pack(anchor="w")

        # History hints
        if res.history_hints:
            _sep(self._rframe).pack(fill="x", pady=7)
            _lbl(self._rframe, "PREVIOUS RATED RUNS - THIS COMBINATION",
                 background=PANEL, foreground=ACCENT2, font=FLBL).pack(anchor="w")
            for h in res.history_hints[:3]:
                rating_text = (h.rating or "unrated").upper()
                _lbl(self._rframe,
                     f"  [{rating_text}]  {h.timestamp[:10]}   {h.summary()}",
                     background=PANEL, foreground=SUBTEXT,
                     font=FSMALL).pack(anchor="w")

        if res.warnings:
            _sep(self._rframe).pack(fill="x", pady=7)
            _lbl(self._rframe, "WARNINGS", background=PANEL,
                 foreground=ERR, font=FLBL).pack(anchor="w")
            for w in res.warnings:
                _lbl(self._rframe, w, background=PANEL, foreground=WARN,
                     wraplength=450, justify="left", font=FSMALL).pack(
                    anchor="w", pady=1)

        if res.notes:
            _sep(self._rframe).pack(fill="x", pady=7)
            _lbl(self._rframe, "NOTES", background=PANEL,
                 foreground=ACCENT2, font=FLBL).pack(anchor="w")
            for n in res.notes:
                _lbl(self._rframe, n, background=PANEL, foreground=SUBTEXT,
                     wraplength=450, justify="left", font=FSMALL).pack(
                    anchor="w", pady=1)

        # G-code reference block
        _sep(self._rframe).pack(fill="x", pady=8)
        gc = tk.Frame(self._rframe, bg=ENTRY_BG, padx=12, pady=10)
        gc.pack(fill="x")
        _lbl(gc, "G-CODE REFERENCE", background=ENTRY_BG,
             foreground=SUBTEXT, font=FCAPS).pack(anchor="w", pady=(0, 4))
        _lbl(gc,
             f"S{int(p.spindle_speed)}   ; Spindle speed (RPM)\n"
             f"F{p.feed_rate:.1f}   ; Feed rate (in/min)\n"
             f"; DOC = {p.depth_of_cut:.4f}\"   Stepover = {p.stepover:.4f}\"",
             background=ENTRY_BG, foreground=ACCENT2, font=FMONO).pack(anchor="w")

    def _save_rated(self, rating: str):
        if not self._result: return
        self._result.rating    = rating
        self._result.notes     = self._notes.get("1.0", "end").strip()
        self._result.timestamp = datetime.now().isoformat(timespec="seconds")
        db.save_cut(self._result)
        messagebox.showinfo("Saved", f"Cut saved with rating: {rating.upper()}.")


class CNCHistoryTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._cuts: list[CuttingProfile] = []
        self._build(); self.refresh()

    def _build(self):
        _mode_bar(self, ACCENT)
        top = tk.Frame(self, bg=BG, padx=16, pady=10); top.pack(fill="x")
        _lbl(top, "CNC CUT HISTORY", font=FH1, foreground=ACCENT2).pack(side="left")
        br = tk.Frame(top, bg=BG); br.pack(side="right")
        _btn(br, "Refresh",      self.refresh,  "Secondary.TButton").pack(side="left", padx=3)
        _btn(br, "Rate Selected", self._rate,   "Accent.TButton").pack(side="left", padx=3)
        _btn(br, "Delete",        self._delete, "Danger.TButton").pack(side="left", padx=3)

        info = tk.Frame(self, bg=CARD, padx=14, pady=8)
        info.pack(fill="x", padx=16, pady=(0, 8))
        _lbl(info,
             "Ratings are stored locally and serve as run notes for your specific machine.  "
             "When you generate settings for a previously-run combination, the last 3 rated "
             "runs appear as reference hints.  Ratings do not alter the calculated parameters.  "
             "All history is saved to cnc_advisor.db and persists across restarts.",
             background=CARD, foreground=SUBTEXT,
             font=FSMALL, wraplength=820, justify="left").pack(anchor="w")

        cols   = ("ts", "material", "tool", "op", "rpm", "feed", "doc", "so", "rating")
        heads  = ("Timestamp", "Material", "Tool", "Operation",
                  "RPM", "IPM", "DOC\"", "SO\"", "Rating")
        widths = [130, 150, 155, 185, 75, 75, 65, 65, 85]

        f = tk.Frame(self, bg=BG, padx=16); f.pack(fill="both", expand=True)
        vs = ttk.Scrollbar(f, orient="vertical")
        hs = ttk.Scrollbar(f, orient="horizontal")
        self._tree = ttk.Treeview(f, columns=cols, show="headings",
                                   yscrollcommand=vs.set, xscrollcommand=hs.set,
                                   selectmode="browse")
        vs.configure(command=self._tree.yview)
        hs.configure(command=self._tree.xview)
        for col, head, w in zip(cols, heads, widths):
            self._tree.heading(col, text=head, command=lambda c=col: self._sort(c))
            self._tree.column(col, width=w, minwidth=40)
        self._tree.tag_configure("good",       background="#1e2e1e")
        self._tree.tag_configure("acceptable", background="#2a2410")
        self._tree.tag_configure("poor",       background="#2a1818")
        self._tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        f.rowconfigure(0, weight=1); f.columnconfigure(0, weight=1)
        self._sort_col = "ts"; self._sort_asc = False

    def refresh(self):
        self._cuts = db.get_all_cuts()
        self._render()

    def _render(self):
        self._tree.delete(*self._tree.get_children())
        for c in self._cuts:
            tag = c.rating or "none"
            self._tree.insert("", "end", iid=str(c.id), tags=(tag,), values=(
                c.timestamp, c.material_name, c.tool_name, c.operation_type,
                f"{c.spindle_speed:,.0f}", f"{c.feed_rate:.1f}",
                f"{c.depth_of_cut:.4f}", f"{c.stepover:.4f}",
                (c.rating or "None").upper()))

    def _sort(self, col):
        amap = {"ts": "timestamp", "material": "material_name",
                "tool": "tool_name", "op": "operation_type",
                "rpm": "spindle_speed", "feed": "feed_rate",
                "doc": "depth_of_cut", "so": "stepover", "rating": "rating"}
        if self._sort_col == col: self._sort_asc = not self._sort_asc
        else: self._sort_col = col; self._sort_asc = True
        self._cuts.sort(key=lambda x: getattr(x, amap.get(col, col)) or "",
                        reverse=not self._sort_asc)
        self._render()

    def _selected(self):
        sel = self._tree.selection()
        if not sel: return None
        return next((c for c in self._cuts if c.id == int(sel[0])), None)

    def _rate(self):
        cut = self._selected()
        if not cut:
            messagebox.showinfo("No Selection", "Select a cut to rate."); return
        dlg = RatingDialog(self)
        if dlg.result:
            db.update_cut_rating(cut.id, dlg.result[0], dlg.result[1])
            self.refresh()

    def _delete(self):
        cut = self._selected()
        if not cut:
            messagebox.showinfo("No Selection", "Select a cut to delete."); return
        if messagebox.askyesno("Confirm Delete",
                               f"Delete cut record from {cut.timestamp}?"):
            db.delete_cut(cut.id); self.refresh()


class MaterialsTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._materials: list[Material] = []
        self._build(); self.refresh()

    def _build(self):
        _mode_bar(self, ACCENT)
        top = tk.Frame(self, bg=BG, padx=16, pady=10); top.pack(fill="x")
        _lbl(top, "CNC MATERIAL LIBRARY", font=FH1, foreground=ACCENT2).pack(side="left")
        br = tk.Frame(top, bg=BG); br.pack(side="right")
        _btn(br, "Add",    self._add,    "Accent.TButton").pack(side="left", padx=3)
        _btn(br, "Edit",   self._edit,   "Secondary.TButton").pack(side="left", padx=3)
        _btn(br, "Delete", self._delete, "Danger.TButton").pack(side="left", padx=3)

        info = tk.Frame(self, bg=CARD, padx=14, pady=8)
        info.pack(fill="x", padx=16, pady=(0, 8))
        _lbl(info,
             "All changes are saved immediately to cnc_advisor.db and persist across restarts.  "
             "Default entries are seeded once and are never overwritten - edits are permanent.  "
             "Materials referenced by saved cuts cannot be deleted.",
             background=CARD, foreground=SUBTEXT,
             font=FSMALL, wraplength=820, justify="left").pack(anchor="w")

        cols   = ("name", "category", "hardness", "sfm", "cl", "notes")
        heads  = ("Name", "Category", "Hardness", "SFM Range", "Chip Factor", "Notes")
        widths = [180, 90, 75, 110, 80, 300]
        f = tk.Frame(self, bg=BG, padx=16); f.pack(fill="both", expand=True)
        vs = ttk.Scrollbar(f, orient="vertical")
        self._tree = ttk.Treeview(f, columns=cols, show="headings",
                                   yscrollcommand=vs.set, selectmode="browse")
        vs.configure(command=self._tree.yview)
        for col, head, w in zip(cols, heads, widths):
            self._tree.heading(col, text=head)
            self._tree.column(col, width=w, minwidth=40)
        self._tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        f.rowconfigure(0, weight=1); f.columnconfigure(0, weight=1)

    def refresh(self):
        self._materials = db.get_all_materials()
        self._tree.delete(*self._tree.get_children())
        for m in self._materials:
            self._tree.insert("", "end", iid=str(m.id), values=(
                m.name, m.category.title(), f"{m.hardness:.1f}/10",
                f"{m.sfm_min:.0f} - {m.sfm_max:.0f}",
                f"{m.chipload_factor:.2f}x", m.notes))

    def _sel(self):
        s = self._tree.selection()
        if not s: return None
        return next((m for m in self._materials if m.id == int(s[0])), None)

    def _add(self):   MaterialDialog(self, None, self.refresh)
    def _edit(self):
        m = self._sel()
        if not m: messagebox.showinfo("No Selection", "Select a material to edit."); return
        MaterialDialog(self, m, self.refresh)
    def _delete(self):
        m = self._sel()
        if not m: messagebox.showinfo("No Selection", "Select a material to delete."); return
        if not db.delete_material(m.id):
            messagebox.showwarning("Cannot Delete",
                                   "This material is referenced by saved cuts.")
        else: self.refresh()


class ToolsTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._tools: list[Tool] = []
        self._build(); self.refresh()

    def _build(self):
        _mode_bar(self, ACCENT)
        top = tk.Frame(self, bg=BG, padx=16, pady=10); top.pack(fill="x")
        _lbl(top, "CNC TOOL LIBRARY", font=FH1, foreground=ACCENT2).pack(side="left")
        br = tk.Frame(top, bg=BG); br.pack(side="right")
        _btn(br, "Add",    self._add,    "Accent.TButton").pack(side="left", padx=3)
        _btn(br, "Edit",   self._edit,   "Secondary.TButton").pack(side="left", padx=3)
        _btn(br, "Delete", self._delete, "Danger.TButton").pack(side="left", padx=3)

        info = tk.Frame(self, bg=CARD, padx=14, pady=8)
        info.pack(fill="x", padx=16, pady=(0, 8))
        _lbl(info,
             "All changes are saved immediately to cnc_advisor.db and persist across restarts.  "
             "Tools referenced by saved cuts cannot be deleted.",
             background=CARD, foreground=SUBTEXT,
             font=FSMALL, wraplength=820, justify="left").pack(anchor="w")

        cols   = ("name", "type", "dia", "fl", "mat", "doc", "brand", "notes")
        heads  = ("Name", "Type", "Dia\"", "Fl", "Material", "Max DOC", "Brand", "Notes")
        widths = [145, 110, 70, 40, 70, 80, 100, 220]
        f = tk.Frame(self, bg=BG, padx=16); f.pack(fill="both", expand=True)
        vs = ttk.Scrollbar(f, orient="vertical")
        self._tree = ttk.Treeview(f, columns=cols, show="headings",
                                   yscrollcommand=vs.set, selectmode="browse")
        vs.configure(command=self._tree.yview)
        for col, head, w in zip(cols, heads, widths):
            self._tree.heading(col, text=head)
            self._tree.column(col, width=w, minwidth=40)
        self._tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        f.rowconfigure(0, weight=1); f.columnconfigure(0, weight=1)

    def refresh(self):
        self._tools = db.get_all_tools()
        self._tree.delete(*self._tree.get_children())
        for t in self._tools:
            self._tree.insert("", "end", iid=str(t.id), values=(
                t.name, t.tool_type.replace("_", " ").title(),
                f"{t.diameter:.4f}", t.flutes, t.material.upper(),
                f"{t.max_doc_ratio:.1f}xD",
                getattr(t, "brand", "") or "-", t.notes))


    def _sel(self):
        s = self._tree.selection()
        if not s: return None
        return next((t for t in self._tools if t.id == int(s[0])), None)

    def _add(self):   ToolDialog(self, None, self.refresh)
    def _edit(self):
        t = self._sel()
        if not t: messagebox.showinfo("No Selection", "Select a tool to edit."); return
        ToolDialog(self, t, self.refresh)
    def _delete(self):
        t = self._sel()
        if not t: messagebox.showinfo("No Selection", "Select a tool to delete."); return
        if not db.delete_tool(t.id):
            messagebox.showwarning("Cannot Delete",
                                   "This tool is referenced by saved cuts.")
        else: self.refresh()


# ===========================================================================
# LASER TABS
# ===========================================================================

class LaserAdvisorTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._laser_materials: list[LaserMaterial] = []
        self._result: Optional[LaserProfile] = None
        self._build()
        self.refresh()

    def _build(self):
        _mode_bar(self, LASER_A)

        # ── Left input panel ────────────────────────────────────────
        left = tk.Frame(self, bg=BG, padx=20, pady=16)
        left.pack(side="left", fill="y")

        _lbl(left, "J-TECH LASER ADVISOR",
             font=FH1, foreground=LASER_A2).pack(anchor="w", pady=(0, 2))
        _lbl(left, "Select laser model, material, and operation.",
             foreground=SUBTEXT, font=FSMALL).pack(anchor="w", pady=(0, 12))

        def combo(label, varname, cbname, values=None, w=38):
            _lbl(left, label, font=FLBL).pack(anchor="w")
            var = tk.StringVar(); setattr(self, varname, var)
            cb  = ttk.Combobox(left, textvariable=var, state="readonly", width=w)
            if values: cb["values"] = values
            setattr(self, cbname, cb)
            cb.pack(anchor="w", pady=(2, 10))
            return cb

        combo("Laser Model", "_laser_var", "_laser_cb", JTECH_LASERS)
        self._laser_cb.current(1)  # default = 14W

        combo("Material", "_mat_var", "_mat_cb")
        self._mat_cb.bind("<<ComboboxSelected>>", lambda _: self._on_mat())

        combo("Operation", "_op_var", "_op_cb", LASER_OPERATIONS)
        self._op_cb.current(0)
        self._op_cb.bind("<<ComboboxSelected>>", lambda _: self._on_op())

        # Thickness - only visible when Cut is selected
        self._thick_frame = tk.Frame(left, bg=BG)
        _lbl(self._thick_frame, "Material Thickness", font=FLBL).pack(anchor="w")
        self._thick_var = tk.StringVar()
        self._thick_cb = ttk.Combobox(self._thick_frame, textvariable=self._thick_var,
                                       state="readonly", width=22)
        self._thick_cb["values"] = [t[0] for t in LASER_THICKNESSES]
        self._thick_cb.current(1)
        self._thick_cb.pack(anchor="w", pady=(2, 10))

        # Air assist - machine capability flag, not a per-operation toggle
        self._air_var = tk.BooleanVar(value=True)
        self._air_chk = tk.Checkbutton(
            left, text="  Machine has air assist connected",
            variable=self._air_var, bg=BG, fg=TEXT,
            selectcolor=CARD, activebackground=BG, font=FBODY)
        self._air_chk.pack(anchor="w", pady=(0, 2))
        _lbl(left, "  Affects warnings only - used to flag when a cut requires it.",
             foreground=SUBTEXT, font=FSMALL).pack(anchor="w", pady=(0, 12))

        _btn(left, "Generate Laser Settings",
             self._generate, "Laser.TButton").pack(anchor="w", ipady=4)

        _sep(left).pack(fill="x", pady=12)

        # Material info card
        self._mat_card = tk.Frame(left, bg=CARD, padx=12, pady=10)
        self._mat_info = _lbl(self._mat_card, "", foreground=SUBTEXT,
                               wraplength=280, justify="left", font=FSMALL,
                               background=CARD)
        self._mat_info.pack()

        # Save / rate
        self._save_frame = tk.Frame(left, bg=BG)
        _lbl(self._save_frame, "RATE & SAVE THIS RUN",
             font=FLBL, foreground=LASER_A2).pack(anchor="w")
        _lbl(self._save_frame,
             "Saves to your local database. Run the same combination\n"
             "again to see past rated runs as reference hints.",
             foreground=SUBTEXT, font=FSMALL, justify="left",
             wraplength=290).pack(anchor="w", pady=(3, 8))
        br = tk.Frame(self._save_frame, bg=BG); br.pack(anchor="w", pady=(0, 2))
        for rating, label, sty in [
            ("good",       "Good",        "Good.TButton"),
            ("acceptable", "Acceptable",  "Warn.TButton"),
            ("poor",       "Poor",        "Poor.TButton"),
        ]:
            _btn(br, label, lambda r=rating: self._save_rated(r), sty).pack(
                side="left", padx=(0, 6))
        _lbl(self._save_frame, "Notes:", foreground=SUBTEXT,
             font=FSMALL).pack(anchor="w", pady=(10, 2))
        self._notes = tk.Text(self._save_frame, height=3, width=38,
                              bg=ENTRY_BG, fg=TEXT, insertbackground=TEXT,
                              relief="flat", font=FBODY)
        self._notes.pack(anchor="w")

        # ── Right results panel ──────────────────────────────────────
        right = tk.Frame(self, bg=PANEL, padx=22, pady=18)
        right.pack(side="right", fill="both", expand=True)
        _lbl(right, "LASER PARAMETERS", font=FH2,
             background=PANEL, foreground=LASER_A2).pack(anchor="w", pady=(0, 12))
        self._rframe = tk.Frame(right, bg=PANEL)
        self._rframe.pack(fill="both", expand=True)
        self._show_placeholder()

    def _show_placeholder(self):
        for w in self._rframe.winfo_children(): w.destroy()
        _lbl(self._rframe,
             "Select laser model, material, and operation,\nthen press Generate.",
             foreground=SUBTEXT, background=PANEL,
             font=("Segoe UI", 12), justify="center").pack(expand=True, pady=60)

    def _on_op(self):
        op = self._op_var.get()
        if op == "Cut":
            self._thick_frame.pack(anchor="w", fill="x", before=self._air_chk)
        else:
            self._thick_frame.pack_forget()

    def _on_mat(self):
        i = self._mat_cb.current()
        if i < 0 or i >= len(self._laser_materials): return
        m = self._laser_materials[i]
        flags = []
        if m.laser_hazard: flags.append("HAZARDOUS MATERIAL")
        if not m.can_cut:  flags.append("Engrave only")
        flag_str = "   " + "   ".join(flags) if flags else ""
        self._mat_info.configure(
            text=f"Category: {m.category.title()}{flag_str}\n"
                 + (m.notes[:160] if m.notes else ""))
        self._mat_card.pack(anchor="w", fill="x", pady=(0, 4))

    def refresh(self):
        prev_mat = self._mat_var.get()
        self._laser_materials = db.get_all_laser_materials()
        mat_names = [m.name for m in self._laser_materials]
        self._mat_cb["values"] = mat_names
        if prev_mat in mat_names:
            self._mat_cb.current(mat_names.index(prev_mat))
        elif self._laser_materials:
            self._mat_cb.current(0)
        self._on_mat()

    def _generate(self):
        li = self._laser_cb.current()
        mi = self._mat_cb.current()
        oi = self._op_cb.current()
        if any(x < 0 for x in (li, mi, oi)):
            messagebox.showwarning("Incomplete Selection",
                                   "Please select all fields."); return

        laser   = JTECH_LASERS[li]
        mat     = self._laser_materials[mi]
        op      = LASER_OPERATIONS[oi]
        has_air = self._air_var.get()

        if mat.laser_hazard:
            messagebox.showwarning(
                "Hazardous Material - Operation Blocked",
                f"'{mat.name}' is flagged as hazardous to laser.\n\n"
                f"{mat.notes}\n\nThis operation has been blocked for safety.")
            return

        if op == "Cut" and not mat.can_cut:
            messagebox.showwarning(
                "Operation Not Supported",
                f"'{mat.name}' cannot be cut with a diode laser.\n\n"
                f"{mat.notes}")
            return

        thick_in = 0.0
        if op == "Cut":
            ti = self._thick_cb.current()
            if ti < 0: ti = 1
            thick_in = LASER_THICKNESSES[ti][1]

        params = get_laser_settings(laser, mat.name, op, thick_in)
        if params is None:
            messagebox.showinfo(
                "No Settings Available",
                f"No settings are on record for:\n{mat.name}  /  {op}\n\n"
                "Try a different material or add one via the Laser Materials tab.")
            return

        # Air assist logic:
        #   params["air"] = True  - operation benefits from air assist (cutting)
        #   params["air"] = False - air assist not recommended (engraving)
        #   has_air = user's machine capability declaration
        op_wants_air = params["air"]
        warnings = list(params["warnings"])
        if op_wants_air and not has_air:
            warnings.insert(0,
                "WARNING: This operation recommends air assist, but you indicated "
                "your machine does not have it connected.  Expect reduced cut quality, "
                "faster lens fouling, and increased char/smoke residue.  Consider "
                "running more passes at lower power as an alternative.")

        # Build profile
        profile = LaserProfile(
            laser_model=laser, material_id=mat.id or -1, operation=op,
            thickness_in=thick_in, power_pct=params["power"],
            speed_ipm=params["speed_ipm"], passes=params["passes"],
            interval_mm=params["interval"], air_assist=op_wants_air,
            focus_note=params["focus"], warnings=warnings,
            notes=params["notes"], material_name=mat.name,
        )

        self._result = profile
        self._build_result(profile, params, has_air)
        self._save_frame.pack(anchor="w", fill="x", pady=(8, 0))
        self._notes.delete("1.0", "end")

    def _build_result(self, profile: LaserProfile, params: dict, has_air: bool = True):
        for w in self._rframe.winfo_children(): w.destroy()
        p = profile

        not_capable = (p.power_pct == 0)
        if not_capable:
            _lbl(self._rframe,
                 "This operation is not supported for the selected material.\n"
                 "See warnings below for details.",
                 foreground=ERR, background=PANEL,
                 font=("Segoe UI", 11), justify="center").pack(
                expand=True, pady=20)
        else:
            cards = [
                ("Power",          f"{p.power_pct:.0f}",  "%",   LASER_A2),
                ("Speed",          f"{p.speed_ipm:.0f}",  "IPM", "#7aaabf"),
                ("Passes",         str(p.passes),           "",    "#7a9e7a"),
                ("Line Interval",
                 f"{p.interval_mm:.3f}" if p.interval_mm else "N/A",
                 "mm", "#9e9a7a"),
            ]
            g = tk.Frame(self._rframe, bg=PANEL); g.pack(fill="x", pady=(0, 8))
            for col, (lname, val, unit, clr) in enumerate(cards):
                c = tk.Frame(g, bg=CARD, padx=14, pady=10)
                c.grid(row=0, column=col, padx=4, pady=2, sticky="nsew")
                g.columnconfigure(col, weight=1)
                _lbl(c, lname.upper(), background=CARD,
                     foreground=SUBTEXT, font=FCAPS).pack(anchor="w")
                _lbl(c, val, background=CARD, foreground=clr,
                     font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(2, 0))
                if unit:
                    _lbl(c, unit, background=CARD,
                         foreground=SUBTEXT, font=FCAPS).pack(anchor="w")

            # Build context-aware air assist status
            if p.air_assist:
                if has_air:
                    air_str  = "Recommended: ON - enable for this operation"
                    air_clr  = SUCCESS
                else:
                    air_str  = "Recommended: ON - not connected on this machine"
                    air_clr  = WARN
            else:
                air_str  = "Recommended: OFF - remove for better detail and contrast"
                air_clr  = SUBTEXT

            _lbl(self._rframe,
                 f"Feed (mm/min): {p.feed_mmpm():.0f}     "
                 f"PWM S-value (S1000): {p.pwm_s1000()}     "
                 f"PWM S-value (S255): {p.pwm_s255()}",
                 background=PANEL, foreground=SUBTEXT,
                 font=FSMALL).pack(anchor="w", pady=(0, 2))
            _lbl(self._rframe, f"Air assist - {air_str}",
                 background=PANEL, foreground=air_clr,
                 font=FSMALL).pack(anchor="w", pady=(0, 6))

            # Focus setup
            if p.focus_note:
                _sep(self._rframe).pack(fill="x", pady=6)
                _lbl(self._rframe, "FOCUS SETUP",
                     background=PANEL, foreground=ACCENT2, font=FLBL).pack(anchor="w")
                _lbl(self._rframe, p.focus_note, background=PANEL, foreground=SUBTEXT,
                     wraplength=450, justify="left", font=FSMALL).pack(anchor="w")

            # History hints
            try:
                hints = db.get_laser_cuts_for_combo(
                    profile.material_id, profile.laser_model, profile.operation)
                if hints:
                    _sep(self._rframe).pack(fill="x", pady=6)
                    _lbl(self._rframe, "PREVIOUS RATED RUNS - THIS COMBINATION",
                         background=PANEL, foreground=LASER_A2, font=FLBL).pack(anchor="w")
                    for h in hints[:3]:
                        rating_text = (h.rating or "unrated").upper()
                        _lbl(self._rframe,
                             f"  [{rating_text}]  {(h.timestamp or '')[:10]}   "
                             f"{h.power_pct:.0f}%   {h.speed_ipm:.0f} IPM   "
                             f"{h.passes} pass{'es' if h.passes != 1 else ''}",
                             background=PANEL, foreground=SUBTEXT,
                             font=FSMALL).pack(anchor="w")
            except Exception:
                pass

        # Warnings - shown even if not capable
        if profile.warnings:
            _sep(self._rframe).pack(fill="x", pady=6)
            _lbl(self._rframe, "WARNINGS",
                 background=PANEL, foreground=ERR, font=FLBL).pack(anchor="w")
            for w in profile.warnings:
                _lbl(self._rframe, w, background=PANEL, foreground=WARN,
                     wraplength=450, justify="left", font=FSMALL).pack(
                    anchor="w", pady=1)

        # Notes
        if params.get("notes") and not not_capable:
            _sep(self._rframe).pack(fill="x", pady=6)
            _lbl(self._rframe, "NOTES",
                 background=PANEL, foreground=LASER_A2, font=FLBL).pack(anchor="w")
            _lbl(self._rframe, params["notes"], background=PANEL, foreground=SUBTEXT,
                 wraplength=450, justify="left", font=FSMALL).pack(anchor="w")

        # G-code reference
        if not not_capable:
            _sep(self._rframe).pack(fill="x", pady=8)
            gc = tk.Frame(self._rframe, bg=ENTRY_BG, padx=12, pady=10)
            gc.pack(fill="x")
            _lbl(gc, "GRBL G-CODE REFERENCE - LASER MODE",
                 background=ENTRY_BG, foreground=SUBTEXT, font=FCAPS).pack(
                anchor="w", pady=(0, 4))
            passes_note   = (f"\n; Repeat path {p.passes} times" if p.passes > 1 else "")
            interval_note = (f"\n; Line interval: {p.interval_mm:.3f}mm  ({p.interval_mm/25.4:.4f}\")"
                             if p.interval_mm else "")
            _lbl(gc,
                 f"$32=1              ; Enable GRBL laser mode\n"
                 f"M3 S{p.pwm_s1000():<5}         ; Laser ON at {p.power_pct:.0f}%  (S1000 scale)\n"
                 f"G1 F{p.speed_ipm:<7.1f}       ; Feed rate {p.speed_ipm:.0f} IPM"
                 f"{passes_note}{interval_note}\n"
                 f"M5                 ; Laser OFF",
                 background=ENTRY_BG, foreground=LASER_A2, font=FMONO).pack(anchor="w")

    def _save_rated(self, rating: str):
        if not self._result: return
        self._result.rating    = rating
        self._result.notes     = self._notes.get("1.0", "end").strip()
        self._result.timestamp = datetime.now().isoformat(timespec="seconds")
        db.save_laser_cut(self._result)
        messagebox.showinfo("Saved", f"Laser run saved with rating: {rating.upper()}.")


class LaserHistoryTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._cuts: list[LaserProfile] = []
        self._build(); self.refresh()

    def _build(self):
        _mode_bar(self, LASER_A)
        top = tk.Frame(self, bg=BG, padx=16, pady=10); top.pack(fill="x")
        _lbl(top, "LASER RUN HISTORY", font=FH1, foreground=LASER_A2).pack(side="left")
        br = tk.Frame(top, bg=BG); br.pack(side="right")
        _btn(br, "Refresh",      self.refresh, "Secondary.TButton").pack(side="left", padx=3)
        _btn(br, "Rate Selected", self._rate,  "Laser.TButton").pack(side="left", padx=3)
        _btn(br, "Delete",        self._delete, "Danger.TButton").pack(side="left", padx=3)

        info = tk.Frame(self, bg=CARD, padx=14, pady=8)
        info.pack(fill="x", padx=16, pady=(0, 8))
        _lbl(info,
             "Ratings are stored as personal run notes and do not alter calculated parameters.  "
             "When you generate settings for a previously-run combination, the last 3 rated runs "
             "appear as reference hints on the Advisor page.  All data is saved to cnc_advisor.db.",
             background=CARD, foreground=SUBTEXT,
             font=FSMALL, wraplength=820, justify="left").pack(anchor="w")

        cols   = ("ts", "laser", "material", "op", "thick",
                  "power", "speed", "passes", "air", "rating")
        heads  = ("Timestamp", "Laser Model", "Material", "Operation",
                  "Thick\"", "Power %", "IPM", "Passes", "Air", "Rating")
        widths = [130, 175, 150, 190, 60, 65, 65, 60, 40, 80]

        f = tk.Frame(self, bg=BG, padx=16); f.pack(fill="both", expand=True)
        vs = ttk.Scrollbar(f, orient="vertical")
        hs = ttk.Scrollbar(f, orient="horizontal")
        self._tree = ttk.Treeview(f, columns=cols, show="headings",
                                   yscrollcommand=vs.set, xscrollcommand=hs.set,
                                   selectmode="browse")
        vs.configure(command=self._tree.yview)
        hs.configure(command=self._tree.xview)
        for col, head, w in zip(cols, heads, widths):
            self._tree.heading(col, text=head)
            self._tree.column(col, width=w, minwidth=40)
        self._tree.tag_configure("good",       background="#1e2e1e")
        self._tree.tag_configure("acceptable", background="#2a2410")
        self._tree.tag_configure("poor",       background="#2a1818")
        self._tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        f.rowconfigure(0, weight=1); f.columnconfigure(0, weight=1)

    def refresh(self):
        self._cuts = db.get_all_laser_cuts()
        self._tree.delete(*self._tree.get_children())
        for c in self._cuts:
            tag = c.rating or "none"
            self._tree.insert("", "end", iid=str(c.id), tags=(tag,), values=(
                c.timestamp, c.laser_model, c.material_name, c.operation,
                f"{c.thickness_in:.4f}" if c.thickness_in else "-",
                f"{c.power_pct:.0f}", f"{c.speed_ipm:.0f}",
                c.passes,
                "Yes" if c.air_assist else "No",
                (c.rating or "None").upper()))

    def _sel(self):
        s = self._tree.selection()
        if not s: return None
        return next((c for c in self._cuts if c.id == int(s[0])), None)

    def _rate(self):
        cut = self._sel()
        if not cut:
            messagebox.showinfo("No Selection", "Select a run to rate."); return
        dlg = RatingDialog(self)
        if dlg.result:
            db.update_laser_cut_rating(cut.id, dlg.result[0], dlg.result[1])
            self.refresh()

    def _delete(self):
        cut = self._sel()
        if not cut:
            messagebox.showinfo("No Selection", "Select a run to delete."); return
        if messagebox.askyesno("Confirm Delete",
                               f"Delete laser run from {cut.timestamp}?"):
            db.delete_laser_cut(cut.id); self.refresh()


class LaserMaterialsTab(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self._materials: list[LaserMaterial] = []
        self._build(); self.refresh()

    def _build(self):
        _mode_bar(self, LASER_A)
        top = tk.Frame(self, bg=BG, padx=16, pady=10); top.pack(fill="x")
        _lbl(top, "LASER MATERIAL LIBRARY", font=FH1, foreground=LASER_A2).pack(side="left")
        br = tk.Frame(top, bg=BG); br.pack(side="right")
        _btn(br, "Add",    self._add,    "Laser.TButton").pack(side="left", padx=3)
        _btn(br, "Edit",   self._edit,   "Secondary.TButton").pack(side="left", padx=3)
        _btn(br, "Delete", self._delete, "Danger.TButton").pack(side="left", padx=3)

        info = tk.Frame(self, bg=CARD, padx=14, pady=8)
        info.pack(fill="x", padx=16, pady=(0, 8))
        _lbl(info,
             "All changes are saved immediately to cnc_advisor.db and persist across restarts.  "
             "Hazard-flagged materials are blocked in the Laser Advisor.  "
             "The hazard flag can be reviewed and edited here.",
             background=CARD, foreground=SUBTEXT,
             font=FSMALL, wraplength=820, justify="left").pack(anchor="w")

        cols   = ("name", "cat", "engrave", "cut", "hazard", "notes")
        heads  = ("Name", "Category", "Can Engrave", "Can Cut", "Hazardous", "Notes")
        widths = [180, 90, 85, 70, 90, 340]
        f = tk.Frame(self, bg=BG, padx=16); f.pack(fill="both", expand=True)
        vs = ttk.Scrollbar(f, orient="vertical")
        self._tree = ttk.Treeview(f, columns=cols, show="headings",
                                   yscrollcommand=vs.set, selectmode="browse")
        vs.configure(command=self._tree.yview)
        for col, head, w in zip(cols, heads, widths):
            self._tree.heading(col, text=head)
            self._tree.column(col, width=w, minwidth=40)
        self._tree.tag_configure("hazard", background="#2a1818")
        self._tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        f.rowconfigure(0, weight=1); f.columnconfigure(0, weight=1)

    def refresh(self):
        self._materials = db.get_all_laser_materials()
        self._tree.delete(*self._tree.get_children())
        for m in self._materials:
            tag = "hazard" if m.laser_hazard else ""
            self._tree.insert("", "end", iid=str(m.id), tags=(tag,), values=(
                m.name, m.category.title(),
                "Yes" if m.can_engrave else "No",
                "Yes" if m.can_cut     else "No",
                "HAZARD" if m.laser_hazard else "-",
                m.notes[:120]))

    def _sel(self):
        s = self._tree.selection()
        if not s: return None
        return next((m for m in self._materials if m.id == int(s[0])), None)

    def _add(self):   LaserMaterialDialog(self, None, self.refresh)
    def _edit(self):
        m = self._sel()
        if not m:
            messagebox.showinfo("No Selection", "Select a material to edit."); return
        LaserMaterialDialog(self, m, self.refresh)
    def _delete(self):
        m = self._sel()
        if not m:
            messagebox.showinfo("No Selection", "Select a material to delete."); return
        if not db.delete_laser_material(m.id):
            messagebox.showwarning("Cannot Delete",
                                   "This material is referenced by saved runs.")
        else: self.refresh()


# ===========================================================================
# DIALOGS
# ===========================================================================

class RatingDialog(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.title("Rate This Run")
        self.resizable(False, False)
        self.result = None
        self._rv = tk.StringVar(value="acceptable")
        self._nv = tk.StringVar()
        self._build(); self.grab_set(); self.wait_window()

    def _build(self):
        pad = tk.Frame(self, bg=BG, padx=24, pady=20); pad.pack()
        _lbl(pad, "How did this run perform?", font=FH2).pack(anchor="w", pady=(0, 12))
        for val, label, clr in [
            ("good",       "Good",        SUCCESS),
            ("acceptable", "Acceptable",  WARN),
            ("poor",       "Poor",        ERR),
        ]:
            tk.Radiobutton(pad, text=f"  {label}", variable=self._rv, value=val,
                           bg=BG, fg=clr, selectcolor=CARD,
                           activebackground=BG, font=FBODY).pack(
                anchor="w", pady=2)
        _lbl(pad, "Notes (optional):", foreground=SUBTEXT,
             font=FSMALL).pack(anchor="w", pady=(12, 3))
        ttk.Entry(pad, textvariable=self._nv, width=34).pack(anchor="w", pady=(0, 14))
        br = tk.Frame(pad, bg=BG); br.pack(anchor="w")
        _btn(br, "Save",   self._save).pack(side="left", padx=(0, 6))
        _btn(br, "Cancel", self.destroy, "Secondary.TButton").pack(side="left")

    def _save(self):
        self.result = (self._rv.get(), self._nv.get()); self.destroy()


class MaterialDialog(tk.Toplevel):
    def __init__(self, parent, mat: Optional[Material], on_save):
        super().__init__(parent, bg=BG)
        self.title("Add Material" if mat is None else "Edit Material")
        self.resizable(False, False)
        self._mat = mat; self._on_save = on_save; self._v = {}
        self._build(); self.grab_set()

    def _f(self, p, label, key, default="", w=30):
        tk.Label(p, text=label, bg=BG, fg=SUBTEXT, font=FSMALL).pack(anchor="w")
        v = tk.StringVar(value=str(default)); self._v[key] = v
        ttk.Entry(p, textvariable=v, width=w).pack(anchor="w", pady=(2, 8))

    def _build(self):
        f = tk.Frame(self, bg=BG, padx=22, pady=16); f.pack()
        m = self._mat or Material("", "wood", 5.0, 200, 400, 1.0)
        self._f(f, "Name",                                          "name",           m.name)
        self._f(f, "Category  (wood / metal / plastic / foam / composite)",
                                                                    "category",       m.category)
        self._f(f, "Hardness  (1 - 10)",                            "hardness",       m.hardness)
        self._f(f, "SFM Minimum",                                   "sfm_min",        m.sfm_min)
        self._f(f, "SFM Maximum",                                   "sfm_max",        m.sfm_max)
        self._f(f, "Chip-load Factor",                              "chipload_factor", m.chipload_factor)
        tk.Label(f, text="Notes", bg=BG, fg=SUBTEXT, font=FSMALL).pack(anchor="w")
        self._nt = tk.Text(f, height=3, width=36, bg=ENTRY_BG, fg=TEXT,
                           insertbackground=TEXT, relief="flat", font=FBODY)
        self._nt.insert("1.0", m.notes)
        self._nt.pack(anchor="w", pady=(2, 12))
        br = tk.Frame(f, bg=BG); br.pack(anchor="w")
        _btn(br, "Save",   self._save).pack(side="left", padx=(0, 6))
        _btn(br, "Cancel", self.destroy, "Secondary.TButton").pack(side="left")

    def _save(self):
        try:
            m = Material(
                id=self._mat.id if self._mat else None,
                name=self._v["name"].get().strip(),
                category=self._v["category"].get().strip().lower(),
                hardness=float(self._v["hardness"].get()),
                sfm_min=float(self._v["sfm_min"].get()),
                sfm_max=float(self._v["sfm_max"].get()),
                chipload_factor=float(self._v["chipload_factor"].get()),
                notes=self._nt.get("1.0", "end").strip(),
            )
            if not m.name: raise ValueError("Name is required.")
            db.save_material(m); self._on_save(); self.destroy()
        except ValueError as e:
            messagebox.showerror("Validation Error", str(e), parent=self)


class ToolDialog(tk.Toplevel):
    def __init__(self, parent, tool: Optional[Tool], on_save):
        super().__init__(parent, bg=BG)
        self.title("Add Tool" if tool is None else "Edit Tool")
        self.resizable(False, False)
        self._tool = tool; self._on_save = on_save; self._v = {}
        self._build(); self.grab_set()

    def _f(self, p, label, key, default=""):
        tk.Label(p, text=label, bg=BG, fg=SUBTEXT, font=FSMALL).pack(anchor="w")
        v = tk.StringVar(value=str(default)); self._v[key] = v
        ttk.Entry(p, textvariable=v, width=28).pack(anchor="w", pady=(2, 8))

    def _c(self, p, label, key, vals, idx=0):
        tk.Label(p, text=label, bg=BG, fg=SUBTEXT, font=FSMALL).pack(anchor="w")
        v = tk.StringVar(); self._v[key] = v
        cb = ttk.Combobox(p, textvariable=v, values=vals, state="readonly", width=26)
        cb.current(idx); cb.pack(anchor="w", pady=(2, 8))

    def _build(self):
        f = tk.Frame(self, bg=BG, padx=22, pady=16); f.pack()
        t = self._tool or Tool("", "end_mill", 0.25, 2, "carbide", 1.0)
        self._f(f, "Name", "name", t.name)
        types = ["end_mill", "ball_nose", "v_bit", "engraving", "drill","surfacing"]
        self._c(f, "Tool Type", "tool_type", types,
                types.index(t.tool_type) if t.tool_type in types else 0)
        self._f(f, "Diameter (inches)", "diameter", t.diameter)
        self._f(f, "Flutes", "flutes", t.flutes)
        mats = ["carbide", "hss", "cobalt"]
        self._c(f, "Tool Material", "material", mats,
                mats.index(t.material) if t.material in mats else 0)
        self._f(f, "Max DOC Ratio  (x diameter)", "max_doc_ratio", t.max_doc_ratio)
        self._f(f, "Brand (optional)", "brand", getattr(t, "brand", ""))
        tk.Label(f, text="Notes", bg=BG, fg=SUBTEXT, font=FSMALL).pack(anchor="w")
        self._nt = tk.Text(f, height=3, width=34, bg=ENTRY_BG, fg=TEXT,
                           insertbackground=TEXT, relief="flat", font=FBODY)
        self._nt.insert("1.0", t.notes)
        self._nt.pack(anchor="w", pady=(2, 12))
        br = tk.Frame(f, bg=BG); br.pack(anchor="w")
        _btn(br, "Save",   self._save).pack(side="left", padx=(0, 6))
        _btn(br, "Cancel", self.destroy, "Secondary.TButton").pack(side="left")

    def _save(self):
        try:
            t = Tool(
                id=self._tool.id if self._tool else None,
                name=self._v["name"].get().strip(),
                tool_type=self._v["tool_type"].get(),
                diameter=float(self._v["diameter"].get()),
                flutes=int(self._v["flutes"].get()),
                material=self._v["material"].get().lower(),
                max_doc_ratio=float(self._v["max_doc_ratio"].get()),
                brand=self._v["brand"].get().strip(),
                notes=self._nt.get("1.0", "end").strip(),
            )
            if not t.name:      raise ValueError("Name is required.")
            if t.diameter <= 0: raise ValueError("Diameter must be greater than 0.")
            if t.flutes < 1:    raise ValueError("Flutes must be 1 or more.")
            db.save_tool(t); self._on_save(); self.destroy()
        except ValueError as e:
            messagebox.showerror("Validation Error", str(e), parent=self)


class LaserMaterialDialog(tk.Toplevel):
    def __init__(self, parent, mat: Optional[LaserMaterial], on_save):
        super().__init__(parent, bg=BG)
        self.title("Add Laser Material" if mat is None else "Edit Laser Material")
        self.resizable(False, False)
        self._mat = mat; self._on_save = on_save; self._v = {}
        self._build(); self.grab_set()

    def _build(self):
        f = tk.Frame(self, bg=BG, padx=22, pady=16); f.pack()
        m = self._mat or LaserMaterial("", "wood")

        tk.Label(f, text="Name", bg=BG, fg=SUBTEXT, font=FSMALL).pack(anchor="w")
        self._v["name"] = tk.StringVar(value=m.name)
        ttk.Entry(f, textvariable=self._v["name"], width=36).pack(
            anchor="w", pady=(2, 8))

        tk.Label(f, text="Category  (wood / plastic / leather / metal / paper / other)",
                 bg=BG, fg=SUBTEXT, font=FSMALL).pack(anchor="w")
        self._v["category"] = tk.StringVar(value=m.category)
        cats = ["wood", "plastic", "leather", "metal", "paper", "other"]
        cb = ttk.Combobox(f, textvariable=self._v["category"], values=cats,
                          state="readonly", width=20)
        cb.current(cats.index(m.category) if m.category in cats else 0)
        cb.pack(anchor="w", pady=(2, 10))

        self._eng = tk.BooleanVar(value=m.can_engrave)
        self._cut = tk.BooleanVar(value=m.can_cut)
        self._haz = tk.BooleanVar(value=m.laser_hazard)
        for txt, var in [
            ("Can Engrave",                                    self._eng),
            ("Can Cut",                                        self._cut),
            ("Laser Hazard  (blocks all laser operations)",    self._haz),
        ]:
            tk.Checkbutton(f, text=f"  {txt}", variable=var,
                           bg=BG, fg=TEXT, selectcolor=CARD,
                           activebackground=BG, font=FBODY).pack(
                anchor="w", pady=2)

        tk.Label(f, text="Notes", bg=BG, fg=SUBTEXT,
                 font=FSMALL).pack(anchor="w", pady=(10, 2))
        self._nt = tk.Text(f, height=4, width=38, bg=ENTRY_BG, fg=TEXT,
                           insertbackground=TEXT, relief="flat", font=FBODY)
        self._nt.insert("1.0", m.notes)
        self._nt.pack(anchor="w", pady=(0, 12))
        br = tk.Frame(f, bg=BG); br.pack(anchor="w")
        _btn(br, "Save",   self._save, "Laser.TButton").pack(side="left", padx=(0, 6))
        _btn(br, "Cancel", self.destroy, "Secondary.TButton").pack(side="left")

    def _save(self):
        try:
            lm = LaserMaterial(
                id=self._mat.id if self._mat else None,
                name=self._v["name"].get().strip(),
                category=self._v["category"].get().strip().lower(),
                can_engrave=self._eng.get(),
                can_cut=self._cut.get(),
                laser_hazard=self._haz.get(),
                notes=self._nt.get("1.0", "end").strip(),
            )
            if not lm.name: raise ValueError("Name is required.")
            db.save_laser_material(lm); self._on_save(); self.destroy()
        except ValueError as e:
            messagebox.showerror("Validation Error", str(e), parent=self)


# ===========================================================================
# MAIN APPLICATION
# ===========================================================================

class CNCAdvisorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CNC & Laser Parameter Advisor")
        self.geometry("1160x710")
        self.minsize(960, 590)
        self.configure(bg=BG)
        _style(self)
        self._mode    = "cnc"
        self._advisor = Advisor()
        self._build()

    def _build(self):
        # ── Title bar ────────────────────────────────────────────────
        bar = tk.Frame(self, bg=PANEL, height=54)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        # Left - application identity
        id_block = tk.Frame(bar, bg=PANEL); id_block.pack(side="left", padx=16, pady=10)
        _lbl(id_block, "CNC & LASER PARAMETER ADVISOR",
             background=PANEL, foreground=TEXT,
             font=("Segoe UI", 12, "bold")).pack(anchor="w")
        _lbl(id_block, "Sienci Labs AltMill | J-Tech Photonics | Feed, Speed & Laser Settings",
             background=PANEL, foreground=SUBTEXT,
             font=FSMALL).pack(anchor="w")

        # Centre - mode toggle
        tog = tk.Frame(bar, bg=PANEL); tog.pack(side="left", padx=30)
        self._cnc_btn   = _btn(tog, "CNC Router",      self._to_cnc,   "Accent.TButton")
        self._laser_btn = _btn(tog, "Laser Engraver",  self._to_laser, "Secondary.TButton")
        self._cnc_btn.pack(side="left", padx=(0, 4))
        self._laser_btn.pack(side="left")

        # Right - reset
        _btn(bar, "Reset Database", self._reset_db, "Danger.TButton").pack(
            side="right", padx=16, pady=10)

        # ── Notebook container ───────────────────────────────────────
        self._nb_frame = tk.Frame(self, bg=BG)
        self._nb_frame.pack(fill="both", expand=True)

        self._build_cnc_tabs()
        self._build_laser_tabs()
        self._show_cnc()

    # ── CNC notebook ─────────────────────────────────────────────────
    def _build_cnc_tabs(self):
        self._cnc_nb = ttk.Notebook(self._nb_frame)
        self._cnc_advisor_tab   = CNCAdvisorTab(self._cnc_nb, self._advisor)
        self._cnc_history_tab   = CNCHistoryTab(self._cnc_nb)
        self._cnc_materials_tab = MaterialsTab(self._cnc_nb)
        self._cnc_tools_tab     = ToolsTab(self._cnc_nb)
        self._cnc_nb.add(self._cnc_advisor_tab,   text="  Advisor  ")
        self._cnc_nb.add(self._cnc_history_tab,   text="  Cut History  ")
        self._cnc_nb.add(self._cnc_materials_tab, text="  Materials  ")
        self._cnc_nb.add(self._cnc_tools_tab,     text="  Tools  ")
        self._cnc_nb.bind("<<NotebookTabChanged>>", self._on_cnc_tab)

    # ── Laser notebook ────────────────────────────────────────────────
    def _build_laser_tabs(self):
        self._laser_nb = ttk.Notebook(self._nb_frame)
        self._laser_advisor_tab = LaserAdvisorTab(self._laser_nb)
        self._laser_history_tab = LaserHistoryTab(self._laser_nb)
        self._laser_mats_tab    = LaserMaterialsTab(self._laser_nb)
        self._laser_nb.add(self._laser_advisor_tab, text="  Laser Advisor  ")
        self._laser_nb.add(self._laser_history_tab, text="  Run History  ")
        self._laser_nb.add(self._laser_mats_tab,    text="  Materials  ")
        self._laser_nb.bind("<<NotebookTabChanged>>", self._on_laser_tab)

    def _to_cnc(self):
        self._mode = "cnc"; self._show_cnc()

    def _to_laser(self):
        self._mode = "laser"; self._show_laser()

    def _show_cnc(self):
        self._laser_nb.pack_forget()
        self._cnc_nb.pack(fill="both", expand=True)
        self._cnc_btn.configure(style="Accent.TButton")
        self._laser_btn.configure(style="Secondary.TButton")
        self.title("CNC Parameter Advisor")

    def _show_laser(self):
        self._cnc_nb.pack_forget()
        self._laser_nb.pack(fill="both", expand=True)
        self._laser_btn.configure(style="Laser.TButton")
        self._cnc_btn.configure(style="Secondary.TButton")
        self.title("Laser Parameter Advisor")
        self._laser_advisor_tab.refresh()

    def _on_cnc_tab(self, e):
        i = e.widget.index("current")
        if i == 0:   self._cnc_advisor_tab.refresh()
        elif i == 1: self._cnc_history_tab.refresh()

    def _on_laser_tab(self, e):
        i = e.widget.index("current")
        if i == 0:   self._laser_advisor_tab.refresh()
        elif i == 1: self._laser_history_tab.refresh()
        elif i == 2: self._laser_mats_tab.refresh()

    def _reset_db(self):
        ResetDialog(self, self._refresh_all_tabs)

    def _refresh_all_tabs(self):
        """Reload every tab after a reset so nothing shows stale data."""
        self._cnc_advisor_tab.refresh()
        self._cnc_history_tab.refresh()
        self._cnc_materials_tab.refresh()
        self._cnc_tools_tab.refresh()
        self._laser_advisor_tab.refresh()
        self._laser_history_tab.refresh()
        self._laser_mats_tab.refresh()


class ResetDialog(tk.Toplevel):
    """
    Two-option reset dialog.

    History Only  - deletes all saved cuts/laser runs; keeps custom
                    materials and tools untouched.
    Factory Reset - drops all tables and re-seeds from defaults.
                    Every custom material, tool, and run is gone.
    """
    def __init__(self, parent, on_complete):
        super().__init__(parent, bg=BG)
        self.title("Reset Database")
        self.resizable(False, False)
        self._on_complete = on_complete
        self._build()
        self.grab_set()

    def _build(self):
        pad = tk.Frame(self, bg=BG, padx=26, pady=22)
        pad.pack(fill="both", expand=True)

        _lbl(pad, "RESET DATABASE", font=FH1, foreground=ERR).pack(anchor="w")
        _sep(pad).pack(fill="x", pady=(8, 16))

        # Option 1 - History only
        h_card = tk.Frame(pad, bg=CARD, padx=16, pady=14)
        h_card.pack(fill="x", pady=(0, 10))
        _lbl(h_card, "Clear History Only",
             background=CARD, foreground=ACCENT2, font=FH2).pack(anchor="w")
        _lbl(h_card,
             "Deletes all saved CNC cuts and laser runs, including ratings and notes.\n"
             "Your custom materials, tools, and settings are kept exactly as-is.",
             background=CARD, foreground=SUBTEXT,
             font=FSMALL, justify="left", wraplength=380).pack(anchor="w", pady=(4, 10))
        _btn(h_card, "Clear History", self._clear_history, "Warn.TButton").pack(anchor="w")

        # Option 2 - Factory reset
        f_card = tk.Frame(pad, bg=CARD, padx=16, pady=14)
        f_card.pack(fill="x", pady=(0, 16))
        _lbl(f_card, "Full Factory Reset",
             background=CARD, foreground=ERR, font=FH2).pack(anchor="w")
        _lbl(f_card,
             "Deletes everything - all cuts, laser runs, custom materials, and custom\n"
             "tools - then restores the original built-in defaults.\n\n"
             "This action cannot be undone.",
             background=CARD, foreground=SUBTEXT,
             font=FSMALL, justify="left", wraplength=380).pack(anchor="w", pady=(4, 10))
        _btn(f_card, "Factory Reset - Erase Everything",
             self._factory_reset, "Danger.TButton").pack(anchor="w")

        _btn(pad, "Cancel", self.destroy, "Secondary.TButton").pack(anchor="e")

    def _clear_history(self):
        if not messagebox.askyesno(
            "Confirm - Clear History",
            "Delete all saved cuts and laser runs?\n\n"
            "Your materials and tools will not be affected.",
            parent=self,
        ):
            return
        db.reset_db(full=False)
        messagebox.showinfo("Complete",
                            "All cut and laser history has been cleared.", parent=self)
        self._on_complete()
        self.destroy()

    def _factory_reset(self):
        if not messagebox.askyesno(
            "Confirm - Factory Reset",
            "This will permanently delete ALL custom materials, tools, cuts, and laser\n"
            "runs, then restore built-in defaults.\n\n"
            "This cannot be undone.  Continue?",
            icon="warning", parent=self,
        ):
            return
        if not messagebox.askyesno(
            "Final Confirmation",
            "All data will be erased and defaults restored.  Proceed?",
            icon="warning", parent=self,
        ):
            return
        db.reset_db(full=True)
        messagebox.showinfo("Complete",
                            "Database has been reset to factory defaults.", parent=self)
        self._on_complete()
        self.destroy()
