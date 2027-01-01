"""Translate source bays into the main building's tiled window and balcony details.
Coordinates remain in the original site's right-handed Z-up frame until siting.
"""
import ast
from collections import defaultdict
from math import cos, radians, sin
import re
from residences import ENTRIES, entrance, lobby, thin_laundry
from facade import Facades, Wall, ANGLE, MOVE, polygon, xyz


# Structural solid : (old glass groups, lights across, horizontal rail heights
# as fractions from the bottom). Rear, balcony and stair façades differ.
BAYS = {
    1905: [((1903,), 2, ()), ((1920,), 2, (.73,))],
    1958: [((1956,), 2, ()), ((1977,), 2, (.73,))],
    2015: [((2013,), 2, ()), ((2023,), 3, (.73,))],
    2035: [((2040,2048,2049), 3, (.73,)), ((2046,), 2, ()), ((2050,), 2, ())],
    2057: [((2063,), 2, (.73,)), ((2068,), 2, ()), ((2070,), 2, ())],
    2080: [((2084,2089,2091), 3, (.73,)), ((2087,), 2, ()), ((2090,), 2, ())],
    2093: [((2097,2102,2104), 3, (.73,)), ((2100,), 2, ()), ((2103,), 2, ())],
    2106: [((2110,2117,2118), 3, (.73,)), ((2115,), 2, ()), ((2119,), 2, ())],
    2121: [((2125,2132,2133), 3, (.73,)), ((2130,), 2, ()), ((2134,), 2, ())],
    2136: [((2140,), 2, (.73,)), ((2142,), 2, ()), ((2144,), 2, ())],
    2148: [((2152,), 2, (.73,)), ((2154,), 2, ()), ((2156,), 2, ())],
    2676: [((2680,), 3, (.22,.62)), ((2689,), 3, (.22,.62))],
    2715: [((2719,), 3, (.22,.62)), ((2728,), 3, (.22,.62))],
    2754: [((2755,), 2, (.22,.62)), ((2763,), 1, (.22,.62)), ((2770,), 3, (.22,.62))],
    2790: [((2804,), 2, (.22,.62)), ((2811,), 2, (.22,.62))],
    2872: [((2886,), 2, (.22,.62))], 2878: [((2893,), 2, (.22,.62))],
}
DOORS = {1905:1924,1958:1981,2057:2067,2676:2687,2715:2726}
# Frames, surface strips and sills superseded by the corresponding bay assembly.
REPLACED = ({1904,1957,2014,2069,2047,2688,2727,2141,2143,2145,2153,2155,2157} |
            {i for a,b in [(1921,1923),(1978,1980),(2024,2027),(2041,2045),(2064,2066),
                           (2085,2086),(2098,2099),(2111,2114),(2126,2129)] for i in range(a,b+1)} |
            {2088,2101,2116,2131} |
            {i for start in [2680,2689,2719,2728,2755,2763,2770,2804,2811,2886,2893]
             for i in range(start+1,start+(6 if start==2763 else 7))})
WINGS = {1814,1829,1836,1845,1862,1876,1883,1896}
WING_FRAMES = {1812,1813,1827,1828,1835,1844,1860,1861,1874,1875,1882,1895}


def read_box(line, instance):
    size=tuple(map(float,re.search(r'box\(([^)]+)\)',line)[1].split(',')))
    angle=ANGLE.search(line)
    match=instance.fullmatch(line)
    if match:
        positions=ast.literal_eval('['+match[2]+']')
    else:
        positions=[tuple(map(float,MOVE.search(line)[1].split(',')))]
    return size, float(angle[1]) if angle else 0, positions


def faces(body, instance):
    (width,depth,_),a,[(x,y,_)]=read_box(body,instance)
    return [(Wall(x+sin(radians(a+d))*r/2,y-cos(radians(a+d))*r/2,a+d),span)
            for d,r,span in [(0,depth,width),(180,depth,width),(90,width,depth),(-90,width,depth)]]


def nearest(walls, x, y, w):
    wall,span=min(walls,key=lambda p:abs(p[0].project(x,y)[1]))
    u,d=wall.project(x,y)
    if abs(d)>.105 or abs(u)+w/2>span/2+.01:
        raise ValueError(f'Bay out of its structural wall at {x},{y}, offset {d}, along {u} of {span}')
    return wall,round(u,6)


def apron(f, wall, w, h, u, z, group):
    # A small chamfer at both lower corners repeats the main gallery panels.
    a,b=w/2,min(.084,h*.18,w*.09)
    points=[(-a,0),(a,0),(a,b-h),(a-b,-h),(b-a,-h),(-a,b-h)]
    profile=f'extrude2d({polygon(points)},0,.045) | rot(90,0,0)'+wall.rotation()
    f.parts[group,'blue',profile].append(wall.point(u,0,z))


