"""Build and render Relic Run's standalone temple-wall studies in Blender."""

import argparse
from math import asin, cos, exp, pi, sin, sqrt
from pathlib import Path
from random import Random
import sys
from typing import Any

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, noise


STEP_X, STEP_Y = 124, 74
PITCH = asin(STEP_Y / STEP_X)
WIDTH = .59
Vec3 = tuple[float, float, float]
HORIZONTAL = (1., 0.)
VERTICAL = (0., 1.)


def clamp(value: float) -> float:
    """Limit a value to the unit interval."""
    return max(0., min(1., value))


def ramp(value: float, low: float, high: float) -> float:
    """Ease smoothly between zero and one."""
    weight = clamp((value - low) / (high - low))
    return weight * weight * (3 - 2 * weight)


def color_mix(tree: Any, factor: Any, first: Any, second: Any) -> Any:
    """Mix colors from sockets or literal RGBA tuples."""
    mix = tree.nodes.new('ShaderNodeMixRGB')
    for index, value in enumerate((factor, first, second)):
        if isinstance(value, (float, tuple)):
            mix.inputs[index].default_value = value
        else:
            tree.links.new(value, mix.inputs[index])
    return mix.outputs['Color']


def texture(tree: Any, coords: Any, scale: float, detail: float) -> Any:
    """Add an object-space fractal noise source."""
    node = tree.nodes.new('ShaderNodeTexNoise')
    node.inputs['Scale'].default_value = scale
    node.inputs['Detail'].default_value = detail
    node.inputs['Roughness'].default_value = .67
    tree.links.new(coords, node.inputs['Vector'])
    return node.outputs['Fac']


def color_ramp(tree: Any, source: Any, stops: list[tuple[float, Any]]) -> Any:
    """Map noise or another scalar through specified ramp stops."""
    node = tree.nodes.new('ShaderNodeValToRGB')
    for index, (position, rgba) in enumerate(stops):
        elements = node.color_ramp.elements
        element = elements[index] if index < 2 else elements.new(position)
        element.position = position
        element.color = rgba
    tree.links.new(source, node.inputs['Fac'])
    return node.outputs['Color']


def arrange_nodes(tree: Any) -> None:
    """Lay out the editable shader from inputs to outputs."""
    upstream: dict[str, list[str]] = {node.name: [] for node in tree.nodes}
    for link in tree.links:
        upstream[link.to_node.name].append(link.from_node.name)

    def level(name: str) -> int:
        """Count the longest incoming signal path."""
        return max((level(parent) + 1 for parent in upstream[name]),
                   default=0)

    rows: dict[int, int] = {}
    for node in tree.nodes:
        column = level(node.name)
        row = rows.get(column, 0)
        node.location = (column * 245, -row * 305)
        rows[column] = row + 1


