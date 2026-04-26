"""
laser_defaults.py - Empirically-validated laser settings for all J-Tech laser heads.

All speeds are in inches per minute (IPM).  Power is 0-100 %.
Air-assist is recommended for ALL cutting operations and most heavy-fill engraving.

Scaling philosophy
------------------
The 14W Dual PRO SI is used as the primary reference laser because:
  - It is the most common attachment laser sold by J-Tech

Other models use speed-scaling factors derived from their optical power ratio,
cross-validated against J-Tech's published speed comparison charts.

Speed scale relative to 14W baseline:
  7W+  → 0.45x  (needs ~2.2x more time or passes)
  14W  → 1.00x  (reference)
  24W  → 1.60x
  44W  → 2.75x
  64W  → 3.40x

Settings flagged NOT_CAPABLE mean the laser is underpowered for that operation.
"""

from models import LaserMaterial

# ---------------------------------------------------------------------------
# Speed scale factors per laser model (relative to 14W baseline)
# ---------------------------------------------------------------------------
LASER_SPEED_SCALE = {
    "7W+ (Engraving / Fine Detail)":             0.45,
    "14W Dual PRO SI (Engraving + Light Cutting)": 1.00,
    "24W Quad PRO (Cutting + Engraving)":         1.60,
    "44W Octo PRO (High-Speed Production)":       2.75,
    "64W 3-in-1 PRO (All-in-One)":               3.40,
}

# Power scale (higher wattage = lower % for same energy density)
LASER_POWER_SCALE = {
    "7W+ (Engraving / Fine Detail)":             1.30,  # needs more % due to lower output
    "14W Dual PRO SI (Engraving + Light Cutting)": 1.00,
    "24W Quad PRO (Cutting + Engraving)":         0.85,
    "44W Octo PRO (High-Speed Production)":       0.70,
    "64W 3-in-1 PRO (All-in-One)":               0.60,
}

# ---------------------------------------------------------------------------
# Default laser materials
# ---------------------------------------------------------------------------
DEFAULT_LASER_MATERIALS = [
    LaserMaterial("Birch Plywood",      "wood",    can_cut=True,
        notes="Most popular laser wood. Light color, good contrast. Glue layers slow cutting."),
    LaserMaterial("Pine / Softwood",    "wood",    can_cut=True,
        notes="Resinous; can flame up. Keep air assist on. Lighter char than hardwoods."),
    LaserMaterial("Oak / Hardwood",     "wood",    can_cut=True,
        notes="Dense grain needs more power. Beautiful dark engravings."),
    LaserMaterial("Walnut / Cherry",    "wood",    can_cut=True,
        notes="Oily hardwoods. Great contrast. May need cleaning between passes."),
    LaserMaterial("MDF",               "wood",    can_cut=True,
        notes="Very dusty. Heavy fume extraction required. Engrave edges for sign work."),
    LaserMaterial("Balsa / Basswood",  "wood",    can_cut=True,
        notes="Very low density - even 7W can cut thin sheets."),
    LaserMaterial("Cardboard",         "paper",   can_cut=True,
        notes="Fast and easy. Watch for flame. Never leave unattended."),
    LaserMaterial("Leather (Veg-Tan)", "leather", can_cut=True,
        notes="Natural veg-tan leather works well. Chrome-tanned leather produces toxic fumes - do NOT laser."),
    LaserMaterial("Felt / Fabric",     "other",   can_cut=True,
        notes="Cuts cleanly. Synthetic fabrics may melt. Test first."),
    LaserMaterial("Acrylic - Cast (Dark/Opaque)", "plastic", can_cut=True,
        notes="Cast acrylic cuts and engraves well. Air assist keeps lens clean."),
    LaserMaterial("Acrylic - Extruded (Dark/Opaque)", "plastic", can_cut=True,
        notes="More prone to melting than cast. Multiple lighter passes preferred."),
    LaserMaterial("Acrylic - Clear",   "plastic", can_cut=False,
        notes="CANNOT be cut - diode wavelength passes through clear acrylic. Apply spray paint or masking to engrave surface only."),
    LaserMaterial("HDPE / Polyethylene", "plastic", can_cut=False,
        notes="Can engrave lightly. Does NOT cut cleanly - melts and re-fuses. Not recommended for cutting."),
    LaserMaterial("Anodized Aluminum", "metal",   can_cut=False,
        notes="Engraves by ablating the anodized layer. Cannot cut metal. Use slower speeds for contrast."),
    LaserMaterial("Painted / Powder-Coated Metal", "metal", can_cut=False,
        notes="Removes coating to expose bare metal. No cutting. Settings similar to anodized aluminum."),
    LaserMaterial("Ceramic Tile (+ Cermark)", "other", can_cut=False,
        notes="Apply Cermark/TherMark or titanium dioxide paste before engraving. Rinse after. High power needed."),
    LaserMaterial("Foam (EVA / Craft)",  "other", can_cut=True,
        notes="Cuts easily. Very low power for engraving. Watch for melting at high power."),
    LaserMaterial("Rubber Stamp Material", "other", can_cut=True,
        notes="Purpose-made laser rubber. Deep engrave for stamps; cut outlines at high power."),
    # HAZARDOUS - flagged
    LaserMaterial("PVC / Vinyl",       "plastic", can_cut=False, laser_hazard=True,
        notes="⛔ NEVER LASER CUT OR ENGRAVE - releases toxic chlorine gas (HCl). Destroys optics, damages machine, extreme health risk."),
    LaserMaterial("ABS Plastic",       "plastic", can_cut=False, laser_hazard=True,
        notes="⚠ Releases styrene and toxic fumes when laser cut. Not recommended. Use in well-ventilated area only for light engraving."),
    LaserMaterial("Carbon Fiber (CFRP)", "other", can_cut=False, laser_hazard=True,
        notes="⚠ HAZARDOUS DUST - airborne carbon fiber particles are carcinogenic. Full respiratory protection + HEPA filtration required. Laser engraving not recommended."),
    LaserMaterial("Polycarbonate (PC)", "plastic", can_cut=False,
        notes="Does NOT cut well - discolors and melts. Limited surface engraving only with low power."),
]

