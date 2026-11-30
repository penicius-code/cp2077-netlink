"""Build netlink_screen.ent + netlink_screen.mesh for Cyberslop Kiroshi NetLink and pack CyberslopKiroshiNetLink.archive.

1.7.2: built from the game's own files only (up to 1.7.1 the entity was an edited copy of Computer Anywhere's
tablet_computer.ent). Sources, serialized to JSON with WolvenKit CLI 9.1.0 from the 2.5 game archives:
- tools\\source\\bunker_laptop.ent.json        = ep1\\gameplay\\devices\\masters\\computers\\bunker_laptop.ent
  (ep1_2_gamedata.archive): the Computer device entity and its device logic components.
- tools\\source\\computer_appearance_3.ent.json = base\\gameplay\\devices\\masters\\computers\\appearances\\
  computer_appearance_3.ent (basegame_4_gamedata.archive): the screen mesh component "computer", the 16:9 computer
  UI component "terminalui" (Computer_16x9 / Zetatech, computer_16_9.inkwidget) and the zoom camera.
- tools\\source\\tablet_c_neo_military.mesh.json = base\\environment\\decoration\\electronics\\devices\\tablet\\
  tablet_c_neo_military.mesh (vanilla), copied to netlink_screen.mesh with a see-through screen material.

Kept from bunker_laptop.ent: the Computer entity, audio, FxResourceMapper, controller, audioComp, master, UI_Slots,
reactionComp, GameplayRole, IKslots, main_slot, ToggleZoomInteraction, interaction. Its scanning, stats, durability,
workspots, vfx, targeting, collider, laptop meshes and takeover camera are left out (a floating screen needs none);
its laptop appearances are dropped (the visual components sit in the entity itself).

NetLink settings on top of the vanilla data:
- controller: starts on the internet page, never sleeps, no laptop lid animation, no quickhacks, resolves its state on
  attach, no skill checks.
- computer: our mesh, chunk 2 only (the 4-vertex screen_UI quad, 23.4 x 13.2 cm, centre (0.0049, -0.0975, 0.0077)
  in mesh space), no parent, quad centre SCREEN_DIST m ahead of the entity origin facing it, no shadows, no motion
  blur.
- terminalui: on the mesh at its origin, projection plane 2 x 2 m with the default face vector (the values the
  NetLink screen ran with since 1.0.0, so cursor mapping stays as it was).
- cameraZoomComponent: no parent, identity transform (entity origin looking +Y at the screen), near plane
  override 1 (as since 1.0.0; the CET script's 0.115 m minimum rests on it).
- interaction: disabled (no world prompt on the floating screen).
The CET script places the entity at V's eye and sets the FOV and distance at runtime.

Usage: python -I -X utf8 build_ent.py
"""
import copy
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.path.dirname(HERE)
SRC = os.path.join(HERE, 'source')
SRC_DEVICE = os.path.join(SRC, 'bunker_laptop.ent.json')
SRC_LOOK = os.path.join(SRC, 'computer_appearance_3.ent.json')
SRC_MESH_JSON = os.path.join(SRC, 'tablet_c_neo_military.mesh.json')
BUILD = os.path.join(REL, 'build')
PACK_ROOT = os.path.join(BUILD, 'CyberslopKiroshiNetLink')  # folder name = archive name
ENT_REL = r'base\cyberslop\kiroshi_netlink\netlink_screen.ent'
MESH_REL = r'base\cyberslop\kiroshi_netlink\netlink_screen.mesh'
OUT_ARCHIVE_DIR = os.path.join(REL, 'src', 'archive', 'pc', 'mod')
WKIT = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'WolvenKit.Console', '9.1.0', 'WolvenKit.CLI.exe')

FROM_DEVICE = ['audio', 'FxResourceMapper', 'controller', 'audioComp', 'master', 'UI_Slots', 'reactionComp',
               'GameplayRole', 'IKslots', 'main_slot', 'ToggleZoomInteraction', 'interaction']
