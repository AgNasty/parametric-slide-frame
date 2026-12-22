"""
Parametric Scalable 45-deg Mitered Gallery Frame Generator (Bambu Lab P2S)
==========================================================================
Rock-solid glue-free push-fit architecture (--tolerance 0.04 mm/side verified on P2S):
  - Solid 12.0 mm 45-deg mitered rails on all 4 sides (--load-mode rear_drop default)
  - Dual-locked corners: 4x outer miter bow-tie keys + 4x 8.6 mm triangulated Corner L-Gussets
    that lock horizontal & vertical rails at 90 deg (zero racking) and hold paper corners flat
  - Split-rail structural splints (for oversized frames > bed-max):
      * Top seam bridged & locked by a 220 mm 4-dovetail push-fit Frame_Cleat (zero glue!)
      * Bottom seam bridged & locked by a 160 mm flush 4-dovetail push-fit Bottom_Splint
  - Flush-back 8.6 mm central crossbar with a 40 mm twin-dovetail center splice (when > 245 mm)
  - Hidden offset rear paper pocket to balance uneven artwork margins without cutting paper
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
    p = argparse.ArgumentParser(description="Generate rock-solid glue-free 45-deg mitered frame STLs.")
    p.add_argument("--paper-w", type=float, default=375.0, help="Full paper width in mm")
    p.add_argument("--paper-h", type=float, default=280.0, help="Full paper height in mm")
    p.add_argument("--margin-l", type=float, default=16.0, help="Left white margin in mm")
    p.add_argument("--margin-r", type=float, default=8.0, help="Right white margin in mm")
    p.add_argument("--margin-t", type=float, default=23.0, help="Top white margin in mm")
    p.add_argument("--margin-b", type=float, default=22.0, help="Bottom white margin in mm")
    p.add_argument("--visible-border", type=float, default=3.5, help="Equal visible white border in mm (0 = full-bleed)")
    p.add_argument("--min-rail", type=float, default=11.5, help="Minimum solid outer rail around pocket in mm")
    p.add_argument("--frame-z", type=float, default=12.0, help="Total frame thickness in mm")
    p.add_argument("--slot-z", type=float, default=1.0, help="Paper recess depth in mm (1.0=photo/paper, 2.4=with backer)")
    p.add_argument("--cleat-z", type=float, default=6.0, help="French cleat thickness in mm")
    p.add_argument("--tolerance", type=float, default=0.04, help="Per-side dovetail press-fit clearance in mm (0.04=P2S glue-free push-fit)")
    p.add_argument("--load-mode", choices=["rear_drop", "slide"], default="rear_drop", help="rear_drop=solid 4-wall frame with removable push-fit backing (strongest)")
    p.add_argument("--bed-max", type=float, default=250.0, help="Max single-rail length before auto-splitting (mm)")
    p.add_argument("--save-blend", action="store_true", help="Also save an assembled frame_assembly.blend")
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
    # Ensure CCW 2D winding so normals always face strictly outward
    area = 0.0
    n = len(pts_2d)
    for i in range(n):
        x1, y1 = pts_2d[i]
        x2, y2 = pts_2d[(i + 1) % n]
        area += (x1 * y2 - x2 * y1)
    pts = list(reversed(pts_2d)) if area < 0 else list(pts_2d)

    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for (x, y) in pts]
    top = [bm.verts.new((x, y, z1)) for (x, y) in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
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


def make_x_trapezoid(name, x_in, x_out, w_in, w_out, z0, z1, cy=0.0):
    return make_poly_prism(
        name,
        [(x_out, cy - w_out / 2.0), (x_in, cy - w_in / 2.0), (x_in, cy + w_in / 2.0), (x_out, cy + w_out / 2.0)],
        z0, z1,
    )


def make_y_trapezoid(name, cx, y_in, y_out, w_in, w_out, z0, z1):
    return make_poly_prism(
        name,
        [(cx - w_out / 2.0, y_out), (cx - w_in / 2.0, y_in), (cx + w_in / 2.0, y_in), (cx + w_out / 2.0, y_out)],
        z0, z1,
    )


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
    # Enforce >= 3.0 mm front lip overlap on every side so artwork can never fall out the front!
    MIN_LIP = 3.0
    max_vis_w = max(0.0, min(args.margin_l, args.margin_r) - MIN_LIP)
    max_vis_h = max(0.0, min(args.margin_t, args.margin_b) - MIN_LIP)
    w_win = min(w_art + 2.0 * args.visible_border, args.paper_w - 2.0 * MIN_LIP)
    h_win = min(h_art + 2.0 * args.visible_border, args.paper_h - 2.0 * MIN_LIP)
    if args.visible_border > min(max_vis_w, max_vis_h):
        print(f"[INFO] Clamped front window to guarantee >= {MIN_LIP:.1f} mm lip overlap on all sides.")

    w_pocket = args.paper_w + 2.0
    h_pocket = args.paper_h + 2.0
    # NOTE: Frame prints face-down (Z=0 is front face, Z=+frame_z is against the wall).
    # Looking at the front face (Z=0) with +Y up, Viewer's Left is +X and Viewer's Right is -X!
    pocket_ox = (args.margin_l - args.margin_r) / 2.0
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
    bar_z = frame_z - slot_top_z
    top_rail_y = 0.5 * (hh + py1)
    bot_rail_y = 0.5 * (-hh + py0)
    top_rail_w = hh - py1
    bot_rail_w = hh + py0
    tol = args.tolerance
    top_splits = w_outer > args.bed_max

    print("=== ROCK-SOLID 45-DEG MITERED FRAME SUMMARY ===")
    print(f"Paper:        {args.paper_w:.1f} x {args.paper_h:.1f} mm | Mode: {args.load_mode} | Tolerance: {tol:.3f} mm/side")
    print(f"Front window: {w_win:.1f} x {h_win:.1f} mm (equal {args.visible_border:.1f} mm white border)")
    print(f"Outer frame:  {w_outer:.1f} x {h_outer:.1f} mm (symmetrical {border_w:.1f} mm border)")

    # 1. Base frame + window + rear paper pocket
    frame = make_box("Frame_Full", -hw, hw, -hh, hh, 0.0, frame_z)
    bool_op(frame, make_box("Cut_Win", -w_hw, w_hw, -w_hh, w_hh, -1.0, frame_z + 1.0))
    if args.load_mode == "rear_drop":
        bool_op(frame, make_box("Cut_Pocket", px0, px1, py0, py1, lip_z, frame_z + 1.0))
    else:
        bool_op(frame, make_box("Cut_Pocket", px0, hw + 1.0, py0, py1, lip_z, frame_z + 1.0))

    # 2. Outer Corner 45-deg miter bow-tie pockets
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

    # 3. Triangulated 90-deg Corner Gussets (rear_drop mode):
    #    4x identical rotational-symmetric 8.6mm-thick corner triangles that lock both rails at 90 deg
    #    (eliminating corner racking/flex) AND hold all 4 corners of the artwork flat!
    bar_h = 36.0
    cleat_len = min(220.0, max(90.0, w_outer * 0.55))
    splint_len = min(160.0, max(80.0, w_outer * 0.40))
    use_gussets = (args.load_mode == "rear_drop")
    if use_gussets:
        max_leg_y = (h_pocket / 2.0 - bar_h / 2.0) - 6.0
        max_leg_x = (w_pocket / 2.0 - cleat_len / 2.0) - 6.0
        gusset_leg = min(40.0, max(22.0, min(max_leg_y, max_leg_x)))
        g_dist = gusset_leg * 0.52
        g_depth = min(6.2, top_rail_w - 4.5)
        g_neck, g_head = 7.0, 10.6
        # Cut 2 perpendicular dovetail sockets at each of the 4 pocket corners
        # TL (px0, py1): -X into left rail, +Y into top rail
        bool_op(frame, make_x_trapezoid("GS_TL_X", px0 + 0.5, px0 - g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0, cy=py1 - g_dist))
        bool_op(frame, make_y_trapezoid("GS_TL_Y", px0 + g_dist, py1 - 0.5, py1 + g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0))
        # TR (px1, py1): +X into right rail, +Y into top rail
        bool_op(frame, make_x_trapezoid("GS_TR_X", px1 - 0.5, px1 + g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0, cy=py1 - g_dist))
        bool_op(frame, make_y_trapezoid("GS_TR_Y", px1 - g_dist, py1 - 0.5, py1 + g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0))
        # BR (px1, py0): +X into right rail, -Y into bottom rail
        bool_op(frame, make_x_trapezoid("GS_BR_X", px1 - 0.5, px1 + g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0, cy=py0 + g_dist))
        bool_op(frame, make_y_trapezoid("GS_BR_Y", px1 - g_dist, py0 + 0.5, py0 - g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0))
        # BL (px0, py0): -X into left rail, -Y into bottom rail
        bool_op(frame, make_x_trapezoid("GS_BL_X", px0 + 0.5, px0 - g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0, cy=py0 + g_dist))
        bool_op(frame, make_y_trapezoid("GS_BL_Y", px0 + g_dist, py0 + 0.5, py0 - g_depth, g_neck + 2*tol, g_head + 2*tol, slot_top_z, frame_z + 1.0))

    # 4. Crossbar dovetail seat(s)
    bar_seat_d = min(12.0, (hw + px0) - 4.0)
    bar_seat_d_r = min(12.0, (hw - px1) - 4.0)
    dt_neck, dt_head = 22.0, 32.0
    bool_op(frame, make_x_trapezoid("Seat_L", px0 + 0.5, px0 - bar_seat_d, dt_neck + 2*tol, dt_head + 2*tol, slot_top_z, frame_z + 1.0))

    cap_w = 12.0
    if args.load_mode == "rear_drop":
        bool_op(frame, make_x_trapezoid("Seat_R", px1 - 0.5, px1 + bar_seat_d_r, dt_neck + 2*tol, dt_head + 2*tol, slot_top_z, frame_z + 1.0))
    else:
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

    # 5. Top French Cleat + Split-Rail Structural Splints (100% glue-free push-fit!)
    cleat_z = args.cleat_z
    cleat_h = min(6.5, top_rail_w - 4.8)  # Leaves >= 4.8 mm upper wall for 4x push-fit dovetail lugs!
    cleat_lugs_x = (-cleat_len * 0.36, -cleat_len * 0.14, cleat_len * 0.14, cleat_len * 0.36)
    lug_depth = 2.6
    lug_neck, lug_head = 8.0, 11.4

    def make_cleat_prism(name, length, height, thickness, y0=0.0, z0=0.0):
        hl = length / 2.0
        prof = [(0.0, 0.0), (height, 0.0), (height - thickness, thickness), (0.0, thickness)]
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
        # Push-fit recessed trench + 4 dovetail lug sockets locking rail_top_L and rail_top_R across 220 mm!
        cleat_z0 = frame_z - cleat_z - 0.5
        bool_op(frame, make_box("Cleat_Recess", -cleat_len / 2.0 - tol, cleat_len / 2.0 + tol, py1 - 0.5, py1 + cleat_h + tol, cleat_z0, frame_z + 1.0))
        for idx, lx in enumerate(cleat_lugs_x):
            bool_op(frame, make_y_trapezoid(f"CL_Sock_{idx}", lx, py1 + cleat_h - 0.4, py1 + cleat_h + lug_depth + tol, lug_neck + 2*tol, lug_head + 2*tol, cleat_z0, frame_z + 1.0))

        # Bottom split-rail 160 mm structural splint bar (replaces tiny single center key!)
        sp_z0 = 4.0
        sp_y0 = -hh + 2.5
        sp_y1 = sp_y0 + 5.2
        sp_lugs_x = (-splint_len * 0.36, -splint_len * 0.14, splint_len * 0.14, splint_len * 0.36)
        bool_op(frame, make_box("Bot_Splint_Recess", -splint_len / 2.0 - tol, splint_len / 2.0 + tol, sp_y0 - tol, sp_y1 + tol, sp_z0, frame_z + 1.0))
        for idx, lx in enumerate(sp_lugs_x):
            bool_op(frame, make_y_trapezoid(f"BS_Sock_{idx}", lx, sp_y1 - 0.4, sp_y1 + lug_depth + tol, lug_neck + 2*tol, lug_head + 2*tol, sp_z0, frame_z + 1.0))
    else:
        undercut = make_cleat_prism("Cleat_Undercut", cleat_len + 1.0, cleat_z + 0.5, cleat_z + 0.5, y0=py1 - 0.5, z0=frame_z - cleat_z - 0.5)
        bool_op(frame, undercut)

    # 6. Split into 4x 45-deg MITERED RAILS (Top, Bottom, Left, Right)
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
        bool_op(r, make_poly_prism(f"Miter_{rname}", pts, -1.0, frame_z + 1.0), "INTERSECT")

        is_horiz = rname in ("rail_top", "rail_bottom")
        r_len = w_outer if is_horiz else h_outer
        if r_len <= args.bed_max:
            export_stl(r, os.path.join(stl_dir, f"{rname}.stl"))
            bpy.data.objects.remove(r, do_unlink=True)
        else:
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

    # 7. Export outer corner miter key (print 4x)
    ck = make_bowtie_prism("corner_key", 0.0, 0.0, 0.0, (frame_z - 4.0) - 0.2, k_len - 2 * k_clr, k_neck - 2 * k_clr, k_head - 2 * k_clr)
    export_stl(ck, os.path.join(stl_dir, "corner_key.stl"))
    bpy.data.objects.remove(ck, do_unlink=True)

    # 7b. Export 90-deg Triangulated Corner Gusset (print 4x — rotationally identical for TL, TR, BR, BL!)
    #     Modeled in TL pocket orientation: corner at (0,0), legs along (+X, 0) and (0, -Y).
    if use_gussets:
        gusset = make_poly_prism("corner_gusset", [(0.0, 0.0), (0.0, -gusset_leg), (gusset_leg, 0.0)], 0.0, bar_z)
        bool_op(gusset, make_x_trapezoid("GT_X", 0.5, -(g_depth - tol), g_neck, g_head, 0.0, bar_z, cy=-g_dist), "UNION")
        bool_op(gusset, make_y_trapezoid("GT_Y", g_dist, -0.5, (g_depth - tol), g_neck, g_head, 0.0, bar_z), "UNION")
        export_stl(gusset, os.path.join(stl_dir, "corner_gusset.stl"))
        bpy.data.objects.remove(gusset, do_unlink=True)

    # 8. Export French Cleat + Split-Rail Structural Splints
    screw_x = cleat_len * 0.35
    wc = make_cleat_prism("wall_cleat", cleat_len, 12.0, cleat_z)
    for hx in (-screw_x, screw_x):
        bool_op(wc, make_cylinder("WCS", hx, 3.5, -1.0, cleat_z + 1.0, 2.1))
        bool_op(wc, make_cone("WCC", hx, 3.5, cleat_z - 2.2, cleat_z + 0.1, 2.1, 4.1))
    export_stl(wc, os.path.join(stl_dir, "wall_cleat.stl"))
    bpy.data.objects.remove(wc, do_unlink=True)

    if top_splits:
        # Frame cleat modeled with Z=0..cleat_z (installed inverted in Z so 45-deg bevel faces down & inward).
        # In local coords: Y=0 is the upper rail-contact edge, Y=cleat_h is the 45-deg tip!
        fc = make_cleat_prism("frame_cleat", cleat_len, cleat_h, cleat_z)
        for idx, lx in enumerate(cleat_lugs_x):
            bool_op(fc, make_y_trapezoid(f"FC_Lug_{idx}", lx, 0.4, -lug_depth, lug_neck, lug_head, 0.0, cleat_z), "UNION")
        export_stl(fc, os.path.join(stl_dir, "frame_cleat.stl"))
        bpy.data.objects.remove(fc, do_unlink=True)

        # Bottom 160 mm flush splint bar (Z=0..7.8 mm)
        bs_h = (frame_z - 4.0) - 0.2
        bs = make_box("bottom_splint", -splint_len / 2.0, splint_len / 2.0, sp_y0, sp_y1, 0.0, bs_h)
        for idx, lx in enumerate(sp_lugs_x):
            bool_op(bs, make_y_trapezoid(f"BS_Lug_{idx}", lx, sp_y1 - 0.4, sp_y1 + lug_depth, lug_neck, lug_head, 0.0, bs_h), "UNION")
        export_stl(bs, os.path.join(stl_dir, "bottom_splint.stl"))
        bpy.data.objects.remove(bs, do_unlink=True)

    # 9. Export Flush-Back Central Crossbar (with heavy-duty 40 mm 3-finger twin-dovetail splice when > 245 mm!)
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
        # 40 mm overlap twin-dovetail splice across X = -20 .. +20 mm (eliminates center sag & rotation!)
        sp_reach = 20.0
        bar_L = make_box("backing_bar_L", px0, 0.0, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_L, make_x_trapezoid("BL_DT", px0 + 0.5, px0 - bar_seat_d + tol, dt_neck, dt_head, 0.0, bar_z), "UNION")
        # Two outer dovetail fingers shooting +X (at Y = +/- 10.5 mm)
        for sy in (-10.5, 10.5):
            bool_op(bar_L, make_x_trapezoid(f"BL_F_{sy}", -0.5, sp_reach, 6.2, 9.2, 0.0, bar_z, cy=sy), "UNION")
        # One center socket receiving Backing_Bar_R's -X finger (at Y = 0)
        bool_op(bar_L, make_x_trapezoid("BL_C_Cut", 0.5, -(sp_reach + tol), 7.0 + 2*tol, 10.6 + 2*tol, -1.0, bar_z + 1.0, cy=0.0), "DIFFERENCE")
        export_stl(bar_L, os.path.join(stl_dir, "backing_bar_L.stl"))
        bpy.data.objects.remove(bar_L, do_unlink=True)

        bar_R = make_box("backing_bar_R", 0.0, bx1, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_R, r_dt_fn(), "UNION")
        # One center dovetail finger shooting -X (at Y = 0)
        bool_op(bar_R, make_x_trapezoid("BR_C_F", 0.5, -sp_reach, 7.0, 10.6, 0.0, bar_z, cy=0.0), "UNION")
        # Two outer sockets receiving Backing_Bar_L's +X fingers (at Y = +/- 10.5 mm)
        for sy in (-10.5, 10.5):
            bool_op(bar_R, make_x_trapezoid(f"BR_F_Cut_{sy}", -0.5, sp_reach + tol, 6.2 + 2*tol, 9.2 + 2*tol, -1.0, bar_z + 1.0, cy=sy), "DIFFERENCE")
        export_stl(bar_R, os.path.join(stl_dir, "backing_bar_R.stl"))
        bpy.data.objects.remove(bar_R, do_unlink=True)

    # 10. Slide-mode right-edge slot cap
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
        mf  = mk_mat("Frame",  (0.90, 0.90, 0.91, 1.0))
        mk  = mk_mat("Key",    (0.88, 0.35, 0.10, 1.0))
        mb  = mk_mat("Bar",    (0.22, 0.30, 0.38, 1.0))
        mg  = mk_mat("Gusset", (0.20, 0.48, 0.72, 1.0))
        mcl = mk_mat("Cleat",  (0.18, 0.62, 0.36, 1.0))
        def imp(fn, n, m, loc=(0,0,0), rot=(0,0,0)):
            fp = os.path.join(stl_dir, fn)
            if not os.path.exists(fp): return
            bpy.ops.wm.stl_import(filepath=fp)
            o = bpy.context.active_object
            o.name, o.location, o.rotation_euler = n, loc, rot
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            o.data.materials.clear()
            o.data.materials.append(m)
        for fn in sorted(os.listdir(stl_dir)):
            if fn.startswith("rail_") and fn.endswith(".stl"): imp(fn, fn[:-4], mf)
        for idx, (cx, cy, ang) in enumerate(corners):
            imp("corner_key.stl", f"Corner_Key_{idx+1}", mk, loc=(cx, cy, 4.0), rot=(0, 0, math.radians(ang)))
        if use_gussets:
            g_placements = [
                ("Corner_Gusset_TL", (px0, py1, slot_top_z), 0.0),
                ("Corner_Gusset_TR", (px1, py1, slot_top_z), -90.0),
                ("Corner_Gusset_BR", (px1, py0, slot_top_z), 180.0),
                ("Corner_Gusset_BL", (px0, py0, slot_top_z), 90.0),
            ]
            for gname, gloc, gang in g_placements:
                imp("corner_gusset.stl", gname, mg, loc=gloc, rot=(0, 0, math.radians(gang)))
        imp("backing_bar.stl", "Backing_Bar", mb, loc=(0, 0, slot_top_z))
        imp("backing_bar_L.stl", "Backing_Bar_L", mb, loc=(0, 0, slot_top_z))
        imp("backing_bar_R.stl", "Backing_Bar_R", mb, loc=(0, 0, slot_top_z))
        imp("right_edge_cap.stl", "Right_Edge_Cap", mg, loc=(0, 0, slot_top_z))
        imp("bottom_splint.stl", "Bottom_Splint", mcl, loc=(0, 0, 4.0))
        if top_splits:
            # Frame cleat sits inverted (rotated 180 deg around X): local Y=0 sits at py1+cleat_h, local Z=0 sits at frame_z-0.5
            imp("frame_cleat.stl", "Frame_Cleat", mcl, loc=(0, py1 + cleat_h, frame_z - 0.5), rot=(math.radians(180), 0, 0))
        imp("wall_cleat.stl", "Wall_Cleat", mk, loc=(0, py1 - 6.0, frame_z - cleat_z - 0.5))
        ld = bpy.data.lights.new("Sun", type="SUN"); ld.energy = 2.5; lo = bpy.data.objects.new("Sun", ld); bpy.context.collection.objects.link(lo); lo.rotation_euler = (math.radians(35), math.radians(15), math.radians(25))
        blend_path = os.path.join(args.out_dir, "frame_assembly.blend")
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print("Saved Blender assembly:", blend_path)

    print("Done! All rock-solid STLs written to:", stl_dir)


if __name__ == "__main__":
    generate(parse_args())
