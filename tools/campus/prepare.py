"""Rebuild campus parcels from the pinned Sculta source. All dimensions are metres."""
import argparse
import ast
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from amenities import enrich, stand_entrance
from forecourt import entrance_details, avenue, pool
from access import align_foundations
from approach import entrance, gate_detail, TREE_BEDS
from connections import DINING, GYM, OVERPASS, bridge_columns, street_details
from layout import grounds, register, table_court
from outer import outer_facades
from residence_links import join_residences
from public_buildings import public_facades, public_finish
from facade import ENTRY_DROP, entry_facades


PART = re.compile(r'^p(\d+) = ')
INSTANCE = re.compile(r'^inst\((.*),at=\[(.*)\],group="(.*)",name="i(\d+)"\)$')
GROUP = re.compile(r'group[=(]"([^"]+)"')
MATERIAL = re.compile(r'mat\("([^"]+)"')

# Site labels follow the corrected survey footprints. The target owns the main
# building and courtyard. Archive the former two side wings separately as
# their footprints overlap the rebuilt northern wing and garden.
PARCELS = {
    '02 办公楼': 'office', '02 图书馆': 'library', '23 南门': 'gate',
    '03 餐英厅': 'dining', '04 乘云楼': 'chengyun', '19 体育馆': 'gym',
    '20 西田径场': 'field', '21 西看台': 'field', '22 篮排球区': 'courts',
    '09 西配楼': 'west-wing', '10 东配楼': 'east-wing',
    '13 东区 · 阳台楼1': 'residence-3', '14 东区 · 阳台楼2': 'residence-2',
    '14 阳台楼': 'residence-2', '15 东区 · 阳台楼3': 'residence-1',
    '16 东区 · 北院4': 'residence-4', '17 东区 · 北院5': 'residence-5',
    **{f'18.{i} 配楼 · 影像补形': f'annex-{i}' for i in range(1, 7)},
    '25 亭榭': 'pavilions', '26 躬行桥': 'bridge', '27 日晷与奋进石': 'monuments',
    '35 乒乓球场': 'tables', '36 西侧站亭': 'shelter', '市政': 'overpass',
    '31 场地': 'site', '32 场地': 'planting',
}

# Palette is keyed to finishes in model/main/core.js, with the material represented in
# Sculta as well so standalone previews show the intended colour relationships.
FINISH = {
    'steel': ('b3bdbe', .32), 'carving': ('afa898', .84), 'warning': ('edbb38', .76),
    'screen': ('192b37', .45), 'bronze': ('b39565', .43), 'signal': ('4aa893', .36),
    'globe': ('427ea8', .22), 'globeSeam': ('224762', .34), 'gateGlass': ('42606b', .27),
    'canopy': ('699fbe', .25), 'guardGlass': ('6894a8', .26), 'poolWater': ('549995', .24),
    'koi': ('e0733b', .56), 'koiLight': ('f0ce95', .54), 'stopSign': ('376480', .52),
    'stopMap': ('edece3', .62), 'service': ('345e77', .44),
    'vermilion': ('a93930', .78), 'wood': ('946849', .72),
    'lamp': ('fffae9', .4), 'track': ('ac4641', .8),
    'turfDark': ('447957', .87), 'turfLight': ('79a65c', .87), 'turfEnd': ('58885e', .87),
    'courtEdge': ('627793', .76), 'courtRust': ('ad6657', .76), 'courtGold': ('d8a869', .76),
    'courtKey': ('af6251', .76), 'courtGreen': ('6f9982', .76),
    'courtFence': ('657e73', .61), 'tableSteel': ('923d36', .54),
    'paving': ('d4cab8', .8), 'lawn': ('87a45c', .86), 'soil': ('76624c', .92),
    'asphalt': ('6c7174', .91), 'hedge': ('608043', .86),
    'square': ('ded7ca', .82), 'curtain': ('7fa0b0', .31),
    'mark': ('e3c688', .78), 'water': ('599395', .25), 'door': ('535b5f', .58), 'clear': ('a6dbf7', .32),
    'tile': ('f1f0e9', .66), 'blue': ('87a6d2', .68),
    'stone': ('ccc5b6', .76), 'slate': ('a7aeb0', .83),
    'roof': ('c2c3bd', .86), 'frame': ('465058', .54),
    'window': ('617987', .32), 'windowLight': ('81959f', .36),
    'trim': ('dbd9cf', .72), 'shade': ('bcbeb7', .85),
}


TRANSPARENCY = {'canopy':.58, 'guardGlass':.33, 'poolWater':.43, 'clear':.18, 'curtain':.59}


