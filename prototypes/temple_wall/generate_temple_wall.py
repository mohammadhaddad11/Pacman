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
from mathutils.bvhtree import BVHTree


STEP_X, STEP_Y = 124, 74
PITCH = asin(STEP_Y / STEP_X)
WIDTH = .59
Vec3 = tuple[float, float, float]
TOP = .613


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


def stone_material(name: str, tint: Vec3, moss: bool = True) -> Any:
    """Shade brown-gray stone with erosion, mineral variation and moss."""
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*tint, 1.)
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    output = tree.nodes.get('Material Output')
    position = tree.nodes.new('ShaderNodeTexCoord').outputs['Object']
    mineral = texture(tree, position, 7., 4.)
    grain = texture(tree, position, 188., 2.)
    weather = texture(tree, position, 31., 4.)
    moss_pattern = texture(tree, position, 7.5, 4.)
    voronoi = tree.nodes.new('ShaderNodeTexVoronoi')
    voronoi.feature = 'DISTANCE_TO_EDGE'
    voronoi.inputs['Scale'].default_value = 15.
    warp = tree.nodes.new('ShaderNodeTexNoise')
    warp.inputs['Scale'].default_value = 46.
    warp.inputs['Detail'].default_value = 3.
    tree.links.new(position, warp.inputs['Vector'])
    bias = tree.nodes.new('ShaderNodeVectorMath')
    bias.operation = 'SCALE'
    tree.links.new(warp.outputs['Color'], bias.inputs[0])
    bias.inputs['Scale'].default_value = .058
    warped_position = tree.nodes.new('ShaderNodeVectorMath')
    warped_position.operation = 'ADD'
    tree.links.new(position, warped_position.inputs[0])
    tree.links.new(bias.outputs['Vector'], warped_position.inputs[1])
    tree.links.new(warped_position.outputs['Vector'], voronoi.inputs['Vector'])
    crevice = color_ramp(tree, voronoi.outputs['Distance'], [
        (.010, (.34, .34, .34, 1.)), (.068, (1., 1., 1., 1.)),
    ])
    palette = color_ramp(tree, mineral, [
        (.25, (*(channel * .29 for channel in tint), 1.)),
        (.53, (*tint, 1.)),
        (.77, (*(channel * 1.65 for channel in tint), 1.)),
    ])
    stain = color_mix(tree, .47, palette, (.044, .032, .022, 1.))
    stone = color_mix(tree, crevice, stain, palette)
    damp = tree.nodes.new('ShaderNodeAttribute')
    damp.attribute_name = 'joint_moisture'
    spread = tree.nodes.new('ShaderNodeMath')
    spread.operation = 'MULTIPLY_ADD'
    tree.links.new(damp.outputs['Fac'], spread.inputs[0])
    spread.inputs[1].default_value = .28
    tree.links.new(moss_pattern, spread.inputs[2])
    mask = color_ramp(tree, spread.outputs[0], [
        (.562, (0., 0., 0., 1.)), (.668, (1., 1., 1., 1.)),
    ])
    growth = color_mix(tree, weather, (.010, .019, .003, 1.),
                       (.115, .151, .013, 1.))
    ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 12
    ao.inputs['Distance'].default_value = .14
    surface = color_mix(tree, mask, stone, growth) if moss else stone
    shadow = color_mix(tree, .46, surface, (.014, .010, .006, 1.))
    tree.links.new(color_mix(tree, ao.outputs['AO'], shadow, surface),
                   shader.inputs['Base Color'])
    roughness = color_ramp(tree, grain, [
        (.23, (.64, .64, .64, 1.)), (.78, (.96, .96, .96, 1.)),
    ])
    tree.links.new(roughness, shader.inputs['Roughness'])
    bump = tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .43
    bump.inputs['Distance'].default_value = .010
    tree.links.new(grain, bump.inputs['Height'])
    tree.links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    displacement = tree.nodes.new('ShaderNodeDisplacement')
    displacement.inputs['Scale'].default_value = .017
    tree.links.new(color_mix(tree, .16, weather, crevice),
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


def groove(u: float, v: float, cyan: bool) -> tuple[float, int]:
    """Shape an integral stone frame and return the appropriate face slot."""
    square = max(abs(u), abs(v))
    rim = .015 * (1 - ramp(abs(square - .172), .008, .023))
    bed = -.029 * (1 - ramp(square, .134, .158))
    kerf = -.008 * (1 - ramp(abs(square - .200), .003, .009))
    if cyan:
        small_square = max(abs(u + .012), abs(v - .009))
        glyph = 1 - ramp(abs(small_square - .091), .004, .009)
        spiral = max(abs(u + .011), abs(v - .010))
        inner = (1 - ramp(abs(spiral - .046), .003, .009))
        inner *= ramp(u + v, -.044, -.014)
        line = max(glyph, inner)
        slot = 1 if line > .52 else 3 if square < .147 else 0
        return bed + rim + kerf - .006 * line, slot
    cross = min(abs(u - v), abs(u + v)) / sqrt(2)
    mark = (1 - ramp(cross, .007, .015)) * (1 - ramp(square, .100, .118))
    inset = bed + rim + kerf + .020 * mark
    return inset, 4 if mark > .46 else 2 if square < .147 else 0


def stone_mesh(collection: Any, name: str, center: Vec3, size: Vec3,
               materials: tuple[Any, ...], rng: Random,
               engraving: str = '') -> Any:
    """Build a watertight, individually chipped block with optional relief."""
    half = tuple(value / 2 for value in size)
    radius = min(half) * rng.uniform(.35, .50)
    inner = [value - radius for value in half]
    density = 212 if engraving else 43
    cuts = tuple(max(8, round(value * density)) for value in size)
    seed = Vector(tuple(rng.uniform(-70., 70.) for _ in range(3)))
    chips = [(Vector(tuple(rng.uniform(-h, h) for h in half)),
              rng.uniform(.033, .080), rng.uniform(.015, .035))
             for _ in range(15)]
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
        shape = noise.noise_vector(seed + point * 6.8)[0]
        offset = shape * (.032 if size[2] < .20 else .027)
        offset += noise.noise_vector(seed + point * 17.3)[2] * .008
        offset += noise.noise_vector(seed + point * 32)[1] * .007
        distances, _ = noise.voronoi(seed + point * 15)
        crack = 1. - ramp(distances[1] - distances[0], .008, .072)
        offset -= crack * .004
        bevel = 1. - max(abs(value) for value in normal)
        offset -= bevel * .13 * max(
            0., noise.noise_vector(seed + point * 17)[2])
        for origin, width, amount in chips:
            offset -= amount * exp(-((point - origin).length / width) ** 2)
        if engraving and key[2] == cuts[2]:
            depth, _ = groove(raw.x, raw.y, engraving == 'cyan')
            offset *= .16 + .84 * ramp(max(abs(raw.x), abs(raw.y)), .196, .234)
            point.z += depth
        point += normal * offset
        # Keep the original span and cap envelope through the end chips.
        for axis, bound in enumerate((1.503, .312)):
            world = center[axis] + point[axis]
            excess = max(0., abs(world) - bound)
            point[axis] -= excess if world > 0 else -excess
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
                        _, slot = groove(x, y, engraving == 'cyan')
                        if slot:
                            detail_faces[len(faces)] = slot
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
    patches = [
        (-1.03, -.08, TOP, .29), (.87, -.23, TOP - .025, .27),
        (-.40, -.24, TOP - .21, .16), (.68, -.25, TOP - .34, .16),
        (1.42, .20, TOP, .15), (-1.42, -.27, .09, .13),
        (.04, .07, TOP, .20), (-.68, -.29, .18, .12),
    ]
    for item, position in zip(moisture.data, vertices):
        x, y, z = (p + c for p, c in zip(position, center))
        item.value = max(
            exp(-((x - px) / reach) ** 2 - ((y - py) / reach) ** 2
                - ((z - pz) / .16) ** 2)
            for px, py, pz, reach in patches)
        if engraving:
            local_x, local_y, _ = position
            distance = max(abs(local_x), abs(local_y))
            item.value *= ramp(distance, .185, .235)
    if engraving:
        obj['engraving'] = engraving
    return obj


def masonry(collection: Any, name: str, intervals: list[tuple[float, float]],
            z: float, height: float, width: float, y: float,
            palette: list[Any], details: tuple[Any, ...], rng: Random,
            carvings: dict[int, str] | None = None) -> None:
    """Lay an irregular course between the established end sockets."""
    for index, (start, end) in enumerate(intervals):
        span = end - start - rng.uniform(.014, .026)
        across = width + rng.uniform(-.021, .012)
        style = (carvings or {}).get(index, '')
        suffix = f' - {style} relief' if style else ''
        stone_mesh(collection, f'{name} {index+1:02d}{suffix}',
                   ((start + end) / 2, y + rng.uniform(-.011, .011),
                    z + rng.uniform(-.006, .006)),
                   (span, across, height * rng.uniform(.97, 1.03)),
                   (rng.choice(palette), *details), rng, style)


def make_leaf(material: Any) -> Any:
    """Give ivy soft translucency and subtle leathery ridges."""
    tree = material.node_tree
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .67
    shader.inputs['Subsurface Weight'].default_value = .074
    shader.inputs['Subsurface Radius'].default_value = (.013, .022, .005)
    return material


def vine(collection: Any, name: str, x: float, spread: float,
         drop: float, materials: list[Any], rng: Random) -> None:
    """Grow several trailing stems with lobed, cupped leaves and veins."""
    stem = bpy.data.curves.new(name, 'CURVE')
    stem.dimensions = '3D'
    stem.bevel_depth = .0030
    stem.bevel_resolution = 2
    stem.materials.append(materials[0])
    stem_obj = bpy.data.objects.new(name, stem)
    collection.objects.link(stem_obj)
    vertices: list[Vec3] = []
    faces: list[tuple[int, ...]] = []
    slots: list[int] = []
    outline = [
        (0., 0.), (-.32, .18), (-.59, .21), (-.48, .43), (-.61, .64),
        (-.28, .66), (0., 1.), (.22, .66), (.49, .62), (.34, .42),
        (.46, .23), (.19, .16),
    ]
    for shoot in range(5):
        length = drop * rng.uniform(.50, 1.06)
        curve = stem.splines.new('POLY')
        curve.points.add(12)
        phase = rng.uniform(0., 2 * pi)
        for index, point in enumerate(curve.points):
            t = index / 12
            px = x + spread * (shoot - 2) * t + .023 * sin(8 * t + phase)
            py = -.214 - .092 * sin(min(1., t * 2.6) * pi / 2)
            pz = TOP - .008 - length * t ** 1.50
            point.co = (px, py, pz, 1.)
            point.radius = 1.0 - .78 * t
            if index % 2:
                continue
            roll = rng.choice((-1, 1)) * rng.uniform(.30, 1.24)
            size = rng.uniform(.040, .090) * (1 - .36 * t)
            leaf = rng.randrange(3)
            base = len(vertices)
            for across, along in outline:
                a, b = size * across, size * along * 1.18
                vertices.append((px + a * cos(roll) + b * sin(roll),
                                 py - .015 - size * (.43 * along),
                                 pz + a * sin(roll) - b * cos(roll)))
            vertices.append((px + .42 * size * sin(roll), py - .039,
                             pz - .42 * size * cos(roll)))
            for edge in range(len(outline)):
                faces.append((base + edge, base + (edge+1) % len(outline),
                              base + len(outline)))
                slots.append((leaf + 1) % 3 if edge in (0, 11) else leaf)
            # A narrow strip follows the folded central vein.
            mid = len(vertices)
            end = Vector(vertices[base + 6])
            ridge = Vector(vertices[base + len(outline)])
            root = Vector(vertices[base])
            for p in (root, ridge, end):
                vertices.extend([(p.x - .0009, p.y - .0009, p.z),
                                 (p.x + .0009, p.y - .0009, p.z)])
            faces.extend([(mid, mid + 1, mid + 3, mid + 2),
                          (mid + 2, mid + 3, mid + 5, mid + 4)])
            slots.extend([3, 3])
    mesh = bpy.data.meshes.new(name + ' leaves')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    for material in materials[1:]:
        mesh.materials.append(material)
    for face, slot in zip(mesh.polygons, slots):
        face.material_index = slot
        face.use_smooth = True


def moss_tufts(collection: Any, materials: list[Any], rng: Random) -> None:
    """Ray-place irregular moss cushions over several damp stone joints."""
    stones = [
        (obj, BVHTree.FromPolygons(
            [vertex.co for vertex in obj.data.vertices],
            [face.vertices[:] for face in obj.data.polygons]))
        for obj in collection.objects if obj.type == 'MESH'
    ]
    vertices: list[Vec3] = []
    faces: list[tuple[int, ...]] = []
    slots: list[int] = []
    for x, y, rx, ry, count in [
        (-.89, .059, .21, .16, 134), (.87, -.217, .23, .086, 170),
        (.28, .03, .19, .048, 65), (1.45, .12, .07, .14, 44),
    ]:
        for _ in range(count):
            px, py = rng.gauss(x, .48 * rx), rng.gauss(y, .48 * ry)
            if abs(px) > 1.465 or abs(py) > .270:
                continue
            point = Vector((px, py, TOP + .27))
            hits = []
            for block, tree in stones:
                if block.get('engraving') and max(
                        abs(px - block.location.x), abs(py - block.location.y)
                ) < .21:
                    continue
                loc, normal, _, _ = tree.ray_cast(
                    point - block.location, Vector((0., 0., -1.)))
                if loc is not None and loc.z + block.location.z > TOP - .155:
                    hits.append((loc + block.location, normal))
            if not hits:
                continue
            center, normal = max(hits, key=lambda hit: hit[0].z)
            if normal.z < .25:
                continue
            a = rng.uniform(.004, .013)
            b = a * rng.uniform(.61, 1.30)
            high = rng.uniform(.003, .012)
            base = len(vertices)
            phase = rng.uniform(0., 2 * pi)
            verts = []
            for index in range(7):
                angle = index * 2 * pi / 7 + phase
                dx, dy = a * cos(angle), b * sin(angle)
                dz = (normal.x * dx + normal.y * dy) / normal.z
                verts.append((center.x + dx, center.y + dy,
                              center.z - dz - .001))
            vertices.extend(verts)
            vertices.append((center.x + .002, center.y, center.z + high))
            for index in range(7):
                faces.append((base + index, base + (index+1) % 7, base + 7))
                slots.append(rng.randrange(3))
    mesh = bpy.data.meshes.new('Moss cushions')
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    for material in materials:
        mesh.materials.append(material)
    for face, slot in zip(mesh.polygons, slots):
        face.material_index = slot
        face.use_smooth = True


def build_straight(stone: list[Any], details: tuple[Any, ...],
                   greens: list[Any], moss: list[Any]) -> Any:
    """Rework the same three-cell straight as broad, staggered masonry."""
    straight = bpy.data.collections.new('Straight | three cell span')
    rng = Random(61042)
    for label, z, height, breaks in [
        ('Footing', .107, .226, [-1.5, -.85, -.24, .33, .87, 1.5]),
        ('Ashlar', .316, .219, [-1.5, -1.16, -.53, .07, .60, 1.12, 1.5]),
    ]:
        masonry(straight, label, list(zip(breaks, breaks[1:])), z, height,
                WIDTH - .065, 0., stone[2:], details, rng)
    # Low, set-back stones close the deep horizontal bed joints.
    core = [(-1.46, -.52), (-.52, .47), (.47, 1.46)]
    masonry(straight, 'Recessed bedding stone', core, .240, .44,
            .215, 0., stone[-1:], details, rng)
    masonry(straight, 'Framed capstone', [(-1.5, -.90), (.89, 1.5)],
            .520, .186, WIDTH, 0., stone[:3], details, rng,
            {0: 'carved', 1: 'cyan'})
    front = [(-.90, -.57), (-.57, -.19), (-.19, .19), (.19, .54), (.54, .89)]
    back = [(-.90, -.56), (-.56, -.30), (-.30, .01), (.01, .43), (.43, .89)]
    for label, blocks, y in [('Front coping', front, -.143),
                             ('Back coping', back, .143)]:
        masonry(straight, label, blocks, .523, .175, .294,
                y, stone[:3], details, rng)
    moss_tufts(straight, moss, rng)
    vine(straight, 'Ivy at cyan cap', .86, .072, .429, greens, rng)
    vine(straight, 'Ivy on the center seam', -.57, .035, .224, greens, rng)
    return straight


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
    sky.inputs['Color'].default_value = (.57, .50, .40, 1.)
    sky.inputs['Strength'].default_value = .12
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
        ('Warm raking key', (-3., -.55, 4.), 635, 1.85, (1., .79, .55)),
        ('Soft reflected fill', (1., -2.7, 1.9), 105, 3., (.95, .79, .63)),
        ('Soft golden edge', (2., 2., 3.), 272, 2.4, (1., .86, .63)),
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


def make_scene(assets: Any, center: Vec3, canvas: tuple[int, int],
               samples: int) -> Any:
    """Create an editable view and record its ground registration."""
    scene = bpy.data.scenes.new('Straight wall | revised')
    scene.collection.children.link(assets)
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
    parser.add_argument('--samples', type=int, default=48)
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
        stone_material('Basalt / warm worn face', (.161, .127, .091)),
        stone_material('Basalt / brown-gray face', (.147, .121, .098)),
        stone_material('Basalt / mineral-gray face', (.132, .115, .099)),
        stone_material('Basalt / damp umber', (.094, .069, .045)),
        stone_material('Basalt / deep olive-brown', (.077, .063, .037)),
    ]
    details = (
        solid('Cyan mineral inlay', (.023, .29, .36), 1.48),
        stone_material('Weathering in carved recess', (.073, .055, .039),
                       moss=False),
        stone_material('Oxidized setting', (.049, .075, .066), moss=False),
        stone_material('Worn raised mark', (.155, .121, .085), moss=False),
    )
    greens = [make_leaf(solid(name, tint)) for name, tint in [
        ('Ivy stems', (.075, .056, .017)),
        ('Ivy / fresh tips', (.128, .162, .020)),
        ('Ivy / olive leaf', (.073, .112, .013)),
        ('Ivy / shaded leaf', (.037, .068, .007)),
        ('Ivy / veins', (.154, .176, .027)),
    ]]
    moss = [solid(name, tint) for name, tint in [
        ('Moss / green tips', (.104, .135, .014)),
        ('Moss / olive-green', (.063, .093, .008)),
        ('Moss / shaded gold-green', (.039, .061, .006)),
    ]]
    straight = build_straight(stone, details, greens, moss)
    straight_view = make_scene(straight, (0., 0., .303), (412, 138),
                               args.samples)
    bpy.context.window.scene = straight_view
    bpy.data.scenes.remove(default_scene)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.region_3d.view_perspective = 'CAMERA'
            area.spaces.active.region_3d.view_camera_zoom = 8
            area.spaces.active.shading.color_type = 'MATERIAL'
    straight_view.cycles.samples = max(48, args.samples)
    render(straight_view, folder, 'straight_refined_124x74.png', 1)
    straight_view.cycles.samples = args.samples
    render(straight_view, folder, 'straight_refined_rgba.png', args.scale)
    straight_view.render.resolution_x *= args.scale
    straight_view.render.resolution_y *= args.scale
    straight_view.render.filepath = '//straight_refined_rgba.png'
    bpy.ops.wm.save_as_mainfile(
        filepath=str(folder / 'temple_wall_refined.blend'), compress=True)


if __name__ == '__main__':
    main()
