"""Details and grade changes at the join with the existing main building."""
from collections import defaultdict
import math
import re

# Web coordinates, +z south. Sculta parts are generated with Z up.
TREE_BEDS = [(side*x, z) for side in (-1, 1) for x, z in
             [(30.3, 84.4), (29.4, 95.2), (26.6, 105.25), (16.9, 95.2), (14.1, 105.25)]]


def entrance(details, xyz, mat):
    grouped = defaultdict(list)
    group = '31 场地/中轴与台基'

    def put(profile, finish, x, z, h):
        grouped[profile, finish].append(xyz(x, -z, h))

    def slab(x1, x2, z1, z2, top, depth, finish):
        put('box'+xyz(abs(x2-x1), abs(z2-z1), depth), finish, (x1+x2)/2, (z1+z2)/2, top-depth/2)

    # Gate plinth is 10 cm above datum. Maintain a single plane across the
    # threshold and separate the stone margins from the existing square tiles.
    slab(-34.56, 34.56, 108.56, 126.8, .107, .31, 'paving')
    slab(-32.5, 32.5, 126.8, 136.69, .094, .33, 'paving')
    for side in (-1, 1):
        for d in (3.25, 12.78, 28.24):
            slab(side*(d-.135), side*(d+.135), 108.56, 126.8, .119, .033, 'slate')
        for d in (3.25, 12.78):
            slab(side*(d-.135), side*(d+.135), 126.8, 136.69, .106, .031, 'slate')
        # Low stone plinth, coping and corner downpipes. The two angled
        # entrance porches keep their original doors, steps, signs and rails.
        for x1, x2, z in [(40.14, 75.13, 60.614), (55.42, 75.13, 75.383)]:
            slab(side*x1, side*x2, z-.055, z+.055, .428, .57, 'slate')
            slab(side*x1, side*x2, z-.083, z+.083, .466, .054, 'stone')
        slab(side*75.02, side*75.14, 60.57, 75.43, .428, .57, 'slate')
        slab(side*75.01, side*75.16, 60.54, 75.46, .466, .054, 'stone')
        for z in (60.528,75.474):
            put('cyl(.062,19.05,segs=12)', 'trim', side*74.67,z,9.94)
            for i in range(6):
                put('cyl(.078,.076,segs=12)', 'frame',side*74.67,z,.72+3.54*i)
        # Side walks, connected to the tiled forecourt and the outer loop.
        slab(side*53.758,side*77.45,56.3,80.7,.008,.21,'paving')
        slab(side*53.758,side*77.45,80.7,86.25,.008,.21,'paving')
        slab(side*34.56,side*35.03,88.4,108.56,.036,.208,'stone')
        slab(side*34.56,side*34.89,108.56,126.8,.131,.329,'stone')
        for j in range(3):
            slab(side*28.22,side*34.56,108.8+j*.32,109.12+j*.32,.119,.048,'stone')
    for z in (108.7,109.25,120.44,125.94,126.65):
        slab(-28.25,28.25,z-.09,z+.09,.124,.023,'stone')
    for x,z in TREE_BEDS:
        put('box(4.6,2.6,.42,z0=0) | cut(box(4.22,2.22,.46,z0=.09))','stone',x,z,-.015)
        put('box(4.68,2.68,.086,z0=0) | cut(box(4.18,2.18,.26,z0=-.05))','trim',x,z,.405)
        put('box(4.22,2.22,.28)','soil',x,z,.228)
        put('box(4.64,2.64,.091,z0=0) | cut(box(4.22,2.22,.21,z0=-.05))','slate',x,z,.018)
    for j, ((profile, finish), positions) in enumerate(grouped.items()):
        details.append(f'inst({profile} | {mat(finish)},at=[{",".join(positions)}],group="{group}",name="i{92000+j}")')


def gate_detail(line, part, xyz, instance):
    if 3202<=part<=3216:
        # A raised joint reads at walking distance without flickering on the sphere.
        line=line.replace(',.012,segs=64)',',.024,segs=64)')
    if part in range(3221, 3230):
        match = instance.fullmatch(line)
        fixed, swung = [], defaultdict(list)
        import ast
        for x, y, z in ast.literal_eval('['+match[2]+']'):
            if not -3.22 < x < 3.35:
                fixed.append(xyz(x,y,z))
            elif part not in (3224,3225):
                # Opening leaves rotate around the two surviving hinge posts.
                sign=1 if x>.06667 else -1
                pivot=3.3625 if sign>0 else -3.2291667
                swung[sign].append(xyz(pivot+sign*(y+120.44),-120.44-sign*(x-pivot),z))
        data=[line.replace(match[2],','.join(fixed))]
        for sign, positions in swung.items():
            profile=match[1].replace(' | mat(',f' | rot(0,0,{-sign*90}) | mat(')
            data.append(f'inst({profile},at=[{",".join(positions)}],group="{match[3]}",name="i{93000+2*part+(sign>0)}")')
        return data
    return [line]