def mat(key):
    color, rough = FINISH[key]
    rgb = ','.join(f'{int(color[i:i+2], 16)/255:.7f}' for i in (0, 2, 4))
    extra = f',alpha={TRANSPARENCY[key]},double_sided=true' if key in TRANSPARENCY else ''
    if key=='steel':extra=',metallic=.58'
    return f'mat("campus_{key}",color=({rgb}),roughness={rough}{extra})'


def change_finish(line, key):
    if not key:
        return line
    return re.sub(r'mat\("[^"\n]+".*?\)(?=\s*\||,at=|\s*$)', mat(key), line, count=1)


def use_finish(group, name, part):
    root, _, sub = group.partition('/')
    parcel = PARCELS[root]
    # Keep plaques, coloured lettering, insignia, furniture and planting in
    # their original colours. Cladding, glazing, reveals and paving are shared.
    if any(s in sub for s in ('题字', '校徽', '文字', '字牌', '标牌', '柱联', '招牌', '五环')):
        return None
    if parcel.startswith(('residence-', 'annex-')) or parcel in ('chengyun','east-wing','west-wing'):
        if part==2924: return 'square'
        if part in (2925,3059): return 'stone'
        if part in range(2926,2935): return 'tile'
        if part==3060: return 'water'
        if part in (1917,1944,1970,2001,2696,2735,1837,1884) or name in ('m6384b4','m799fce','m638abc'):
            return 'blue'
        if name in ('meae9e3','me5e8e7','mf2f0eb','me0e6e5'):
            return 'tile'
        if name in ('mb5b4ad','m78905a','md5d4cb'):
            return 'roof'
        if name in ('md2cec2','md7cebc','maeb4ad','md0cec4'):
            return 'stone'
        if name in ('m99a8ad','mb4bec3','m6b8185','mbdc5ca'):
            return 'trim' if name=='mbdc5ca' else 'frame'
    if parcel in ('office', 'library'):
        if part in (2363,2375,2386,2640,2652):
            return 'blue'
        if part in (2371,2383,2397,2403,2643,2648,2662):
            return 'tile'
        if part in (2164, 2424):
            return 'roof'
        if name in ('meae9e3', 'mf6f6f2'):
            return 'tile'
        if name in ('m366864', 'm71b5bd', 'm5c888b', 'm659fa4', 'm526872'):
            return 'window'
        if name in ('mb4bec3', 'm929c9c', 'm9caaaa', 'mbfc1c4'):
            return 'trim'
        if name in ('mdddcd2', 'mb7ada0', 'mc8c1b3', 'md6cbbb'):
            return 'stone'
        if name in ('m9b9690', 'm969f9f', 'm9d9f99', 'mcad0d0'):
            return 'slate'
        if name in ('m536062', 'm293a3c', 'm2e3c3b'):
            return 'frame' if name == 'm536062' else 'window'
    if parcel == 'gate':
        if part==3201:return 'globe'
        if 3202<=part<=3216:return 'globeSeam'
        if part in (3138, 3168):
            return 'slate'
        if name in ('m203949', 'm274251', 'm2c4753', 'm243e49', 'm172933', 'm1b303b'):
            return 'windowLight' if name in ('m2c4753', 'm243e49') else 'window'
        if name in ('mbeb7aa','mc6c1b9','mc7c3bb','m8e8374','mc5c1b8'):
            return 'tile'
        if name == 'm1b292f':
            return 'frame'
        if part == 3070:
            return 'tile'
        if '屋面压边' in sub:
            return 'roof' if part == 3081 else 'trim'
        if name in ('mfffefa', 'meae9e3', 'mf6f6f2', 'mddd9d3'):
            return 'tile'
        if '窗' in sub and name in ('m1b292f', 'm31404c'):
            return 'window'
        if '柱' in sub and name in ('m413936', 'm544f4b'):
            return 'frame'
    if parcel=='overpass':
        if part==5374:return 'guardGlass'
        if name in ('m6299c1','m6198be'):return 'canopy'
    return public_finish(parcel, part, name, sub)


