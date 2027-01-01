"""Small, inferred public vestibules. No attempt to reconstruct private rooms."""
import ast
from facade import Wall, box, polygon, xyz

EAST_WALK_EDGE=69.4

# Structural shell, elevation index, centre along the face, opening width,
# return depth, source bay being converted. Match existing mullion centres.
ENTRIES = {
    2015: (0,-2.11,3.376,.36,2023),
    1958: (3,0,2.42,0,None),
    1905: (3,0,2.42,0,None),
    2035: (0,1.8165,2.79741,0,2040),
    2057: (3,.69228,.836,0,2067),
}


def entrance(body, walls):
    face,u,width,extra,old=ENTRIES[body]
    wall=walls[face][0]
    # On the west elevation positive u runs south.
    if body==2057:
        u=wall.project(127.755,82.60772)[0]
    x,y,_=wall.point(u,0,0)
    return Wall(x,y,wall.angle),width,extra,old


def lobby(body, walls, f, group, result, lines, instance):
    wall,width,extra,old=entrance(body,walls)
    group=group.split('/')[0]+'/首层门厅（推定）'
    depth=5.26
    top=2.89 if body==2015 else (2.475 if body==2057 else 2.9)
    floor=.16
    # The fifth building already has a narrow gallery door and a deep reveal.
    # Widen the room only after clearing the window returns on either side.
    inside=3.18 if body==2057 else width
    bed=floor if body==2057 else .117  # align with the existing stone base
    f.cut(wall,body,(width,depth+.14,top-bed),0,(.14-depth)/2,(bed+top)/2)
    if inside>width:
        f.cut(wall,body,(inside,depth-.68,top-floor),0,-(depth+.68)/2,(floor+top)/2)
    if body==2015:
        # The apron is a continuous strip below the school-facing windows.
        m=instance.fullmatch(lines[2021]);ground,*other=ast.literal_eval('['+m[2]+']')
        result[2021]=[lines[2021].replace(m[2],','.join(xyz(*q) for q in other))]
        offset=wall.project(*ground[:2])[0]
        for lo,hi in [(offset-21.1,-width/2),(width/2,offset+21.1)]:
            f.component(wall,'tile',(hi-lo,.36,.92),(lo+hi)/2,.18,.46,group)
    def add(key,w,d,h,u,v,z):
        f.component(wall,key,(w,d,h),u,v,z,group)
    # Carry the threshold through the doorway under the interior paving.
    # A single surface avoids a hairline crack when two meshes at the wall
    # plane round to different positions during float32 GLB export.
    if body!=2057:  # No second threshold over the fifth building's gallery slab.
        reach=.77+extra
        grade=-.009
        half=width/2
        if extra:  # stay between the two existing tiled returns
            outline=[(-half,-reach),(half,-reach),(half,depth),(-half,depth)]
        else:
            lip=half+.06
            outline=[(-lip,-reach),(lip,-reach),(lip,0),(half,0),
                     (half,depth),(-half,depth),(-half,0),(-lip,0)]
        slab=f'extrude2d({polygon(outline)},{bed},{floor})'+wall.rotation()
        f.parts[group,'stone',slab].append(wall.point(0,0,0))
        start,end=.066,reach-.02
        center=wall.point(0,(start+end)/2,(grade+bed)/2)
        profile=box(width if extra else width+.16,end-start,bed-grade)+wall.rotation()
        if body==1958:
            # The oblique entrance straddles the straight edge of the walk.
            # Cut away the part over the paving up to its finished surface.
            corner=xyz(EAST_WALK_EDGE-1-center[0],0,.112-1-center[2])
            profile+=f' | cut(box(2,4,2),at={corner})'
        f.parts[group,'slate',profile].append(center)
    paved=floor+.014
    add('paving',inside,depth-.8,paved-floor,0,-(depth+.8)/2,(paved+floor)/2)
    clear=width-.15 if width<1 else 1.76
    lintel=2.31-.063/2
    transom=lintel+.063
    head=top-.062
    for side in (-1,1):
        u=side*(clear+.058)/2
        add('frame',.058,.135,lintel-floor,u,extra-.105,(floor+lintel)/2)
        if width>1:
            w=(width-clear)/2-.058-.052
            pane=side*(width/2-.052-w/2)
            add('clear',w,.026,lintel-.63,pane,extra-.114,(lintel+.63)/2)
            add('blue',w,.063,.47,pane,extra-.068,.395)
            add('frame',.052,.096,lintel-floor,side*(width-.052)/2,extra-.106,(floor+lintel)/2)
            add('stone',.091,.11,top-floor,side*(width+.091)/2,extra+.055,(top+floor)/2)
        # Low blue dado with stone cap. End doors make the boundary legible.
        length=depth-.83
        add('blue',.032,length,.9-paved,side*(inside/2-.016),-depth+length/2,(paved+.9)/2)
        add('stone',.063,length,.052,side*(inside/2-.0315),-depth+length/2,.926)
        add('door',.786,.056,2.116,side*.405,-depth+.028,paved+1.058)
        add('trim',.052,.106,.34,side*.109,-depth+.109,1.18)
        add('windowLight',.58,.035,.55,side*.405,-depth+.0735,1.799)
    add('frame',width,.128,.063,0,extra-.105,2.31)
    add('frame',width,.128,.062,0,extra-.105,top-.031)
    add('windowLight',width,.027,head-transom,0,extra-.113,(head+transom)/2)
    for d in (1.59,3.99):
        add('frame',.86,.29,.058,0,-d,top-.029)
        add('lamp',.81,.23,.024,0,-d,top-.070)
    if body!=2057:
        add('tile',width+.55,1.28,.166,0,.64+extra,top+.102)
        add('blue',width+.59,1.305,.076,0,.6525+extra,top+.223)
        add('lamp',.86,.16,.019,0,.73+extra,top+.0095)
    f.manifest.append(dict(body=body,source=old,door=True,open=True,inferred=True,
                           center=wall.point(0,extra,(top+floor)/2),width=clear,height=2.12,angle=wall.angle))
    return dict(x=wall.x,z=-wall.y,angle=wall.angle,clear=clear,room=inside,
                throat=width,extra=extra,depth=depth,floor=floor,body=body)


def thin_laundry(lines, result, instance):
    # Keep the existing distribution of colours, but leave more empty lines.
    for k in range(1903,2013):
        if k not in lines or not lines[k].startswith('inst(box(0.45,0.032,0.8)'):continue
        m=instance.fullmatch(lines[k])
        positions=ast.literal_eval('['+m[2]+']')
        keep=[xyz(x,y,z) for x,y,z in positions if (round(x*117)+round(z*91)+k)%11<4]
        result[k]=[lines[k].replace(m[2],','.join(keep))] if keep else []
