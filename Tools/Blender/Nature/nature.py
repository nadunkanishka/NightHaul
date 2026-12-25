"""Night Haul nature set. Every shape is made here from formulas; nothing is copied from another pack.
Writes to Tools/Blender/build/Nature. Run: blender -b --factory-startup -P nature.py [-- asset names...]   (no names = all)
Look rules, taken from the truck: metres, matte solid colours, broad flat planes that meet at narrow bevels."""
import bpy, sys, os, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import Asset, material
import plants, trees, rocks

# name -> (group, colour swaps, snow). Assets in one group share one shape, so it is made once.
SET, MAKE, LODS = {}, {}, {}
def group(key, fn, lods, *members):
    MAKE[key], LODS[key] = fn, lods
    for n, swap, snow in members: SET[n] = (key, swap, snow)
for n, f in plants.SMALL.items(): group(n, f, 3, (n, {}, False))
for i, (rows, H) in plants.PALM.items(): group(f'PalmTree_{i}', lambda a, r=rows, h=H: plants.palm(a, r, h), 3, (f'PalmTree_{i}', {}, False))
for i in range(1, 6):
    group(f'Cactus_{i}', lambda a, k=i: plants.cactus(a, k), 4, (f'Cactus_{i}', {}, False))
    if i > 1: group(f'CactusFlowers_{i}', lambda a, k=i: plants.cactus(a, k, True), 4, (f'CactusFlowers_{i}', {}, False))

GREEN = dict(CommonTree=('leaf', 'leaf_dk'), BirchTree=('lime', 'lime_dk'), Willow=('willow', 'willow_dk'))
AUTUMN = dict(CommonTree=(('orange', 'amber'), ('gold', 'orange'), ('orange', 'gold'), ('amber', 'rust'), ('rust', 'orange')), BirchTree=(('orange', 'gold'), ('gold', 'amber'), ('gold', 'orange'), ('orange', 'gold'), ('gold', 'orange')),
    Willow=(('amber', 'rust'), ('gold', 'amber'), ('orange', 'rust'), ('amber', 'rust'), ('gold', 'orange')))
for kind, spec in (('CommonTree', trees.COMMON), ('BirchTree', trees.BIRCH), ('Willow', trees.WILLOW)):
    for i in range(1, 6):
        g, u = dict(zip('AB', GREEN[kind])), dict(zip('AB', AUTUMN[kind][i-1])); style = dict(CommonTree='common', BirchTree='birch', Willow='willow')[kind]
        group(f'{kind}_{i}', lambda a, s=spec[i], k=style: trees.leafy(a, s, k), 4, (f'{kind}_{i}', g, False), (f'{kind}_Autumn_{i}', u, False), (f'{kind}_Snow_{i}', g, True))
        group(f'{kind}_Dead_{i}', lambda a, k=kind, i=i: trees.bare(a, k, i), 4, (f'{kind}_Dead_{i}', {}, False), (f'{kind}_Dead_Snow_{i}', {}, True))
tiers = lambda *c: {f'{k}{i}': c[i % len(c)][j] for i in range(3) for j, k in enumerate('AB')}
GP, OR, GO, AM, RU = ('pine', 'pine_dk'), ('orange', 'rust'), ('gold', 'amber'), ('amber', 'rust'), ('rust', 'bark_dk')
for i, c in enumerate(((OR, GO), (OR, AM, RU), (AM, OR, GO), (GO, OR), (OR, GO, AM)), 1):
    group(f'PineTree_{i}', lambda a, i=i: trees.pine(a, **trees.PINES[i]), 4, (f'PineTree_{i}', tiers(GP), False), (f'PineTree_Autumn_{i}', tiers(*c), False), (f'PineTree_Snow_{i}', tiers(GP), True))
for i in (1, 2):
    g = dict(A='leaf', B='leaf_dk'); group(f'Bush_{i}', lambda a, i=i: trees.bush(a, i), 3, (f'Bush_{i}', g, False), (f'Bush_Snow_{i}', g, True)); group(f'BushBerries_{i}', lambda a, i=i: trees.bush(a, i, 16), 3, (f'BushBerries_{i}', g, False))
for i in range(1, 8): group(f'Rock_{i}', lambda a, i=i: rocks.rock(a, i), 3, (f'Rock_{i}', {}, False), (f'Rock_Moss_{i}', {}, 'moss'), (f'Rock_Snow_{i}', {}, True))
for n, f in (('TreeStump', rocks.stump), ('WoodLog', rocks.log)): group(n, f, 3, (n, {}, False), (n+'_Moss', {}, 'moss'), (n+'_Snow', {}, True))

SEED = lambda key: zlib.crc32(key.replace('CactusFlowers', 'Cactus').replace('Bush_', 'BushBerries_').replace('Rock_2', 'Rock_Moss_2').encode())
def main(names):
    if set(names) - set(SET): sys.exit(f'No such model: {sorted(set(names) - set(SET))}')
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build', 'Nature')
    os.makedirs(out, exist_ok=True); jobs = {}
    for n in (n for n in SET if not names or n in names): jobs.setdefault(SET[n][0], []).append(n)
    for key, members in jobs.items():
        bpy.ops.wm.read_factory_settings(use_empty=True); base = Asset(SEED(key), LODS[key]); MAKE[key](base)
        for n in members:
            bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.system = 'METRIC'; a = base.copy()
            [f(a) for f in (base.moss if SET[n][2] == 'moss' else base.late if SET[n][2] else ())]
            o = a.build(n, material(), SET[n][1]); bpy.context.view_layer.update()
            print('Q', n, [len(x.data.polygons) for x in o], 'tris', len(a.hulls), 'boxes', [round(x, 2) for x in o[0].dimensions], flush=True)
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, n+'.blend'), compress=True)

if __name__ == '__main__':
    if sys.argv[-1] == 'list': print(*[f'{k}: '+' '.join(n for n in SET if SET[n][0] == k) for k in MAKE], sep='\n'); sys.exit()
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
