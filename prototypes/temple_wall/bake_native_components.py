"""Render individual dressed stones from the approved wall at native scale."""
import argparse
import json
from math import sqrt
from pathlib import Path
from random import Random
import sys
from typing import Any

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_temple_wall import ramp, stone_mesh  # noqa: E402

FRAME = 104
STEP_X, STEP_Y = 124, 74
RISE = sqrt(STEP_X**2 - STEP_Y**2)


def match_surround() -> None:
    """Bring the approved stone recipe toward the surround's darker hues."""
    for material in bpy.data.materials:
        if material.name.startswith('Cyan '):
            bsdf = material.node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Emission Strength'].default_value *= 1.16
        if not material.name.startswith('Basalt /'):
            continue
        tree = material.node_tree
        shader = tree.nodes.get('Principled BSDF')
        base = shader.inputs['Base Color']
        source = base.links[0].from_socket
        glaze = tree.nodes.new('ShaderNodeMixRGB')
        glaze.label = 'Warm gray-brown exterior mineral glaze'
        glaze.blend_type = 'MULTIPLY'
        glaze.inputs[0].default_value = 1.
        glaze.inputs[2].default_value = (.73, .70, .64, 1.)
        glaze.location = (shader.location.x-235, shader.location.y-130)
        tree.links.new(source, glaze.inputs[1])
        tree.links.new(glaze.outputs[0], base)


def remodeled(source: Any, variant: int) -> Any:
    """Cut several shallow chips into a copy of an approved masonry mesh."""
    mesh = source.data.copy()
    bounds = [tuple(v) for v in source.bound_box]
    center = (Vector(bounds[0]) + Vector(bounds[6]))*.5
    size = Vector(bounds[6])-Vector(bounds[0])
    rng = Random(1729+variant)
    cuts = []
    for i in range(3):
        loc = Vector((center.x + size.x*rng.uniform(-.46, .46),
                      center.y - size.y*(.49 if i < 2 else -.48),
                      center.z + size.z*rng.uniform(.25, .49)))
        cuts.append((loc, rng.uniform(.030, .063), rng.uniform(.018, .038)))
    for vertex in mesh.vertices:
        for loc, span, amount in cuts:
            d = (vertex.co-loc).length / span
            if d < 1.:
                vertex.co -= vertex.normal*(1-d)*amount
    mesh.update()
    return mesh


def dress_cap(group: Any, source: Any, key: list[int]) -> float:
    """Sculpt a short, medium or long stone at its actual plan dimensions."""
    axis, wide, deep, variant = key
    vertical = axis == 7
    length_px = deep*STEP_X/STEP_Y if vertical else wide
    family = 0 if length_px < 53 else 1 if length_px < 67 else 2
    # The mesh itself stops short of both pitch boundaries. Light can reach
    # the recessed joints between the independently rendered silhouettes.
    w, d = (wide-1.45)/STEP_X, (deep-1.5)/STEP_Y
    thickness = .152
    names = ('short', 'medium', 'long')
    seed = 5711+axis*661+family*341+variant*197+wide*11+deep
    rng = Random(seed)
    ramp_profile = rng.choice((-1., 1.))
    shape = stone_mesh(group, f'{names[family]} cap / {group.name}',
                       (0., 0., 0.), (w, d, thickness),
                       (source.data.materials[0],), rng)
    dimension = (d, w) if vertical else (w, d)
    index = (1, 0) if vertical else (0, 1)
    wet = shape.data.attributes['joint_moisture']
    worn = shape.data.attributes['worn_edge']
    for vertex, moss, wear in zip(shape.data.vertices, wet.data, worn.data):
        coord = vertex.co
        u, v = (2*coord[j]/size for j, size in zip(index, dimension))
        corner = max(0., abs(u)+abs(v)-(1.44+.08*family))
        chip = corner * (.049 if family == 0 else .038)
        side = 1. if v > 0 else -1.
        end = 1. if u > 0 else -1.
        shoulder = max(0., end*u-.57)
        if family == 0:
            coord[index[0]] -= chip*end
            coord[index[1]] -= chip*side*.90
        elif family == 1:
            coord[index[0]] -= chip*end*.75
            coord[index[1]] += ramp_profile*u*.012 - chip*side
        else:
            coord[index[1]] -= side*(chip+shoulder*.012)
            coord[index[0]] -= chip*end*.55
        tilt = (.008 if family == 2 else .004) * ramp_profile
        coord.z += u*tilt - chip*.72
        for j, limited in enumerate((w, d, thickness)):
            coord[j] = min(limited/2, max(-limited/2, coord[j]))
        side_patch = -.72 if variant % 3 == 0 else .72
        edge_growth = max(0., 1.-abs(u+.63)*2.3-abs(v-side_patch)*1.7)
        moss.value = max(.12*moss.value,
                         .99*edge_growth if variant in (2, 5, 6) else 0.)
        wear.value = min(1., wear.value+corner*.42)
    shape.data.update()
    crown = max(v.co.z for v in shape.data.vertices)
    shape.location.z = -crown
    shape['length_class'] = names[family]
    return float(min(v.co.z for v in shape.data.vertices)-crown)


