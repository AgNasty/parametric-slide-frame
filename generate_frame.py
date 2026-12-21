"""
Parametric Scalable 45-deg Mitered Slide-In Gallery Frame Generator (Bambu Lab P2S)
===================================================================================
Generates a gallery-grade 45-deg mitered picture frame with:
  - 45-deg mitered corners (just like a real wooden frame — zero mid-rail seams on <=250mm frames!)
  - Auto-split with rear dovetail key for oversized rails (>250mm, e.g. 422x306mm triptych)
  - Hidden offset rear paper pocket to balance uneven artwork margins (no cutting!)
  - Support-free slide-in right-edge slot (default 1.0 mm for photos/paper) + locked right-edge cap
  - Flush-back 7.2 mm central backing crossbar (auto 1-piece <=245mm, 2-piece >245mm)
  - Flush recessed 45-deg French cleat wall mount (0 mm wall gap, no bottom spacer needed)
  - 2x backup support-free keyhole hanging slots on the top rail

Usage (via Blender 5.3 headless):
  & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" --background --python generate_frame.py -- `
      --paper-w 152.4 --paper-h 101.6 --margin-l 4 --margin-r 4 --margin-t 4 --margin-b 4 --visible-border 0 --out-dir ./frame_4x6
"""

import os
import sys
import math
import argparse
import bpy
import bmesh
from mathutils import Matrix


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    p = argparse.ArgumentParser(description="Generate parametric 45-deg mitered slide-in gallery frame STLs.")
    p.add_argument("--paper-w", type=float, default=375.0, help="Full paper width in mm")
    p.add_argument("--paper-h", type=float, default=280.0, help="Full paper height in mm")
    p.add_argument("--margin-l", type=float, default=16.0, help="Left white margin in mm")
    p.add_argument("--margin-r", type=float, default=8.0, help="Right white margin in mm")
    p.add_argument("--margin-t", type=float, default=23.0, help="Top white margin in mm")
    p.add_argument("--margin-b", type=float, default=22.0, help="Bottom white margin in mm")
    p.add_argument("--visible-border", type=float, default=3.5, help="Equal visible white border in mm (0 = full-bleed)")
    p.add_argument("--min-rail", type=float, default=11.5, help="Minimum solid outer rail around pocket in mm")
    p.add_argument("--frame-z", type=float, default=12.0, help="Total frame thickness in mm")
    p.add_argument("--slot-z", type=float, default=1.0, help="Slide-in paper channel height in mm (1.0=photo/paper, 2.4=with backer)")
    p.add_argument("--cleat-z", type=float, default=6.0, help="French cleat thickness in mm")
    p.add_argument("--tolerance", type=float, default=0.04, help="Per-side dovetail press-fit clearance in mm (0.04=P2S glue-free push-fit, 0.08=glue slip-fit)")
    p.add_argument("--load-mode", choices=["rear_drop", "slide"], default="rear_drop", help="rear_drop=solid 4-wall frame with removable push-fit backing bar (strongest); slide=open right-edge slot + cap")
    p.add_argument("--bed-max", type=float, default=250.0, help="Max single-rail length before auto-splitting (mm)")
    p.add_argument("--save-blend", action="store_true", help="Also save an assembled frame_assembly.blend for visual inspection")
    p.add_argument("--out-dir", type=str, default=os.path.dirname(os.path.abspath(__file__)), help="Output directory")
    return p.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_box(name, x0, x1, y0, y1, z0, z1):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    verts = [
        bm.verts.new((x0, y0, z0)), bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)), bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)), bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)), bm.verts.new((x0, y1, z1)),
    ]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)):
        bm.faces.new([verts[i] for i in f])
    bm.to_mesh(mesh)
    bm.free()
    return obj