# ---------------------------------------------------------------------------
# 14W Base settings lookup
# ---------------------------------------------------------------------------
# Structure: material_name → operation_key → { thickness_in → params }
# operation_key: "engrave_vector" | "engrave_photo" | "engrave_deep" | "cut"
# params: { power, speed_ipm, passes, interval_mm, air_assist, focus_note, notes, warnings }
#
# Thickness 0.0 is used for all engraving operations.
# Cut entries use the actual workpiece thickness.

_BASE_14W: dict = {
    "Birch Plywood": {
        "engrave_vector": {0.0: dict(power=50, speed=60,  passes=1, interval=0.10, air=False,
            focus="Focus to top surface of wood. Use adjustable-focus model or shimming.",
            notes="Dark mid-tone. Increase speed for lighter, reduce for darker.",
            warnings=[])},
        "engrave_photo":  {0.0: dict(power=30, speed=40,  passes=1, interval=0.08, air=False,
            focus="Focus to top surface. Tight line interval critical for photo detail.",
            notes="Lower power preserves highlight detail. Test grayscale ramp first.",
            warnings=["Photo engraving quality depends heavily on image preparation - adjust contrast/brightness before importing into CAM."])},
        "engrave_deep":   {0.0: dict(power=80, speed=30,  passes=2, interval=0.15, air=False,
            focus="Focus to top surface.",
            notes="Multiple passes for deep fill engravings. Allow cooling between passes.",
            warnings=[])},
        "cut": {
            0.0625: dict(power=100, speed=30,  passes=2, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud for cutting.",
                notes="1/16\" material cuts cleanly in 2 passes with air assist.",
                warnings=[]),
            0.125:  dict(power=100, speed=20,  passes=3, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud.",
                notes="1/8\" birch is the sweet spot for the 14W. Good quality cuts.",
                warnings=[]),
            0.25:   dict(power=100, speed=12,  passes=6, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud. Air assist mandatory.",
                notes="1/4\" will cut but expect some char on edges. Good quality plywood recommended - cheap plywood glue resists the laser.",
                warnings=["1/4\" cutting is aggressive for the 14W - test before committing to a full project. Consider a 24W+ for this thickness regularly."]),
        },
    },
    "Pine / Softwood": {
        "engrave_vector": {0.0: dict(power=40, speed=100, passes=1, interval=0.10, air=False,
            focus="Top surface. Pine is resinous - clean lens frequently.",
            notes="Soft grain produces excellent contrast at moderate settings.",
            warnings=["Resinous wood can flame briefly - keep air assist nearby and never leave unattended."])},
        "engrave_photo":  {0.0: dict(power=25, speed=60,  passes=1, interval=0.08, air=False,
            focus="Top surface.",
            notes="Grain variation in pine can affect photo uniformity. Consistent, tight-grained pine works best.",
            warnings=[])},
        "engrave_deep":   {0.0: dict(power=70, speed=40,  passes=2, interval=0.15, air=False,
            focus="Top surface.",
            notes="Two passes gives a bold, deep burn on pine.",
            warnings=[])},
        "cut": {
            0.125:  dict(power=100, speed=25, passes=2, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud.",
                notes="Pine is less dense than birch - cuts faster per pass.",
                warnings=[]),
            0.25:   dict(power=100, speed=14, passes=4, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud.",
                notes="4 passes at moderate speed reduces charring vs. fewer slow passes.",
                warnings=[]),
            0.375:  dict(power=100, speed=10, passes=6, interval=0, air=True,
                focus="Fixed focus. Air assist required.",
                notes="3/8\" is near the practical limit for 14W on pine.",
                warnings=["Near maximum cutting depth for this laser. Expect some charring."]),
        },
    },
    "Oak / Hardwood": {
        "engrave_vector": {0.0: dict(power=65, speed=70,  passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Dense grain means more power needed. Beautiful dark results.",
            warnings=[])},
        "engrave_photo":  {0.0: dict(power=40, speed=50,  passes=1, interval=0.08, air=False,
            focus="Top surface.",
            notes="Tight grain holds fine detail well.",
            warnings=[])},
        "engrave_deep":   {0.0: dict(power=90, speed=35,  passes=2, interval=0.15, air=False,
            focus="Top surface.",
            notes="High power needed for deep engrave on dense hardwood.",
            warnings=[])},
        "cut": {
            0.125:  dict(power=100, speed=15, passes=4, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud.",
                notes="Hard woods cut slower. Multiple passes are recommended for clean edges.",
                warnings=["Dense hardwoods are challenging to cut with the 14W. Consider the 24W for regular use."]),
            0.25:   dict(power=100, speed=10, passes=8, interval=0, air=True,
                focus="Fixed focus. Air assist mandatory.",
                notes="Very slow process. May not cut cleanly all the way through in all spots.",
                warnings=["1/4\" hardwood is beyond the practical cutting limit of the 14W. A 24W or 44W laser is strongly recommended."]),
        },
    },
    "Walnut / Cherry": {
        "engrave_vector": {0.0: dict(power=60, speed=75,  passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Oily woods. Results vary - always run a test patch.",
            warnings=[])},
        "engrave_photo":  {0.0: dict(power=35, speed=50,  passes=1, interval=0.08, air=False,
            focus="Top surface.",
            notes="Walnut's dark base color reduces contrast. Test to find your sweet spot.",
            warnings=["Dark wood base color means photos need high-contrast source images for best results."])},
        "engrave_deep":   {0.0: dict(power=85, speed=40,  passes=2, interval=0.15, air=False,
            focus="Top surface.",
            notes="",
            warnings=[])},
        "cut": {
            0.125:  dict(power=100, speed=13, passes=4, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud.",
                notes="",
                warnings=["Dense hardwood. Consider upgrading to 24W for regular 1/8\" hardwood cutting."]),
        },
    },
    "MDF": {
        "engrave_vector": {0.0: dict(power=45, speed=90,  passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Very uniform surface produces consistent results.",
            warnings=["MDF produces extremely fine toxic dust. HEPA extraction and respirator required.", "Formaldehyde off-gassing from MDF binder - ventilate well."])},
        "engrave_photo":  {0.0: dict(power=28, speed=55,  passes=1, interval=0.08, air=False,
            focus="Top surface.",
            notes="MDF is excellent for photo engraving due to its uniform surface.",
            warnings=["MDF dust - use HEPA extraction."])},
        "engrave_deep":   {0.0: dict(power=70, speed=40,  passes=2, interval=0.15, air=False,
            focus="Top surface.",
            notes="",
            warnings=["MDF dust hazard - ensure fume extraction is running."])},
        "cut": {
            0.125:  dict(power=100, speed=22, passes=3, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud.",
                notes="MDF cuts well with multiple passes. Air assist keeps smoke out of beam path.",
                warnings=["MDF produces toxic formaldehyde fumes when burned - fume extraction is mandatory."]),
            0.25:   dict(power=100, speed=12, passes=5, interval=0, air=True,
                focus="Fixed focus. Air assist mandatory.",
                notes="",
                warnings=["MDF produces toxic formaldehyde fumes - mandatory fume extraction and respirator."]),
            0.5:    dict(power=100, speed=10, passes=8, interval=0, air=True,
                focus="Fixed focus. Air assist mandatory.",
                notes="Multiple passes needed for 1/2\" MDF.",
                warnings=["1/2\" MDF is at the limit for 14W. Fume extraction critical."]),
        },
    },
    "Balsa / Basswood": {
        "engrave_vector": {0.0: dict(power=25, speed=150, passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Very soft - use lower power than you think. Balsa burns easily.",
            warnings=["Extremely flammable. Never leave unattended. Keep a fire extinguisher accessible."])},
        "engrave_photo":  {0.0: dict(power=15, speed=80,  passes=1, interval=0.08, air=False,
            focus="Top surface.",
            notes="Very low power for gradients on balsa.",
            warnings=["Balsa is highly flammable."])},
        "engrave_deep":   {0.0: dict(power=40, speed=60,  passes=1, interval=0.15, air=False,
            focus="Top surface.",
            notes="Even 'deep' settings are light on balsa.",
            warnings=[])},
        "cut": {
            0.0625: dict(power=60,  speed=50,  passes=1, interval=0, air=True,
                focus="Fixed focus.",
                notes="Even 7W can cut 1/16\" balsa. Use modest settings.",
                warnings=["Highly flammable. Air assist recommended. Never leave unattended."]),
            0.125:  dict(power=80,  speed=35,  passes=2, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Flammable material - use air assist and monitor closely."]),
            0.25:   dict(power=100, speed=22,  passes=3, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=[]),
        },
    },
    "Cardboard": {
        "engrave_vector": {0.0: dict(power=25, speed=200, passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Very fast - cardboard engrave is great for prototyping.",
            warnings=["Flammable. Monitor closely."])},
        "engrave_deep":   {0.0: dict(power=45, speed=100, passes=1, interval=0.15, air=False,
            focus="Top surface.",
            notes="",
            warnings=[])},
        "cut": {
            0.0625: dict(power=70,  speed=60,  passes=1, interval=0, air=True,
                focus="Fixed focus.",
                notes="Single pass cardboard cutting.",
                warnings=["Cardboard is highly flammable. Never leave unattended."]),
            0.125:  dict(power=85,  speed=40,  passes=2, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Flammable - use air assist and monitor closely."]),
        },
    },
    "Leather (Veg-Tan)": {
        "engrave_vector": {0.0: dict(power=40, speed=100, passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Vegetable-tanned leather engraves beautifully. Chrome-tanned is NOT safe to laser.",
            warnings=["ONLY use vegetable-tanned leather. Chrome-tanned leather releases hexavalent chromium - a potent carcinogen."])},
        "engrave_photo":  {0.0: dict(power=25, speed=60,  passes=1, interval=0.08, air=False,
            focus="Top surface.",
            notes="",
            warnings=["Use veg-tan leather only."])},
        "engrave_deep":   {0.0: dict(power=65, speed=50,  passes=2, interval=0.15, air=False,
            focus="Top surface.",
            notes="Deep engrave creates tactile texture on leather.",
            warnings=["Use veg-tan leather only."])},
        "cut": {
            0.0625: dict(power=70,  speed=30,  passes=2, interval=0, air=True,
                focus="Fixed focus.",
                notes="Clean edges on veg-tan leather.",
                warnings=["Veg-tan only. Chrome-tanned leather is toxic when laser cut."]),
            0.125:  dict(power=80,  speed=22,  passes=3, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Veg-tan only."]),
        },
    },
    "Felt / Fabric": {
        "engrave_vector": {0.0: dict(power=30, speed=150, passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Felt engrave singes the fibers for a subtle mark.",
            warnings=["Synthetic fabrics can melt or ignite - always test first."])},
        "cut": {
            0.0625: dict(power=65, speed=40, passes=1, interval=0, air=True,
                focus="Fixed focus.",
                notes="Natural felt cuts very cleanly. Synthetic blends may melt.",
                warnings=["Test synthetic fabrics before full project - some melt, some ignite."]),
            0.125:  dict(power=80, speed=28, passes=2, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Test first - synthetic fabrics may be hazardous."]),
        },
    },
    "Acrylic - Cast (Dark/Opaque)": {
        "engrave_vector": {0.0: dict(power=50, speed=80,  passes=1, interval=0.10, air=False,
            focus="Top surface. Remove protective film before engraving.",
            notes="Cast acrylic engraves to a frosted finish. Remove paper backing.",
            warnings=["Acrylic fumes are irritating. Ensure ventilation."])},
        "engrave_deep":   {0.0: dict(power=75, speed=40,  passes=2, interval=0.15, air=False,
            focus="Top surface.",
            notes="",
            warnings=["Acrylic fumes - ventilate well."])},
        "cut": {
            0.0625: dict(power=100, speed=25, passes=2, interval=0, air=True,
                focus="Fixed focus 1/4\" below shroud.",
                notes="Air assist critical for acrylic - keeps beam path clear and reduces melting.",
                warnings=["Acrylic cutting produces irritating fumes. Fume extraction required."]),
            0.125:  dict(power=100, speed=18, passes=4, interval=0, air=True,
                focus="Fixed focus.",
                notes="Multiple passes at moderate speed avoids melt-back.",
                warnings=["Ventilate and use fume extraction."]),
            0.25:   dict(power=100, speed=10, passes=7, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["1/4\" acrylic is challenging for 14W. 24W recommended for this thickness.", "Fume extraction required."]),
        },
    },
    "Acrylic - Extruded (Dark/Opaque)": {
        "engrave_vector": {0.0: dict(power=45, speed=90,  passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Extruded acrylic is more prone to melting. Slightly faster speed than cast.",
            warnings=["Acrylic fumes - ensure ventilation."])},
        "cut": {
            0.0625: dict(power=100, speed=22, passes=3, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Extruded acrylic melts more than cast. Air assist essential.", "Ventilate well."]),
            0.125:  dict(power=100, speed=15, passes=5, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Fume extraction required."]),
        },
    },
    "Acrylic - Clear": {
        "engrave_vector": {0.0: dict(power=60, speed=60, passes=1, interval=0.10, air=False,
            focus="Apply flat-black spray paint or masking tape to surface before engraving. Engrave through coating.",
            notes="Clear acrylic must have a coating applied first - the diode laser wavelength passes straight through without absorbing.",
            warnings=["Clear acrylic CANNOT be cut with a diode laser - laser passes through.", "Apply surface coating (paint, masking tape, Cermark) to engrave the surface only."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A - not possible.",
            notes="",
            warnings=["⛔ Clear acrylic CANNOT be cut with a diode/blue laser. The 450nm wavelength is transparent to clear acrylic. Use CO2 laser for clear acrylic cutting."])},
    },
    "Anodized Aluminum": {
        "engrave_vector": {0.0: dict(power=70, speed=50,  passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Laser ablates the anodized coating to reveal bare aluminum. Black anodize gives best contrast.",
            warnings=["Cannot cut metal with diode laser.", "Wear laser safety glasses rated for 450nm wavelength."])},
        "engrave_photo":  {0.0: dict(power=50, speed=35,  passes=1, interval=0.08, air=False,
            focus="Top surface.",
            notes="Excellent photo engraving surface. Pre-clean with isopropyl alcohol.",
            warnings=["Cannot cut metal."])},
        "engrave_deep":   {0.0: dict(power=90, speed=30,  passes=2, interval=0.12, air=False,
            focus="Top surface.",
            notes="Multiple passes deepens the etch mark.",
            warnings=["Cannot cut metal."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ Diode lasers cannot cut metal. Use the CNC router with proper tooling for metal cutting."])},
    },
    "Painted / Powder-Coated Metal": {
        "engrave_vector": {0.0: dict(power=65, speed=55,  passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Laser removes coating to expose base metal. Results vary by coating type.",
            warnings=["Cannot cut metal.", "Fumes from burning paint - ensure ventilation."])},
        "engrave_deep":   {0.0: dict(power=85, speed=35,  passes=2, interval=0.15, air=False,
            focus="Top surface.",
            notes="",
            warnings=["Cannot cut metal.", "Ventilate - burning paint/powder coat can release toxic fumes."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ Cannot cut metal with a diode laser."])},
    },
    "Ceramic Tile (+ Cermark)": {
        "engrave_vector": {0.0: dict(power=100, speed=30, passes=1, interval=0.10, air=False,
            focus="Top surface. Apply Cermark or titanium dioxide paste evenly; let dry before engraving.",
            notes="After engraving, wipe away excess Cermark with water - the fused marks remain. Black Cermark gives best contrast.",
            warnings=["Cannot cut tile.", "Cermark/TherMark is required - direct diode laser on bare tile produces minimal marks without it."])},
        "engrave_deep":   {0.0: dict(power=100, speed=20, passes=2, interval=0.12, air=False,
            focus="Top surface with Cermark applied.",
            notes="Higher contrast with multiple passes.",
            warnings=["Cannot cut tile."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ Cannot cut ceramic tile with a diode laser."])},
    },
    "Foam (EVA / Craft)": {
        "engrave_vector": {0.0: dict(power=20, speed=200, passes=1, interval=0.12, air=False,
            focus="Top surface.",
            notes="Very low power needed. High speed prevents burning.",
            warnings=["EVA foam melts easily. Start with lower power and test."])},
        "engrave_deep":   {0.0: dict(power=35, speed=100, passes=1, interval=0.20, air=False,
            focus="Top surface.",
            notes="Creates 3D relief effect in foam.",
            warnings=[])},
        "cut": {
            0.25:   dict(power=60, speed=35, passes=2, interval=0, air=True,
                focus="Fixed focus.",
                notes="EVA foam cuts cleanly. Air assist blows debris away.",
                warnings=["Foam vapors - ventilate. Some foam types may emit irritating fumes."]),
            0.5:    dict(power=75, speed=25, passes=3, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Ventilate well."]),
        },
    },
    "Rubber Stamp Material": {
        "engrave_vector": {0.0: dict(power=60, speed=60, passes=1, interval=0.15, air=False,
            focus="Top surface. Use wide line interval for stamp relief - 0.15mm gives good stamp texture.",
            notes="Purpose-made laser rubber (e.g., Moo Rubber, Stafford laser rubber). Engrave negative of design.",
            warnings=["Rubber fumes - fume extraction recommended."])},
        "cut": {
            0.125:  dict(power=90, speed=20, passes=2, interval=0, air=True,
                focus="Fixed focus.",
                notes="Cut the outline of the stamp block after engraving.",
                warnings=["Rubber fumes - ventilate."]),
        },
    },
    "PVC / Vinyl": {
        "engrave_vector": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A - NOT SAFE",
            notes="",
            warnings=["⛔ NEVER LASER CUT OR ENGRAVE PVC/VINYL. Releases hydrogen chloride (HCl) gas - acutely toxic, immediately dangerous to life, and permanently damages laser optics and machine components."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ NEVER LASER CUT PVC/VINYL."])},
    },
    "ABS Plastic": {
        "engrave_vector": {0.0: dict(power=40, speed=100, passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Use only in extremely well-ventilated space. Not recommended for regular use.",
            warnings=["⚠ ABS releases styrene and toxic fumes when heated/burned. Full ventilation and fume extraction required.", "Consider substituting with a less-hazardous material."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ ABS cutting releases toxic fumes at unacceptable levels. Do not laser cut ABS."])},
    },
    "Carbon Fiber (CFRP)": {
        "engrave_vector": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A - see warnings",
            notes="",
            warnings=["⛔ Carbon fiber dust is a serious carcinogen. Laser engraving CFRP requires industrial-grade HEPA enclosure, P100 respirator, and is not recommended for hobby/shop use."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ Do not laser cut carbon fiber in a hobby/shop environment."])},
    },
    "HDPE / Polyethylene": {
        "engrave_vector": {0.0: dict(power=35, speed=150, passes=1, interval=0.12, air=False,
            focus="Top surface.",
            notes="Light engraving only. HDPE does not cut cleanly - it melts and re-fuses.",
            warnings=["HDPE cannot be cut - it melts back together. Engraving only.", "Fumes - ventilate."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ HDPE melts and re-fuses when laser cut - clean cuts are not achievable. Use CNC router for HDPE cutting."])},
    },
    "Polycarbonate (PC)": {
        "engrave_vector": {0.0: dict(power=45, speed=80, passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="Surface marking only. PC discolors rather than engraving cleanly.",
            warnings=["Polycarbonate cannot be cut with diode laser - turns yellow/brown and doesn't cut through.", "Limited engraving quality."])},
        "cut": {0.0: dict(power=0, speed=0, passes=0, interval=0, air=False,
            focus="N/A",
            notes="",
            warnings=["⛔ Polycarbonate does not cut cleanly with a diode laser - it discolors and melts without through-cutting."])},
    },
    "Felt / Fabric": {
        "engrave_vector": {0.0: dict(power=30, speed=150, passes=1, interval=0.10, air=False,
            focus="Top surface.",
            notes="",
            warnings=["Test synthetic fabrics first - some melt or ignite."])},
        "cut": {
            0.0625: dict(power=65, speed=40, passes=1, interval=0, air=True,
                focus="Fixed focus.",
                notes="",
                warnings=["Test first - some synthetics may be hazardous."]),
        },
    },
}


def get_laser_settings(laser_model: str, material_name: str, operation: str, thickness_in: float) -> dict:
    """
    Look up laser settings for a given laser model / material / operation combination.

    Applies the speed and power scaling factors for non-14W lasers.
    If the exact thickness isn't in the table, uses the nearest available.

    Returns a dict with keys: power, speed, passes, interval, air, focus, notes, warnings
    Returns None if the combination is not supported.
    """
    op_key_map = {
        "Engrave - Vector / Text / Logo": "engrave_vector",
        "Engrave - Photo / Grayscale":    "engrave_photo",
        "Engrave - Deep / Dark Fill":     "engrave_deep",
        "Cut":                             "cut",
    }
    op_key = op_key_map.get(operation)
    if not op_key:
        return None

    mat_data = _BASE_14W.get(material_name)
    if not mat_data:
        return None

    op_data = mat_data.get(op_key)
    if not op_data:
        # Fall back to vector engrave for photo/deep if not explicitly defined
        if op_key in ("engrave_photo", "engrave_deep"):
            op_data = mat_data.get("engrave_vector")
        if not op_data:
            return None

    # For engraving, thickness is always 0
    if op_key != "cut":
        params = op_data.get(0.0)
        if not params:
            params = list(op_data.values())[0]
    else:
        # Find nearest thickness entry
        available = sorted(op_data.keys())
        if not available:
            return None
        nearest = min(available, key=lambda t: abs(t - thickness_in))
        params = op_data[nearest]

    if not params:
        return None

    # Zero power means "not capable" - return as-is (UI will render warnings)
    if params["power"] == 0:
        return dict(params, speed_ipm=0)

    # Apply laser model scaling
    speed_scale = LASER_SPEED_SCALE.get(laser_model, 1.0)
    power_scale  = LASER_POWER_SCALE.get(laser_model, 1.0)

    # Scale speed and power, then clamp
    scaled_speed = min(300, max(10, round(params["speed"] * speed_scale)))
    scaled_power = min(100, max(1,  round(params["power"] * power_scale)))

    # For 7W, passes may need to increase to compensate for lower power
    passes = params["passes"]
    if laser_model.startswith("7W") and scaled_power >= 100:
        passes = round(passes * 1.5)

    # Cutting below 10 IPM is a fire hazard - cap and warn
    extra_warnings = list(params.get("warnings", []))
    if op_key == "cut" and scaled_speed < 10:
        scaled_speed = 10
        extra_warnings.insert(0, "⚠ Minimum safe cutting speed is 10 IPM - speed has been clamped. Add more passes if needed.")

    return {
        "power":      scaled_power,
        "speed_ipm":  scaled_speed,
        "passes":     passes,
        "interval":   params.get("interval", 0.0),
        "air":        params.get("air", False),
        "focus":      params.get("focus", ""),
        "notes":      params.get("notes", ""),
        "warnings":   extra_warnings,
    }
