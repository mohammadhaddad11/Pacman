"""Bake all Moss Court sockets from the approved Blender masonry."""
import argparse
from math import pi
from pathlib import Path
import sys
from typing import Any

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


STEP_X = 124

N, E, S, W = 1, 2, 4, 8
CORNERS = (N | E, E | S, S | W, W | N)
WIDTH, HEIGHT = 160, 186
ANCHOR = (80, 123)


def enrich() -> None:
    """Adjust the inlay, edge color and joint moss in the preview project."""
    for material in bpy.data.materials:
        if material.name.startswith('Cyan '):
            shader = material.node_tree.nodes.get('Principled BSDF')
            strength = shader.inputs['Emission Strength']
            strength.default_value *= 1.09
        if not material.name.startswith('Basalt /'):
            continue
        tree = material.node_tree
        for link in tree.links:
            node = link.from_node
            if node.bl_idname != 'ShaderNodeAttribute':
                continue
            if node.attribute_name == 'joint_moisture':
                link.to_node.inputs[1].default_value = .55
            if node.attribute_name == 'worn_edge':
                socket = link.to_node.inputs[2]
                ramp = socket.links[0].from_node.color_ramp
                for element in ramp.elements:
                    r, g, b, alpha = element.color
                    element.color = (r * 1.08, g * 1.04, b, alpha)


def place(collection: Any, source: Any, rect: tuple[float, ...],
          angle: float = 0.) -> None:
    """Fit a dressed block to a socket while retaining its height."""
    x0, y0, x1, y1 = rect
    obj = source.copy()
    collection.objects.link(obj)
    obj.rotation_euler.z = angle
    scale_x, scale_y = ((x1 - x0) / source.dimensions.x,
                        (y1 - y0) / source.dimensions.y)
    bounds = source.bound_box
    raw = Vector(((bounds[0][0] + bounds[6][0]) * scale_x / 2,
                  (bounds[0][1] + bounds[6][1]) * scale_y / 2, 0))
    center = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0)) - raw
    rotation = obj.rotation_euler.to_matrix()
    obj.scale = (scale_x, scale_y, 1.)
    center = rotation @ center
    obj.location = (center.x, center.y, source.location.z)


def span(collection: Any, stones: list[list[Any]], start: float,
         end: float, north_south: bool, phase: int) -> None:
    """Stagger both ashlar courses and the split coping across a straight."""
    angle = pi / 2 if north_south else 0.
    for level, (course, splits) in enumerate(zip(stones, [
            (0., .37, .71, 1.), (0., .23, .58, .84, 1.),
            (0., .32, .66, 1.)])):
        for index, (a, b) in enumerate(zip(splits, splits[1:])):
            left = start + (end - start) * a + .006
            right = start + (end - start) * b - .006
            bands = [(-.293, -.004), (.004, .293)] if level == 2 else [
                (-.258, .258)]
            for band, (near, far) in enumerate(bands):
                source = course[(index + phase + band * 3) % len(course)]
                place(collection, source, (left, near, right, far), angle)


def build_socket(mask: int, style: str, stones: list[list[Any]],
                 glyphs: dict[str, Any], ivy: list[Any]) -> Any:
    """Build one true 3D socket for each nonempty compass mask."""
    collection = bpy.data.collections.new(f'Wall {mask:02d} {style}')
    if mask & (N | S) == 0 or mask & (E | W) == 0:
        north_south = bool(mask & (N | S))
        left, right = (S, N) if north_south else (W, E)
        span(collection, stones, -.5 if mask & left else -.294,
             .5 if mask & right else .294, north_south, mask)
        return collection

    for level, course in enumerate(stones):
        half = .293 if level == 2 else .258
        if level == 2:
            source = glyphs.get(style, course[mask % len(course)])
            place(collection, source, (-half, -half, half, half))
        else:
            split = -.074 if level == 0 else .096
            for index, (a, b) in enumerate([(-half, split), (split, half)]):
                source = course[(mask + index + level) % len(course)]
                place(collection, source, (a+.005, -half, b-.005, half))
        for side, angle in ((E, 0.), (N, pi/2), (W, pi), (S, -pi/2)):
            if mask & side:
                source = course[(mask + side + level) % len(course)]
                place(collection, source, (half+.007, -half, .494, half),
                      angle)
    if style == 'carved':
        edge = -.18 if mask & W else .18
        for source in ivy:
            plant = source.copy()
            collection.objects.link(plant)
            plant.location.x += .57 + edge
    return collection


def main() -> None:
    """Render all straight, terminal, elbow, tee and cross configurations."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--samples', type=int, default=20)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    scene = bpy.context.scene
    approved = bpy.data.collections['Straight | three cell span']
    groups = [[obj for obj in approved.objects
               if obj.name.startswith(prefix)]
              for prefix in ('Footing', 'Ashlar', 'Front coping')]
    glyphs = {obj['engraving']: obj for obj in approved.objects
              if 'engraving' in obj}
    ivy = [obj for obj in approved.objects
           if obj.name.startswith('Ivy on the center seam')]
    assert all(groups) and ivy and set(glyphs) == {'carved', 'cyan'}
    enrich()
    scene.collection.children.unlink(approved)
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, HEIGHT
    scene.cycles.samples = args.samples
    camera = scene.camera
    camera.data.ortho_scale = max(WIDTH, HEIGHT) / STEP_X
    bpy.context.view_layer.update()
    uv = world_to_camera_view(scene, camera, Vector((0, 0, 0)))
    adjust = (ANCHOR[1] - (1 - uv.y) * HEIGHT) / STEP_X
    up = camera.rotation_euler.to_matrix() @ Vector((0, adjust, 0))
    camera.location += up
    bpy.context.view_layer.update()
    registered = world_to_camera_view(scene, camera, Vector((0, 0, 0)))
    assert abs(registered.x * WIDTH - ANCHOR[0]) < .001
    assert abs((1 - registered.y) * HEIGHT - ANCHOR[1]) < .001
    modules = []
    for mask in range(1, 16):
        styles = ('plain', 'carved', 'cyan') if mask in CORNERS else ('plain',)
        for style in styles:
            module = build_socket(mask, style, groups, glyphs, ivy)
            scene.collection.children.link(module)
            scene.render.filepath = str(folder / f'{mask}-{style}.png')
            bpy.ops.render.render(write_still=True)
            module.hide_render = True
            module.hide_viewport = True
            modules.append(module)
    example = next(part for part in modules if part.name == 'Wall 10 plain')
    example.hide_render = False
    example.hide_viewport = False
    scene.render.filepath = '//wall-module.png'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(folder / 'wall_modules.blend'), compress=True)


if __name__ == '__main__':
    main()