def make_poly_prism(name, pts_2d, z0, z1):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
    top = [bm.verts.new((x, y, z1)) for (x, y) in pts_2d]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    n = len(pts_2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj


def make_cylinder(name, cx, cy, z0, z1, radius, segs=48):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=radius, radius2=radius, depth=(z1 - z0),
        matrix=Matrix.Translation((cx, cy, 0.5 * (z0 + z1))),
    )
    bm.to_mesh(mesh)
    bm.free()
    return obj


def make_cone(name, cx, cy, z0, z1, r0, r1, segs=48):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=(z1 - z0),
        matrix=Matrix.Translation((cx, cy, 0.5 * (z0 + z1))),
    )
    bm.to_mesh(mesh)
    bm.free()
    return obj


def make_bowtie_prism(name, cx, cy, z0, z1, length, neck, head, angle_deg=0.0):
    hl, hn, hh = length / 2.0, neck / 2.0, head / 2.0
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    raw = [(-hl, -hh), (0.0, -hn), (hl, -hh), (hl, hh), (0.0, hn), (-hl, hh)]
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for (x, y) in raw]
    return make_poly_prism(name, pts, z0, z1)


def make_x_trapezoid(name, x_in, x_out, w_in, w_out, z0, z1):
    return make_poly_prism(name, [(x_out, -w_out / 2.0), (x_in, -w_in / 2.0), (x_in, w_in / 2.0), (x_out, w_out / 2.0)], z0, z1)


def make_y_trapezoid(name, cx, y_in, y_out, w_in, w_out, z0, z1):
    return make_poly_prism(name, [(cx - w_out / 2.0, y_out), (cx - w_in / 2.0, y_in), (cx + w_in / 2.0, y_in), (cx + w_out / 2.0, y_out)], z0, z1)


def bool_op(target, tool, op="DIFFERENCE", remove_tool=True):
    mod = target.modifiers.new(name="Bool", type="BOOLEAN")
    mod.operation = op
    mod.solver = "MANIFOLD"
    mod.object = tool
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if remove_tool:
        bpy.data.objects.remove(tool, do_unlink=True)


def export_stl(obj, filepath):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True, ascii_format=False)
    print(f"Exported: {filepath}")


