"""
Tuned for: Sienci AltMill with 2.2kW 220V spindle (10,000 RPM min, 24,000 RPM max)

Verification (1/4" tool at 65th percentile):
  MDF / softwood:   ~20,000 RPM  (Sienci recommends 20,000)
  Hardwood:         ~17,500 RPM  (Sienci recommends 18,000)
  Aluminum 6061:    ~16,700 RPM  (Sienci recommends 15,000-18,000)

Aluminum chip load note
-----------------------
chipload_factor for aluminum is tuned for SINGLE-FLUTE tooling (correct choice
at router spindle speeds). If using a 2-flute, halve the chip load factor.
"""

from models import Material, Tool, Operation

# ---------------------------------------------------------------------------
# Default Materials
# ---------------------------------------------------------------------------

DEFAULT_MATERIALS: list[Material] = [

    # ── Wood ──────────────────────────────────────────────────────────────
    Material(
        name="MDF",
        category="wood",
        hardness=3.0,
        sfm_min=1100,
        sfm_max=1500,
        chipload_factor=1.2,
        notes="Very dusty - HEPA dust collection essential. Formaldehyde off-gassing "
              "- ventilate well. Uniform surface holds detail consistently.",
    ),
    Material(
        name="Plywood (Baltic Birch)",
        category="wood",
        hardness=3.5,
        sfm_min=1000,
        sfm_max=1400,
        chipload_factor=1.1,
        notes="Glue layers dull carbide faster than solid wood. Compression bits "
              "strongly recommended for clean top and bottom faces.",
    ),
    Material(
        name="Softwood (Pine / Cedar)",
        category="wood",
        hardness=2.5,
        sfm_min=1100,
        sfm_max=1500,
        chipload_factor=1.3,
        notes="Resinous woods foul tooling quickly - clean bits between runs. "
              "High chip load prevents burning.",
    ),
    Material(
        name="Hardwood (Oak / Maple)",
        category="wood",
        hardness=6.0,
        sfm_min=900,
        sfm_max=1300,
        chipload_factor=0.95,
        notes="Dense grain needs sharp tooling. Climb-cut for finish passes to "
              "reduce tearout. Blue or brown chips indicate excessive heat.",
    ),
    Material(
        name="Hardwood (Walnut / Cherry)",
        category="wood",
        hardness=5.5,
        sfm_min=950,
        sfm_max=1350,
        chipload_factor=1.0,
        notes="Oily grain can cause chip re-welding. Upcut spiral preferred for "
              "chip evacuation. Fine-grained - holds detail very well.",
    ),

    # ── Plastic ───────────────────────────────────────────────────────────
    Material(
        name="Acrylic (Cast)",
        category="plastic",
        hardness=4.5,
        sfm_min=1100,
        sfm_max=1600,
        chipload_factor=1.0,
        notes="Keep chip load high to prevent heat build-up and melting. "
              "Single-flute O-flute tools strongly recommended. Air blast helps.",
    ),
    Material(
        name="Acrylic (Extruded)",
        category="plastic",
        hardness=4.0,
        sfm_min=900,
        sfm_max=1400,
        chipload_factor=0.95,
        notes="More prone to melting than cast. Multiple lighter passes preferred. "
              "O-flute or single-flute tooling only.",
    ),
    Material(
        name="HDPE",
        category="plastic",
        hardness=3.5,
        sfm_min=1000,
        sfm_max=1400,
        chipload_factor=1.15,
        notes="Excellent machinability. Chips can re-weld if chip evacuation is "
              "poor - air blast essential.",
    ),

    # ── Metal ─────────────────────────────────────────────────────────────
    Material(
        name="Aluminum (6061)",
        category="metal",
        hardness=8.0,
        sfm_min=900,
        sfm_max=1200,
        chipload_factor=1.50,
        notes="chipload_factor tuned for single-flute tooling - correct choice at "
              "router spindle speeds. If using 2-flute, halve to 0.75. "
              "Use WD-40 or cutting oil - mandatory for multi-pass work. "
              "Climb milling only. Light fast passes preferred over heavy slow ones.",
    ),
    Material(
        name="Aluminum (Cast)",
        category="metal",
        hardness=6.5,
        sfm_min=700,
        sfm_max=1000,
        chipload_factor=1.30,
        notes="chipload_factor tuned for single-flute tooling. If using 2-flute, "
              "halve to 0.65. More abrasive than 6061 - shorter tool life. "
              "Use cutting fluid.",
    ),
    Material(
        name="Brass (360)",
        category="metal",
        hardness=7.0,
        sfm_min=700,
        sfm_max=1100,
        chipload_factor=0.60,
        notes="Free-machining alloy. Fine sharp chips - safety glasses mandatory. "
              "No coolant required but WD-40 improves finish.",
    ),

    # ── Foam ──────────────────────────────────────────────────────────────
    Material(
        name="Foam (Tooling / EPS)",
        category="foam",
        hardness=1.0,
        sfm_min=1200,
        sfm_max=1800,
        chipload_factor=2.5,
        notes="Virtually no cutting force. Speed limited by machine acceleration. "
              "High feed rates reduce surface melt on EPS.",
    ),

    # ── Composite ─────────────────────────────────────────────────────────
    Material(
        name="Carbon Fiber (CFRP)",
        category="composite",
        hardness=9.0,
        sfm_min=700,
        sfm_max=1100,
        chipload_factor=0.45,
        notes="HAZARDOUS DUST - P100 respirator and HEPA extraction mandatory. "
              "Diamond-coated or solid carbide tooling required. Wet cutting preferred.",
    ),
    Material(
        name="G10 / FR4 (PCB)",
        category="composite",
        hardness=7.5,
        sfm_min=700,
        sfm_max=1000,
        chipload_factor=0.55,
        notes="Very abrasive - carbide only, expect shorter tool life. "
              "Silica dust hazard - use dust extraction and a respirator.",
    ),
]

