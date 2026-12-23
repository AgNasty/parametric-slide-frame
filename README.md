# Parametric 3D-Printed Gallery Frame

**Live Web App (Zero Installs):** https://agnasty.github.io/parametric-slide-frame/

A free, parametric generator for **support-free, glue-free push-fit `45°` mitered picture frames** — designed to print on standard `256 × 256 mm` (or smaller) 3D printers and **discretely balance uneven margins** on kids' art, watercolors, or prints **without cutting the paper**.

## Key Features
- **Zero-Install Browser STL Generator (Manifold 3D WASM):** Open the [live web page](https://agnasty.github.io/parametric-slide-frame/), enter your paper size & margins, preview in **Front / Back / 3D Orbit View**, and download watertight push-fit STLs directly — **no Blender, Python, or terminal required**.
- **Hidden Offset Paper Pocket:** Automatically compensates for uneven Left/Right/Top/Bottom white margins (with face-down print mirroring handled automatically) so the front window shows an **equal, balanced border** on all 4 sides.
- **Hard `3.0 mm` Minimum Front Lip:** Auto-clamps the viewing window so artwork can never fall out the front, even if margins are set to `0`.
- **Rock-Solid Glue-Free Push-Fit (`0.04 mm`/side default):**
  - **`Solid Rear-Drop` (default, strongest):** Full `12.0 mm` solid `45°` mitered rails on all 4 sides with **4× outer bow-tie corner keys** and **4× triangulated `8.6 mm` corner gussets** (zero racking).
  - **Optional `Side Slide-In Slot`:** Open left or right edge with a locked edge cap for frequent art swaps without removing the backing bar.
  - **Split-Rail Reinforcement (`> bed max`):** `220 mm` **4-lug push-fit `frame_cleat.stl`** bridges the top center seam, `160 mm` **4-lug `bottom_splint.stl`** locks the bottom seam, and a **`40 mm` 3-finger twin-dovetail splice** locks oversized central crossbars.
- **Flush Recessed `45°` French Cleat Wall Mount:** Prints flat with zero supports (`0 mm` wall gap, no bottom spacer needed).

---

## Using the Live Web Page
1. Go to **https://agnasty.github.io/parametric-slide-frame/**
2. Lay your artwork **right-side up facing you** and enter:
   - Paper **Width × Height** (mm)
   - White margins on **Left, Right, Top, Bottom** (mm)
   - Desired **Visible White Border** (mm; `0` = borderless)
3. Choose **`Solid Rear-Drop`** (strongest) or **`Side Slide-In Slot`**, and your printer bed size (`256×256` straight or diagonal `320 mm`, `220×220`, or `180×180`).
4. Wait for the green **`✓ In-browser Manifold 3D engine ready`** message and click **`Download Exact Push-Fit STLs (.zip)`**.

---

## Optional: Blender CLI (`--save-blend`)
Use **`Copy Blender CLI Command (--save-blend)`** on the web page if you want to inspect an assembled `frame_assembly.blend` locally (requires **Blender 4.0+**, tested on Blender 5.3):

```powershell
blender --background --python generate_frame.py -- `
    --paper-w 375 --paper-h 280 `
    --margin-l 16 --margin-r 8 --margin-t 23 --margin-b 22 `
    --visible-border 3.5 --frame-z 12 --slot-z 1.0 `
    --load-mode rear_drop --tolerance 0.04 --bed-max 320 `
    --save-blend --out-dir ./frame_375x280
```

| Flag | Default | Description |
|---|---:|---|
| `--paper-w` / `--paper-h` | `375.0` / `280.0` | Full paper width / height (mm) |
| `--margin-l/r/t/b` | `16` / `8` / `23` / `22` | White margins on paper facing right-side up (mm) |
| `--visible-border` | `3.5` | Equal visible white border around art (mm; auto-clamped for ≥ `3.0 mm` lip) |
| `--min-rail` | `11.5` | Minimum solid outer rail width around pocket (mm) |
| `--frame-z` | `12.0` | Total frame thickness (mm) |
| `--slot-z` | `1.0` | Paper recess depth (mm; `1.0` for photos/sheets, `2.4` with backer board) |
| `--cleat-z` | `6.0` | French cleat thickness (mm) |
| `--tolerance` | `0.04` | Per-side dovetail push-fit clearance (mm; `0.04` = P2S glue-free push-fit) |
| `--load-mode` | `rear_drop` | `rear_drop` (solid 4-wall frame) or `slide` (open side slot + edge cap) |
| `--bed-max` | `250.0` | Max single-rail length before auto-splitting (mm; use `320` for diagonal P2S) |
| `--save-blend` | off | Also save an assembled `frame_assembly.blend` |

---

## Recommended Print Settings
- **Orientation:** Print all rails **face-down** (`Z = 0` on the build plate) for a clean front surface.
- **Supports:** **None (`0` supports)** on all parts.
- **Walls & Infill:** `0.20 mm` layer height, **3 wall loops**, **10% Lateral Honeycomb (`90°`)**, Cross Hatch, or Rectilinear infill.
- **Oversized Rails (`> bed max`):** Rotate `rail_left.stl` and `rail_right.stl` **`45°` diagonally** on a `256 × 256 mm` plate.

## License
MIT