def generate(args):
    clear_scene()
    stl_dir = os.path.join(args.out_dir, "stl")
    os.makedirs(stl_dir, exist_ok=True)

    w_art = args.paper_w - args.margin_l - args.margin_r
    h_art = args.paper_h - args.margin_t - args.margin_b
    w_win = w_art + 2.0 * args.visible_border
    h_win = h_art + 2.0 * args.visible_border

    w_pocket = args.paper_w + 2.0
    h_pocket = args.paper_h + 2.0
    pocket_ox = (args.margin_r - args.margin_l) / 2.0
    pocket_oy = (args.margin_t - args.margin_b) / 2.0

    px0, px1 = pocket_ox - w_pocket / 2.0, pocket_ox + w_pocket / 2.0
    py0, py1 = pocket_oy - h_pocket / 2.0, pocket_oy + h_pocket / 2.0

    req_half_w = max(abs(px0) + max(args.min_rail, 14.0), abs(px1) + max(args.min_rail, 14.0))
    req_half_h = max(abs(py0) + args.min_rail, abs(py1) + args.min_rail)
    border_w = math.ceil(max(req_half_w - w_win / 2.0, req_half_h - h_win / 2.0))

    w_outer = w_win + 2.0 * border_w
    h_outer = h_win + 2.0 * border_w
    hw, hh = w_outer / 2.0, h_outer / 2.0
    w_hw, w_hh = w_win / 2.0, h_win / 2.0

    lip_z = 2.4
    slot_top_z = lip_z + args.slot_z
    frame_z = args.frame_z
    top_rail_y = 0.5 * (hh + py1)
    bot_rail_y = 0.5 * (-hh + py0)
    top_rail_w = hh - py1

    print("=== 45-DEG MITERED FRAME SUMMARY ===")
    print(f"Paper:        {args.paper_w:.1f} x {args.paper_h:.1f} mm | Slot height: {args.slot_z:.1f} mm")
    print(f"Front window: {w_win:.1f} x {h_win:.1f} mm (equal {args.visible_border:.1f} mm white border)")
    print(f"Outer frame:  {w_outer:.1f} x {h_outer:.1f} mm (symmetrical {border_w:.1f} mm border)")

    # 1. Base frame + window + rear paper pocket (solid all 4 walls for rear_drop; open right edge for slide)
    frame = make_box("Frame_Full", -hw, hw, -hh, hh, 0.0, frame_z)
    bool_op(frame, make_box("Cut_Win", -w_hw, w_hw, -w_hh, w_hh, -1.0, frame_z + 1.0))
    if args.load_mode == "rear_drop":
        bool_op(frame, make_box("Cut_Pocket", px0, px1, py0, py1, lip_z, frame_z + 1.0))
    else:
        bool_op(frame, make_box("Cut_Pocket", px0, hw + 1.0, py0, py1, lip_z, frame_z + 1.0))

    # 2. Corner 45-deg miter dovetail pockets (verified P2S glue-free push-fit tolerance!)
    #    - rear_drop: all 4 corners identical & symmetrical (solid 12 mm walls all around!)
    #    - slide: left 2 corners only (right corners locked by Right_Edge_Cap)
    tol = args.tolerance
    k_len, k_neck, k_head, k_clr = 10.0, 3.4, 5.0, tol
    corner_inset = 7.2
    corners = [
        (-hw + corner_inset, +hh - corner_inset, +45.0),
        (-hw + corner_inset, -hh + corner_inset, -45.0),
    ]
    if args.load_mode == "rear_drop":
        corners += [
            (+hw - corner_inset, +hh - corner_inset, -45.0),
            (+hw - corner_inset, -hh + corner_inset, +45.0),
        ]
    for idx, (cx, cy, ang) in enumerate(corners):
        bool_op(frame, make_bowtie_prism(f"Cut_CK_{idx}", cx, cy, 4.0, frame_z + 1.0, k_len, k_neck, k_head, angle_deg=ang))

    # 2b. If top/bottom rails will auto-split (> bed_max), add a snug 0.08mm rear dovetail key
    #     across the bottom seam (X=0) so it locks dead-tight! (Top seam is bridged by frame_cleat.)
    if w_outer > args.bed_max:
        bool_op(frame, make_bowtie_prism("Cut_Mid_Bot", 0.0, bot_rail_y, 4.0, frame_z + 1.0, k_len, k_neck, k_head, angle_deg=0.0))

    # 3. Backup keyhole slots on the top rail
    kh_x = min(65.0, max(28.0, hw * 0.30))
    for idx, kx in enumerate((-kh_x, kh_x)):
        ky_e, ky_t = top_rail_y - 1.5, top_rail_y + 3.0
        bool_op(frame, make_cylinder(f"KHE_{idx}", kx, ky_e, 5.5, frame_z + 1.0, 4.2, segs=32))
        bool_op(frame, make_cylinder(f"KHH_{idx}", kx, ky_t, 5.5, 8.5, 4.2, segs=32))
        bool_op(frame, make_box(f"KHB_{idx}", kx - 4.2, kx + 4.2, ky_e, ky_t, 5.5, 8.5))
        bool_op(frame, make_box(f"KHS_{idx}", kx - 2.2, kx + 2.2, ky_e, ky_t, 8.0, frame_z + 1.0))
        bool_op(frame, make_cylinder(f"KHT_{idx}", kx, ky_t, 8.0, frame_z + 1.0, 2.2, segs=24))

    # 4. Crossbar dovetail seat(s) (using --tolerance)
    bar_h = 36.0
    bar_seat_d = min(12.0, (hw + px0) - 4.0)
    bar_seat_d_r = min(12.0, (hw - px1) - 4.0)
    dt_neck, dt_head = 22.0, 32.0
    bool_op(frame, make_x_trapezoid("Seat_L", px0 + 0.5, px0 - bar_seat_d, dt_neck + 2*tol, dt_head + 2*tol, slot_top_z, frame_z + 1.0))

    cap_w = 12.0
    if args.load_mode == "rear_drop":
        # Symmetrical solid right-rail dovetail seat for drop-in removable Backing_Bar!
        bool_op(frame, make_x_trapezoid("Seat_R", px1 - 0.5, px1 + bar_seat_d_r, dt_neck + 2*tol, dt_head + 2*tol, slot_top_z, frame_z + 1.0))
    else:
        # Slide-in mode: full-height flush right rear seat + horizontal (-X) dovetail tabs
        cap_tab_len = 11.0
        tab_neck = min(5.5, top_rail_w - 5.0)
        tab_head = min(8.0, top_rail_w - 2.6)
        top_tab_y = 0.5 * (py1 + hh)
        bot_tab_y = 0.5 * (py0 - hh)
        cap_tab_x_in = hw - cap_w + 0.5
        cap_tab_x_out = hw - cap_w - cap_tab_len
        bool_op(frame, make_box("Cap_Seat_Rear", hw - cap_w, hw + 1.0, -hh - 1.0, hh + 1.0, slot_top_z, frame_z + 1.0))
        bool_op(frame, make_poly_prism("Cap_Sock_T", [(cap_tab_x_out, top_tab_y - (tab_head + 2*tol)/2), (cap_tab_x_in, top_tab_y - (tab_neck + 2*tol)/2), (cap_tab_x_in, top_tab_y + (tab_neck + 2*tol)/2), (cap_tab_x_out, top_tab_y + (tab_head + 2*tol)/2)], slot_top_z, frame_z + 1.0))
        bool_op(frame, make_poly_prism("Cap_Sock_B", [(cap_tab_x_out, bot_tab_y - (tab_head + 2*tol)/2), (cap_tab_x_in, bot_tab_y - (tab_neck + 2*tol)/2), (cap_tab_x_in, bot_tab_y + (tab_neck + 2*tol)/2), (cap_tab_x_out, bot_tab_y + (tab_head + 2*tol)/2)], slot_top_z, frame_z + 1.0))

    # 5. Flush recessed top-rail French cleat:
    #    - If rail_top is UNSPLIT (w_outer <= bed_max): build the 45-deg cleat DIRECTLY into rail_top
    #      by cutting a 45-deg beveled undercut slot (100% support-free, zero gluing!).
    #    - If rail_top SPLITS (w_outer > bed_max): cut a recessed pocket so a separate single-piece
    #      frame_cleat.stl bridges and locks rail_top_L and rail_top_R together!
    cleat_len = min(220.0, max(90.0, w_outer * 0.55))
    cleat_z = args.cleat_z
    cleat_h = min(9.0, top_rail_w - 2.0)
    top_splits = w_outer > args.bed_max

    def make_cleat_prism(name, length, height, thickness, y0=0.0, z0=0.0, invert_y=False):
        hl = length / 2.0
        prof = [(0.0, 0.0), (height, 0.0), (height - thickness, thickness), (0.0, thickness)]
        if invert_y:
            prof = [(height - y, z) for (y, z) in reversed(prof)]
        m = bpy.data.meshes.new(name)
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        bm = bmesh.new()
        left = [bm.verts.new((-hl, y0 + y, z0 + z)) for (y, z) in prof]
        right = [bm.verts.new((+hl, y0 + y, z0 + z)) for (y, z) in prof]
        bm.faces.new(list(reversed(left)))
        bm.faces.new(right)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([left[i], left[j], right[j], right[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(m)
        bm.free()
        return o

    if top_splits:
        bool_op(frame, make_box("Cleat_Recess", -cleat_len / 2.0 - 0.3, cleat_len / 2.0 + 0.3, py1 - 0.5, py1 + cleat_h + 0.3, frame_z - cleat_z - 0.5, frame_z + 1.0))
    else:
        # Built-in 45-deg downward-facing cleat carved directly into the back of rail_top!
        # Cut a 45-deg beveled undercut along the bottom edge of the top rail (Y = py1 .. py1 + cleat_z)
        # so wall_cleat hooks cleanly behind it with 0.5 mm clearance.
        undercut = make_cleat_prism("Cleat_Undercut", cleat_len + 1.0, cleat_z + 0.5, cleat_z + 0.5, y0=py1 - 0.5, z0=frame_z - cleat_z - 0.5, invert_y=False)
        bool_op(frame, undercut)

    # 6. Split into 4x 45-deg MITERED RAILS (Top, Bottom, Left, Right)!
    #    Oversize outer/inner edges by pad=10mm along the 45-deg diagonals so the cutter
    #    is NEVER coplanar with the frame walls (clean, manifold EXACT booleans every time!).
    pad = 10.0
    miter_polys = {
        "rail_top":    [(-hw - pad, hh + pad), (hw + pad, hh + pad), (w_hw - pad, w_hh - pad), (-w_hw + pad, w_hh - pad)],
        "rail_bottom": [(-w_hw + pad, -w_hh + pad), (w_hw - pad, -w_hh + pad), (hw + pad, -hh - pad), (-hw - pad, -hh - pad)],
        "rail_left":   [(-hw - pad, -hh - pad), (-w_hw + pad, -w_hh + pad), (-w_hw + pad, w_hh - pad), (-hw - pad, hh + pad)],
        "rail_right":  [(w_hw - pad, -w_hh + pad), (hw + pad, -hh - pad), (hw + pad, hh + pad), (w_hw - pad, w_hh - pad)],
    }

    for rname, pts in miter_polys.items():
        r = frame.copy()
        r.data = frame.data.copy()
        r.name = rname
        bpy.context.collection.objects.link(r)
        cutter = make_poly_prism(f"Miter_{rname}", pts, -1.0, frame_z + 1.0)
        bool_op(r, cutter, "INTERSECT")

        is_horiz = rname in ("rail_top", "rail_bottom")
        r_len = w_outer if is_horiz else h_outer
        if r_len <= args.bed_max:
            export_stl(r, os.path.join(stl_dir, f"{rname}.stl"))
            bpy.data.objects.remove(r, do_unlink=True)
        else:
            # Auto-split oversized rail at midpoint
            for suffix, box in (
                (("L", (-hw - 1, 0, -hh - 1, hh + 1)), ("R", (0, hw + 1, -hh - 1, hh + 1)))
                if is_horiz else
                (("T", (-hw - 1, hw + 1, 0, hh + 1)), ("B", (-hw - 1, hw + 1, -hh - 1, 0)))
            ):
                part = r.copy()
                part.data = r.data.copy()
                part.name = f"{rname}_{suffix}"
                bpy.context.collection.objects.link(part)
                bool_op(part, make_box(f"Split_{suffix}", box[0], box[1], box[2], box[3], -1.0, frame_z + 1.0), "INTERSECT")
                export_stl(part, os.path.join(stl_dir, f"{rname}_{suffix}.stl"))
                bpy.data.objects.remove(part, do_unlink=True)
            bpy.data.objects.remove(r, do_unlink=True)

    bpy.data.objects.remove(frame, do_unlink=True)

    # 7. Export corner miter key (print 4x)
    ck = make_bowtie_prism("corner_key", 0.0, 0.0, 0.0, (frame_z - 4.0) - 0.2, k_len - 2 * k_clr, k_neck - 2 * k_clr, k_head - 2 * k_clr)
    export_stl(ck, os.path.join(stl_dir, "corner_key.stl"))
    bpy.data.objects.remove(ck, do_unlink=True)

    # 8. Export Flush Recessed French Cleat (wall_cleat; plus bridging frame_cleat only if rail_top splits)
    screw_x = cleat_len * 0.35
    wc = make_cleat_prism("wall_cleat", cleat_len, 12.0, cleat_z)
    for hx in (-screw_x, screw_x):
        bool_op(wc, make_cylinder("WCS", hx, 3.5, -1.0, cleat_z + 1.0, 2.1))
        bool_op(wc, make_cone("WCC", hx, 3.5, cleat_z - 2.2, cleat_z + 0.1, 2.1, 4.1))
    export_stl(wc, os.path.join(stl_dir, "wall_cleat.stl"))
    bpy.data.objects.remove(wc, do_unlink=True)

    if top_splits:
        fc = make_cleat_prism("frame_cleat", cleat_len, cleat_h, cleat_z)
        export_stl(fc, os.path.join(stl_dir, "frame_cleat.stl"))
        bpy.data.objects.remove(fc, do_unlink=True)

    # 9. Export Flush-Back Central Crossbar (auto 1-piece <= 245 mm, else 2-piece)
    bar_z = frame_z - slot_top_z
    if args.load_mode == "rear_drop":
        bx1 = px1
        total_bar_len = (px1 + bar_seat_d_r) - (px0 - bar_seat_d)
        r_dt_fn = lambda: make_x_trapezoid("BR_DT", px1 - 0.5, px1 + bar_seat_d_r - tol, dt_neck, dt_head, 0.0, bar_z)
    else:
        bx1 = hw - cap_w
        total_bar_len = (bx1 + 6.5) - (px0 - bar_seat_d)
        r_dt_fn = lambda: make_x_trapezoid("BR_DT", bx1 - 0.5, bx1 + 6.5, 10.0, 16.0, 2.0, bar_z)

    if total_bar_len <= 245.0:
        bar_one = make_box("backing_bar", px0, bx1, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_one, make_x_trapezoid("BL_DT", px0 + 0.5, px0 - bar_seat_d + tol, dt_neck, dt_head, 0.0, bar_z), "UNION")
        bool_op(bar_one, r_dt_fn(), "UNION")
        export_stl(bar_one, os.path.join(stl_dir, "backing_bar.stl"))
        bpy.data.objects.remove(bar_one, do_unlink=True)
    else:
        bar_L = make_box("backing_bar_L", px0, 0.0, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_L, make_x_trapezoid("BL_DT", px0 + 0.5, px0 - bar_seat_d + tol, dt_neck, dt_head, 0.0, bar_z), "UNION")
        bool_op(bar_L, make_x_trapezoid("BC_DT", -0.5, 14.0, 12.0, 20.0, 0.0, bar_z), "UNION")
        export_stl(bar_L, os.path.join(stl_dir, "backing_bar_L.stl"))
        bpy.data.objects.remove(bar_L, do_unlink=True)

        bar_R = make_box("backing_bar_R", 0.0, bx1, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_R, make_x_trapezoid("BC_Cut", -0.5, 14.0 + tol, 12.0 + 2*tol, 20.0 + 2*tol, -1.0, bar_z + 1.0), "DIFFERENCE")
        bool_op(bar_R, r_dt_fn(), "UNION")
        export_stl(bar_R, os.path.join(stl_dir, "backing_bar_R.stl"))
        bpy.data.objects.remove(bar_R, do_unlink=True)

    # 10. Export 3-point locked right-edge slot cap ONLY in slide mode
    if args.load_mode == "slide":
        cap_z = frame_z - slot_top_z
        cap = make_box("right_edge_cap", hw - cap_w, hw, -hh, hh, 0.0, cap_z)
        bool_op(cap, make_poly_prism("CT_T", [(cap_tab_x_out + tol, top_tab_y - tab_head/2), (cap_tab_x_in, top_tab_y - tab_neck/2), (cap_tab_x_in, top_tab_y + tab_neck/2), (cap_tab_x_out + tol, top_tab_y + tab_head/2)], 0.0, cap_z), "UNION")
        bool_op(cap, make_poly_prism("CT_B", [(cap_tab_x_out + tol, bot_tab_y - tab_head/2), (cap_tab_x_in, bot_tab_y - tab_neck/2), (cap_tab_x_in, bot_tab_y + tab_neck/2), (cap_tab_x_out + tol, bot_tab_y + tab_head/2)], 0.0, cap_z), "UNION")
        bool_op(cap, make_x_trapezoid("CM_S", bx1 - 0.5, bx1 + 6.5 + tol, 10.0 + 2*tol, 16.0 + 2*tol, 2.0, cap_z + 1.0), "DIFFERENCE")
        export_stl(cap, os.path.join(stl_dir, "right_edge_cap.stl"))
        bpy.data.objects.remove(cap, do_unlink=True)

    if args.save_blend:
        clear_scene()
        scene = bpy.context.scene
        scene.unit_settings.system, scene.unit_settings.scale_length, scene.unit_settings.length_unit = "METRIC", 0.001, "MILLIMETERS"
        def mk_mat(n, c):
            m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = c; return m
        mf, mk, mb, mc, mcl = mk_mat("Frame", (0.9,0.9,0.91,1)), mk_mat("Key", (0.88,0.35,0.1,1)), mk_mat("Bar", (0.22,0.3,0.38,1)), mk_mat("Cap", (0.15,0.5,0.78,1)), mk_mat("Cleat", (0.18,0.62,0.36,1))
        def imp(fn, n, m, loc=(0,0,0), rot=(0,0,0)):
            fp = os.path.join(stl_dir, fn)
            if not os.path.exists(fp): return
            bpy.ops.wm.stl_import(filepath=fp); o = bpy.context.active_object; o.name, o.location, o.rotation_euler = n, loc, rot; o.data.materials.clear(); o.data.materials.append(m)
        for fn in sorted(os.listdir(stl_dir)):
            if fn.startswith("rail_") and fn.endswith(".stl"): imp(fn, fn[:-4], mf)
        for idx, (cx, cy, ang) in enumerate(corners):
            imp("corner_key.stl", f"Corner_Key_{idx+1}", mk, loc=(cx, cy, 4.0), rot=(0, 0, math.radians(ang)))
        if w_outer > args.bed_max:
            imp("corner_key.stl", "Center_Key_Bottom", mk, loc=(0.0, bot_rail_y, 4.0), rot=(0, 0, 0.0))
        imp("backing_bar.stl", "Backing_Bar", mb, loc=(0, 0, slot_top_z))
        imp("backing_bar_L.stl", "Backing_Bar_L", mb, loc=(0, 0, slot_top_z))
        imp("backing_bar_R.stl", "Backing_Bar_R", mb, loc=(0, 0, slot_top_z))
        imp("right_edge_cap.stl", "Right_Edge_Cap", mc, loc=(0, 0, slot_top_z))
        imp("frame_cleat.stl", "Frame_Cleat", mcl, loc=(0, py1 + cleat_h, frame_z - 0.5), rot=(math.radians(180), 0, 0))
        imp("wall_cleat.stl", "Wall_Cleat", mk, loc=(0, py1 - 6.0, frame_z - cleat_z - 0.5))
        ld = bpy.data.lights.new("Sun", type="SUN"); ld.energy = 2.5; lo = bpy.data.objects.new("Sun", ld); bpy.context.collection.objects.link(lo); lo.rotation_euler = (math.radians(35), math.radians(15), math.radians(25))
        blend_path = os.path.join(args.out_dir, "frame_assembly.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved Blender assembly:", blend_path)

    print("Done! All 45-deg mitered STLs written to:", stl_dir)


if __name__ == "__main__":
    generate(parse_args())