def corner_joint(group: Any, mask: int) -> None:
    """Carve the return into the top surface of a single corner hub."""
    stone = group.objects[0]
    for vertex in stone.data.vertices:
        x, y, z = vertex.co
        if z <= .018:
            continue
        groove = 0.
        for bit, along, across in ((1, y, x), (2, x, y),
                                   (4, -y, x), (8, -x, y)):
            if mask & bit and along > -.012:
                strength = 1-min(1., abs(across)/.021)
                groove = max(groove, strength)
        vertex.co.z -= groove*.038
    stone.data.update()


def recess(source: Any) -> Any:
    """Deepen the inner bed and retain the dressed square frame."""
    mesh = source.data.copy()
    for vertex in mesh.vertices:
        local = vertex.co
        if local.z > .009:
            square = max(abs(local.x), abs(local.y))
            local.z -= .009*(1-ramp(square, .131, .157))
    mesh.update()
    return mesh


def build_block(group: Any, source: Any, mesh: Any, key: list[int]
                ) -> float:
    """Fit the sculpt to the requested ground or facade dimensions."""
    kind, width, height, _ = key
    obj = bpy.data.objects.new(group.name, mesh)
    group.objects.link(obj)
    minimum = Vector(tuple(min(v.co[k] for v in mesh.vertices)
                           for k in range(3)))
    maximum = Vector(tuple(max(v.co[k] for v in mesh.vertices)
                           for k in range(3)))
    native = maximum-minimum
    sx = (width-.5)/STEP_X
    if kind in (3, 4):
        # Ground-plan height is projected separately from the lip thickness.
        sy = (height-.6)/STEP_Y
        sz = .127
        z = -maximum.z * sz/native.z
        y = -(minimum.y+maximum.y)*.5*sy/native.y
    else:
        depth = 2.8 if kind == 1 else 3.3
        sy = depth/STEP_Y
        sz = (height-depth-.7)/RISE
        z = -(minimum.z+maximum.z)*.5*sz/native.z
        y = -(minimum.y+maximum.y)*.5*sy/native.y
    obj.scale = (sx/native.x, sy/native.y, sz/native.z)
    obj.location = (-(minimum.x+maximum.x)*.5*obj.scale.x, y, z)
    if 'engraving' in source:
        obj['engraving'] = source['engraving']
    return float(z+minimum.z*obj.scale.z)


def build_ivy(group: Any, source: list[Any], key: list[int],
              camera: Any) -> None:
    """Project and center an approved trailing ivy sprig."""
    _, w, h, _ = key
    points = [o.matrix_world @ Vector(v) for o in source for v in o.bound_box]
    inverse = camera.rotation_euler.to_matrix().transposed()
    screen = [inverse @ p for p in points]
    l, r = min(p.x for p in screen), max(p.x for p in screen)
    b, t = min(p.y for p in screen), max(p.y for p in screen)
    factor = min(w / ((r-l)*STEP_X), h / ((t-b)*STEP_X))*.96
    offset = camera.rotation_euler.to_matrix() @ Vector(
        ((l+r)*.5, (b+t)*.5, 0.))
    for reference in source:
        ivy = reference.copy()
        group.objects.link(ivy)
        ivy.scale *= factor
        ivy.location = (reference.location-offset)*factor


