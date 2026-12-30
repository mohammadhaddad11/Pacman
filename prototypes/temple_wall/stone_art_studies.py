"""Render three isolated Moss Court straight-wall art studies in Blender."""
from math import exp, sqrt
from pathlib import Path
from random import Random
import sys
from typing import Any

import bpy
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_temple_wall import (  # noqa: E402
    camera_and_lights, projection_check, ramp, solid, stone_material,
    stone_mesh, vine,
)

SCENES = ('01 Dressed limestone', '02 Fractured fieldstone',
          '03 Moss-grown ashlar')
PALETTE = ((.153, .132, .105), (.137, .120, .102), (.128, .118, .089))
GROUND_RISE = 58 / sqrt(124**2-74**2)
WIDTH, DEPTH = 372 / 124, 44 / 74
CUTS = (0, 61, 115, 184, 251, 310, 372)


def carve(x: float, y: float, cyan: bool) -> tuple[float, int]:
    """Cut a recessed framed square with a stone cross or cyan spiral."""
    square = max(abs(x), abs(y))
    inside = 1 - ramp(square, .093, .112)
    rim = 1 - ramp(abs(square-.116), .003, .009)
    recess = .030*inside - .009*rim
    if cyan:
        line = abs(square-.071)
        inner = abs(max(abs(x+.013), abs(y))-.034)
        cut = 1-ramp(min(line, inner if y > -.025 else 1.), .003, .008)
        return recess+.007*cut, 1 if cut > .44 else int(inside > .6)*2
    cross = min(abs(x-y), abs(x+y))
    mark = (1-ramp(cross, .007, .013))*(1-ramp(square, .062, .080))
    return recess-.015*mark, (2 if inside > .65 and mark < .45 else 0)


def dress(obj: Any, size: tuple[float, float, float], model: int,
          seed: int, wet: float, motif: str) -> None:
    """Sculpt chamfer planes, angular spalls and irregular fracture beds."""
    rng = Random(seed)
    w, d, h = size
    angle = (.042, .067, .048)[model]
    salt = Vector((rng.uniform(-30, 30), rng.uniform(-30, 30), 5.))
    chips = [(rng.uniform(-.44, .44)*w, rng.choice((-1, 1))*d*.50,
              rng.uniform(.024, .068), rng.uniform(.013, .040))
             for _ in range(4 if model == 1 else 3)]
    fissures = [(rng.uniform(-.40, .40)*w, rng.uniform(-.16, .12)*d,
                 rng.uniform(-.60, .60)) for _ in range(2)]
    stone = obj.data
    worn = stone.attributes['worn_edge'].data
    moisture = stone.attributes['joint_moisture'].data
    for index, v in enumerate(stone.vertices):
        x, y, z = v.co
        u, t, f = 2*x/w, 2*y/d, 2*z/h
        n = noise.noise_vector(salt+v.co*8.4)
        # Broad sloped facets clip the top and sides at the same time.
        bevel = max(0., abs(u)*.65+abs(t)*.86+max(f, 0.)*.72-1.76)
        v.co.x -= (1 if x >= 0 else -1)*bevel*angle*.40
        v.co.y -= (1 if y >= 0 else -1)*bevel*angle*.55
        v.co.z -= bevel*angle*(.81+.32*n[0])
        tool = max((max(0., 1-abs(x-a)/span-abs(y-b)/(span*.87))
                    * depth for a, b, span, depth in chips), default=0.)
        if f > .05:
            v.co.z -= tool*ramp(f, .05, .65)
            v.co.y -= (1 if y >= 0 else -1)*tool*.48
        vein = 0.
        for a, b, slope in fissures:
            wiggle = n[1]*.025
            distance = abs(x-a + slope*(y-b) + wiggle)
            length = max(0., 1-abs(y-b)/(d*.66))
            width = (.012, .019, .014)[model]
            vein = max(vein, max(0., 1-distance/width)*length)
        if motif and max(abs(x), abs(y)) < .125:
            if f > .7:
                cut, _ = carve(x, y, motif == 'cyan')
                v.co.z = h*.48-cut+n[0]*.002
        elif f > .30:
            v.co.z += n[0]*(.012, .032, .018)[model]
            v.co.z -= vein*(.028 if model == 1 else .018)
        elif abs(t) > .76:
            v.co.y -= (1 if y >= 0 else -1)*(
                max(0., n[0]+.30)*.012+vein*.008)
        worn[index].value = min(1., worn[index].value*1.32 + bevel*.82
                                + tool*15)
        patch = exp(-((x-w*.25)/(w*.23))**2-((y+d*.33)/(d*.50))**2)
        mask = wet*(patch*.94+vein*.87)*ramp(n[2], -.43, .23)
        if motif:
            mask *= ramp(max(abs(x), abs(y)), .123, .151)
        moisture[index].value = min(1., mask)
        for axis, length in enumerate(size):
            limit = length/2
            v.co[axis] = min(limit, max(-limit, v.co[axis]))
    if motif:
        for face in stone.polygons:
            x, y, z = face.center
            if z > .029 and max(abs(x), abs(y)) < .126:
                face.material_index = carve(x, y, motif == 'cyan')[1]
    stone.update()


