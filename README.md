# Parametric Slide-In 3D-Printed Gallery Frame

A free, parametric Blender Python generator for **support-free, 4-piece slide-in picture frames** — designed to print on standard `256 × 256 mm` (or smaller) 3D printers and **discretely balance uneven margins** on kids' art, watercolors, or prints **without cutting the paper**.

## Key Features
- **Hidden Offset Paper Pocket:** Enter your paper's exact width/height and its uneven left/right/top/bottom white margins. The generator automatically shifts the rear paper pocket so the **front window shows an equal, balanced border** on all 4 sides — no trimming required.
- **True Side Slide-In (100% Support-Free):** Includes a slim `2.4 mm` right-edge slide-in slot with a **3-point locked right-edge cap** so you can glue the frame together permanently and still swap artwork anytime.
- **Interlocking Central Crossbar:** A 2-piece rear backing bar with integrated dovetail joints keeps heavy watercolor paper dead flat and locks the left & right halves together.
- **Hidden 45° French Cleat Wall Mount:** Prints flat with zero supports (`wall_cleat.stl`, `frame_cleat.stl`, and `bottom_spacer.stl` for dead-plumb hanging), plus **2× backup keyhole slots** on the top rail.

---

## Zero-Install Web UI (GitHub Pages Ready!)
Open **`index.html`** directly in any web browser (or enable **GitHub Pages** on your fork/repo → `Settings → Pages → Deploy from branch: main / root`):
- **No Blender, no Python, no installs required.**
- Enter paper dimensions, uneven margins, visible border, slide-in edge (Right/Left), and French cleat placement.
- View a live **Front / Back preview** with automatic printer bed-fit check (`256×256`, `220×220`, or `180×180 mm`).
- Click **Download All STLs (.zip)** to generate watertight binary STLs right in the browser.

---

## Requirements (Blender CLI Version)
- **Blender 4.0+** (free, open-source — tested on Blender 5.3; no extra Python packages needed)
- Any FDM 3D printer (default bed-fit check is `256 × 256 mm`)

---

## Quick Start

### 1. Standard 4×6 inch Photo (`152.4 × 101.6 mm`, borderless)
```powershell
blender --background --python generate_frame.py -- `
    --paper-w 152.4 --paper-h 101.6 `
    --margin-l 4 --margin-r 4 --margin-t 4 --margin-b 4 `
    --visible-border 0 `
    --out-dir ./frame_4x6
```

### 2. Asymmetric Kid's Art (`375 × 280 mm` paper with uneven margins)
```powershell
blender --background --python generate_frame.py -- `
    --paper-w 375 --paper-h 280 `
    --margin-l 16 --margin-r 8 --margin-t 23 --margin-b 22 `
    --visible-border 3.5 `
    --out-dir ./frame_art
```

*(On Windows, if `blender` is not on your `PATH`, use `& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"` instead of `blender`. On macOS/Linux, replace backticks `` ` `` with `\`.)*

---

## All CLI Parameters

| Flag | Default | Description |
|---|---:|---|
| `--paper-w` | `375.0` | Full paper width (mm) |
| `--paper-h` | `280.0` | Full paper height (mm) |
| `--margin-l` | `16.0` | Left white margin on paper (mm) |
| `--margin-r` | `8.0` | Right white margin on paper (mm) |
| `--margin-t` | `23.0` | Top white margin on paper (mm) |
| `--margin-b` | `22.0` | Bottom white margin on paper (mm) |
| `--visible-border` | `3.5` | Equal visible white border around art (mm; `0` = full-bleed) |
| `--min-rail` | `11.5` | Minimum solid outer rail width around pocket (mm) |
| `--frame-z` | `12.0` | Total frame thickness (mm) |
| `--slot-z` | `2.4` | Slide-in paper channel height (mm) |
| `--cleat-z` | `6.0` | French cleat thickness (mm) |
| `--out-dir` | `.` | Output directory (creates `<out-dir>/stl/`) |

---

## Recommended Print Settings
- **Orientation:** Print all 4 quadrants **face-down** (`Z = 0` on the build plate) for a smooth/textured front face.
- **Supports:** **None (0 supports)** on all parts.
- **Walls & Infill:** `0.20 mm` layer height, **3 wall loops**, **10–15% Lateral Honeycomb (at 90°)**, Cross Hatch, or Rectilinear infill.
- **Parts to Print:**
  - `frame_TL.stl`, `frame_TR.stl`, `frame_BL.stl`, `frame_BR.stl` (1× each)
  - `dovetail_key.stl` (**2×** — top & bottom seams)
  - `backing_bar_L.stl`, `backing_bar_R.stl` (1× each)
  - `right_edge_cap.stl` (1× — rotate 45° on bed if > 250 mm)
  - `wall_cleat.stl`, `frame_cleat.stl`, `bottom_spacer.stl` (1× each)

## Assembly
1. Lay the 4 frame quadrants face-down and press/glue the **2× `dovetail_key`** pieces into the top and bottom seams.
2. Interlock **`backing_bar_L`** and **`backing_bar_R`** and seat/glue the left dovetail into the left rail.
3. Seat/glue **`right_edge_cap`** into the top-right and bottom-right corner dovetails (locking into `backing_bar_R` in the middle). This leaves a clean `2.4 mm` slide-in slot underneath.
4. Glue **`frame_cleat`** (bevel facing **down**) onto the back of the top rail and **`bottom_spacer`** onto the back of the bottom rail.
5. Mount **`wall_cleat`** (bevel facing **up**) level on your wall with screws or Command strips, slide your artwork into the right edge, and hang!

## License
MIT