# ---------------------------------------------------------------------------
# Default Tools
# ---------------------------------------------------------------------------

DEFAULT_TOOLS: list[Tool] = [

    # ── Sienci Labs tools ─────────────────────────────────────────────────
    Tool(
        name="Surfacing Bit 22mm",
        tool_type="surfacing",
        diameter=0.866,
        flutes=2,
        material="carbide",
        max_doc_ratio=0.06,
        brand="Sienci Labs",
        notes="d22*12*D1/4*46L 2T. Wasteboard and slab flattening only. "
              "Run at 18,000-20,000 RPM regardless of calculated value. "
              "Max DOC: 1.5mm (0.06\"). 45% stepover. Not for profiling.",
    ),
    Tool(
        name="V-Bit 60 deg",
        tool_type="v_bit",
        diameter=0.590,
        flutes=2,
        material="carbide",
        max_doc_ratio=0.3,
        brand="Sienci Labs",
        notes="d15*17*D1/4*49L 2T. 60 degree included angle. V-carving, "
              "engraving, lettering, chamfering.",
    ),
    Tool(
        name="Flat End Mill",
        tool_type="end_mill",
        diameter=0.25,
        flutes=2,
        material="carbide",
        max_doc_ratio=1.0,
        brand="Sienci Labs",
        notes="d1/4*1*D1/4*2.5L 2T. General purpose 1/4\" 2-flute for wood, "
              "MDF, plywood, plastics. 1\" cutting length.",
    ),
    Tool(
        name="Single Flute Upcut",
        tool_type="end_mill",
        diameter=0.25,
        flutes=1,
        material="carbide",
        max_doc_ratio=1.0,
        brand="Sienci Labs",
        notes="d1/4*3/4*D1/4*2.5L 1T. For aluminum, acrylic, foam, plastics. "
              "Single flute maximizes chip clearance at high RPM. 3/4\" cutting length.",
    ),
    Tool(
        name="Single Flute Upcut",
        tool_type="end_mill",
        diameter=0.125,
        flutes=1,
        material="carbide",
        max_doc_ratio=1.0,
        brand="Sienci Labs",
        notes="1/8\" single flute upcut. For aluminum, acrylic, foam, plastics. "
              "Requires 1/8\" ER20 collet or 1/4\"-to-1/8\" collet adapter.",
    ),
    Tool(
        name="Flat End Mill",
        tool_type="end_mill",
        diameter=0.125,
        flutes=2,
        material="carbide",
        max_doc_ratio=1.0,
        brand="Sienci Labs",
        notes="1/8\" 2-flute flat carbide end mill. For detail work, small features, "
              "inlays. Requires 1/8\" ER20 collet or adapter.",
    ),

    # ── Generic carbide tools ─────────────────────────────────────────────
    Tool(name="Flat End Mill", tool_type="end_mill", diameter=0.25,  flutes=3, material="carbide", max_doc_ratio=1.0,
         notes="3-flute for better finish in hardwood. Not for aluminum."),
    Tool(name="Flat End Mill", tool_type="end_mill", diameter=0.375, flutes=2, material="carbide", max_doc_ratio=1.0),
    Tool(name="Flat End Mill", tool_type="end_mill", diameter=0.375, flutes=3, material="carbide", max_doc_ratio=1.0),
    Tool(name="Flat End Mill", tool_type="end_mill", diameter=0.5,   flutes=2, material="carbide", max_doc_ratio=1.0),
    Tool(name="Flat End Mill", tool_type="end_mill", diameter=0.5,   flutes=4, material="carbide", max_doc_ratio=1.0),
    Tool(name="Flat End Mill", tool_type="end_mill", diameter=0.25,  flutes=2, material="hss",     max_doc_ratio=0.75,
         notes="HSS - advisor automatically applies 50% SFM reduction vs carbide."),
    Tool(name="O-Flute (Plastic / Aluminum)", tool_type="end_mill",  diameter=0.25, flutes=1, material="carbide", max_doc_ratio=1.0,
         notes="Single-flute O-flute. Best chip evacuation for plastics and aluminum."),

    # ── Ball Nose ─────────────────────────────────────────────────────────
    Tool(name="Ball Nose", tool_type="ball_nose", diameter=0.125, flutes=2, material="carbide", max_doc_ratio=0.5),
    Tool(name="Ball Nose", tool_type="ball_nose", diameter=0.25,  flutes=2, material="carbide", max_doc_ratio=0.5),
    Tool(name="Ball Nose", tool_type="ball_nose", diameter=0.375, flutes=2, material="carbide", max_doc_ratio=0.5),
    Tool(name="Ball Nose", tool_type="ball_nose", diameter=0.5,   flutes=2, material="carbide", max_doc_ratio=0.5),

    # ── V-Bits (generic) ─────────────────────────────────────────────────
    Tool(name="V-Bit 30 deg", tool_type="v_bit", diameter=0.375, flutes=2, material="carbide", max_doc_ratio=0.2,
         notes="30 degree included angle - fine detail lettering and inlays."),
    Tool(name="V-Bit 90 deg", tool_type="v_bit", diameter=0.5,   flutes=2, material="carbide", max_doc_ratio=0.3,
         notes="90 degree included angle - wider V-carving and chamfering."),

    # ── Engraving ────────────────────────────────────────────────────────
    Tool(name="Engraving Bit 0.1mm tip", tool_type="engraving", diameter=0.125, flutes=1, material="carbide", max_doc_ratio=0.1,
         notes="Micro-engraving. Very low feed rates. Fragile - do not plunge aggressively."),
    Tool(name="Engraving Bit 0.2mm tip", tool_type="engraving", diameter=0.125, flutes=1, material="carbide", max_doc_ratio=0.15),

    # ── Drill Bits ───────────────────────────────────────────────────────
    Tool(name="Drill Bit", tool_type="drill", diameter=0.125, flutes=2, material="carbide", max_doc_ratio=5.0,
         notes="Peck drilling recommended for depths greater than 3x diameter."),
    Tool(name="Drill Bit", tool_type="drill", diameter=0.25,  flutes=2, material="carbide", max_doc_ratio=5.0),

    # ── Specialty ────────────────────────────────────────────────────────
    Tool(name="Compression Bit", tool_type="end_mill", diameter=0.25, flutes=2, material="carbide", max_doc_ratio=1.0,
         notes="Up/down shear for clean top and bottom surfaces on plywood and sheet goods. "
               "Full-depth pass preferred to engage both shear directions."),
]

