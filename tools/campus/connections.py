"""Inferred walkable link inside the gym and small street fixtures, in metres."""
import ast
import re
from collections import defaultdict
from math import atan2, degrees, hypot
from facade import xyz
from outer import read_box

# Positive z in these floor plans means south. The second flight runs under
# the 2 m wide opening between the two north bleachers (source parts 4934–36).
GYM = dict(door=-139.18, turn=-131, flightStart=-137.55, stairZ=64.57, courtStart=72.4,
           returnZ=65.55, rise=5.72/34, tread=.30, count=17, floor=.2)

# The hall is assembled in the old coordinates before the north shift.
# These dimensions come from i1397, p1395, p1396 and p6156.
DINING = dict(bounds=(10.9,46.54,-71,-45), cutout=(40.89,46.25,-51.73,-48.34),
              start=40.845, tread=.25, count=15, width=1.66, lowerZ=-50.885,
              upperZ=-49.185, turnEnd=46.24, floor=.202, turn=2.70, upper=5.205,
              rise=.1667333333, roof=(7.36,46.64,-71.20,-44.80))
OVERPASS = dict(x=54, z=(131.8,179.4), halfSpan=2.8, halfStair=1.9,
                bend=8.24, landingEnd=10.44, stairEnd=15.88, end=18.08,
                deck=6.11, halfDeckEnd=2.35, lowerLanding=.16, midLanding=3.133,
                steps=18, tread=.3022222222, rise=.1651666667,
                lowerBeamCenter=1.2565, beamThickness=.39,
                medianZ=155.6, medianHalf=1.475)


def dining_table_position(x, y):
    # The two eastern sets at the stair occupy the same bay as the bottom
    # treads. Reuse them in the open east bay of the inferred upper gallery.
    if y==52.49 and x in (41.035,43.615):
        return x,64.89,DINING['upper']
    if 51.8 < y < 56.9:
        y -= .26
    elif 58.3 < y < 61.5:
        y += .19
    return x,y,DINING['floor']