FROM_LOOK = ['computer', 'terminalui', 'cameraZoomComponent']
ORDER = ['computer', 'audio', 'FxResourceMapper', 'terminalui', 'controller', 'audioComp', 'cameraZoomComponent',
         'master', 'UI_Slots', 'reactionComp', 'GameplayRole', 'IKslots', 'main_slot', 'ToggleZoomInteraction',
         'interaction']

SCREEN_MT = r'base\fx\shaders\parallaxscreen_transparent_ui.mt'
# Match the opaque screen_ui.mi look (EmissiveEV 2.5), no parallax ghost layers, no scanlines, no 5 % upscale.
SCREEN_VALUES = [
    {'$type': 'Float', 'EmissiveEV': 2.5},
    {'$type': 'Float', 'AdditiveAlphaBlend': 0},
    {'$type': 'Float', 'LayersSeparation': 0},
    {'$type': 'Vector4', 'IntensityPerLayer': {'$type': 'Vector4', 'W': 0, 'X': 1, 'Y': 0, 'Z': 0}},
    {'$type': 'Float', 'ScanlinesIntensity': 0},
    {'$type': 'Float', 'ImageScale': 1},
    {'$type': 'Float', 'IsBroken': 0},
    {'$type': 'Float', 'EdgeMask': 0},
    {'$type': 'Float', 'AlphaAsOne': 0},
]
BASE_EV = 2.5
# 1.7.4 brightness steps: one entity + mesh per step, identical to step 0 except the screen material's EmissiveEV
# (+0.5 EV per step; the shader reads EmissiveEV: parallaxscreen_transparent_ui.mt usedParameters, its own default
# is 6). EmissiveEVRaytracingBias takes the same amount off again for ray-traced lighting, so a brighter panel
# does not light V's surroundings more than before. Step 0 = the 1.7.2 files, byte for byte.
BRIGHT_STEP = 0.5
BRIGHT_STEPS = 12  # 0 .. +6 EV
STEP = 0


def set_step(k):
    """Point the module at brightness step k: file names and screen material values."""
    global STEP, ENT_REL, MESH_REL, SCREEN_VALUES
    STEP = k
    suffix = '' if k == 0 else '_b%02d' % k
    ENT_REL = r'base\cyberslop\kiroshi_netlink\netlink_screen%s.ent' % suffix
    MESH_REL = r'base\cyberslop\kiroshi_netlink\netlink_screen%s.mesh' % suffix
    vals = [v for v in SCREEN_VALUES if 'EmissiveEV' not in v and 'EmissiveEVRaytracingBias' not in v]
    vals.insert(0, {'$type': 'Float', 'EmissiveEV': BASE_EV + BRIGHT_STEP * k})
    if k:
        vals.append({'$type': 'Float', 'EmissiveEVRaytracingBias': -BRIGHT_STEP * k})
    SCREEN_VALUES = vals


def base_name(rel):
    return os.path.basename(rel)
SCREEN_CENTRE = (0.0049, -0.09745, 0.0077)  # mesh space, from the glb export of chunk 2
SCREEN_DIST = 0.23  # default; the script recomputes it from FOV and panel size
Q_SCREEN = (0.0, -0.70710678, 0.70710678, 0.0)  # i, j, k, r (180 deg about (0,-1,1)/sqrt2)


def qrot(q, v):
    x, y, z, w = q
    cx = y * v[2] - z * v[1]
    cy = z * v[0] - x * v[2]
    cz = x * v[1] - y * v[0]
    ccx = y * cz - z * cy
    ccy = z * cx - x * cz
    ccz = x * cy - y * cx
    return (v[0] + 2 * (w * cx + ccx), v[1] + 2 * (w * cy + ccy), v[2] + 2 * (w * cz + ccz))


def fixed(v):
    return {'$type': 'FixedPoint', 'Bits': int(round(v * 65536))}


def world_transform(pos, q):
    return {
        '$type': 'WorldTransform',
        'Orientation': {'$type': 'Quaternion', 'i': q[0], 'j': q[1], 'k': q[2], 'r': q[3]},
        'Position': {'$type': 'WorldPosition', 'x': fixed(pos[0]), 'y': fixed(pos[1]), 'z': fixed(pos[2])},
    }


def mesh_position():
    rc = qrot(Q_SCREEN, SCREEN_CENTRE)
    return (0.0 - rc[0], SCREEN_DIST - rc[1], 0.0 - rc[2])


