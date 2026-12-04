"""Hand-written program faults for the mutation suite (layer 3), and the two faults the founder's
blind audit found in v1.

Each fault is one exact text replacement in one module of the vtf package: the kind of slip a
tired engineer makes (the wrong reference point, a flipped comparison, the wrong frame, an
off-by-one, a rule ignored). scripts/proof/mutation.py writes the patched module under
out/mutation/programs/<fault id>/ and loads it in a subprocess in place of the real one; the
repository's files are never changed.

`old` must occur exactly once in the module's source. Data only: no logic here.
"""

LIB = "vtf.programs.library"
GEOM = "vtf.programs.geometry"
G3 = "vtf.validate.gates.g3_evidence_visible"

FAULTS: list[dict] = [
    # --- count ------------------------------------------------------------------------------
    dict(id="count.off_by_one", family="count", module=LIB, kind="off-by-one",
         what="count_all skips the first object",
         old="    ids = [o.id for o in ctx.sg.objects]\n    rows = _on_table_check(ctx, ids)",
         new="    ids = [o.id for o in ctx.sg.objects][1:]\n    rows = _on_table_check(ctx, ids)"),
    dict(id="count.flipped_category", family="count", module=LIB, kind="flipped comparison",
         what="count_category counts every object NOT of the category",
         old="ids = [o.id for o in ctx.sg.objects if o.category == category]",
         new="ids = [o.id for o in ctx.sg.objects if o.category != category]"),
    dict(id="count.ignores_raised", family="count", module=LIB, kind="rule ignored",
         what="count_all leaves out stacked and contained objects ('every object' includes them)",
         old="    ids = [o.id for o in ctx.sg.objects]\n    rows = _on_table_check(ctx, ids)",
         new="    ids = [o.id for o in ctx.sg.objects if ctx.sg.placement_kind(o.id) == 'table']\n"
             "    rows = _on_table_check(ctx, ids)"),
    dict(id="count.synonym_rule_ignored", family="count", module=LIB, kind="rule ignored",
         what="count_category no longer refuses a category whose synonym is also in the scene "
              "(a 'cube' question with a 'box' present)",
         old="    if rivals:\n        raise ProgramReject(\"ambiguous_category\"",
         new="    if False:\n        raise ProgramReject(\"ambiguous_category\""),
    # --- count_attribute --------------------------------------------------------------------
    dict(id="count_attribute.flipped_colour", family="count_attribute", module=LIB,
         kind="flipped comparison", what="count_color counts objects NOT of the colour",
         old="ids = [o.id for o in ctx.sg.objects if o.color_name == colour]\n",
         new="ids = [o.id for o in ctx.sg.objects if o.color_name != colour]\n"),
    dict(id="count_attribute.outside_counted", family="count_attribute", module=LIB,
         kind="flipped comparison", what="count_color_in counts the objects outside the container",
         old='counted = [r["object_id"] for r in rows if r["inside"]]',
         new='counted = [r["object_id"] for r in rows if not r["inside"]]'),
    dict(id="count_attribute.container_counted", family="count_attribute", module=LIB,
         kind="off-by-one",
         what="count_color_in counts the container itself when it has the colour",
         old="if o.color_name == colour and o.id != c.id]",
         new="if o.color_name == colour]"),
    # --- nearest_to_gripper -----------------------------------------------------------------
    dict(id="nearest.camera_not_gripper", family="nearest_to_gripper", module=LIB,
         kind="wrong reference point", what="measures from the camera instead of the gripper tip",
         old="tip = np.asarray(ctx.scene.gripper.tip.position, dtype=float)",
         new="tip = np.asarray(ctx.camera.pose.position, dtype=float)"),
    dict(id="nearest.farthest", family="nearest_to_gripper", module=LIB,
         kind="flipped comparison", what="sorts by distance descending: answers the farthest",
         old='surface_distance(tip)} for o in ctx.sg.objects),\n'
             '        key=lambda r: (r["distance_m"], r["object_id"]),',
         new='surface_distance(tip)} for o in ctx.sg.objects),\n'
             '        key=lambda r: (-r["distance_m"], r["object_id"]),'),
    dict(id="nearest.centre_not_surface", family="nearest_to_gripper", module=LIB,
         kind="wrong reference point",
         what="distance to the object's centre instead of its nearest surface",
         old='"distance_m": ctx.sg.geom[o.id].surface_distance(tip)} for o in ctx.sg.objects),',
         new='"distance_m": float(np.linalg.norm(ctx.sg.geom[o.id].centre - tip))}'
             ' for o in ctx.sg.objects),'),
    dict(id="nearest.near_tie_ignored", family="nearest_to_gripper", module=LIB,
         kind="rule ignored", what="no longer refuses a near tie for nearest",
         old='    if _below(gap, threshold):\n        raise ProgramReject("near_tie_gripper"',
         new='    if False:\n        raise ProgramReject("near_tie_gripper"'),
    # --- distance ---------------------------------------------------------------------------
    dict(id="distance.three_d", family="distance", module=LIB, kind="wrong frame",
         what="3D centre distance instead of the distance along the table",
         old="d = float(np.linalg.norm(ga.xy - gb.xy))",
         new="d = float(np.linalg.norm(np.asarray(ga.centre) - np.asarray(gb.centre)))"),
    dict(id="distance.unit_slip", family="distance", module=LIB, kind="wrong unit",
         what="metres to centimetres by 10 instead of 100",
         old="truth = round(d * 100.0, 1)", new="truth = round(d * 10.0, 1)"),
    dict(id="distance.tolerance_in_metres", family="distance", module=LIB, kind="wrong unit",
         what="the 10% tolerance taken of the distance in metres (so always the 2 cm floor)",
         old="tol = round(max(DISTANCE_TOL_CM, DISTANCE_TOL_FRACTION * truth), 2)",
         new="tol = round(max(DISTANCE_TOL_CM, DISTANCE_TOL_FRACTION * d), 2)"),
    dict(id="distance.min_ignored", family="distance", module=LIB, kind="rule ignored",
         what="no longer refuses two objects closer than 8 cm",
         old="    if _below(d, DISTANCE_MIN_M):", new="    if False:"),
    # --- front_to_back ----------------------------------------------------------------------
    dict(id="front_to_back.flipped", family="front_to_back", module=LIB,
         kind="flipped comparison", what="answers the farther object",
         old="closer, farther = (a, b) if depth[0] < depth[1] else (b, a)",
         new="closer, farther = (a, b) if depth[0] > depth[1] else (b, a)"),
    dict(id="front_to_back.world_y", family="front_to_back", module=LIB, kind="wrong frame",
         what="depth read as world y (the table's long axis) instead of camera depth",
         old="depth = [planar_depth(cam, p) for p in pos]",
         new="depth = [float(p[1]) for p in pos]"),
    dict(id="front_to_back.euclid_check_ignored", family="front_to_back", module=LIB,
         kind="rule ignored",
         what="no longer requires the straight-line distance to agree with the depth order",
         old="    if _below(signed_dist_gap, threshold):", new="    if False:"),
    # --- relation ---------------------------------------------------------------------------
    dict(id="relation.left_right_swapped", family="relation", module=LIB,
         kind="flipped comparison", what="left and right swapped",
         old='want = right if direction == "right" else -right',
         new='want = -right if direction == "right" else right'),
    dict(id="relation.world_frame", family="relation", module=LIB, kind="wrong frame",
         what="'right' is the world's x axis, not the camera's right",
         old="right = camera_right_xy(ctx.camera)", new="right = np.array([1.0, 0.0])"),
    dict(id="relation.cone_ignored", family="relation", module=LIB, kind="rule ignored",
         what="any object on that side counts (cone 90 degrees, not 30)",
         old='r["angle_deg"] <= RELATION_CONE_DEG),', new='r["angle_deg"] <= 90.0),'),
    dict(id="relation.farthest", family="relation", module=LIB, kind="flipped comparison",
         what="takes the farthest candidate instead of the nearest",
         old='key=lambda r: (r["distance_m"], r["object_id"]))  # fmt: skip',
         new='key=lambda r: (-r["distance_m"], r["object_id"]))  # fmt: skip'),
    # --- support ----------------------------------------------------------------------------
    dict(id="support.lowest_surface", family="support", module=GEOM, kind="flipped comparison",
         what="picks the lowest surface under the object instead of the highest",
         old='cands.sort(key=lambda c: (-c["surface_z"], c["support_id"]))',
         new='cands.sort(key=lambda c: (c["surface_z"], c["support_id"]))'),
    dict(id="support.always_table", family="support", module=LIB, kind="rule ignored",
         what="answers 'table' even when another object carries it",
         old='    if s.support_id == "table":', new='    if True:'),
    dict(id="support.tolerance_10cm", family="support", module=GEOM, kind="wrong unit",
         what="resting tolerance 10 cm instead of 1 cm",
         old="RESTING_TOL_M = 0.01  #", new="RESTING_TOL_M = 0.1  #"),
    # --- containment ------------------------------------------------------------------------
    dict(id="containment.height_ignored", family="containment", module=GEOM, kind="rule ignored",
         what="inside means over the interior footprint, whatever the height",
         old="xy_in and z_in, float(boundary)", new="xy_in, float(boundary)"),
    dict(id="containment.world_frame", family="containment", module=GEOM, kind="wrong frame",
         what="the container's rotation ignored (world frame, not the container's)",
         old="local = cg.obj.pose.rotation_matrix().T @ (g.centre - cg.centre)",
         new="local = g.centre - cg.centre"),
    dict(id="containment.shrink_sign", family="containment", module=GEOM, kind="off-by-one",
         what="the 5 mm wall allowance added instead of subtracted (circular containers)",
         old="* s - CONTAINER_SHRINK_M - math.hypot(",
         new="* s + CONTAINER_SHRINK_M - math.hypot("),
    dict(id="containment.xy_only_members", family="containment", module=LIB,
         kind="rule ignored", what="contents lists objects over the interior, ignoring height",
         old='rows, margin = _inside_rows(ctx, c.id, others)\n'
             '    members = [r["object_id"] for r in rows if r["inside"]]',
         new='rows, margin = _inside_rows(ctx, c.id, others)\n'
             '    members = [r["object_id"] for r in rows if r["xy_inside"]]'),
    # --- occlusion --------------------------------------------------------------------------
    dict(id="occlusion.least_hidden", family="occlusion", module=LIB, kind="flipped comparison",
         what="sorts by covered share ascending",
         old='rows.sort(key=lambda r: (-r["share"], r["object_id"]))',
         new='rows.sort(key=lambda r: (r["share"], r["object_id"]))'),
    dict(id="occlusion.occluder_amodal", family="occlusion", module=LIB, kind="wrong layer",
         what="the occluder's full silhouette (amodal) instead of its visible pixels",
         old="occ_mask = view.index == occ.pass_index",
         new="occ_mask = view.amodal[occ.pass_index]"),
    dict(id="occlusion.holder_rule_ignored", family="occlusion", module=LIB, kind="rule ignored",
         what="no longer refuses 'hidden by' when the occluder rests on or in the answer",
         old='    if win["object_id"] in holders:', new="    if False:"),
    # --- reachability -----------------------------------------------------------------------
    dict(id="reachability.sign_flipped", family="reachability", module=LIB,
         kind="flipped comparison", what="circle zones: inside and outside swapped",
         old="return float(zone.radius or 0.0) - float(np.linalg.norm(np.asarray(xy) - "
             "zone.center_xy))",
         new="return float(np.linalg.norm(np.asarray(xy) - zone.center_xy)) - "
             "float(zone.radius or 0.0)"),
    dict(id="reachability.loose_boundary", family="reachability", module=LIB,
         kind="off-by-one", what="objects up to 5 cm outside the zone count as inside",
         old='"inside": sd >= 0,', new='"inside": sd >= -0.05,'),
    dict(id="reachability.image_inside", family="reachability", module=LIB,
         kind="wrong frame", what="the flat-picture rule as truth: inside the zone's outline "
                                  "in the image instead of on the table",
         old='members = [r["object_id"] for r in rows if r["inside"]]\n'
             '    names = sorted(ctx.require_name(oid, "member") for oid in members)\n'
             '    heur_ids',
         new='members = [r["object_id"] for r in rows if r["image_inside"]]\n'
             '    names = sorted(ctx.require_name(oid, "member") for oid in members)\n'
             '    heur_ids'),
    # --- free_space -------------------------------------------------------------------------
    dict(id="free_space.centre_gap", family="free_space", module=LIB,
         kind="wrong reference point", what="gap measured between centres, not footprints",
         old="gap = polygon_distance(ga.hull, gb.hull)",
         new="gap = float(np.linalg.norm(ga.xy - gb.xy))"),
    dict(id="free_space.min_width", family="free_space", module=LIB, kind="wrong reference point",
         what="'yes' compares the gap with the item's smallest width, not its largest",
         old="elif not _below(spot - w_max, FREE_YES_M):",
         new="elif not _below(spot - w_min, FREE_YES_M):"),
    dict(id="free_space.blockers_ignored", family="free_space", module=LIB, kind="rule ignored",
         what="never looks for a clear spot past an object in the way (the straight gap only)",
         old="    if _below(w_min - gap, FREE_NO_M):\n        clear, at = clear_spot(",
         new="    if False:\n        clear, at = clear_spot("),
    # --- gripper_view -----------------------------------------------------------------------
    dict(id="gripper_view.axes_swapped", family="gripper_view", module=LIB,
         kind="wrong reference point", what="image centre with x and y swapped",
         old="cu, cv = w / 2.0, h / 2.0", new="cu, cv = h / 2.0, w / 2.0"),
    dict(id="gripper_view.off_by_one_index", family="gripper_view", module=LIB,
         kind="off-by-one", what="pass index to object off by one",
         old="by_pass = {o.pass_index: o for o in ctx.sg.objects}",
         new="by_pass = {o.pass_index + 1: o for o in ctx.sg.objects}"),
    dict(id="gripper_view.disc_rule_ignored", family="gripper_view", module=LIB,
         kind="rule ignored", what="no longer requires one object to fill the 15 px centre disc",
         old="    if values != [centre_idx]:", new="    if False:"),
]  # fmt: skip