# The window lists are extracted from the original frame instances. A positive
# direction points out of the wall. From the base up, each bay has a tiled
# apron, a projecting sill, a lined reveal and a window behind the reveal.
# Keyed by original frame ID: axis, face, direction, width, lower and upper
# edges relative to frame centre, number of lights.
WINDOWS = {
    2170: ('y', -75.36, -1, 2.535, -1.0245, 1.055, 3),
    2176: ('y', -60.64, 1, 2.625, -1.0245, 1.055, 2),
    2180: ('y', -75.36, -1, 2.535, -1.3945, 1.425, 3),
    2426: ('y', -75.36, -1, 2.535, -1.0245, 1.055, 3),
    2432: ('y', -60.64, 1, 2.625, -1.0245, 1.055, 2),
    2436: ('x', 75.055, 1, 1.935, -1.0245, 1.055, 2),
}
# The original sub-centimetre line overlays resolve as flicker in motion.
# Use the main building's world-scale tile joints instead.
DROP = (ENTRY_DROP | set(range(3084,3090)) | {3193,3194,3199} | set(range(3312,3322)) |
        set(range(3160,3166)) | set(range(2170, 2185)) | set(range(2426, 2440)) | set(range(3071, 3081)))


def xyz(x, y, z):
    return '(' + ','.join(f'{v:.7f}'.rstrip('0').rstrip('.') or '0' for v in (x, y, z)) + ')'


def windows(lines, body, frames, prefix, next_id, extra_cuts=''):
    buckets = defaultdict(list)
    cuts = defaultdict(list)
    manifest = []
    for frame in frames:
        axis, face, sign, wide, base, top, panes = WINDOWS[frame]
        positions = ast.literal_eval('['+INSTANCE.fullmatch(lines[frame])[2]+']')

        def dims(w, d, h):
            return (w, d, h) if axis == 'y' else (d, w, h)

        def point(u, d, z):
            v = face+sign*d
            return (u, v, z) if axis == 'y' else (v, u, z)

        def add(finish, w, d, h, u, depth, z):
            buckets[(finish, dims(w, d, h))].append(point(u, depth, z))

        for x, y, z in positions:
            u = x if axis == 'y' else y
            # Preserve the dimensions of the original opening. The sill and
            # bottom glazing edge sit just above its original lower edge.
            lo, hi = z+base+.018, z+top-.024
            h = hi-lo
            middle = (hi+lo)/2
            cuts[dims(wide, .68, h)].append(point(u, 0, middle))
            apron = .53 if h>2.5 else .46
            add('blue', wide-.055, .056, apron, u, .026, lo-apron/2-.027)
            add('stone', wide+.115, .443, .055, u, -.139, lo-.002)
            add('trim', wide+.100, .173, .083, u, .022, hi+.034)

            # Real tile jambs at both edges of the cut. The frame occupies the
            # back third of the reveal. Glazing is a thin solid with a dark
            # backing supplied by the existing mass at the back of the recess.
            bar = .058
            add('shade', wide-.10, .021, h-.09, u, -.327, middle)
            for side in (-1, 1):
                add('frame', bar, .101, h-.035, u+side*(wide/2-.042), -.244, middle)
                add('trim', .034, .233, h-.055, u+side*(wide/2-.024), -.120, middle)
            for zz in (lo+.044, hi-.043):
                add('frame', wide-.07, .098, bar, u, -.243, zz)
            w = (wide-.105)/panes
            transom = hi-max(.37, h*.226)
            add('frame', wide-.105, .087, .048, u, -.234, transom)
            for i in range(panes):
                cu = u+w*(i+.5-panes/2)
                finish = 'windowLight' if (round(u*100)+i+round(z*100))%5 == 0 else 'window'
                add(finish, w-bar+.007, .017, transom-lo-.096, cu, -.251,
                    (transom+lo+.049)/2)
                add('windowLight', w-bar+.007, .017, hi-transom-.076, cu, -.251,
                    (transom+hi-.045)/2)
                if i:
                    add('frame', bar-.006, .093, h-.105, cu-w/2, -.238, middle)
            manifest.append({'axis': axis, 'face': face, 'side': sign, 'along': u,
                             'bottom': round(lo, 5), 'top': round(hi, 5), 'width': wide,
                             'glassInset': .2425, 'cutDepth': .34})

    body_line = lines[body]
    insert = ''.join(f' | cut(box{xyz(*size)},at=[{",".join(xyz(*p) for p in pos)}])'
                     for size, pos in cuts.items())
    body_line = body_line.replace(' | mat(', insert+extra_cuts+' | mat(', 1)
    result = [change_finish(body_line, 'tile')]
    for (finish, size), pos in buckets.items():
        result.append(f'inst(box{xyz(*size)} | {mat(finish)},at=[{",".join(xyz(*p) for p in pos)}],'
                      f'group="{prefix}/窗墙改造",name="i{next_id}")')
        next_id += 1
    return result, manifest, next_id