def stone_material(name: str, tint: Vec3) -> Any:
    """Shade limestone with mineral patches, granular relief and moss."""
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*tint, 1.)
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    output = tree.nodes.get('Material Output')
    position = tree.nodes.new('ShaderNodeTexCoord').outputs['Object']
    mineral = texture(tree, position, 9., 3.)
    grain = texture(tree, position, 170., 2.)
    weather = texture(tree, position, 34., 4.)
    moss_pattern = texture(tree, position, 7.5, 4.)
    voronoi = tree.nodes.new('ShaderNodeTexVoronoi')
    voronoi.feature = 'DISTANCE_TO_EDGE'
    voronoi.inputs['Scale'].default_value = 15.
    tree.links.new(position, voronoi.inputs['Vector'])
    crevice = color_ramp(tree, voronoi.outputs['Distance'], [
        (.019, (.24, .24, .24, 1.)), (.093, (1., 1., 1., 1.)),
    ])
    palette = color_ramp(tree, mineral, [
        (.26, (*(channel * .47 for channel in tint), 1.)),
        (.53, (*tint, 1.)),
        (.77, (*(channel * 1.42 for channel in tint), 1.)),
    ])
    stain = color_mix(tree, .46, palette, (.070, .063, .050, 1.))
    stone = color_mix(tree, crevice, stain, palette)
    damp = tree.nodes.new('ShaderNodeAttribute')
    damp.attribute_name = 'joint_moisture'
    spread = tree.nodes.new('ShaderNodeMath')
    spread.operation = 'MULTIPLY_ADD'
    tree.links.new(damp.outputs['Fac'], spread.inputs[0])
    spread.inputs[1].default_value = .28
    tree.links.new(moss_pattern, spread.inputs[2])
    mask = color_ramp(tree, spread.outputs[0], [
        (.585, (0., 0., 0., 1.)), (.695, (1., 1., 1., 1.)),
    ])
    moss = color_mix(tree, weather, (.022, .030, .006, 1.),
                     (.137, .162, .021, 1.))
    tree.links.new(color_mix(tree, mask, stone, moss),
                   shader.inputs['Base Color'])
    roughness = color_ramp(tree, grain, [
        (.23, (.64, .64, .64, 1.)), (.78, (.96, .96, .96, 1.)),
    ])
    tree.links.new(roughness, shader.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .32
    bump.inputs['Distance'].default_value = .010
    tree.links.new(grain, bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    displacement = tree.nodes.new('ShaderNodeDisplacement')
    displacement.inputs['Scale'].default_value = .014
    tree.links.new(color_mix(tree, .14, weather, crevice),
                   displacement.inputs['Height'])
    tree.links.new(displacement.outputs['Displacement'],
                   output.inputs['Displacement'])
    material.displacement_method = 'BUMP'
    arrange_nodes(tree)
    return material


def solid(name: str, tint: Vec3, emission: float = 0.) -> Any:
    """Create a rough material with optional colored emission."""
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*tint, 1.)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*tint, 1.)
    shader.inputs['Roughness'].default_value = .84
    shader.inputs['Emission Color'].default_value = (*tint, 1.)
    shader.inputs['Emission Strength'].default_value = emission
    return material


def groove(u: float, v: float, cyan: bool) -> tuple[float, bool]:
    """Return the engraved height and the cyan inlay footprint."""
    square = max(abs(u), abs(v))
    depth = .012 * (1 - ramp(square, .163, .188))
    outer = 1 - ramp(abs(square - .140), .008, .016)
    if cyan:
        inner = 1 - ramp(abs(square - .084), .006, .013)
        center = 1 - ramp(max(abs(u - .012), abs(v)), .015, .023)
        line = max(outer, inner, center)
        return -depth - .005 * line, line > .52
    cross = min(abs(u - v), abs(u + v)) / sqrt(2)
    cross = (1 - ramp(cross, .009, .020)) * (1 - ramp(square, .093, .109))
    return -depth - .012 * outer + .011 * cross, False


