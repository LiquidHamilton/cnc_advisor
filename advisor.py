"""
Tuned for: Sienci AltMill with 2.2kW 220V spindle
Spindle range: 10,000 RPM minimum (air-cooled thermal floor) — 24,000 RPM maximum
"""

from __future__ import annotations
from typing import Optional

from models import Material, Tool, Operation, CuttingProfile

# ---------------------------------------------------------------------------
# AltMill spindle constraints
# ---------------------------------------------------------------------------
# Air-cooled spindles must not run below 10,000 RPM or bearings overheat.
# 24,000 RPM is the rated maximum.
SPINDLE_RPM_MIN = 10_000
SPINDLE_RPM_MAX = 24_000

# Surfacing bits use a fixed RPM range — the SFM formula does not apply
# to large-diameter fly-cutters on a router spindle.
SURFACING_RPM_TARGET = 20_000   # recommended operating point
SURFACING_RPM_MIN    = 16_000
SURFACING_RPM_MAX    = 20_000

# ---------------------------------------------------------------------------
# Base chip-load table (inches per tooth)
# Keys = tool diameter (in).  Values = (min, mid, max) chip load per tooth.
# ---------------------------------------------------------------------------
_CHIPLOAD_TABLE: dict[float, tuple[float, float, float]] = {
    0.0625: (0.0005, 0.0008, 0.0012),
    0.125:  (0.0010, 0.0015, 0.0020),
    0.1875: (0.0015, 0.0020, 0.0030),
    0.25:   (0.0020, 0.0028, 0.0040),
    0.3125: (0.0025, 0.0035, 0.0050),
    0.375:  (0.0030, 0.0042, 0.0060),
    0.4375: (0.0035, 0.0048, 0.0065),
    0.5:    (0.0040, 0.0055, 0.0075),
    0.625:  (0.0050, 0.0070, 0.0095),
    0.75:   (0.0060, 0.0085, 0.0110),
    1.0:    (0.0080, 0.0110, 0.0150),
}

# Surfacing bit chip load override — the large cutting diameter means standard
# chip load lookup overestimates. Based on Sienci's 8000 mm/min at 20,000 RPM
# with 22mm 2-flute: chipload = 315 IPM / (20000 x 2) = 0.00788" per tooth.
_SURFACING_CHIPLOAD = 0.0079   # inches per tooth

_HSS_SFM_FACTOR = 0.50


def _lookup_chipload(diameter: float) -> tuple[float, float, float]:
    keys = sorted(_CHIPLOAD_TABLE.keys())
    if diameter <= keys[0]:
        return _CHIPLOAD_TABLE[keys[0]]
    if diameter >= keys[-1]:
        return _CHIPLOAD_TABLE[keys[-1]]
    for i in range(len(keys) - 1):
        lo, hi = keys[i], keys[i + 1]
        if lo <= diameter <= hi:
            t = (diameter - lo) / (hi - lo)
            a, b = _CHIPLOAD_TABLE[lo], _CHIPLOAD_TABLE[hi]
            return tuple(round(a[j] + t * (b[j] - a[j]), 6) for j in range(3))
    return _CHIPLOAD_TABLE[keys[-1]]


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


# ---------------------------------------------------------------------------
# RecommendationResult
# ---------------------------------------------------------------------------

class RecommendationResult:
    def __init__(
        self,
        profile: CuttingProfile,
        sfm_used: float,
        chipload_used: float,
        warnings: list[str],
        notes: list[str],
        history_hints: list[CuttingProfile] | None = None,
    ):
        self.profile       = profile
        self.sfm_used      = sfm_used
        self.chipload_used = chipload_used
        self.warnings      = warnings
        self.notes         = notes
        self.history_hints = history_hints or []

    def spindle_range(self) -> tuple[float, float]:
        rpm = self.profile.spindle_speed
        # Respect AltMill hard limits in the displayed range
        lo = max(SPINDLE_RPM_MIN, round(rpm * 0.92))
        hi = min(SPINDLE_RPM_MAX, round(rpm * 1.08))
        return lo, hi

    def feed_range(self) -> tuple[float, float]:
        f = self.profile.feed_rate
        return round(f * 0.90, 1), round(f * 1.10, 1)


# ---------------------------------------------------------------------------
# Advisor
# ---------------------------------------------------------------------------