def make_block(group: Any, name: str, bounds: tuple[float, ...],
               model: int, seed: int, wet: float, materials: Any,
               motif: str = '') -> None:
    """Seat one sculpted block inside its existing course allocation."""
    x, y, z, w, d, h = bounds
    if motif:
        template = bpy.data.objects['Moss Court inscription mesh']
        obj = bpy.data.objects.new(name, template.data.copy())
        group.objects.link(obj)
        obj.location = (x, y, z)
        for v in obj.data.vertices:
            v.co.x *= w/.40
            v.co.y *= d/.29
            v.co.z *= h/.152
        obj.data.materials.clear()
        obj.data.materials.append(materials[seed % 3])
        obj.data.materials.append(materials[3])
        obj.data.materials.append(materials[4])
    else:
        obj = stone_mesh(group, name, (x, y, z), (w, d, h),
                         (materials[seed % 3],), Random(seed))
    dress(obj, (w, d, h), model, seed, wet, motif)


def wall(scene: Any, model: int) -> None:
    """Build the same paired cap course and staggered wall faces."""
    label = SCENES[model]
    group = bpy.data.collections.new(label)
    scene.collection.children.link(group)
    red, green, blue = PALETTE[model]
    holder = bpy.data.meshes.new('Study materials')
    palette = bpy.data.objects.new('Material palette', holder)
    group.objects.link(palette)
    for i, gain in enumerate((.71, .93, 1.18)):
        mat = stone_material(f'{SCENES[model]} mineral {i+1}',
                             (red*gain, green*gain, blue*gain))
        for node in mat.node_tree.nodes:
            if node.bl_idname == 'ShaderNodeBump':
                distance = node.inputs['Distance']
                distance.default_value *= (.85, 1.02, .91)[model]
            if node.label == 'Contact shade from neighboring stones':
                node.inputs['Distance'].default_value = .12
        holder.materials.append(mat)
    cyan = bpy.data.materials.get('Subtle cyan inlay')
    if cyan is None:
        cyan = solid('Subtle cyan inlay', (.014, .33, .40), 1.65)
    holder.materials.append(cyan)
    bed = stone_material(label+' recessed bed', (.017, .014, .011),
                         moss=False)
    holder.materials.append(bed)
    rng = Random(992)
    height = .152
    base = GROUND_RISE-height
    for row, cuts in enumerate(((0, 49, 101, 144, 199, 249, 291, 337, 372),
                                (0, 33, 83, 137, 182, 228, 282, 326, 372))):
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            h = base/2
            bounds = ((a+b)/248-1.5, 0., h*(row+.5),
                      (b-a-2)/124, DEPTH-.048, h-.016)
            make_block(group, 'Staggered ashlar', bounds, model,
                       601+row*29+i, .62 if i % 3 == 0 else .18,
                       holder.materials)
    for row in range(2):
        for i, (a, b) in enumerate(zip(CUTS, CUTS[1:])):
            bounds = ((a+b)/248-1.5, (row-.5)*DEPTH/2,
                      GROUND_RISE-height/2, (b-a-1.5)/124,
                      DEPTH/2-1.5/74, height)
            motif = ('carved' if i == 0 else 'cyan' if i == 5 else '')
            make_block(group, 'Paired capstone', bounds, model,
                       141+row*71+i*7, (1.03, .84, 1.7)[model]
                       if i in (1, 3, 4) else .19, holder.materials,
                       motif if row == 0 else '')
    group.objects.unlink(palette)
    plants = [bpy.data.materials.get(f'Study ivy {i}') or solid(
        f'Study ivy {i}', value) for i, value in enumerate((
            (.035, .041, .009), (.065, .099, .009), (.094, .126, .017),
            (.039, .065, .007), (.115, .132, .019)))]
    for spot in ((-.56, .26, .91) if model == 2 else (.91,)):
        vine(group, 'Trailing ivy', spot, .041, .31, plants, rng)
    for obj in group.objects:
        if obj.name.startswith('Trailing ivy'):
            obj.location.z -= .613-GROUND_RISE


def main() -> None:
    """Save editable scenes and render each at 1x and 5x native scale."""
    output = Path(sys.argv[sys.argv.index('--')+1]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    noise.seed_set(9021)
    start = bpy.context.scene
    temp = bpy.data.collections.new('Temporary engraving template')
    motif = stone_mesh(temp, 'Moss Court inscription mesh', (0, 0, 0),
                       (.40, .29, .152), (), Random(777), 'carved')
    for model, label in enumerate(SCENES):
        scene = bpy.data.scenes.new(label)
        bpy.context.window.scene = scene
        wall(scene, model)
        camera = camera_and_lights(scene, (0., 0., .30), (412, 138), 24)
        bpy.context.view_layer.update()
        projection_check(scene, camera)
        for light in scene.objects:
            if light.name.startswith('Warm raking key'):
                light.data.size = (.65, .45, .75)[model]
            if light.name.startswith('Grazing amber edge'):
                light.data.energy = (142, 152, 126)[model]
    bpy.data.objects.remove(motif, do_unlink=True)
    bpy.data.collections.remove(temp)
    bpy.data.scenes.remove(start)
    bpy.context.window.scene = bpy.data.scenes[SCENES[0]]
    project = output/'Moss Court stone studies.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(project), compress=True)
    resume = '--resume' in sys.argv[sys.argv.index('--')+2:]
    for model, label in enumerate(SCENES):
        scene = bpy.data.scenes[label]
        bpy.context.window.scene = scene
        for factor, name in ((1, 'native'), (5, 'high')):
            target = output/f'{model+1:02d}-{name}.png'
            if resume and target.is_file():
                continue
            scene.render.resolution_percentage = 100*factor
            scene.cycles.samples = 18 if factor == 1 else 12
            scene.render.filepath = str(target)
            bpy.ops.render.render(write_still=True)
        scene.render.resolution_percentage = 100


if __name__ == '__main__':
    main()