def dining_link(lines, replace, hall, change, instance):
    d = DINING
    start, end = d['start'], d['start']+d['count']*d['tread']
    a, b, north, south = d['cutout']
    group = '03 餐英厅/首层/后部折梯'
    def box(key, x, z, h, w, depth, thick):
        hall.parts[group,key,'box'+xyz(w,depth,thick)].append((x,-z,h))

    # Reuse the original tread and handrail geometry. A continuous stone
    # cap connects both flights to the mid-landing and the upper slab.
    replace[1397]=[change(lines[1397],'slate')]
    # The 12 mm edge strips were centred on the riser, projecting 6 mm
    # beyond the tread. Seat them on the actual top face instead.
    m=instance.fullmatch(lines[1398])
    strips=ast.literal_eval('['+m[2]+']')
    coords=','.join(xyz(x+.006,y,h+.014) for x,y,h in strips)
    profile='box(.012,1.66,.002) | '+hall.mat('frame')
    replace[1398]=[f'inst({profile},at=[{coords}],group="{m[3]}",name="i1398")']
    replace[6156]=[change(lines[6156],'slate')]
    replace[1402]=[change(lines[1402],'tile')]
    box('stone',(end+44.72)/2,(north+south)/2,d['turn']-.09,44.72-end,south-north,.18)
    box('stone',(start+a)/2,d['upperZ'],d['upper']-.04,a-start,d['width'],.08)
    # Guard all slab edges except at the top of the returning flight.
    for x,z,w,depth in [((a+b)/2,north,b-a+.08,.085),((a+b)/2,south,b-a+.08,.085),
                         (b,(north+south)/2,.085,south-north),
                         (a,(north+d['upperZ']-d['width']/2)/2,.085,
                          d['upperZ']-d['width']/2-north)]:
        box('stone',x,z,d['upper']+.072,w,depth,.144)
        box('blue',x,z,d['upper']+.547,w*.998,depth*.998,.805)
        box('frame',x,z,d['upper']+.99,w+.026,depth+.026,.081)

    # Assign each bench, brace, foot and place setting to its source table
    # before moving any row. Tableware has a sparse, interleaved instance list.
    centres=ast.literal_eval('['+instance.fullmatch(lines[1772])[2]+']')
    shifts={}
    for x,y,_ in centres:
        u,v,level=dining_table_position(x,y)
        shifts[x,y]=(u-x,v-y,level-.203)  # i1779 source foot elevation
    for key in (*range(1772,1782),*range(6150,6156)):
        m=instance.fullmatch(lines[key]); coords=[]
        for x,y,z in ast.literal_eval('['+m[2]+']'):
            anchor=min(shifts,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
            assert abs(anchor[0]-x)<.76 and abs(anchor[1]-y)<.9, (key,x,y)
            dx,dy,dz=shifts[anchor]
            coords.append(xyz(x+dx,y+dy,z+dz))
        replace[key]=[lines[key].replace(m[2],','.join(coords))]


def bridge_columns(lines, replace, change, instance):
    # Extend the shafts down to the sidewalks. Leave the original column
    # heads and bearing elevations unchanged.
    for key, extension in [(5375,.085),(5411,.095)]:
        m=instance.fullmatch(lines[key]); positions=ast.literal_eval('['+m[2]+']')
        profile=re.sub(r'^(cyl\([^,]+,)([\d.]+)',
                       lambda n:n[1]+str(round(float(n[2])+extension,6)),m[1])
        profile=change(profile,'tile')
        replace[key]=[f'inst({profile},at=[{",".join(xyz(x,y,z-extension/2) for x,y,z in positions)}],group="{m[3]}",name="i{key}")']


def gym_link(lines, replace, gym, wall, change, instance):
    g = GYM
    group = '19 体育馆/北门柱廊/补配楼梯'

    # At X=-131, independent float32 translations of the 208 mm boards
    # left hairline cracks above the slab. Snap both pitch and width to
    # the same binary fraction (less than 0.4 mm shift at the outside edge).
    pitch=round(.208*32768)/32768
    for key in range(4704,4709):
        m=instance.fullmatch(lines[key]); boards=[]
        for x,y,h in ast.literal_eval('['+m[2]+']'):
            i=round((x-g['turn'])/.208-.5)
            boards.append(xyz(g['turn']+(i+.5)*pitch,y,h))
        profile=m[1].replace('box(0.208,',f'box({pitch},')
        replace[key]=[f'inst({profile},at=[{",".join(boards)}],group="{m[3]}",name="i{key}")']

    def put(profile, finish, x, z, h):
        gym.parts[group, finish, profile].append((x, -z, h))

    def box(finish, x, z, top, w, d, t):
        put('box'+xyz(w, d, t), finish, x, z, top-t/2)

    def modify(k, dims, locations, finish):
        profile = 'box'+xyz(*dims)+' | '+gym.mat(finish)
        return [f'inst({profile},at=[{",".join(xyz(*v) for v in locations)}],group="{group}",name="i{k}")']

    # Reuse the original doorway, with a transom and opened doors on both sides.
    x = g['door']
    gym.cut(wall, 4569, (1.93, .52, 2.79), wall.project(x, -62.22)[0], -.12, 1.495)
    gym.manifest.append(dict(center=(x, -62.22, 1.545), width=1.93, height=2.69,
                             source=4574, door=True, open=True))
    box('stone', x, 62.11, .2, 2.12, .65, .088)
    box('frame', x, 62.32, 2.89, 1.93, .109, .06)
    box('frame', x, 62.32, 2.52, 1.93, .109, .064)
    box('clear', x, 62.32, 2.83, 1.82, .019, .31)
    for s in (-1, 1):
        a = x+s*.917
        box('frame', x+s*.94, 62.32, 2.83, .05, .116, 2.63)
        box('clear', a, 62.867, 2.389, .019, .801, 2.046)
        for q in (62.436, 63.298):
            box('frame', a, q, 2.449, .071, .061, 2.161)
        for h in (.343, 2.449):
            box('frame', a, 62.867, h, .071, .801, .06)
        box('trim', a-s*.08, 63.222, 1.491, .032, .041, .415)
        for h in (1.116, 1.477):
            box('trim', a-s*.04, 63.222, h, .08, .026, .026)
    # The two flights and landing occupy an existing column bay. Frame the
    # floor opening with paired jambs, and trim just the beam at that opening.
    x0, x1, z0, z1 = g['flightStart'], g['turn'], g['stairZ'], g['returnZ']
    n, t, r = g['count'], g['tread'], g['rise']
    span = n*t
    top = g['floor']+2*n*r
    middle = g['floor']+n*r
    cutter = f' | cut(box{xyz(1.88,span,.5)},at={xyz(x1,-z1-span/2,5.78)})'
    replace[4565] = [change(lines[4565], 'stone').replace(' | group(', cutter+' | group(')]
    for k, at, finish in [(4567, (-131, -67.15, 2.92), 'tile'), (4568, (-131, -66.51, 5.4), 'trim')]:
        dims, _, points = read_box(lines[k], instance)
        points.remove(at)
        replace[k] = modify(k, dims, points, finish)
    for side in (-1, 1):
        box('trim', x1+side*15.82, 66.51, 5.64, 29.76, .54, .48)
        box('tile', x1+side*1.215, 67.15, 5.64, .55, .55, 5.44)
        box('trim', x1+side*1.07, 68.1, 5.64, .26, span, .37)
        box('trim', x1+side*.981, 68.93, 6.92, .082, 6.76, 1.0)
        box('blue', x1+side*.932, 68.93, 6.37, .016, 6.76, .38)
    # Separate stair enclosure, light tiled walls with a rounded steel handrail.
    box('tile', -135.66, 65.61, 5.64, 7.44, .12, 5.44)
    box('tile', -139.84, 65.61, 5.64, .92, .12, 5.44)
    box('tile', -140.31, 64.005, 5.64, .12, 3.09, 5.44)
    box('tile', -129.98, 63.98, 5.64, .16, 3.04, 5.44)
    box('blue', -139.04, 65.54, 1.128, 2.414, .02, .831)
    box('stone', -139.04, 65.51, 1.177, 2.414, .08, .049)
    box('stone', (x0+span+x1+.94)/2, z0, middle, x1+.94-x0-span, 1.96, .232)
    for k in range(n):
        for flight in (0, 1):
            u = (k+.5)*t
            x, z = (x1, z1+u) if flight else (x0+u, z0)
            h = g['floor']+(k+1+flight*n)*r
            w, d = (1.88, t) if flight else (t, 1.96)
            box('slate', x, z, h, w, d, r+.09)
            dx, dz = (0, -.119) if flight else (-.119, 0)
            box('trim', x+dx, z+dz, h+.002, 1.78 if flight else .026,
                .026 if flight else 1.86, .002)
            if k%2 == 0:
                for s in (-1, 1):
                    put('cyl(.021,.912,segs=12)', 'frame', x+s*.865*flight,
                        z+s*.898*(1-flight), h+.456)
    length, angle = hypot(span, n*r), degrees(atan2(n*r, span))
    for f in (0, 1):
        rot = xyz(0, -angle, -90*f)
        mx, mz = (x1, z1+span/2) if f else (x0+span/2, z0)
        level = g['floor']+(.5+f)*n*r+r/2
        put('box'+xyz(length, 1.88 if f else 1.96, .123)+' | rot'+rot, 'trim', mx, mz, level-.25)
        for s in (-1, 1):
            put('cyl(.035,'+str(round(length, 6))+',segs=16) | rot'+xyz(0, 90-angle, -90*f),
                'frame', mx+s*.865*f, mz+s*.898*(1-f), level+.916)
    for k in (0, 1, 2):
        x = -139.07+k*3.24
        box('frame', x, 64.47, 5.64, 1.23, .26, .103)
        box('lamp', x, 64.47, 5.537, 1.18, .214, .036)
    landing=g['courtStart']-(z1+span)
    box('slate', x1, g['courtStart']-landing/2, top, 2, landing, .064)
    box('stone', x1, g['courtStart']-.013, top+.004, 1.94, .026, .004)


def street_details(parcels, mat):
    """Keep the canopy size and four bays. Carry the seats on real supports."""
    batches = defaultdict(list)
    def add(finish, profile, x, z, h):
        batches[finish, profile].append(xyz(x, -z, h))
    for x in (-53.115, -49.705, -46.295, -42.885):
        for s in (-1, 1):
            add('frame', 'box(.068,.502,.5275) | cut(box(.15,.414,.4395))', x+s*.931, 133.64, .27875)
            add('frame', 'box(.044,.077,2.33)', x+s*1.612, 133.14, 1.82)
        for h in (.6825, 2.9575):
            add('frame', 'box(3.18,.096,.055)', x, 133.14, h)
        for h in (1.063, 1.579, 1.673):
            add('trim', 'box(3.18,.012,.036)', x, 133.196, h)
        add('frame', 'box(.065,3.07,.108)', x, 134.1, 3.06)
        add('lamp', 'box(2.68,.163,.057)', x, 134.89, 2.9775)
    for x in (-54.82, -51.41, -48, -44.59, -41.18):
        add('slate','box(.27,.26,.075)', x,133.14,.0525)
        add('frame','box(.099,3.29,.159)', x,134.1,3.0345)
    for z in (132.43,135.77):
        add('trim','box(15,.05,.099)', -48,z,3.335)
        add('blue','box(15,.05,.171)', -48,z,3.200)
    for i, ((finish, profile), points) in enumerate(batches.items()):
        parcels['shelter'].append(f'inst({profile} | {mat(finish)},at=[{",".join(points)}],group="36 西侧站亭/灯带与支架",name="i{260000+i}")')