class Advisor:
    """
    Stateless formula engine tuned for the AltMill 2.2kW spindle.
    Surfacing bits bypass the SFM formula and use a fixed RPM target.
    """

    def recommend(
        self,
        material: Material,
        tool: Tool,
        operation: Operation,
        material_id: int = -1,
        tool_id: int = -1,
        conservative: bool = False,
        fetch_history: bool = True,
    ) -> RecommendationResult:

        warnings: list[str] = []
        notes: list[str] = []

        is_surfacing = (tool.tool_type == "surfacing")

        # ---- 1. Spindle speed (RPM) ----------------------------------
        if tool.diameter <= 0:
            raise ValueError("Tool diameter must be > 0.")

        if is_surfacing:
            # Surfacing bits: bypass SFM formula entirely.
            # The AltMill should run surfacing bits at 18,000-20,000 RPM.
            # At that range the spindle operates at peak power efficiency.
            rpm = SURFACING_RPM_MIN if conservative else SURFACING_RPM_TARGET
            sfm = round((rpm * tool.diameter) / 3.82, 1)   # back-calculate for display
        else:
            # Standard end mills, ball nose, V-bits, drills: use SFM formula.
            sfm_lo = material.sfm_min
            sfm_hi = material.sfm_max
            if tool.material.lower() == "hss":
                sfm_lo *= _HSS_SFM_FACTOR
                sfm_hi *= _HSS_SFM_FACTOR
                notes.append("HSS tool — SFM range halved vs. carbide.")

            sfm = sfm_lo + (sfm_hi - sfm_lo) * (0.25 if conservative else 0.65)
            rpm_raw = (sfm * 3.82) / tool.diameter
            rpm = round(_clamp(rpm_raw, SPINDLE_RPM_MIN, SPINDLE_RPM_MAX))

            # Flag when the clamp changes the result meaningfully
            if rpm_raw < SPINDLE_RPM_MIN * 0.85:
                notes.append(
                    f"Formula produced {rpm_raw:,.0f} RPM — raised to AltMill "
                    f"minimum {SPINDLE_RPM_MIN:,} RPM. Consider a smaller diameter tool "
                    "or increase material SFM range in the Materials editor.")
            elif rpm_raw > SPINDLE_RPM_MAX * 1.10:
                notes.append(
                    f"Formula produced {rpm_raw:,.0f} RPM — capped to AltMill "
                    f"maximum {SPINDLE_RPM_MAX:,} RPM. This is normal for small "
                    "diameter tools (1/8\" and below).")

        # ---- 2. Chip load & feed rate --------------------------------
        if is_surfacing:
            chipload = _SURFACING_CHIPLOAD
        else:
            cl_min, cl_mid, _ = _lookup_chipload(tool.diameter)
            cl_min *= material.chipload_factor
            cl_mid *= material.chipload_factor
            chipload = cl_min if conservative else cl_mid

        feed = round(_clamp(rpm * chipload * tool.flutes * operation.feed_factor,
                            1.0, 600.0), 1)

        # ---- 3. Depth of cut ----------------------------------------
        max_doc = tool.diameter * tool.max_doc_ratio
        doc = round(_clamp(max_doc * operation.doc_factor, 0.001, 2.0), 4)

        # ---- 4. Stepover --------------------------------------------
        if operation.stepover_pct > 0:
            stepover = tool.diameter * (operation.stepover_pct / 100.0)
        else:
            stepover = tool.diameter * 0.40
        stepover = round(_clamp(stepover, 0.001, tool.diameter), 4)

        # ---- 5. Build profile ---------------------------------------
        profile = CuttingProfile(
            material_id=material_id, tool_id=tool_id,
            operation_type=operation.name,
            spindle_speed=float(rpm), feed_rate=feed,
            depth_of_cut=doc, stepover=stepover,
        )

        # ---- 6. Warnings & notes ------------------------------------
        self._warnings(warnings, notes, material, tool, operation, rpm, feed, doc,
                       is_surfacing)

        # ---- 7. History hints ---------------------------------------
        hints = []
        if fetch_history and material_id > 0 and tool_id > 0:
            try:
                import database as db
                hints = db.get_cuts_for_combo(material_id, tool_id, operation.name)
            except Exception:
                pass

        return RecommendationResult(
            profile=profile, sfm_used=round(sfm, 1),
            chipload_used=round(chipload, 5),
            warnings=warnings, notes=notes, history_hints=hints,
        )

    # ------------------------------------------------------------------

    def _warnings(self, warnings, notes, material, tool, operation,
                  rpm, feed, doc, is_surfacing=False):

        # Surfacing-specific guidance
        if is_surfacing:
            notes.append(
                f"Surfacing bits run at a fixed {SURFACING_RPM_MIN:,}-{SURFACING_RPM_MAX:,} RPM "
                f"on the AltMill — the SFM formula does not apply to large-diameter fly-cutters. "
                f"Sienci reference: 20,000 RPM at 8,000 mm/min (315 IPM) in MDF.")
            notes.append(
                "Use 40-50% stepover for efficient surfacing. Multiple light passes "
                "(0.5-1.5mm DOC) give better surface quality than one heavy pass.")
            return  # surfacing notes are sufficient — skip the generic checks below

        # Metal lubrication reminder
        if material.category == "metal":
            notes.append(
                "Metal cutting — apply WD-40, cutting oil, or mist coolant. "
                "Climb milling only. Watch for shiny sticky chips (sign of re-welding).")

        # Aluminum + multi-flute warning
        if material.category == "metal" and "alum" in material.name.lower() and tool.flutes > 1:
            warnings.append(
                "Single-flute O-flute tooling is strongly recommended for aluminum "
                "at router spindle speeds (15,000+ RPM). Multi-flute tools cannot "
                "evacuate chips fast enough and risk re-welding.")

        # Plastics + multi-flute
        if material.category == "plastic" and tool.flutes > 2:
            warnings.append(
                "Multi-flute tools in plastics risk heat build-up and melting. "
                "Single-flute O-flute cutters are preferred.")

        # Hazardous composites
        if material.category == "composite":
            warnings.append(
                "HAZARDOUS MATERIAL — Wear P100 respirator. "
                "Wet cutting or full-enclosure HEPA extraction strongly recommended.")

        # Small tool + aggressive DOC
        if tool.diameter <= 0.125 and doc > tool.diameter * 0.5:
            warnings.append(
                f"DOC {doc:.4f}\" may be aggressive for a {tool.diameter}\" tool. "
                "Consider reducing for first pass.")

        # Drilling peck recommendation
        if operation.op_type == "drilling" and doc > tool.diameter * 3:
            notes.append(
                "Peck drilling recommended: 0.5-1xD per peck to aid chip evacuation.")

        # V-bit / engraving DOC caveat
        if tool.tool_type in ("v_bit", "engraving"):
            notes.append(
                "V-bit and engraving DOC is controlled by feature width in your CAM "
                "software — the DOC shown here is a starting guideline only.")

        # Material and tool notes from defaults
        if material.notes:
            notes.append(f"Material note: {material.notes}")
        if tool.notes:
            notes.append(f"Tool note: {tool.notes}")