# The two faults the founder's blind audit found in frozen v1 (docs/thinking-partner/NOW.md,
# "What the audit found"; docs/VALIDATION.md). Each re-introduces the old behaviour into today's
# code. They are real mutants: v1 shipped them, and the gates of the time let them through.
_FREE_SPACE_NEW = '''\
    others = [ctx.sg.geom[o.id].hull for o in ctx.sg.objects if o.id != item.id]
    spot, at, spot_hi = gap, None, gap
    if _below(w_min - gap, FREE_NO_M):
        clear, at = clear_spot(ga.hull, gb.hull, others)
        spot = min(2 * clear, gap)
        spot_hi = min(spot + FIT_STEP_M * math.sqrt(2), gap)  # the grid can miss this much
    if not _below(w_min - spot_hi, FREE_NO_M):
        answer, margin = False, w_min - spot_hi
        crowded = blockers or borderline
        reason = "blocked" if crowded and _below(w_min - gap, FREE_NO_M) else "gap"
    elif not _below(spot - w_max, FREE_YES_M):
        answer, margin = True, spot - w_max
        reason = "fits_beside_blocker" if blockers else "gap"
    elif blockers or borderline:
'''
_FREE_SPACE_V1 = '''\
    spot, at = gap, None  # programs 0.2.2 (v1): no spot beside a blocker
    if not _below(w_min - gap, FREE_NO_M):
        answer, reason, margin = False, "gap", w_min - gap
    elif not _below(gap - w_max, FREE_YES_M) and blockers:
        answer, reason = False, "blocked"
        margin = max(bk["penetration_m"] for bk in blockers)
    elif not _below(gap - w_max, FREE_YES_M) and not borderline:
        answer, reason, margin = True, "gap", gap - w_max
    elif borderline:
'''

AUDIT_FAULTS: list[dict] = [
    dict(id="audit.free_space_between", family="free_space", module=LIB, kind="audit fault",
         what="v1's free-space rule (programs 0.2.2): 'no' whenever another object enters the "
              "corridor between a and b, even when the item fits beside it; fixed in programs "
              "0.4.0",
         old=_FREE_SPACE_NEW, new=_FREE_SPACE_V1,
         tests=["tests/test_gates.py::test_room_between_program_fits_beside_a_blocker",
                "tests/test_gates.py::test_g2_free_space"],
         measured="docs/reports/v1/audit_robustness.json patterns.blocker_leaves_room"),
    dict(id="audit.g3_frame_cut", family="(G3, every family)", module=G3, kind="audit fault",
         what="v1's G3 (validate 0.2.1): visibility measured inside the frame only, so an object "
              "mostly outside the picture counted as fully visible; fixed in validate 0.3.0",
         old="in_frame=float(in_frame.get(p, 1.0)),", new="in_frame=1.0,",
         tests=["tests/test_gates.py::test_g3_counts_the_part_outside_the_frame"],
         measured="docs/reports/v1/audit_robustness.json patterns.frame_cut"),
]  # fmt: skip
