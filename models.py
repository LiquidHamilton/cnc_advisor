from dataclasses import dataclass, field
from typing import Optional


# ============================================================
# CNC Router models
# ============================================================

@dataclass
class Material:
    """Workpiece material with SFM and chip-load preferences for CNC."""
    name: str
    category: str          # "wood" | "metal" | "plastic" | "foam" | "composite"
    hardness: float        # 1-10 scale
    sfm_min: float
    sfm_max: float
    chipload_factor: float
    notes: str = ""
    id: Optional[int] = None


@dataclass
class Tool:
    """Cutting tool for CNC router."""
    name: str
    tool_type: str         # "end_mill" | "ball_nose" | "v_bit" | "engraving" | "drill"
    diameter: float        # inches
    flutes: int
    material: str          # "carbide" | "hss" | "cobalt"
    max_doc_ratio: float
    brand: str = ""
    notes: str = ""
    id: Optional[int] = None

    @property
    def diameter_mm(self) -> float:
        return round(self.diameter * 25.4, 3)

    @property
    def display_name(self) -> str:
        frac = _inches_to_fraction(self.diameter)
        brand_str = f"[{self.brand}]" if self.brand else ""
        return f"{frac}\" {self.name} ({self.flutes}fl, {self.material.upper()}){brand_str}"


def _inches_to_fraction(inches: float) -> str:
    table = {
        0.0625: "1/16", 0.125: "1/8", 0.1875: "3/16", 0.25: "1/4",
        0.3125: "5/16", 0.375: "3/8", 0.4375: "7/16", 0.5: "1/2",
        0.625: "5/8", 0.75: "3/4", 1.0: "1",
    }
    closest = min(table.keys(), key=lambda k: abs(k - inches))
    if abs(closest - inches) < 0.005:
        return table[closest]
    return f"{inches:.4f}"


@dataclass
class Operation:
    """Machining strategy (pocketing, contour, etc.)."""
    name: str
    op_type: str
    doc_factor: float
    feed_factor: float
    stepover_pct: float
    notes: str = ""


@dataclass
class CuttingProfile:
    """A saved CNC cutting run, optionally rated."""
    material_id: int
    tool_id: int
    operation_type: str
    spindle_speed: float   # RPM
    feed_rate: float       # IPM
    depth_of_cut: float    # inches
    stepover: float        # inches
    rating: Optional[str] = None
    notes: str = ""
    timestamp: Optional[str] = None
    id: Optional[int] = None
    material_name: str = ""
    tool_name: str = ""

    def rating_emoji(self) -> str:
        return {"poor": "🔴", "acceptable": "🟡", "good": "🟢"}.get(self.rating or "", "⬜")

    def summary(self) -> str:
        return (
            f"{self.spindle_speed:,.0f} RPM  |  {self.feed_rate:.1f} IPM  |  "
            f"DOC {self.depth_of_cut:.4f}\"  |  SO {self.stepover:.4f}\""
        )


# ============================================================
# Laser models
# ============================================================

JTECH_LASERS = [
    "7W+ (Engraving / Fine Detail)",
    "14W Dual PRO SI (Engraving + Light Cutting)",
    "24W Quad PRO (Cutting + Engraving)",
    "44W Octo PRO (High-Speed Production)",
    "64W 3-in-1 PRO (All-in-One)",
]

LASER_OPERATIONS = [
    "Engrave - Vector / Text / Logo",
    "Engrave - Photo / Grayscale",
    "Engrave - Deep / Dark Fill",
    "Cut",
]

LASER_THICKNESSES = [
    ('1/16" (1.5 mm)',  0.0625),
    ('1/8" (3 mm)',     0.125),
    ('3/16" (5 mm)',    0.1875),
    ('1/4" (6 mm)',     0.25),
    ('3/8" (10 mm)',    0.375),
    ('1/2" (12 mm)',    0.5),
    ('3/4" (19 mm)',    0.75),
]


@dataclass
class LaserMaterial:
    """A material entry for the laser library."""
    name: str
    category: str          # "wood" | "plastic" | "leather" | "metal" | "paper" | "other"
    notes: str = ""
    id: Optional[int] = None
    can_engrave: bool = True
    can_cut: bool = True
    laser_hazard: bool = False


@dataclass
class LaserProfile:
    """
    A complete laser parameter set.

    power_pct   : 0-100 % of laser maximum output
    speed_ipm   : feed rate in inches per minute
    passes      : how many times to traverse the same path
    interval_mm : raster line interval in mm (0 for vector/cut)
    air_assist  : whether air-assist should be active
    focus_note  : plain-English focus setup tip
    """
    laser_model: str
    material_id: int
    operation: str
    thickness_in: float    # 0.0 for engraving
    power_pct: float
    speed_ipm: float
    passes: int
    interval_mm: float
    air_assist: bool
    focus_note: str
    warnings: list = field(default_factory=list)
    notes: str = ""
    rating: Optional[str] = None
    timestamp: Optional[str] = None
    id: Optional[int] = None
    material_name: str = ""

    def rating_emoji(self) -> str:
        return {"poor": "🔴", "acceptable": "🟡", "good": "🟢"}.get(self.rating or "", "⬜")

    def pwm_s1000(self) -> int:
        return round(self.power_pct / 100 * 1000)

    def pwm_s255(self) -> int:
        return round(self.power_pct / 100 * 255)

    def feed_mmpm(self) -> float:
        return round(self.speed_ipm * 25.4, 1)
