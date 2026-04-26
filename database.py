import sqlite3
import os
import sys
from datetime import datetime
from typing import Optional

from models import Material, Tool, CuttingProfile, LaserMaterial, LaserProfile

def _get_db_path() -> str:
    if getattr(sys, 'frozen', False):
        if sys.platform == "win32":
            base = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                                "CNC Advisor")
        elif sys.platform == "darwin":
            base = os.path.join(os.path.expanduser("~"),
                                "Library", "Application Support", "CNC Advisor")
        else:  # Linux
            base = os.path.join(os.path.expanduser("~"), ".cnc_advisor")
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, "cnc_advisor.db")

DB_PATH = _get_db_path()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

def initialize_db() -> None:
    conn = _connect()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS materials (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    UNIQUE NOT NULL,
            category        TEXT    NOT NULL,
            hardness        REAL    NOT NULL,
            sfm_min         REAL    NOT NULL,
            sfm_max         REAL    NOT NULL,
            chipload_factor REAL    NOT NULL,
            notes           TEXT    DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS tools (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT    NOT NULL,
            tool_type     TEXT    NOT NULL,
            diameter      REAL    NOT NULL,
            flutes        INTEGER NOT NULL,
            material      TEXT    NOT NULL,
            max_doc_ratio REAL    NOT NULL,
            brand         TEXT    DEFAULT '',
            notes         TEXT    DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS cuts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id   INTEGER NOT NULL,
            tool_id       INTEGER NOT NULL,
            operation_type TEXT   NOT NULL,
            spindle_speed REAL    NOT NULL,
            feed_rate     REAL    NOT NULL,
            depth_of_cut  REAL    NOT NULL,
            stepover      REAL    NOT NULL,
            rating        TEXT,
            notes         TEXT    DEFAULT '',
            timestamp     TEXT    NOT NULL,
            FOREIGN KEY (material_id) REFERENCES materials(id),
            FOREIGN KEY (tool_id)     REFERENCES tools(id)
        );

        CREATE TABLE IF NOT EXISTS laser_materials (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            name         TEXT    UNIQUE NOT NULL,
            category     TEXT    NOT NULL,
            can_engrave  INTEGER DEFAULT 1,
            can_cut      INTEGER DEFAULT 1,
            laser_hazard INTEGER DEFAULT 0,
            notes        TEXT    DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS laser_cuts (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            laser_model   TEXT    NOT NULL,
            material_id   INTEGER NOT NULL,
            operation     TEXT    NOT NULL,
            thickness_in  REAL    NOT NULL DEFAULT 0,
            power_pct     REAL    NOT NULL,
            speed_ipm     REAL    NOT NULL,
            passes        INTEGER NOT NULL,
            interval_mm   REAL    NOT NULL DEFAULT 0,
            air_assist    INTEGER DEFAULT 0,
            focus_note    TEXT    DEFAULT '',
            rating        TEXT,
            notes         TEXT    DEFAULT '',
            timestamp     TEXT    NOT NULL,
            FOREIGN KEY (material_id) REFERENCES laser_materials(id)
        );
    """)
    conn.commit()
    conn.close()
    _seed_defaults()

def reset_db(full: bool = False) -> None:
    """
    Reset the database.

    full=False  - History-only reset: deletes all saved cuts/runs but keeps
                  every material and tool the user has added or edited.

    full=True   - Factory reset: drops and recreates all tables, then
                  re-seeds with the original defaults.  Every custom
                  material, tool, and cut is permanently deleted.
    """
    conn = _connect()
    if full:
        conn.executescript("""
            DROP TABLE IF EXISTS cuts;
            DROP TABLE IF EXISTS laser_cuts;
            DROP TABLE IF EXISTS tools;
            DROP TABLE IF EXISTS materials;
            DROP TABLE IF EXISTS laser_materials;
        """)
        conn.commit()
        conn.close()
        initialize_db()   # recreates schema + re-seeds defaults
    else:
        conn.executescript("""
            DELETE FROM cuts;
            DELETE FROM laser_cuts;
        """)
        conn.commit()
        conn.close()


def _seed_defaults() -> None:
    from defaults import DEFAULT_MATERIALS, DEFAULT_TOOLS
    from laser_defaults import DEFAULT_LASER_MATERIALS

    conn = _connect()
    c = conn.cursor()

    for mat in DEFAULT_MATERIALS:
        c.execute(
            "INSERT OR IGNORE INTO materials "
            "(name,category,hardness,sfm_min,sfm_max,chipload_factor,notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (mat.name, mat.category, mat.hardness, mat.sfm_min,
             mat.sfm_max, mat.chipload_factor, mat.notes),
        )

    if c.execute("SELECT COUNT(*) FROM tools").fetchone()[0] == 0:
        for tool in DEFAULT_TOOLS:
            c.execute(
                "INSERT INTO tools (name,tool_type,diameter,flutes,material,max_doc_ratio,brand,notes) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (tool.name, tool.tool_type, tool.diameter, tool.flutes,
                tool.material, tool.max_doc_ratio, tool.brand, tool.notes),
            )

    for lm in DEFAULT_LASER_MATERIALS:
        c.execute(
            "INSERT OR IGNORE INTO laser_materials "
            "(name,category,can_engrave,can_cut,laser_hazard,notes) "
            "VALUES (?,?,?,?,?,?)",
            (lm.name, lm.category, int(lm.can_engrave), int(lm.can_cut),
             int(lm.laser_hazard), lm.notes),
        )

    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# CNC Materials
# ---------------------------------------------------------------------------

def get_all_materials() -> list[Material]:
    conn = _connect()
    rows = conn.execute("SELECT * FROM materials ORDER BY category,name").fetchall()
    conn.close()
    return [_row_to_material(r) for r in rows]


def get_material(mid: int) -> Optional[Material]:
    conn = _connect()
    row = conn.execute("SELECT * FROM materials WHERE id=?", (mid,)).fetchone()
    conn.close()
    return _row_to_material(row) if row else None


def save_material(mat: Material) -> int:
    conn = _connect()
    c = conn.cursor()
    if mat.id:
        c.execute(
            "UPDATE materials SET name=?,category=?,hardness=?,sfm_min=?,sfm_max=?,"
            "chipload_factor=?,notes=? WHERE id=?",
            (mat.name, mat.category, mat.hardness, mat.sfm_min, mat.sfm_max,
             mat.chipload_factor, mat.notes, mat.id),
        )
        row_id = mat.id
    else:
        c.execute(
            "INSERT INTO materials (name,category,hardness,sfm_min,sfm_max,chipload_factor,notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (mat.name, mat.category, mat.hardness, mat.sfm_min, mat.sfm_max,
             mat.chipload_factor, mat.notes),
        )
        row_id = c.lastrowid
    conn.commit(); conn.close()
    return row_id


def delete_material(mid: int) -> bool:
    conn = _connect()
    c = conn.cursor()
    if c.execute("SELECT COUNT(*) FROM cuts WHERE material_id=?", (mid,)).fetchone()[0]:
        conn.close(); return False
    c.execute("DELETE FROM materials WHERE id=?", (mid,))
    conn.commit(); conn.close()
    return True


def _row_to_material(row) -> Material:
    return Material(id=row["id"], name=row["name"], category=row["category"],
        hardness=row["hardness"], sfm_min=row["sfm_min"], sfm_max=row["sfm_max"],
        chipload_factor=row["chipload_factor"], notes=row["notes"] or "")


# ---------------------------------------------------------------------------
# CNC Tools
# ---------------------------------------------------------------------------

def get_all_tools() -> list[Tool]:
    conn = _connect()
    rows = conn.execute("SELECT * FROM tools ORDER BY tool_type,diameter,flutes").fetchall()
    conn.close()
    return [_row_to_tool(r) for r in rows]


def get_tool(tid: int) -> Optional[Tool]:
    conn = _connect()
    row = conn.execute("SELECT * FROM tools WHERE id=?", (tid,)).fetchone()
    conn.close()
    return _row_to_tool(row) if row else None


def save_tool(tool: Tool) -> int:
    conn = _connect()
    c = conn.cursor()
    if tool.id:
        c.execute(
            "UPDATE tools SET name=?,tool_type=?,diameter=?,flutes=?,material=?,"
            "max_doc_ratio=?,brand=?,notes=? WHERE id=?",
            (tool.name, tool.tool_type, tool.diameter, tool.flutes,
             tool.material, tool.max_doc_ratio, getattr(tool, 'brand', ''), tool.notes, tool.id),
        )
        row_id = tool.id
    else:
        c.execute(
            "INSERT INTO tools (name,tool_type,diameter,flutes,material,max_doc_ratio,brand,notes) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (tool.name, tool.tool_type, tool.diameter, tool.flutes,
             tool.material, tool.max_doc_ratio, getattr(tool, 'brand', ''), tool.notes),
        )
        row_id = c.lastrowid
    conn.commit(); conn.close()
    return row_id


def delete_tool(tid: int) -> bool:
    conn = _connect()
    c = conn.cursor()
    if c.execute("SELECT COUNT(*) FROM cuts WHERE tool_id=?", (tid,)).fetchone()[0]:
        conn.close(); return False
    c.execute("DELETE FROM tools WHERE id=?", (tid,))
    conn.commit(); conn.close()
    return True


def _row_to_tool(row) -> Tool:
    return Tool(id=row["id"], name=row["name"], tool_type=row["tool_type"],
        diameter=row["diameter"], flutes=row["flutes"], material=row["material"],
        max_doc_ratio=row["max_doc_ratio"], brand=row["brand"] if "brand" in row.keys() else "",
          notes=row["notes"] or "")


# ---------------------------------------------------------------------------
# CNC Cuts
# ---------------------------------------------------------------------------

def save_cut(profile: CuttingProfile) -> int:
    conn = _connect()
    c = conn.cursor()
    ts = profile.timestamp or datetime.now().isoformat(timespec="seconds")
    if profile.id:
        c.execute(
            "UPDATE cuts SET material_id=?,tool_id=?,operation_type=?,spindle_speed=?,"
            "feed_rate=?,depth_of_cut=?,stepover=?,rating=?,notes=?,timestamp=? WHERE id=?",
            (profile.material_id, profile.tool_id, profile.operation_type,
             profile.spindle_speed, profile.feed_rate, profile.depth_of_cut,
             profile.stepover, profile.rating, profile.notes, ts, profile.id),
        )
        row_id = profile.id
    else:
        c.execute(
            "INSERT INTO cuts (material_id,tool_id,operation_type,spindle_speed,"
            "feed_rate,depth_of_cut,stepover,rating,notes,timestamp) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (profile.material_id, profile.tool_id, profile.operation_type,
             profile.spindle_speed, profile.feed_rate, profile.depth_of_cut,
             profile.stepover, profile.rating, profile.notes, ts),
        )
        row_id = c.lastrowid
    conn.commit(); conn.close()
    return row_id


def get_all_cuts(limit: int = 300) -> list[CuttingProfile]:
    conn = _connect()
    rows = conn.execute(
        """SELECT c.*, m.name AS material_name, t.name AS tool_name
           FROM cuts c
           JOIN materials m ON m.id=c.material_id
           JOIN tools     t ON t.id=c.tool_id
           ORDER BY c.timestamp DESC LIMIT ?""", (limit,)).fetchall()
    conn.close()
    return [_row_to_cut(r) for r in rows]


def get_cuts_for_combo(material_id: int, tool_id: int, operation_type: str) -> list[CuttingProfile]:
    conn = _connect()
    rows = conn.execute(
        """SELECT c.*, m.name AS material_name, t.name AS tool_name
           FROM cuts c
           JOIN materials m ON m.id=c.material_id
           JOIN tools     t ON t.id=c.tool_id
           WHERE c.material_id=? AND c.tool_id=? AND c.operation_type=?
             AND c.rating IS NOT NULL
           ORDER BY c.timestamp DESC LIMIT 5""",
        (material_id, tool_id, operation_type)).fetchall()
    conn.close()
    return [_row_to_cut(r) for r in rows]


def update_cut_rating(cut_id: int, rating: str, notes: str = "") -> None:
    conn = _connect()
    conn.execute("UPDATE cuts SET rating=?,notes=? WHERE id=?", (rating, notes, cut_id))
    conn.commit(); conn.close()


def delete_cut(cut_id: int) -> None:
    conn = _connect()
    conn.execute("DELETE FROM cuts WHERE id=?", (cut_id,))
    conn.commit(); conn.close()


def _row_to_cut(row) -> CuttingProfile:
    return CuttingProfile(
        id=row["id"], material_id=row["material_id"], tool_id=row["tool_id"],
        operation_type=row["operation_type"], spindle_speed=row["spindle_speed"],
        feed_rate=row["feed_rate"], depth_of_cut=row["depth_of_cut"],
        stepover=row["stepover"], rating=row["rating"], notes=row["notes"] or "",
        timestamp=row["timestamp"],
        material_name=row["material_name"] if "material_name" in row.keys() else "",
        tool_name=row["tool_name"] if "tool_name" in row.keys() else "",
    )


# ---------------------------------------------------------------------------
# Laser Materials
# ---------------------------------------------------------------------------

def get_all_laser_materials() -> list[LaserMaterial]:
    conn = _connect()
    rows = conn.execute("SELECT * FROM laser_materials ORDER BY category,name").fetchall()
    conn.close()
    return [_row_to_laser_mat(r) for r in rows]


def get_laser_material(mid: int) -> Optional[LaserMaterial]:
    conn = _connect()
    row = conn.execute("SELECT * FROM laser_materials WHERE id=?", (mid,)).fetchone()
    conn.close()
    return _row_to_laser_mat(row) if row else None


def save_laser_material(lm: LaserMaterial) -> int:
    conn = _connect()
    c = conn.cursor()
    if lm.id:
        c.execute(
            "UPDATE laser_materials SET name=?,category=?,can_engrave=?,can_cut=?,"
            "laser_hazard=?,notes=? WHERE id=?",
            (lm.name, lm.category, int(lm.can_engrave), int(lm.can_cut),
             int(lm.laser_hazard), lm.notes, lm.id),
        )
        row_id = lm.id
    else:
        c.execute(
            "INSERT INTO laser_materials (name,category,can_engrave,can_cut,laser_hazard,notes) "
            "VALUES (?,?,?,?,?,?)",
            (lm.name, lm.category, int(lm.can_engrave), int(lm.can_cut),
             int(lm.laser_hazard), lm.notes),
        )
        row_id = c.lastrowid
    conn.commit(); conn.close()
    return row_id


def delete_laser_material(mid: int) -> bool:
    conn = _connect()
    c = conn.cursor()
    if c.execute("SELECT COUNT(*) FROM laser_cuts WHERE material_id=?", (mid,)).fetchone()[0]:
        conn.close(); return False
    c.execute("DELETE FROM laser_materials WHERE id=?", (mid,))
    conn.commit(); conn.close()
    return True


def _row_to_laser_mat(row) -> LaserMaterial:
    return LaserMaterial(
        id=row["id"], name=row["name"], category=row["category"],
        can_engrave=bool(row["can_engrave"]), can_cut=bool(row["can_cut"]),
        laser_hazard=bool(row["laser_hazard"]), notes=row["notes"] or "",
    )


# ---------------------------------------------------------------------------
# Laser Cuts
# ---------------------------------------------------------------------------

def save_laser_cut(profile: LaserProfile) -> int:
    conn = _connect()
    c = conn.cursor()
    ts = profile.timestamp or datetime.now().isoformat(timespec="seconds")
    if profile.id:
        c.execute(
            "UPDATE laser_cuts SET laser_model=?,material_id=?,operation=?,thickness_in=?,"
            "power_pct=?,speed_ipm=?,passes=?,interval_mm=?,air_assist=?,focus_note=?,"
            "rating=?,notes=?,timestamp=? WHERE id=?",
            (profile.laser_model, profile.material_id, profile.operation,
             profile.thickness_in, profile.power_pct, profile.speed_ipm,
             profile.passes, profile.interval_mm, int(profile.air_assist),
             profile.focus_note, profile.rating, profile.notes, ts, profile.id),
        )
        row_id = profile.id
    else:
        c.execute(
            "INSERT INTO laser_cuts (laser_model,material_id,operation,thickness_in,"
            "power_pct,speed_ipm,passes,interval_mm,air_assist,focus_note,rating,notes,timestamp) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (profile.laser_model, profile.material_id, profile.operation,
             profile.thickness_in, profile.power_pct, profile.speed_ipm,
             profile.passes, profile.interval_mm, int(profile.air_assist),
             profile.focus_note, profile.rating, profile.notes, ts),
        )
        row_id = c.lastrowid
    conn.commit(); conn.close()
    return row_id


def get_all_laser_cuts(limit: int = 300) -> list[LaserProfile]:
    conn = _connect()
    rows = conn.execute(
        """SELECT lc.*, lm.name AS material_name
           FROM laser_cuts lc
           JOIN laser_materials lm ON lm.id=lc.material_id
           ORDER BY lc.timestamp DESC LIMIT ?""", (limit,)).fetchall()
    conn.close()
    return [_row_to_laser_cut(r) for r in rows]


def get_laser_cuts_for_combo(material_id: int, laser_model: str, operation: str) -> list[LaserProfile]:
    conn = _connect()
    rows = conn.execute(
        """SELECT lc.*, lm.name AS material_name
           FROM laser_cuts lc
           JOIN laser_materials lm ON lm.id=lc.material_id
           WHERE lc.material_id=? AND lc.laser_model=? AND lc.operation=?
             AND lc.rating IS NOT NULL
           ORDER BY lc.timestamp DESC LIMIT 5""",
        (material_id, laser_model, operation)).fetchall()
    conn.close()
    return [_row_to_laser_cut(r) for r in rows]


def update_laser_cut_rating(cut_id: int, rating: str, notes: str = "") -> None:
    conn = _connect()
    conn.execute("UPDATE laser_cuts SET rating=?,notes=? WHERE id=?", (rating, notes, cut_id))
    conn.commit(); conn.close()


def delete_laser_cut(cut_id: int) -> None:
    conn = _connect()
    conn.execute("DELETE FROM laser_cuts WHERE id=?", (cut_id,))
    conn.commit(); conn.close()


def _row_to_laser_cut(row) -> LaserProfile:
    return LaserProfile(
        id=row["id"], laser_model=row["laser_model"], material_id=row["material_id"],
        operation=row["operation"], thickness_in=row["thickness_in"],
        power_pct=row["power_pct"], speed_ipm=row["speed_ipm"],
        passes=row["passes"], interval_mm=row["interval_mm"],
        air_assist=bool(row["air_assist"]), focus_note=row["focus_note"] or "",
        rating=row["rating"], notes=row["notes"] or "", timestamp=row["timestamp"],
        material_name=row["material_name"] if "material_name" in row.keys() else "",
        warnings=[],
    )