def stone_mesh(collection: Any, name: str, center: Vec3, size: Vec3,
               materials: tuple[Any, ...], rng: Random,
               engraving: str = '') -> Any:
    """Build a watertight, individually chipped block with optional relief."""
    half = tuple(value / 2 for value in size)
    radius = min(half) * rng.uniform(.35, .57)
    inner = [value - radius for value in half]
    density = 130 if engraving else 34
    cuts = tuple(max(8, round(value * density)) for value in size)
    seed = Vector(tuple(rng.uniform(-70., 70.) for _ in range(3)))
    chips = [(Vector(tuple(rng.uniform(-h, h) for h in half)),
              rng.uniform(.033, .083), rng.uniform(.013, .036))
             for _ in range(11)]
    vertices: list[Vec3] = []
    indices: dict[tuple[int, ...], int] = {}
    faces: list[tuple[int, ...]] = []
    detail_faces: dict[int, int] = {}

    def vertex(key: tuple[int, ...]) -> int:
        """Share boundary vertices between adjacent sides."""
        if key in indices:
            return indices[key]
        raw = Vector(tuple((2 * i / n - 1) * h
                           for i, n, h in zip(key, cuts, half)))
        box = Vector(tuple(max(-h, min(h, coord))
                           for h, coord in zip(inner, raw)))
        normal = (raw - box).normalized()
        point = box + radius * normal
        offset = noise.noise_vector(seed + point * 8)[0] * .023
        offset += noise.noise_vector(seed + point * 32)[1] * .007
        distances, _ = noise.voronoi(seed + point * 15)
        crack = 1. - ramp(distances[1] - distances[0], .008, .072)
        offset -= crack * .008
        bevel = 1. - max(abs(value) for value in normal)
        offset -= bevel * .11 * max(
            0., noise.noise_vector(seed + point * 17)[2])
        for origin, width, amount in chips:
            offset -= amount * exp(-((point - origin).length / width) ** 2)
        depth, _ = groove(raw.x, raw.y, engraving == 'cyan')
        if engraving and key[2] == cuts[2]:
            offset *= ramp(max(abs(raw.x), abs(raw.y)), .145, .20)
            point.z += depth
        point += normal * offset
        indices[key] = len(vertices)
        vertices.append((point.x, point.y, point.z))
        return indices[key]

    for axis in range(3):
        a, b = (axis + 1) % 3, (axis + 2) % 3
        for positive in (False, True):
            for i in range(cuts[a]):
                for j in range(cuts[b]):
                    face = []
                    for u, v in ((i, j), (i + 1, j), (i + 1, j + 1),
                                 (i, j + 1)):
                        corners = [0, 0, 0]
                        corners[axis] = cuts[axis] if positive else 0
                        corners[a], corners[b] = u, v
                        face.append(vertex(tuple(corners)))
                    if axis == 2 and positive and engraving:
                        x = (2 * (i + .5) / cuts[a] - 1) * half[a]
                        y = (2 * (j + .5) / cuts[b] - 1) * half[b]
                        depth, inlay = groove(x, y, engraving == 'cyan')
                        if inlay:
                            detail_faces[len(faces)] = 1
                        elif engraving == 'carved' and depth < -.009:
                            detail_faces[len(faces)] = 2
                        elif engraving == 'cyan' and depth < -.014:
                            detail_faces[len(faces)] = 3
                    faces.append(tuple(face if positive else reversed(face)))

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.location = center
    for material in materials:
        mesh.materials.append(material)
    for face in mesh.polygons:
        face.use_smooth = True
    for face_index, slot in detail_faces.items():
        mesh.polygons[face_index].material_index = slot
    moisture = mesh.attributes.new('joint_moisture', 'FLOAT', 'POINT')
    patches = [(-.34, -.29, .39, .22), (.86, -.29, .35, .16),
               (-1.40, -.27, .14, .18)] if collection.name.startswith(
                   'Straight') else [
                       (.30, -.27, .39, .23), (.27, .85, .40, .20),
                       (-.26, 1.47, .40, .17), (1.99, -.27, .16, .19),
                   ]
    for item, position in zip(moisture.data, vertices):
        x, y, z = (p + c for p, c in zip(position, center))
        item.value = max(
            exp(-((x - px) / reach) ** 2 - ((y - py) / reach) ** 2
                - ((z - pz) / .16) ** 2)
            for px, py, pz, reach in patches)
    if engraving:
        obj['engraving'] = engraving
    return obj