def name_of(c):
    n = c.get('name')
    return n.get('$value') if isinstance(n, dict) else None


def cname(v):
    return {'$type': 'CName', '$storage': 'string', '$value': v}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


# ---------------------------------------------------------------------------------------------- handle bookkeeping
def to_refs(o):
    """A components-list entry is its compiled chunk with every handle definition replaced by a reference."""
    if isinstance(o, dict):
        if 'HandleId' in o:
            return {'HandleRefId': o['HandleId']}
        return {k: to_refs(v) for k, v in o.items()}
    if isinstance(o, list):
        return [to_refs(v) for v in o]
    return o


def renumber(o, counter):
    if isinstance(o, dict):
        if 'HandleId' in o:
            o['HandleId'] = str(counter[0])
            counter[0] += 1
        for v in o.values():
            renumber(v, counter)
    elif isinstance(o, list):
        for v in o:
            renumber(v, counter)


def collect(o, key, out):
    if isinstance(o, dict):
        if key in o:
            out.append(str(o[key]))
        for v in o.values():
            collect(v, key, out)
    elif isinstance(o, list):
        for v in o:
            collect(v, key, out)
    return out


def check_layout(doc, label):
    """Prove on a vanilla file that components == to_refs(chunks) and CruidDict == chunk ids, so the rebuild
    follows the same layout the game's own files use."""
    root = doc['Data']['RootChunk']
    data = root['compiledData']['Data']
    chunks = data['Chunks']
    assert to_refs(chunks[1:]) == root['components'], label + ': components are not the chunk refs'
    for i, c in enumerate(chunks):
        want = '0' if i == 0 else str(c['id'])
        assert str(data['CruidDict'][str(i)]) == want, (label, i)
    assert root['entity']['Data'] == chunks[0], label + ': entity differs from chunk 0'