def prepare(source, destination):
    raw = source.read_bytes()
    # Part numbers are tied to this exact source. Accept CRLF checkouts.
    signature = sha256(raw.replace(b'\r\n', b'\n')).hexdigest()
    if signature != '4c459c60e9ae3e0a879a6f3c3073438bf83c374be27209a947eb3a7f84895b56':
        raise ValueError(f'Unexpected Campus.sculta revision {signature}. See README.md.')
    lines = raw.decode('utf-8').splitlines()
    if lines[0].strip() != 'units("m")':
        raise ValueError('Sculta source must use metres')
    parcel_lines = defaultdict(list)
    selected = {}
    source_parcels = {}
    for line in lines[1:]:
        if not line.strip():
            continue
        p, inst = PART.match(line), INSTANCE.fullmatch(line)
        group = GROUP.search(line)
        if not group or not (p or inst):
            raise ValueError(f'Unexpected source syntax: {line[:100]}')
        group = group[1]
        root = group.split('/')[0]
        parcel = PARCELS.get(root)
        if not parcel:
            continue
        part = int(p[1] if p else inst[4])
        if part in selected:
            raise ValueError(f'Duplicate source part {part}')
        selected[part] = line
        source_parcels[part] = (group, parcel)

    align_foundations(selected, INSTANCE)
    replacements, entry_windows = entry_facades(selected, mat, change_finish, INSTANCE)
    outer, assemblies, lobbies = outer_facades(selected, source_parcels, mat, change_finish, INSTANCE)
    public, public_models = public_facades(selected, mat, change_finish, INSTANCE)
    replacements.update(outer)
    replacements.update(public)
    bridge_columns(selected, replacements, change_finish, INSTANCE)
    stand_entrance(selected, replacements, INSTANCE)
    pool(selected,replacements,change_finish,mat)
    assemblies.update(public_models)
    for j, (parcel, assembly) in enumerate(assemblies.items()):
        parcel_lines[parcel].extend(assembly.emit(101000+1000*j))
        entry_windows[parcel].extend(assembly.manifest)
    links,ends=join_residences(selected,INSTANCE,mat,parcel_lines,entry_windows,replacements)
    for part,line in selected.items():
        group, parcel = source_parcels[part]
        if part in replacements:
            parcel_lines[parcel].extend(replacements[part])
            continue
        if part in DROP or part in (2163, 2423):
            continue
        original = MATERIAL.search(line)
        styled = change_finish(line, use_finish(group, original[1] if original else '', part))
        parcel_lines[parcel].extend(gate_detail(styled, part, xyz, INSTANCE) if parcel=='gate' else [styled])

    window_manifest = {}
    next_id = 90000
    for parcel, body, frames in [('office', 2163, (2170, 2176, 2180)),
                                 ('library', 2423, (2426, 2432, 2436))]:
        prefix = GROUP.search(selected[body])[1].split('/')[0]
        new, window_manifest[parcel], next_id = windows(selected, body, frames, prefix, next_id,
                                                        replacements.get(parcel+'Cuts',''))
        parcel_lines[parcel] = new + parcel_lines[parcel] + replacements[parcel]
    parcel_lines['gate'].extend(replacements['gate'])
    for parcel, new in entry_windows.items():
        window_manifest.setdefault(parcel, []).extend(new)

    entrance(parcel_lines['approach'], xyz, mat)
    parcel_lines['site'], plan = grounds(selected, mat, INSTANCE, change_finish, lobbies, ends)
    plan['residenceLinks']=links
    parcel_lines['tables'] = table_court(selected, mat, INSTANCE)
    del parcel_lines['planting']
    register(parcel_lines, window_manifest, INSTANCE)
    plan.update(gym=GYM, dining=DINING, overpass=OVERPASS, beds=TREE_BEDS)
    street_details(parcel_lines, mat)
    enrich(parcel_lines, plan, mat, selected, INSTANCE)
    entrance_details(parcel_lines,plan,mat)
    avenue(parcel_lines,plan,mat)
    destination.mkdir(parents=True, exist_ok=True)
    (destination/'plan.json').write_text(json.dumps(plan, ensure_ascii=False, separators=(',',':'))+'\n', encoding='utf-8', newline='\n')
    for parcel, data in parcel_lines.items():
        (destination/(parcel+'.sculta')).write_text(lines[0]+'\n'+'\n'.join(data)+'\n', encoding='utf-8', newline='\n')
    metadata = {'sourceSHA256': signature, 'parcels': sorted(parcel_lines), 'windows': window_manifest}
    (destination/'parcels.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+'\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    prepare(args.source, args.destination)
