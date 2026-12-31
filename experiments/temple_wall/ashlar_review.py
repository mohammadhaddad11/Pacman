"""Render isolated full-width ashlar corner samples and their return."""
from pathlib import Path
from random import Random
import sys
from typing import Any

import bpy
from mathutils import noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stone_art_studies import CUTS, DEPTH, GROUND_RISE, dress  # noqa: E402
from generate_temple_wall import (  # noqa: E402
    camera_and_lights, color_mix, projection_check, ramp, solid,
    stone_material, stone_mesh, vine,
)

H = .152
BASE = GROUND_RISE-H


def frame(x: float, y: float, lit: bool) -> tuple[float, int]:
    """Cut two concentric channels around a sunken saltire."""
    s = max(abs(x), abs(y))
    gap = min(abs(s-.202), abs(s-.156))
    trench = 1-ramp(gap, .006, .016)
    field = 1-ramp(s, .124, .142)
    cross = (1-ramp(abs(abs(x)-abs(y)), .013, .032))
    cross *= 1-ramp(s, .092, .116)
    z = .068-.029*trench-.038*field+.022*cross
    if cross > .52:
        return z, 2 if lit else 1
    if field > .52 or trench > .54:
        return z, 3
    return z, int(.163 < s < .194 or .128 < s < .148)


def build(scene: Any, turn: bool) -> None:
    """Lay out paired courses and a single monolithic turning block."""
    group = bpy.data.collections.new(scene.name+' blocks')
    scene.collection.children.link(group)
    rock = [stone_material('Ashlar '+str(i), rgb) for i, rgb in enumerate((
        (.139, .122, .105), (.112, .102, .092), (.17, .144, .113),
        (.092, .081, .069), (.079, .068, .058), (.108, .094, .077)))]
    for mat in rock:
        for node in mat.node_tree.nodes:
            if node.type == 'TEX_VORONOI':
                node.inputs['Scale'].default_value = 5.4
            if node.type == 'VALTORGB':
                stops = node.color_ramp.elements
                if abs(stops[0].position-.005) < .001:
                    stops[0].color = (.01, .01, .01, 1.)
                    stops[1].position = .065
                if abs(stops[0].position-.44) < .001:
                    stops[0].position, stops[1].position = .36, .56
                if abs(stops[0].position-.35) < .001:
                    stops[1].color = (.43, .313, .184, 1.)
                    stops[2].color = (.59, .44, .281, 1.)
            if node.type == 'AMBIENT_OCCLUSION':
                node.inputs['Distance'].default_value = .205
        tree = mat.node_tree
        base = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        socket = base.inputs['Base Color']
        fault = tree.nodes.new('ShaderNodeAttribute')
        fault.attribute_name = 'Fissure'
        layer = color_mix(tree, fault.outputs['Fac'],
                          socket.links[0].from_socket, (.013, .01, .007, 1.))
        tree.links.new(layer, socket)
    trim = (stone_material('Burnished lip', (.31, .219, .128), moss=False),
            solid('Inlaid turquoise', (.011, .42, .56), 2.6),
            stone_material('Channel', (.022, .017, .013), moss=False))

    def block(x: float, y: float, w: float, d: float, seed: int,
              course: int = 2, symbol: str = '') -> None:
        """Keep the carving integral to the continuous upper surface."""
        cap = course == 2
        z = BASE+H/2 if cap else BASE*(course+.5)/2
        size = (w-.012, d-.015, H if cap else BASE/2-.012)
        mat = rock[seed % 3+(0 if cap else 3)]
        obj = stone_mesh(group, symbol or ('Coping' if cap else 'Ashlar'),
                         (x, y, z), size, (mat, *trim, mat, mat, mat),
                         Random(seed), 'carved' if symbol else '')
        mesh = obj.data
        points = [(v.index, v.co.copy()) for v in mesh.vertices
                  if symbol and v.co.z > .021 and
                  max(abs(v.co.x), abs(v.co.y)) < .224]
        dress(obj, size, 1, seed, (1.57 if seed % 5 in (1, 3) else .22), '')
        scar = mesh.attributes.new('Fissure', 'FLOAT', 'POINT').data
        rng = Random(seed*71)
        start = rng.uniform(-.27, .27)*w
        slope = rng.choice((-1., 1.))*rng.uniform(.36, .93)
        edge = mesh.attributes['worn_edge'].data
        moss = mesh.attributes['joint_moisture'].data
        for v in mesh.vertices:
            a, b, c = v.co
            along = b if cap else c
            drift = abs(along+.03)*.41-abs(along-.045)*.29
            delta = a-start+slope*along+drift+abs(along+.09)*.11
            if not symbol and (c > .035 if cap else b < -d*.38):
                strength = 1-ramp(abs(delta), .002, .015)
                scar[v.index].value = strength*.92
                v.co[2 if cap else 1] += (-1 if cap else 1)*strength*.014
                if .012 < delta < .026:
                    edge[v.index].value = .84
                if seed % 3 == 2:
                    moss[v.index].value += strength*.72
            margin = min(size[0]/2-abs(a), size[1]/2-abs(b))
            if c > size[2]*.29 and margin < .029:
                edge[v.index].value = max(edge[v.index].value,
                                          .87*ramp(margin, .002, .015))
                if seed % 3 == 0:
                    moss[v.index].value += .48*ramp(a+b, -.16, .12)
        if symbol:
            for index, p in points:
                height, _ = frame(p.x, p.y, symbol == 'Cyan')
                mesh.vertices[index].co = (p.x, p.y, height)
                moss[index].value = edge[index].value = 0.
            mesh.update()
            for face in mesh.polygons:
                a, b, c = face.center
                face.material_index = (frame(a, b, symbol == 'Cyan')[1]
                                       if c > .018 else 0)
        mesh.update()

    cuts = list(CUTS)
    samples = scene.name == 'Corner pair'
    if samples:
        cuts[1:3] = [DEPTH*124, 119]
    if turn or samples:
        cuts[-2] = 372-DEPTH*124
    mid = (cuts[-2]+372)/2
    left = cuts[1]/2
    for row, joints in enumerate((
            [0, left, 76, 121, 167, 215, 260, 303, mid, 372],
            [0, left, 61, 101, 145, 190, 237, 281, mid, 372])):
        for i, (a, b) in enumerate(zip(joints, joints[1:])):
            block((a+b)/248-1.5, 0., (b-a)/124, DEPTH-.042,
                  601+row*29+i, row)
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        x, w = (a+b)/248-1.5, (b-a)/124
        if (i == 5 and turn) or (samples and i in (0, 5)):
            block(x, 0., w, DEPTH, 142+i, 2, 'Cyan' if i else 'Carved')
        else:
            for row in range(2):
                block(x, (row-.5)*DEPTH/2, w, DEPTH/2, 141+row*71+i*7)
    if turn:
        cx = 1.5-DEPTH/2
        for row, stops in enumerate(((0., .35, .78, 1.2, 1.59),
                                     (0., .53, .90, 1.29, 1.59))):
            for i, (a, b) in enumerate(zip(stops, stops[1:])):
                block(cx, DEPTH/2+(a+b)/2, DEPTH-.034, b-a,
                      331+row*11+i, row)
        for i, (a, b) in enumerate(((0., .55), (.55, 1.05), (1.05, 1.59))):
            for row in range(2):
                block(cx+(row-.5)*DEPTH/2, DEPTH/2+(a+b)/2,
                      DEPTH/2, b-a, 458+i+row*7)
    greens = [solid('Leaf '+str(i), rgb) for i, rgb in enumerate((
        (.032, .047, .005), (.09, .13, .012), (.14, .17, .018),
        (.047, .076, .006), (.126, .16, .012)))]
    for k, spot in enumerate((-.57, .27, .88)):
        vine(group, 'Ivy', spot, .039, (.31, .18, .28)[k],
             greens, Random(988+k))
    for obj in group.objects:
        if obj.name.startswith('Ivy'):
            obj.location.z += GROUND_RISE-.613