# ---------------------------------------------------------------------------------------------- edits
def patch(c):
    n = name_of(c)
    if n == 'computer':
        assert c['$type'] == 'entPhysicalMeshComponent', c['$type']
        c['mesh']['DepotPath']['$value'] = MESH_REL
        c['chunkMask'] = '4'
        c['parentTransform'] = None
        c['localTransform'] = world_transform(mesh_position(), Q_SCREEN)
        for k in ('castShadows', 'castLocalShadows', 'castRayTracedGlobalShadows', 'castRayTracedLocalShadows'):
            c[k] = 'Never'
        c['motionBlurScale'] = 0
        # query filter bit 21 as on handheld tablet props (vanilla monitor: bit 22); the value NetLink ran with
        c['filterData']['Data']['queryFilter']['mask2'] = '2097152'
    elif n == 'terminalui':
        assert c['$type'] == 'WorldWidgetComponent', c['$type']
        assert c['parentTransform']['Data']['bindName']['$value'] == 'computer'
        assert c['meshTargetBinding']['Data']['bindName']['$value'] == 'computer'
        assert c['screenDefinition']['screenDefinition']['$value'] == 'DevicesUIDefinitions.Computer_16x9'
        assert c['widgetResource']['DepotPath']['$value'].endswith('computer_16_9.inkwidget')
        c['localTransform'] = world_transform((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        p = c['sceneWidgetProperties']
        p['projectionPlaneSize']['X'] = 2
        p['projectionPlaneSize']['Y'] = 2
        p['useCustomFaceVector'] = 0
        p['faceVector']['X'] = 0
        p['faceVector']['Y'] = 0
        p['faceVector']['Z'] = 1
    elif n == 'cameraZoomComponent':
        assert c['$type'] == 'gameCameraComponent', c['$type']
        c['parentTransform'] = None
        c['localTransform'] = world_transform((0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))
        c['nearPlaneOverride'] = 1
    elif n == 'controller':
        assert c['$type'] == 'ComputerController', c['$type']
        ps = c['persistentState']['Data']
        assert ps['$type'] == 'ComputerControllerPS', ps['$type']
        setup = ps['computerSetup']
        setup['startingMenu'] = 'INTERNET'
        setup['ignoreSleepMode'] = 1
        setup['animationState'] = 'None'
        ps['disableQuickHacks'] = 1
        ps['forceResolveStateOnAttach'] = 1
        ps['terminalSkillChecks'] = None
    elif n == 'interaction':
        assert c['$type'] == 'gameinteractionsComponent', c['$type']
        c['isEnabled'] = 0


def build_doc():
    dev, look = load(SRC_DEVICE), load(SRC_LOOK)
    check_layout(dev, 'bunker_laptop')
    check_layout(look, 'computer_appearance_3')
    dev_chunks = {name_of(c): c for c in dev['Data']['RootChunk']['compiledData']['Data']['Chunks'][1:]}
    look_chunks = {name_of(c): c for c in look['Data']['RootChunk']['compiledData']['Data']['Chunks'][1:]}
    assert dev['Data']['RootChunk']['entity']['Data']['$type'] == 'Computer'

    picked = {}
    for n in FROM_DEVICE:
        picked[n] = copy.deepcopy(dev_chunks[n])
    for n in FROM_LOOK:
        picked[n] = copy.deepcopy(look_chunks[n])
    assert sorted(picked) == sorted(ORDER)

    doc = copy.deepcopy(dev)
    root = doc['Data']['RootChunk']
    data = root['compiledData']['Data']
    chunks = [copy.deepcopy(data['Chunks'][0])] + [picked[n] for n in ORDER]
    for c in chunks[1:]:
        patch(c)

    # every binding must point at a component that is still there
    names = set(ORDER)
    for c in chunks[1:]:
        for key in ('parentTransform', 'meshTargetBinding'):
            h = c.get(key)
            if h and h.get('Data'):
                b = h['Data']['bindName']['$value']
                assert b in names, (name_of(c), key, b)
    ids = [str(c['id']) for c in chunks[1:]]
    assert len(set(ids)) == len(ids), 'duplicate component ids'

    counter = [0]
    renumber(chunks, counter)
    data['Chunks'] = chunks
    data['CruidDict'] = {str(i): ('0' if i == 0 else str(c['id'])) for i, c in enumerate(chunks)}
    root['components'] = to_refs(chunks[1:])
    root['entity'] = {'HandleId': str(counter[0]), 'Data': copy.deepcopy(chunks[0])}
    root['appearances'] = []
    root['defaultAppearance'] = cname('default')
    root['resolvedDependencies'] = []
    root['inplaceResources'] = []
    doc['Header']['ArchiveFileName'] = ENT_REL

    defs = collect(doc, 'HandleId', [])
    refs = collect(doc, 'HandleRefId', [])
    assert len(set(defs)) == len(defs), 'duplicate handle ids'
    assert set(refs) <= set(defs), ('refs without a definition', set(refs) - set(defs))
    text = json.dumps(doc)
    assert 'ep1\\\\' not in text and 'deceptious' not in text.lower(), 'foreign path left in the entity'
    return doc


def f32(o):
    if isinstance(o, float):
        return float('%.6g' % o)
    if isinstance(o, dict):
        return {k: f32(v) for k, v in o.items()}
    if isinstance(o, list):
        return [f32(v) for v in o]
    return o


def run(args):
    print('>', ' '.join(args))
    r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace')
    tail = (r.stdout + r.stderr).strip().splitlines()[-4:]
    for line in tail:
        print('   ', line)
    if r.returncode != 0 or any('Error' in line for line in tail):
        sys.exit('WolvenKit step failed')




def build_mesh():
    doc = load(SRC_MESH_JSON)
    root = doc['Data']['RootChunk']
    entry = root['materialEntries'][0]
    assert entry['name']['$value'] == 'screen_UI' and int(entry['isLocalInstance']) == 1, entry
    inst = root['preloadLocalMaterialInstances'][int(entry['index'])]['Data']
    assert inst['baseMaterial']['DepotPath']['$value'] == r'base\materials\screen\screen_ui.mi', inst['baseMaterial']
    inst['baseMaterial']['DepotPath']['$value'] = SCREEN_MT
    inst['values'] = copy.deepcopy(SCREEN_VALUES)
    doc['Header']['ArchiveFileName'] = MESH_REL
    name = base_name(MESH_REL)
    json_path = os.path.join(BUILD, name + '.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=2)
    run([WKIT, 'convert', 'deserialize', json_path, '-o', BUILD])
    mesh_path = os.path.join(PACK_ROOT, MESH_REL)
    shutil.move(os.path.join(BUILD, name), mesh_path)
    check_dir = os.path.join(BUILD, 'roundtrip')
    shutil.copy(mesh_path, check_dir)
    run([WKIT, 'convert', 'serialize', os.path.join(check_dir, name)])
    back = load(os.path.join(check_dir, name + '.json'))['Data']['RootChunk']
    b = back['preloadLocalMaterialInstances'][int(entry['index'])]['Data']
    assert b['baseMaterial']['DepotPath']['$value'] == SCREEN_MT, 'mesh material edit lost'
    assert len(b['values']) == len(SCREEN_VALUES)
    ev = [v['EmissiveEV'] for v in b['values'] if 'EmissiveEV' in v]
    assert len(ev) == 1 and abs(ev[0] - (BASE_EV + BRIGHT_STEP * STEP)) < 1e-6, ev
    bias = [v['EmissiveEVRaytracingBias'] for v in b['values'] if 'EmissiveEVRaytracingBias' in v]
    assert (bias == []) if STEP == 0 else (len(bias) == 1 and abs(bias[0] + BRIGHT_STEP * STEP) < 1e-6), bias
    print('mesh round trip ok; step', STEP, 'EmissiveEV', ev[0], 'RT bias', bias)


def build_step(k):
    set_step(k)
    doc = build_doc()
    ent_path = os.path.join(PACK_ROOT, ENT_REL)
    os.makedirs(os.path.dirname(ent_path), exist_ok=True)
    name = base_name(ENT_REL)
    json_path = os.path.join(BUILD, name + '.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(doc, f, indent=2)
    run([WKIT, 'convert', 'deserialize', json_path, '-o', BUILD])
    shutil.move(os.path.join(BUILD, name), ent_path)

    # Round trip: serialize the built .ent again and check it came back as built.
    check_dir = os.path.join(BUILD, 'roundtrip')
    os.makedirs(check_dir, exist_ok=True)
    shutil.copy(ent_path, check_dir)
    run([WKIT, 'convert', 'serialize', os.path.join(check_dir, name)])
    back = load(os.path.join(check_dir, name + '.json'))
    # floats come back as float32 (0.70710678 -> 0.707106769): compare at 6 significant digits
    for key in ('components', 'entity'):
        assert f32(back['Data']['RootChunk'][key]) == f32(doc['Data']['RootChunk'][key]), key + ' changed'
    assert f32(back['Data']['RootChunk']['compiledData']['Data']) == \
        f32(doc['Data']['RootChunk']['compiledData']['Data']), 'compiled data changed'
    meshes = [c['mesh']['DepotPath']['$value'] for c in back['Data']['RootChunk']['components']
              if name_of(c) == 'computer']
    assert meshes == [MESH_REL], meshes
    print('entity round trip ok; step', k, name, '->', base_name(MESH_REL), ';', len(ORDER),
          'components; mesh local position', [round(v, 4) for v in mesh_position()])
    build_mesh()


def main():
    if os.path.isdir(BUILD):
        shutil.rmtree(BUILD)
    os.makedirs(BUILD)
    for k in range(BRIGHT_STEPS + 1):
        build_step(k)
    folder = os.path.join(PACK_ROOT, os.path.dirname(ENT_REL))
    files = sorted(os.listdir(folder))
    assert len(files) == 2 * (BRIGHT_STEPS + 1), files
    print(len(files), 'files to pack')

    os.makedirs(OUT_ARCHIVE_DIR, exist_ok=True)
    out = os.path.join(OUT_ARCHIVE_DIR, 'CyberslopKiroshiNetLink.archive')
    if os.path.isfile(out):
        os.remove(out)
    run([WKIT, 'pack', PACK_ROOT, '-o', OUT_ARCHIVE_DIR])
    assert os.path.isfile(out), out
    print('archive', out, os.path.getsize(out), 'bytes')


if __name__ == '__main__':
    main()