def main() -> None:
    """Bake the required sizes and eight capstone variants."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--samples', type=int, default=24)
    parser.add_argument('--reuse-renders', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder = args.output.resolve()
    keys = json.loads((folder/'requests.json').read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = FRAME
    scene.cycles.samples = args.samples
    scene.cycles.adaptive_threshold = .06
    camera = scene.camera
    camera.data.ortho_scale = FRAME/STEP_X
    rotation = camera.rotation_euler.to_matrix()
    camera.location = rotation @ Vector((0., 0., 8.))
    bpy.context.view_layer.update()
    for point, expected in [((0., 0., 0.), (52., 52.)),
                            ((1., 0., 0.), (176., 52.)),
                            ((0., -1., 0.), (52., 126.))]:
        u, v, _ = world_to_camera_view(scene, camera, Vector(point))
        assert abs(u*FRAME-expected[0]) < .001
        assert abs((1-v)*FRAME-expected[1]) < .001

    approved = bpy.data.collections['Straight | three cell span']
    group_cap = [o for o in approved.objects if 'coping' in o.name][:8]
    group_face = [o for o in approved.objects if o.name.startswith('Ashlar')]
    glyphs = {o['engraving']: o for o in approved.objects if 'engraving' in o}
    plants = [[o for o in approved.objects if o.name.startswith(name)]
              for name in ('Ivy on the center seam', 'Ivy at cyan cap')]
    assert len(group_cap) == 8 and len(group_face) >= 6 and all(plants)
    assert set(glyphs) == {'carved', 'cyan'}
    noise.seed_set(6619)
    match_surround()
    approved.hide_render = True
    approved.hide_viewport = True
    bpy.ops.mesh.primitive_plane_add(size=3)
    bed = bpy.context.object
    bed.name = 'Invisible contact receiver'
    bed.visible_camera = False
    bed.data.materials.append(group_face[0].data.materials[0])
    face_light = bpy.data.lights.new('Wall face bounce', 'AREA')
    face_light.energy, face_light.size = 158., 1.65
    face_light.color = (1., .87, .67)
    bounce = bpy.data.objects.new(face_light.name, face_light)
    scene.collection.objects.link(bounce)
    bounce.location = (-.9, -2.7, .64)
    bounce.rotation_euler = (-bounce.location).to_track_quat(
        '-Z', 'Y').to_euler()
    raking = bpy.data.lights.new('Warm grazing relief', 'AREA')
    raking.energy, raking.size = 96., 1.35
    raking.color = (1., .82, .60)
    edge = bpy.data.objects.new(raking.name, raking)
    scene.collection.objects.link(edge)
    edge.location = (-2.4, -1.2, 1.22)
    edge.rotation_euler = (-edge.location).to_track_quat('-Z', 'Y').to_euler()
    meshes = {}
    groups = []
    for key in keys:
        kind, _, _, variant = key
        name = '-'.join(map(str, key))
        group = bpy.data.collections.new('Component '+name)
        scene.collection.children.link(group)
        bounce.hide_render = kind not in (1, 2)
        if kind in (0, 7, 8):
            profile = group_cap[variant % len(group_cap)]
            bottom = dress_cap(group, profile, key)
            if kind == 8:
                corner_joint(group, variant)
            bed.location.z = bottom-.003
            bed.hide_render = False
        elif kind in (5, 6):
            build_ivy(group, plants[kind-5], key, camera)
            bed.hide_render = True
        else:
            if kind in (3, 4):
                source = glyphs['carved' if kind == 3 else 'cyan']
                mesh = recess(source)
            else:
                source = group_face[variant]
                if variant not in meshes:
                    meshes[variant] = remodeled(source, variant)
                mesh = meshes[variant]
            bottom = build_block(group, source, mesh, key)
            bed.location.z = bottom-.003
            bed.hide_render = False
        target = folder/f'{name}.png'
        if not args.reuse_renders or not target.is_file():
            scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)
        group.hide_render = group.hide_viewport = True
        groups.append(group)
    example = next((g for g in groups if g.name == 'Component 0-58-21-2'),
                   groups[0])
    example.hide_viewport = example.hide_render = False
    bed.hide_render = bounce.hide_render = True
    scene.render.filepath = '//component.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(folder/'native_stone_components.blend'), compress=True)


if __name__ == '__main__':
    main()