def masonry(collection: Any, name: str, direction: tuple[float, float],
            boundaries: list[float], z: float, height: float, width: float,
            palette: list[Any], details: tuple[Any, ...], rng: Random,
            carvings: dict[int, str] | None = None) -> None:
    """Lay spaced blocks along one course using explicit end sockets."""
    dx, dy = direction
    for index, (start, end) in enumerate(zip(boundaries, boundaries[1:])):
        center = (start + end) / 2
        shift = rng.uniform(-.018, .018)
        span = end - start - rng.uniform(.017, .025)
        across = width + rng.uniform(-.027, .024)
        size = (span, across) if dx else (across, span)
        style = (carvings or {}).get(index, '')
        suffix = f' - {style} relief' if style else ''
        stone_mesh(collection, f'{name} {index+1:02d}{suffix}',
                   (center * dx + shift * dy, center * dy + shift * dx,
                    z + rng.uniform(-.009, .009)),
                   (*size, height * rng.uniform(.96, 1.05)),
                   (rng.choice(palette), *details), rng, style)


def vine(collection: Any, name: str, x: float, z: float, spread: float,
         drop: float, materials: list[Any], rng: Random) -> None:
    """Grow an editable stem with small folded ivy leaves over the lip."""
    stem = bpy.data.curves.new(name, 'CURVE')
    stem.dimensions = '3D'
    stem.bevel_depth = .0043
    stem.bevel_resolution = 2
    stem.materials.append(materials[0])
    stem_obj = bpy.data.objects.new(name, stem)
    collection.objects.link(stem_obj)
    vertices: list[Vec3] = []
    faces: list[tuple[int, ...]] = []
    for shoot in range(3):
        length = drop * rng.uniform(.54, 1.04)
        curve = stem.splines.new('POLY')
        curve.points.add(10)
        for index, point in enumerate(curve.points):
            t = index / 10
            px = x + spread * (shoot - 1) * t + .019 * sin(8 * t + shoot)
            py = -.196 - .132 * sin(min(1., t * 2.7) * pi / 2)
            pz = z - length * t ** 1.7
            point.co = (px, py, pz, 1.)
            point.radius = 1.0 - .69 * t
            if index % 2:
                continue
            sign = rng.choice((-1, 1))
            leaf = rng.uniform(.040, .082) * (1 - .36 * t)
            base = len(vertices)
            tip_x, tip_z = px + sign * leaf * .66, pz - leaf * .77
            vertices.extend([
                (px, py, pz),
                (px + sign * leaf * .67, py - .018, pz + leaf * .15),
                (tip_x, py - .025, tip_z),
                (px - sign * leaf * .31, py - .014, pz - leaf * .43),
                (px + sign * leaf * .24, py - .033, pz - leaf * .28),
            ])
            for edge in range(4):
                faces.append((base + edge, base + (edge+1) % 4, base + 4))
    mesh = bpy.data.meshes.new(name + ' leaves')
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    for material in materials[1:]:
        mesh.materials.append(material)
    for index, face in enumerate(mesh.polygons):
        face.material_index = (index // 4) % 3


def build_assets(stone: list[Any], details: tuple[Any, ...],
                 greens: list[Any]) -> tuple[Any, Any]:
    """Assemble one straight span and one bonded right angle."""
    straight = bpy.data.collections.new('Straight | three cell span')
    corner = bpy.data.collections.new('Corner | two cells per leg')
    rng = Random(61042)
    for course, (z, height, width) in enumerate([
        (.086, .179, WIDTH - .077), (.246, .153, WIDTH - .071),
        (.368, .140, WIDTH),
    ]):
        cap = course == 2
        palette = stone[:3] if cap else stone[2:]
        label = ('Footing', 'Wall block', 'Capstone')[course]
        straight_cuts = [
            (-1.5, -.89, -.31, .28, .92, 1.5),
            (-1.5, -1.21, -.60, -.04, .52, 1.10, 1.5),
            (-1.5, -.90, -.34, .27, .87, 1.5),
        ]
        masonry(straight, label, HORIZONTAL, list(straight_cuts[course]),
                z, height, width, palette, details, rng,
                {4: 'cyan'} if cap else None)
        joint = width / 2
        horizontal_cuts = [-joint, .29, .88, 1.43, 2.]
        vertical_cuts = [joint, .85, 1.46, 2.]
        if course == 1:
            horizontal_cuts = [joint, .68, 1.23, 1.72, 2.]
            vertical_cuts = [-joint, .20, .77, 1.37, 2.]
        masonry(corner, label + ' east', HORIZONTAL, horizontal_cuts,
                z, height, width, palette, details, rng,
                {0: 'carved'} if cap else None)
        masonry(corner, label + ' north', VERTICAL, vertical_cuts,
                z, height, width, palette, details, rng,
                {2: 'cyan'} if cap else None)
    vine(straight, 'Ivy from cap joint', -.34, .433, .084, .34, greens, rng)
    vine(straight, 'Small shoot at coping', .86, .431, .043, .18, greens, rng)
    vine(corner, 'Ivy on front return', .31, .432, .074, .31, greens, rng)
    return straight, corner


def camera_and_lights(scene: Any, center: Vec3, canvas: tuple[int, int],
                      samples: int) -> Any:
    """Calibrate an orthographic view and add soft directional lighting."""
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.adaptive_threshold = .045
    scene.render.resolution_x, scene.render.resolution_y = canvas
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '8'
    scene.view_settings.view_transform = 'AgX'
    scene.world = bpy.data.worlds.new(scene.name + ' ambient')
    scene.world.use_nodes = True
    sky = scene.world.node_tree.nodes.get('Background')
    sky.inputs['Color'].default_value = (.46, .55, .74, 1.)
    sky.inputs['Strength'].default_value = .21
    rig = bpy.data.collections.new('Orthographic camera and lighting')
    scene.collection.children.link(rig)
    data = bpy.data.cameras.new('124 x 74 ground projection')
    data.type = 'ORTHO'
    data.ortho_scale = canvas[0] / STEP_X
    camera = bpy.data.objects.new(data.name, data)
    rig.objects.link(camera)
    camera.location = Vector(center) + Vector((0, -cos(PITCH), sin(PITCH))) * 8
    camera.rotation_euler = (Vector(center) - camera.location).to_track_quat(
        '-Z', 'Y').to_euler()
    scene.camera = camera
    lamps = [
        ('Warm overhead key', (-3., -3.5, 5.), 675, 3., (1., .85, .69)),
        ('Cool temple fill', (1., -2., 3.), 84, 4., (.65, .77, 1.)),
        ('Soft edge light', (2., 3., 4.), 490, 3., (1., .91, .78)),
    ]
    for name, offset, power, size, tint in lamps:
        light = bpy.data.lights.new(name, 'AREA')
        light.energy, light.size, light.color = power, size, tint
        lamp = bpy.data.objects.new(name, light)
        rig.objects.link(lamp)
        lamp.location = Vector(center) + Vector(offset)
        lamp.rotation_euler = (Vector(center) - lamp.location).to_track_quat(
            '-Z', 'Y').to_euler()
    return camera


def projection_check(scene: Any, camera: Any) -> dict[str, list[float]]:
    """Measure cell axes directly through Blender's camera."""
    width, height = scene.render.resolution_x, scene.render.resolution_y

    def pixel(position: Vec3) -> list[float]:
        """Return image coordinates with the origin at the upper left."""
        uv = world_to_camera_view(scene, camera, Vector(position))
        return [round(uv.x * width, 4), round((1 - uv.y) * height, 4)]

    origin = pixel((0., 0., 0.))
    right = pixel((1., 0., 0.))
    down = pixel((0., -1., 0.))
    assert abs(right[0] - origin[0] - STEP_X) < .001
    assert abs(right[1] - origin[1]) < .001
    assert abs(down[0] - origin[0]) < .001
    assert abs(down[1] - origin[1] - STEP_Y) < .001, (origin, down)
    return {'origin': origin, 'column +1': right, 'row +1': down}


def make_scene(name: str, assets: list[tuple[Any, Vec3]], center: Vec3,
               canvas: tuple[int, int], samples: int) -> Any:
    """Create an editable view with its recorded screen registration."""
    scene = bpy.data.scenes.new(name)
    for collection, offset in assets:
        if offset == (0., 0., 0.):
            scene.collection.children.link(collection)
        else:
            instance = bpy.data.objects.new(collection.name, None)
            instance.instance_type = 'COLLECTION'
            instance.instance_collection = collection
            instance.location = offset
            scene.collection.objects.link(instance)
    bpy.context.window.scene = scene
    camera = camera_and_lights(scene, center, canvas, samples)
    bpy.context.view_layer.update()
    scene['Native pixel anchors'] = str(projection_check(scene, camera))
    return scene


def render(scene: Any, folder: Path, name: str, scale: int) -> None:
    """Render an RGBA PNG at an integer multiple of native scale."""
    settings = scene.render
    width = settings.resolution_x
    height = settings.resolution_y
    settings.resolution_x = width * scale
    settings.resolution_y = height * scale
    settings.filepath = str(folder / name)
    bpy.ops.render.render(scene=scene.name, write_still=True)
    settings.resolution_x, settings.resolution_y = width, height


def main() -> None:
    """Create the project and render the native and high-resolution views."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent)
    parser.add_argument('--scale', type=int, default=5)
    parser.add_argument('--samples', type=int, default=32)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:]
                             if '--' in sys.argv else [])
    if args.scale < 1 or args.samples < 1:
        parser.error('--scale and --samples must be positive')
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    default_scene = bpy.context.scene
    stone = [
        stone_material('Limestone / worn ash', (.228, .204, .182)),
        stone_material('Limestone / sandy gray', (.253, .211, .154)),
        stone_material('Limestone / cool gray', (.192, .190, .180)),
        stone_material('Limestone / damp umber', (.159, .140, .111)),
        stone_material('Limestone / dark olive', (.164, .155, .120)),
    ]
    details = (
        solid('Cyan mineral inlay', (.003, .32, .69), 3.4),
        stone_material('Weathering in carved recess', (.092, .074, .053)),
        solid('Oxidized edges of cyan channels', (.018, .095, .11)),
    )
    greens = [solid(name, tint) for name, tint in [
        ('Ivy stems', (.064, .051, .020)),
        ('Ivy / fresh tips', (.125, .186, .032)),
        ('Ivy / olive leaf', (.075, .118, .021)),
        ('Ivy / shaded leaf', (.045, .076, .015)),
    ]]
    straight, corner = build_assets(stone, details, greens)
    straight_view = make_scene('01 Straight', [(straight, (0., 0., 0.))],
                               (0., 0., .22), (412, 118), args.samples)
    corner_view = make_scene('02 Corner', [(corner, (0., 0., 0.))],
                             (.85, .84, .19), (328, 252), args.samples)
    preview = make_scene('03 Native scale preview', [
        (straight, (-1.43, 0., 0.)), (corner, (.57, 0., 0.)),
    ], (-.19, .80, .18), (756, 244), max(args.samples, 48))
    bpy.context.window.scene = straight_view
    bpy.data.scenes.remove(default_scene)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.region_3d.view_camera_zoom = 8
            area.spaces.active.shading.color_type = 'MATERIAL'
    render(preview, folder, 'preview_124x74.png', 1)
    render(straight_view, folder, 'straight_rgba.png', args.scale)
    render(corner_view, folder, 'corner_rgba.png', args.scale)
    for scene, name in [(straight_view, 'straight_rgba.png'),
                        (corner_view, 'corner_rgba.png')]:
        scene.render.resolution_x *= args.scale
        scene.render.resolution_y *= args.scale
        scene.render.filepath = '//' + name
    preview.render.filepath = '//preview_124x74.png'
    bpy.ops.wm.save_as_mainfile(
        filepath=str(folder / 'temple_wall.blend'), compress=True)


if __name__ == '__main__':
    main()