def bay(f,wall,body,center,w,h,columns,rails,group,source,*,depth=.34,inset=.244,
        panel=.43,glazed=False,door=False):
    """One opening, a stone threshold, separate returns, framing and cut panes."""
    u,z=center
    if not (.08<inset<depth-.04 and w>.25 and h>.3):
        raise ValueError((source,w,h,inset,depth))
    if body is not None:
        f.cut(wall,body,(w,depth+.12,h),u,(.12-depth)/2,z)
    def part(key,width,d,height,offset,distance,level):
        f.component(wall,key,(width,d,height),u+offset,distance,level,group)
    bottom=z-h/2
    if panel:
        apron(f,wall,w-.064,panel,u,bottom-.047,group)
    if not door:
        part('stone',w+.108,.091,.061,0,.0455,bottom-.009)
        part('trim',w+.076,.071,.047,0,.0355,z+h/2+.012)
    jamb=.029 if w>1.25 else .022
    rim=.055 if w>2.45 else .047
    bar=.047 if w>1.55 else .041
    for sign in (-1,1):
        part('trim',jamb,inset-.036,h,sign*(w-jamb)/2,-(inset-.036)/2,z)
        part('frame',rim,.072,h,sign*(w-rim)/2,-inset,z)
        part('frame',w-2*rim,.072,rim,0,-inset,z+sign*(h-rim)/2)
    width=w-2*rim
    if not door:
        part('stone',w-2*jamb,inset-.036,.028,0,-(inset-.036)/2,bottom+.014)
    spacing=(width+bar)/columns
    limits=[bottom+rim]+[bottom+h*frac for frac in rails]+[bottom+h-rim]
    for k in range(1,columns):
        part('frame',bar,.068,h-2*rim,-width/2+spacing*k-bar/2,-inset,z)
    for i in range(columns):
        pos=spacing*(i+.5-columns/2)
        for r in limits[1:-1]:
            part('frame',spacing-bar,.065,bar,pos,-inset,r)
        for j,(a,b) in enumerate(zip(limits,limits[1:])):
            a+=bar/2 if j else 0
            b-=bar/2 if j<len(rails) else 0
            tint='clear' if glazed else ('windowLight' if b-a<.65 or (round(u*6+z*2)+i)%7==0 else 'window')
            if door and j==0:
                tint='door'
            part(tint,spacing-bar,.019,b-a,pos,-inset-.012,(b+a)/2)
    if door:
        # Dorm door pulls sit against the 65 mm horizontal rail.
        offset=.065/2+.04/2 if body in ENTRIES else .035
        part('trim',.028,.04,.265,w/2-.117,-inset+offset,bottom+.993)
    f.manifest.append({'source':source,'body':body,'center':wall.point(u,0,z),'angle':wall.angle,
                       'width':w,'height':h,'cutDepth':depth if body is not None else None,
                       'glassInset':inset+.0025,'lights':columns*len(limits[1:]),'door':door})


def outer_facades(lines, parcels, mat, change, instance):
    result={i:[] for i in REPLACED|WING_FRAMES}
    assemblies=defaultdict(lambda:Facades(mat))
    lobbies={}
    thin_laundry(lines,result,instance)
    for body,sets in BAYS.items():
        walls=faces(lines[body],instance)
        group,parcel=parcels[body]
        group+='/门窗与窗台'
        f=assemblies[parcel]
        if body in ENTRIES:
            lobbies[body]=lobby(body,walls,f,group,result,lines,instance)
        if body in DOORS:
            sets=sets+[((DOORS[body],),1,(.40,.81))]
        for ids,columns,rails in sets:
            for source in ids:
                result[source]=[]
                (dx,dy,h),_,positions=read_box(lines[source],instance)
                w=max(dx,dy)
                for x,y,z in positions:
                    wall,u=nearest(walls,x,y,w)
                    # The new six-storey junction covers the southern stack
                    # on the east face of the short west wing.
                    if source==2103 and wall.angle==90 and u<0:
                        continue
                    if body in ENTRIES and source==ENTRIES[body][-1] and z<3:
                        entry=entrance(body,walls)[0]
                        if abs(entry.project(x,y)[0])<.01:
                            continue
                    door=source==DOORS.get(body)
                    if source==2023:
                        # This elevation is already assembled from piers, aprons and lintels.
                        wall=Wall(*wall.point(0,.36,0)[:2],wall.angle)
                        bay(f,wall,None,(u,z-.033),w,1.97,columns,rails,group,source,depth=.36)
                    else:
                        panel=0 if door else (.245 if source in (1920,1977,2063,2680,2719,2763) else .43)
                        bay(f,wall,body,(u,z),w,h,columns,rails,group,source,panel=panel,door=door)
        # Operate after the source rotation and translation, before assigning
        # the finish so all reveal faces inherit the wall's mosaic.
        before,groupop=lines[body].split(' | group(')
        profile=before.split(' | mat(')[0]
        result[body]=[profile+MOVE.search(before)[0]+f.cut_ops(body)+f' | {mat("tile")} | group('+groupop]

    # Preserve both historical side wings as standalone assets. At the new
    # north wing their equivalent is already part of the interactive building.
    for source in sorted(WINGS):
        group,parcel=parcels[source];result[source]=[]
        (w,_,h),_,points=read_box(lines[source],instance)
        for x,y,z in points:
            wall=Wall(x,-.71,0) if y<0 else Wall(x,10.59 if y>5 else 2.83,180)
            bay(assemblies[parcel],wall,None,(0,z),w,h,2 if w==2 else 3,(1-.49/h,),
                group+'/镶窗',source,depth=.204,inset=.136,glazed=True)
    return result,assemblies,lobbies