def inlay(scene: Any) -> None:
    """Blend the cross into the recess using the sculpted vertex profile."""
    for obj in scene.objects:
        if not obj.name.startswith(('Cyan', 'Carved')):
            continue
        mesh = obj.data
        lit = obj.name.startswith('Cyan')
        bed = mesh.materials[3].copy()
        mesh.materials[3] = bed
        weight = mesh.attributes.new('Inlay', 'FLOAT', 'POINT').data
        for v in mesh.vertices:
            x, y, z = v.co
            if z > .015:
                weight[v.index].value = (1-ramp(abs(abs(x)-abs(y)),
                                                .012, .024)) * (
                    1-ramp(max(abs(x), abs(y)), .087, .108))
        for face in mesh.polygons:
            x, y, z = face.center
            if z > .016 and max(abs(x), abs(y)) < .122:
                face.material_index = 3
        tree = bed.node_tree
        output = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
        surface = output.inputs['Surface']
        mask = tree.nodes.new('ShaderNodeAttribute')
        mask.attribute_name = 'Inlay'
        insert = tree.nodes.new('ShaderNodeBsdfPrincipled')
        insert.inputs['Base Color'].default_value = (
            (.01, .37, .55, 1.) if lit else (.36, .252, .155, 1.))
        if lit:
            insert.inputs['Emission Color'].default_value = (.01, .49, .68, 1.)
            insert.inputs['Emission Strength'].default_value = 2.1
        blend = tree.nodes.new('ShaderNodeMixShader')
        tree.links.new(mask.outputs['Fac'], blend.inputs[0])
        tree.links.new(surface.links[0].from_socket, blend.inputs[1])
        tree.links.new(insert.outputs[0], blend.inputs[2])
        tree.links.new(blend.outputs[0], surface)


def main() -> None:
    """Render all review scenes at game scale and five times larger."""
    out = Path(sys.argv[sys.argv.index('--')+1])
    out.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    noise.seed_set(9021)
    for name in ('Corner pair', 'Straight', 'Corner'):
        turn = name == 'Corner'
        scene = (bpy.context.scene if name == 'Corner pair'
                 else bpy.data.scenes.new(name))
        scene.name = name
        bpy.context.window.scene = scene
        build(scene, turn)
        inlay(scene)
        camera = camera_and_lights(scene, (0., .795 if turn else 0., .30),
                                   (412, 256 if turn else 138), 12)
        bpy.context.view_layer.update()
        projection_check(scene, camera)
        for obj in scene.objects:
            if obj.name.startswith('Warm raking key'):
                obj.data.size = .62
            if obj.name.startswith('Grazing amber edge'):
                obj.data.energy = 155
        scene.render.filepath = str(out/(name+'.png'))
        bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Ashlar.blend'),
                                compress=True)
    for scene in bpy.data.scenes:
        bpy.context.window.scene = scene
        scene.render.resolution_percentage = 500
        scene.render.filepath = str(out/(scene.name+'-5x.png'))
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