# ---------------------------------------------------------------------------
# Operations
# ---------------------------------------------------------------------------

OPERATIONS: list[Operation] = [
    Operation(
        name="Pocketing (Roughing)",
        op_type="pocketing",
        doc_factor=0.50,
        feed_factor=1.00,
        stepover_pct=45,
        notes="Adaptive or trochoidal clearing preferred if your CAM supports it.",
    ),
    Operation(
        name="Pocketing (Finishing)",
        op_type="pocketing",
        doc_factor=0.20,
        feed_factor=0.80,
        stepover_pct=10,
        notes="Light stepover for smooth floor finish.",
    ),
    Operation(
        name="Contour / Profile (Roughing)",
        op_type="contour",
        doc_factor=0.50,
        feed_factor=1.00,
        stepover_pct=40,
        notes="Leave 0.010-0.020\" stock for finishing pass.",
    ),
    Operation(
        name="Contour / Profile (Finishing)",
        op_type="contour",
        doc_factor=0.80,
        feed_factor=0.85,
        stepover_pct=0,
        notes="Full depth if possible. Climb milling gives better surface finish.",
    ),
    Operation(
        name="Surfacing / Flattening",
        op_type="pocketing",
        doc_factor=0.06,
        feed_factor=1.10,
        stepover_pct=45,
        notes="Use with surfacing bit. Very shallow DOC (0.5-1.5mm). "
              "Multiple light passes preferred over one heavy pass.",
    ),
    Operation(
        name="Drilling",
        op_type="drilling",
        doc_factor=1.00,
        feed_factor=0.40,
        stepover_pct=0,
        notes="Use peck drilling (0.5-1x diameter per peck) for depths over 3x diameter.",
    ),
    Operation(
        name="3D Carving (Roughing)",
        op_type="carving",
        doc_factor=0.40,
        feed_factor=0.90,
        stepover_pct=40,
        notes="Ball-nose recommended. Large stepover for speed. Leave 0.020-0.040\" stock.",
    ),
    Operation(
        name="3D Carving (Finishing)",
        op_type="carving",
        doc_factor=0.10,
        feed_factor=0.75,
        stepover_pct=8,
        notes="Tight stepover for fine surface quality.",
    ),
    Operation(
        name="V-Carving",
        op_type="v_carving",
        doc_factor=0.30,
        feed_factor=0.70,
        stepover_pct=0,
        notes="Depth controlled by feature width in CAM - DOC shown is a guideline only.",
    ),
    Operation(
        name="Engraving",
        op_type="v_carving",
        doc_factor=0.10,
        feed_factor=0.50,
        stepover_pct=0,
        notes="Very shallow passes only. Keep spindle speed high and feed conservative.",
    ),
    Operation(
        name="Slotting (Full Width)",
        op_type="pocketing",
        doc_factor=0.25,
        feed_factor=0.55,
        stepover_pct=100,
        notes="Worst-case chip evacuation. Consider trochoidal path in CAM instead.",
    ),
]

OPERATION_MAP: dict[str, Operation] = {op.name: op for op in OPERATIONS}
