"""
Parametric Scalable 4-Piece Slide-In Gallery Frame Generator (Bambu Lab P2S)
============================================================================
Generates a symmetrical front-view 4-quadrant slide-in frame with:
  - Hidden offset rear paper pocket to balance uneven artwork margins (no cutting!)
  - Support-free 2.4 mm right-edge slide-in slot + 3-point locked right-edge cap
  - Interlocking 2-piece central backing crossbar with integrated dovetails
  - Flush recessed 45-deg French cleat wall mount (wall cleat + self-aligning frame cleat, 0 mm wall gap)
  - 2x backup support-free keyhole hanging slots on the top rail

Usage (via Blender 5.3 headless):
  & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" --background --python generate_frame.py -- `
      --paper-w 375 --paper-h 280 `
      --margin-l 16 --margin-r 8 --margin-t 23 --margin-b 22 `
      --visible-border 3.5 --out-dir ./my_frame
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
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    p = argparse.ArgumentParser(description="Generate parametric 4-piece slide-in gallery frame STLs.")
    p.add_argument("--paper-w", type=float, default=375.0, help="Full paper width in mm (default: 375)")
    p.add_argument("--paper-h", type=float, default=280.0, help="Full paper height in mm (default: 280)")
    p.add_argument("--margin-l", type=float, default=16.0, help="Left white margin on paper in mm (default: 16)")
    p.add_argument("--margin-r", type=float, default=8.0, help="Right white margin on paper in mm (default: 8)")
    p.add_argument("--margin-t", type=float, default=23.0, help="Top white margin on paper in mm (default: 23)")
    p.add_argument("--margin-b", type=float, default=22.0, help="Bottom white margin on paper in mm (default: 22)")
    p.add_argument("--visible-border", type=float, default=3.5, help="Equal visible white border around art in mm (default: 3.5; 0 = full-bleed)")
    p.add_argument("--min-rail", type=float, default=11.5, help="Minimum solid outer rail around paper pocket in mm (default: 11.5)")
    p.add_argument("--frame-z", type=float, default=12.0, help="Total frame thickness in mm (default: 12.0)")
    p.add_argument("--slot-z", type=float, default=2.4, help="Paper slide-in channel height in mm (default: 2.4)")
    p.add_argument("--cleat-z", type=float, default=6.0, help="French cleat thickness in mm (default: 6.0)")
    p.add_argument("--out-dir", type=str, default=os.path.dirname(os.path.abspath(__file__)), help="Output directory")
    return p.parse_args(argv)


# ---------------------------------------------------------------------------
# Geometry Helpers
# ---------------------------------------------------------------------------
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


def make_bowtie_prism(name, cx, cy, z0, z1, length, neck, head, vertical=False):
    hl, hn, hh = length / 2.0, neck / 2.0, head / 2.0
    pts_2d = [(-hl, -hh), (0.0, -hn), (hl, -hh), (hl, hh), (0.0, hn), (-hl, hh)]
    if vertical:
        pts_2d = [(-y, x) for (x, y) in pts_2d]
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bot = [bm.verts.new((cx + x, cy + y, z0)) for (x, y) in pts_2d]
    top = [bm.verts.new((cx + x, cy + y, z1)) for (x, y) in pts_2d]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(len(pts_2d)):
        j = (i + 1) % len(pts_2d)
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    return obj


def make_x_trapezoid(name, x_in, x_out, w_in, w_out, z0, z1):
    pts = [(x_out, -w_out / 2.0), (x_in, -w_in / 2.0), (x_in, w_in / 2.0), (x_out, w_out / 2.0)]
    m = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for (x, y) in pts]
    top = [bm.verts.new((x, y, z1)) for (x, y) in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(m)
    bm.free()
    return o


def make_y_trapezoid(name, cx, y_in, y_out, w_in, w_out, z0, z1):
    pts = [(cx - w_out / 2.0, y_out), (cx - w_in / 2.0, y_in), (cx + w_in / 2.0, y_in), (cx + w_out / 2.0, y_out)]
    m = bpy.data.meshes.new(name)
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for (x, y) in pts]
    top = [bm.verts.new((x, y, z1)) for (x, y) in pts]
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(m)
    bm.free()
    return o


def bool_op(target, tool, op="DIFFERENCE", remove_tool=True):
    mod = target.modifiers.new(name="Bool", type="BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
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


# ---------------------------------------------------------------------------
# Main Parametric Generator
# ---------------------------------------------------------------------------
def generate(args):
    clear_scene()
    stl_dir = os.path.join(args.out_dir, "stl")
    os.makedirs(stl_dir, exist_ok=True)

    # 1. Compute artwork & window dimensions
    w_art = args.paper_w - args.margin_l - args.margin_r
    h_art = args.paper_h - args.margin_t - args.margin_b
    w_win = w_art + 2.0 * args.visible_border
    h_win = h_art + 2.0 * args.visible_border

    # Paper pocket (+1 mm clearance per side)
    w_pocket = args.paper_w + 2.0
    h_pocket = args.paper_h + 2.0
    pocket_ox = (args.margin_r - args.margin_l) / 2.0
    pocket_oy = (args.margin_t - args.margin_b) / 2.0

    px0 = pocket_ox - w_pocket / 2.0
    px1 = pocket_ox + w_pocket / 2.0
    py0 = pocket_oy - h_pocket / 2.0
    py1 = pocket_oy + h_pocket / 2.0

    # Auto-calculate symmetrical front border width so every rail >= min_rail (and >= 16 mm on left/right for cap/dovetail)
    req_half_w = max(abs(px0) + max(args.min_rail, 14.0), abs(px1) + max(args.min_rail, 14.0))
    req_half_h = max(abs(py0) + args.min_rail, abs(py1) + args.min_rail)
    border_w = math.ceil(max(req_half_w - w_win / 2.0, req_half_h - h_win / 2.0))

    w_outer = w_win + 2.0 * border_w
    h_outer = h_win + 2.0 * border_w
    hw, hh = w_outer / 2.0, h_outer / 2.0

    print("=== PARAMETRIC FRAME SUMMARY ===")
    print(f"Paper:         {args.paper_w:.1f} x {args.paper_h:.1f} mm")
    print(f"Painted area:  {w_art:.1f} x {h_art:.1f} mm")
    print(f"Front window:  {w_win:.1f} x {h_win:.1f} mm (equal {args.visible_border:.1f} mm white border)")
    print(f"Outer frame:   {w_outer:.1f} x {h_outer:.1f} mm (symmetrical {border_w:.1f} mm border)")
    print(f"Quadrant size: {hw:.1f} x {hh:.1f} mm (P2S bed limit: 256 x 256 mm)")
    if hw > 250.0 or hh > 250.0:
        print("[WARNING] Quadrant exceeds 250 mm — may not fit a 256x256 mm P2S bed!")

    lip_z = 2.4
    slot_top_z = lip_z + args.slot_z   # 4.8 mm default
    frame_z = args.frame_z

    top_rail_y = 0.5 * (hh + py1)
    bot_rail_y = 0.5 * (-hh + py0)
    top_rail_w = hh - py1

    # 2. Build base frame + window + right-edge slide-in pocket
    frame = make_box("Frame_Full", -hw, hw, -hh, hh, 0.0, frame_z)
    bool_op(frame, make_box("Cut_Win", -w_win / 2.0, w_win / 2.0, -h_win / 2.0, h_win / 2.0, -1.0, frame_z + 1.0))
    bool_op(frame, make_box("Cut_Pocket", px0, hw + 1.0, py0, py1, lip_z, frame_z + 1.0))

    # 3. Top & Bottom seam dovetail pockets (snug 0.08 mm/side P2S press-fit)
    k_len, k_neck, k_head, k_clr = 28.0, 5.0, 7.6, 0.08
    for idx, ky in enumerate((top_rail_y, bot_rail_y)):
        bool_op(frame, make_bowtie_prism(f"Cut_Key_{idx}", 0.0, ky, 4.0, frame_z + 1.0, k_len, k_neck, k_head))

    # 4. Backup keyhole slots on the top rail (auto-scaled to frame width)
    kh_x = min(65.0, max(28.0, hw * 0.30))
    for idx, kx in enumerate((-kh_x, kh_x)):
        ky_e, ky_t = top_rail_y - 1.5, top_rail_y + 3.0
        bool_op(frame, make_cylinder(f"KHE_{idx}", kx, ky_e, 5.5, frame_z + 1.0, 4.2, segs=32))
        bool_op(frame, make_cylinder(f"KHH_{idx}", kx, ky_t, 5.5, 8.5, 4.2, segs=32))
        bool_op(frame, make_box(f"KHB_{idx}", kx - 4.2, kx + 4.2, ky_e, ky_t, 5.5, 8.5))
        bool_op(frame, make_box(f"KHS_{idx}", kx - 2.2, kx + 2.2, ky_e, ky_t, 8.0, frame_z + 1.0))
        bool_op(frame, make_cylinder(f"KHT_{idx}", kx, ky_t, 8.0, frame_z + 1.0, 2.2, segs=24))

    # 5. Integrated crossbar left dovetail seat + right-edge cap corner dovetail sockets
    #    All floors aligned at exact slot_top_z (4.8 mm) so crossbar & cap sit 100% level & flush with back!
    #    Snug 0.10 mm/side (+0.20 mm total) press-fit tolerance for calibrated FDM printers.
    bar_h = 36.0
    bar_seat_d = min(12.0, (hw + px0) - 4.0)
    dt_neck, dt_head = 22.0, 32.0
    bool_op(frame, make_x_trapezoid("Seat_L", px0 + 0.5, px0 - bar_seat_d, dt_neck + 0.2, dt_head + 0.2, slot_top_z, frame_z + 1.0))

    cap_w = 12.0
    cap_cx = hw - cap_w / 2.0
    cap_tab_len = min(8.0, top_rail_w - 2.5)
    bool_op(frame, make_y_trapezoid("Cap_Sock_T", cap_cx, py1 - 0.5, py1 + cap_tab_len, 6.2, 9.2, slot_top_z, frame_z + 1.0))
    bool_op(frame, make_y_trapezoid("Cap_Sock_B", cap_cx, py0 + 0.5, py0 - cap_tab_len, 6.2, 9.2, slot_top_z, frame_z + 1.0))

    # 5b. Cut self-aligning recessed pocket on the back of the top rail for the FLUSH French cleat
    #     Depth: Z = frame_z - cleat_z - 0.5 .. frame_z (6.5 mm deep for a 6.0 mm cleat -> 0.5 mm wall clearance).
    #     wall_cleat nests inside the open back of the frame right below the top rail (Z = 5.5..12.0),
    #     leaving the entire frame 100% FLUSH against the wall with no bottom spacer needed!
    cleat_len = min(220.0, max(90.0, w_outer * 0.55))
    cleat_z = args.cleat_z  # 6.0 mm default
    cleat_pocket_z0 = frame_z - cleat_z - 0.5
    cleat_h = min(9.0, top_rail_w - 2.0)
    bool_op(
        frame,
        make_box(
            "Cleat_Recess",
            -cleat_len / 2.0 - 0.3, cleat_len / 2.0 + 0.3,
            py1 - 0.5, py1 + cleat_h + 0.3,
            cleat_pocket_z0, frame_z + 1.0,
        ),
    )

    # 6. Split & export 4 quadrants
    for qname, (x0, x1, y0, y1) in {
        "frame_TL": (-hw - 1.0, 0.0, 0.0, hh + 1.0),
        "frame_TR": (0.0, hw + 1.0, 0.0, hh + 1.0),
        "frame_BL": (-hw - 1.0, 0.0, -hh - 1.0, 0.0),
        "frame_BR": (0.0, hw + 1.0, -hh - 1.0, 0.0),
    }.items():
        q = frame.copy()
        q.data = frame.data.copy()
        q.name = qname
        bpy.context.collection.objects.link(q)
        bool_op(q, make_box(f"Box_{qname}", x0, x1, y0, y1, -1.0, frame_z + 1.0), "INTERSECT")
        export_stl(q, os.path.join(stl_dir, f"{qname}.stl"))
        bpy.data.objects.remove(q, do_unlink=True)
    bpy.data.objects.remove(frame, do_unlink=True)

    # 7. Export dovetail key (print 2x)
    key_obj = make_bowtie_prism("dovetail_key", 0.0, 0.0, 0.0, (frame_z - 4.0) - 0.2, k_len - 2 * k_clr, k_neck - 2 * k_clr, k_head - 2 * k_clr)
    export_stl(key_obj, os.path.join(stl_dir, "dovetail_key.stl"))
    bpy.data.objects.remove(key_obj, do_unlink=True)

    # 8. Export Flush Recessed 45-deg French Cleat System (wall_cleat + self-aligning frame_cleat)
    #    Printed flat with the 45-deg bevel sloping UPWARD (100% support-free!).
    screw_x = cleat_len * 0.35

    def make_cleat_prism(name, length, height, thickness):
        hl = length / 2.0
        prof = [(0.0, 0.0), (height, 0.0), (height - thickness, thickness), (0.0, thickness)]
        m = bpy.data.meshes.new(name)
        o = bpy.data.objects.new(name, m)
        bpy.context.collection.objects.link(o)
        bm = bmesh.new()
        left = [bm.verts.new((-hl, y, z)) for (y, z) in prof]
        right = [bm.verts.new((+hl, y, z)) for (y, z) in prof]
        bm.faces.new(list(reversed(left)))
        bm.faces.new(right)
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new([left[i], left[j], right[j], right[i]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(m)
        bm.free()
        return o

    # Wall cleat (12 mm tall, 6 mm thick; nests inside the open back of the frame for 0 mm wall gap!)
    wall_cleat = make_cleat_prism("wall_cleat", cleat_len, 12.0, cleat_z)
    for hx in (-screw_x, screw_x):
        bool_op(wall_cleat, make_cylinder("WCS", hx, 3.5, -1.0, cleat_z + 1.0, 2.1))
        bool_op(wall_cleat, make_cone("WCC", hx, 3.5, cleat_z - 2.2, cleat_z + 0.1, 2.1, 4.1))
    export_stl(wall_cleat, os.path.join(stl_dir, "wall_cleat.stl"))
    bpy.data.objects.remove(wall_cleat, do_unlink=True)

    # Self-aligning frame cleat (drops straight into the recessed top-rail pocket!)
    frame_cleat = make_cleat_prism("frame_cleat", cleat_len, cleat_h, cleat_z)
    export_stl(frame_cleat, os.path.join(stl_dir, "frame_cleat.stl"))
    bpy.data.objects.remove(frame_cleat, do_unlink=True)

    # 9. Export Flush-Back Central Crossbar (7.2 mm thick, Z = slot_top_z .. frame_z)
    #    Auto 1-piece whenever total length <= 245 mm (zero sag on 4x6, 5x7, 8x10!);
    #    auto 2-piece interlocking with snug 0.10 mm/side dovetail when > 245 mm.
    bx1 = hw - cap_w
    bar_z = frame_z - slot_top_z  # 7.2 mm (100% flush with back of frame!)
    total_bar_len = (bx1 + 6.5) - (px0 - bar_seat_d)

    if total_bar_len <= 245.0:
        bar_one = make_box("backing_bar", px0, bx1, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_one, make_x_trapezoid("BL_DT", px0 + 0.5, px0 - bar_seat_d + 0.15, dt_neck, dt_head, 0.0, bar_z), "UNION")
        bool_op(bar_one, make_x_trapezoid("BR_DT", bx1 - 0.5, bx1 + 6.5, 10.0, 16.0, 2.0, bar_z), "UNION")
        export_stl(bar_one, os.path.join(stl_dir, "backing_bar.stl"))
        bpy.data.objects.remove(bar_one, do_unlink=True)
    else:
        bar_L = make_box("backing_bar_L", px0, 0.0, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_L, make_x_trapezoid("BL_DT", px0 + 0.5, px0 - bar_seat_d + 0.15, dt_neck, dt_head, 0.0, bar_z), "UNION")
        bool_op(bar_L, make_x_trapezoid("BC_DT", -0.5, 14.0, 12.0, 20.0, 0.0, bar_z), "UNION")
        export_stl(bar_L, os.path.join(stl_dir, "backing_bar_L.stl"))
        bpy.data.objects.remove(bar_L, do_unlink=True)

        bar_R = make_box("backing_bar_R", 0.0, bx1, -bar_h / 2.0, bar_h / 2.0, 0.0, bar_z)
        bool_op(bar_R, make_x_trapezoid("BC_Cut", -0.5, 14.15, 12.2, 20.2, -1.0, bar_z + 1.0), "DIFFERENCE")
        bool_op(bar_R, make_x_trapezoid("BR_DT", bx1 - 0.5, bx1 + 6.5, 10.0, 16.0, 2.0, bar_z), "UNION")
        export_stl(bar_R, os.path.join(stl_dir, "backing_bar_R.stl"))
        bpy.data.objects.remove(bar_R, do_unlink=True)

    # 10. Export 3-point locked right-edge slot cap (with solid 2.0 mm floor under center socket!)
    cap_z = frame_z - slot_top_z
    cap = make_box("right_edge_cap", hw - cap_w, hw, py0, py1, 0.0, cap_z)
    bool_op(cap, make_y_trapezoid("CT_T", cap_cx, py1 - 0.5, py1 + cap_tab_len - 0.1, 6.0, 9.0, 0.0, cap_z), "UNION")
    bool_op(cap, make_y_trapezoid("CT_B", cap_cx, py0 + 0.5, py0 - cap_tab_len + 0.1, 6.0, 9.0, 0.0, cap_z), "UNION")
    bool_op(cap, make_x_trapezoid("CM_S", bx1 - 0.5, bx1 + 6.65, 10.2, 16.2, 2.0, cap_z + 1.0), "DIFFERENCE")
    export_stl(cap, os.path.join(stl_dir, "right_edge_cap.stl"))
    bpy.data.objects.remove(cap, do_unlink=True)

    print("Done! All STLs written to:", stl_dir)


if __name__ == "__main__":
    generate(parse_args())
