# CNC & Laser Feed/Speed Advisor  v2.0

A single desktop application covering Sienci Labs AltMill CNC Machine and J-Tech Photonics Laser Attachments.
Switch modes with one click in the title bar - each mode remembers its own history and library.

## Supported J-Tech Laser Models

| Model | Best For | Cutting Ability |
| 7W+ | Fine detail / photo engraving | Very thin material only (balsa, cardstock) |
| 14W+ Engraving + light cutting | Up to 1/4" birch/pine/MDF |
| 24W Quad PRO | Cutting monster + engraving | Up to 3/8" wood, 1/4" acrylic |
| 44W Octo PRO | High-speed production | Thick materials at speed |
| 64W 3-in-1 PRO | All-in-one | Maximum capability |

## Requirements

Python 3.10 minimum, with standard library only.

# Run directly - no virtual environment needed
python main.py

# CNC Mode - How It Works

1. Select Material -> Tool -> Operation
2. Toggle conservative mode for first-run safety margin
3. Press Generate
4. Review the 4 parameter cards (RPM, Feed, DOC, Stepover)
5. Rate with 🟢/🟡/🔴 after cutting - next time that combo appears, your rated history shows as a hint

## Laser Mode - How It Works

1. Select your laser model (default = 14W Dual PRO SI)
2. Select material - hazardous materials are blocked automatically
3. Select operation - Vector Engrave, Photo Engrave, Deep Fill, or Cut
4. For cut select the material thickness
5. Toggle Air Assist Available - affects warnings if OFF for cutting
6. Press generate
7. Review Power %, Speed (IPM), Passes, Line Interval, and the G-code snippet