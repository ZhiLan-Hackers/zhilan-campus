"""Align the old northern drive with the rebuilt moat. Distances in metres."""
from collections import defaultdict
import ast
import math
from facade import xyz
from access import entry_plans, floor_patches, register_fixtures
from connections import dining_table_position
from residences import EAST_WALK_EDGE

# The former north drive was at z=-34.70. The main hall and its restored
# courtyard set the same axis at -58.12625. Move its northern block rigidly.
NORTH=23.42625
SHIFTED=('dining','annex-3','annex-4','courts')

# The marked strip faces the north elevation of Chengyun (wall Z=60),
# south of the road at Z=50, opposite residence 1. X increases eastwards.
# Keep the asphalt in place. Leave the west approach and centre crossing open.
TABLES = {
    'z': 57.0, 'width': 5.16, 'height': .150,
    'ranges': ((91.25,111.75),(114.75,135.25)),
    'view': (89.18,58.7,108.5,54.7,-.062),
    'endRim': .05, 'sideRim': .095, 'rimHeight': .127,
}
TABLES['rows']=tuple(round(a+(b-a)*(i+.5)/5,3) for a,b in TABLES['ranges'] for i in range(5))
TABLE_FENCE=TABLES['z']-TABLES['width']/2+.12
TABLE_WALK=TABLES['z']-TABLES['width']/2-TABLES['sideRim']
TABLE_INSET=.085
TABLE_RETURN=TABLES['z']+TABLES['width']/2-.62

# Apply the corrected labels to the air-photo footprints. The numerals in
# the legacy group names are survey identifiers and are reversed at the ends.
RESIDENCES = (
    ('一号楼',107,35,81,53.8,94,41,.415),
    ('二号楼',94,-15,102.9,7,102,-9,.449),
    ('三号楼',98,-51,98,-32,98,-47,.46),
    ('四号楼',96,-111,101,-96,119,-106,.257),
    ('五号楼',131,-83,115,-95,127,-86,.265),
)


def translate(line, delta, instance):
    m=instance.fullmatch(line)
    if not m:
        return line.replace(' | group(', ' | move'+xyz(0,delta,0)+' | group(')
    return line.replace(m[2],','.join(xyz(x,y+delta,z) for x,y,z in ast.literal_eval('['+m[2]+']')))


def register(parcels, windows, instance):
    for key in SHIFTED:
        parcels[key]=[translate(line,NORTH,instance) for line in parcels[key]]
        for opening in windows.get(key,[]):
            x,y,z=opening['center'];opening['center']=(x,y+NORTH,z)
    for old,new in ((1,3),(3,1)):
        key=f'residence-{new}'
        parcels[key]=[line.replace(f'{12+old} 东区 · 阳台楼{old}',f'{12+new} 东区 · 阳台楼{new}')
                      for line in parcels[key]]


def table_court(lines, mat, instance):
    """Keep the original ten tabletops and nets, with red curved supports."""
    z=TABLES['z']; elevation=TABLES['height']
    group='35 乒乓球场'
    court=defaultdict(list)

    def put(shape,key,x,z,y):
        court[shape,key].append(xyz(x,-z,y))

    def slab(w,d,h,key,x,z,y):
        put('box'+xyz(w,d,h),key,x,z,y)

    def beam(a,b,z0,z1,w,h,key,y):
        slab(b-a if a!=b else w,z1-z0 if z0!=z1 else w,h,key,(a+b)/2,(z0+z1)/2,y)

    w=TABLES['width']; rim=TABLES['rimHeight']
    for a,b in TABLES['ranges']:
        d=b-a; x=(a+b)/2
        # Both curbs rest directly on the lawn. The playing layer sits on
        # the plinth, with flush lines just above it and no buried second mat.
        base=-.009
        slab(d+2*TABLES['endRim'],w+2*TABLES['sideRim'],rim-base,'stone',x,z,(base+rim)/2)
        slab(d,w,elevation-rim,'courtGreen',x,z,(rim+elevation)/2)
        for side in (-1,1):
            slab(d-.08,.235,.005,'courtRust',x,z+side*(w/2-.32),elevation+.0025)
            slab(d-.08,.037,.005,'trim',x,z+side*(w/2-.48),elevation+.0025)
        slots=[s for s in TABLES['rows'] if a<s<b]
        for c in [a+.21,*((p+q)/2 for p,q in zip(slots,slots[1:])),b-.21]:
            slab(.045,w-1.04,.005,'trim',c,z,elevation+.0025)

    # Road-side mesh stops at the central footpath. A short return by the
    # perimeter closes the east end. The west end opens towards the junction.
    edge=TABLE_FENCE
    for west,east in TABLES['ranges']:
        a,b=west+TABLE_INSET,east-TABLE_INSET
        n=math.ceil((b-a)/2.28)
        fence=[(a+(b-a)*i/n,a+(b-a)*(i+1)/n,edge,edge) for i in range(n)]
        if east==TABLES['ranges'][-1][1]:
            end=TABLE_RETURN
            fence += [(b,b,edge+(end-edge)*i/2,edge+(end-edge)*(i+1)/2) for i in range(2)]
        posts=set()
        for x0,x1,z0,z1 in fence:
            posts.update(((x0,z0),(x1,z1)))
            length=math.hypot(x1-x0,z1-z0)
            # Rails butt against the posts. The two wire layers meet on the
            # court side of the frame without crossing through one another.
            dx,dz=(x1-x0)/length,(z1-z0)/length
            def rail(offset,inset,depth,height,key,y):
                beam(x0+dx*inset-dz*offset,x1-dx*inset-dz*offset,
                     z0+dz*inset+dx*offset,z1-dz*inset+dx*offset,depth,height,key,y)
            for y in (.24,1.17,2.28):
                rail(0,.0375,.045,.044,'frame',elevation+y)
            for j in range(1,math.ceil(length/.21)):
                t=j/math.ceil(length/.21)
                slab(.014,.014,2.04,'courtFence',x0+(x1-x0)*t-dz*.0295,z0+(z1-z0)*t+dx*.0295,elevation+1.26)
            for j in range(1,10):
                rail(.0425,.052,.012,.012,'courtFence',elevation+.24+.204*j)
        for px,pz in sorted(posts):
            slab(.075,.075,2.23,'frame',px,pz,elevation+1.225)
            slab(.136,.136,.11,'slate',px,pz,elevation+.055)

    furniture=[]
    for k in (5364,5365,5366):
        m=instance.fullmatch(lines[k]); pos=[]
        # Preserve the source's north-south tabletop, net and line orientation.
        for ox,oy,oz in ast.literal_eval('['+m[2]+']'):
            n=round((ox-88)/4)
            # Seat the net on the paint and keep the original three stripes.
            h=oz+elevation-.15+(.0115 if k==5365 else 0)
            pos.append(xyz(TABLES['rows'][n]+ox-(88+4*n),oy-26.5-z,h))
        furniture.append(f'inst({m[1]},at=[{",".join(pos)}],group="{group}/球台",name="i{k}")')
    for x in TABLES['rows']:
        for side in (-1,1):
            profile=[(-1.22,.024526),(-1.04,.31),(-.79,.56),(-.51,.668),(-.23,.6885),
                     (.23,.6885),(.51,.668),(.79,.56),(1.04,.31),(1.22,.024526)]
            # Rotate the finished sweep to preserve the section at each foot.
            path='['+','.join(xyz(u,0,v) for u,v in profile)+']'
            put(f'tube({path},r=.046,segs=10) | rot(0,0,90)','tableSteel',x+side*.54,z,elevation)
        slab(.581,2.74,.027,'frame',x,z,elevation+.721)

    return furniture+[f'inst({shape} | {mat(key)},at=[{",".join(spots)}],group="{group}",name="i{280000+i}")'
                      for i,((shape,key),spots) in enumerate(court.items())]

# All coordinates below are in the website's plan (+z south). Both the model
# and walking surfaces are generated from these strips. The original plaza,
# old service road across the courtyard and duplicate ground are not layered
# over the rebuilt teaching block.
NORTH_EDGE=-128-NORTH
ROAD_END=-63.02625
EAST=64.368


def grounds(lines, mat, instance, change_finish, lobbies, ends):
    from outer import read_box
    shapes=defaultdict(list)
    site=[];grades=[];blocks=[];circles=[];trees=[]
    def positions(k):
        i=instance.fullmatch(lines[k])
        return ast.literal_eval('['+i[2]+']') if i else [tuple(map(float,lines[k].split(' | move(')[-1].split(')')[0].split(',')))]
    def put(shape,key,x,z,y):
        shapes[shape,key].append(xyz(x,-z,y))
    def slab(a,b,c,d,top,depth,key,walk=True):
        assert b>a and d>c, (a,b,c,d)
        put('box'+xyz(b-a,d-c,depth),key,(a+b)/2,(c+d)/2,top-depth/2)
        if walk:grades.append([a,b,c,d,top])
    def block(x,z,w,d,angle=0,*,top=None,base=None):
        bounds=[round(x,5),round(z,5),round(w/2+.171,5),round(d/2+.171,5),round(angle,4)]
        if top is not None:
            bounds.extend([round(top,5),round(base,5)])
        blocks.append(bounds)
    def obstacle(x,z,r):
        circles.append([round(x,4),round(z,4),round(r+.17,4)])
    # New grass buffers stop exactly at the current plaza, moat and perimeter
    # lanes. All tops are below the source footings, including the bridge beds.
    for a,b,c,d in [(-197,149,NORTH_EDGE-4,ROAD_END),(-197,-EAST,ROAD_END,56.3),
                    (EAST,149,ROAD_END,56.3),(-197,-53.758,56.3,88.4),(53.758,149,56.3,88.4),
                    (-197,-34.56,88.4,125),(34.56,149,88.4,125)]:
        slab(a,b,c,d,-.009,.23,'lawn',False)
    # The avenue's sidewalk starts outside the gate slabs, not beneath them.
    for a,b,c,d in [(-197,-34.56,125,136.695),(34.56,149,125,136.695),
                    (-34.56,-32.5,126.8,136.695),(32.5,34.56,126.8,136.695),
                    (-197,149,136.695,184.5)]:
        slab(a,b,c,d,.015,.21,'paving')
    for k in range(4222,4227):
        site.append(change_finish(lines[k],{4222:'asphalt',4223:'lawn',4226:'hedge'}.get(k)))
    grades.append([-197,149,136.695,174.505,.043])
    # Continuous perimeter wall, including the angled west edge. The only
    # openings are south of the gate. Carry the blue-grey stone coping around.
    def fence(x,z,x1,z1):
        length=math.hypot(x1-x,z1-z);angle=math.degrees(math.atan2(z-z1,x1-x))
        for key,w,h,t in [('tile',.31,2.04,.99),('slate',.46,.21,2.115),('stone',.36,.25,.115)]:
            put('box'+xyz(length,w,h)+' | rot'+xyz(0,0,angle),key,(x+x1)/2,(z+z1)/2,t)
        block((x+x1)/2,(z+z1)/2,length,.46,angle)
    perimeter=[(-27.25,123),(-194,123),(-197,72),(-181,NORTH_EDGE+9),(-178,NORTH_EDGE),
               (136,NORTH_EDGE),(141,NORTH_EDGE+7),(141,123),(27.25,123)]
    for p,q in zip(perimeter,perimeter[1:]):fence(*p,*q)
    for side in (-1,1):
        fence(side*27.25,123,side*27.25,120.46)
        if side<0:fence(-27.25,120.46,-26.14,120.46)
    roads=[]
    def road(x,z,x1,z1,width,lane,*,level=0,marks=False,south_edge=None):
        # Crossings get different finished levels. Shoulders sit below all
        # asphalt and the marks follow the local axis of each road.
        horiz=z==z1
        assert horiz or x==x1
        def band(w,top,dep,key):
            a,b=(x,x1) if horiz else (x-w/2,x+w/2)
            c,d=(z-w/2,z+w/2) if horiz else (z,z1)
            slab(a,b,c,d,top,dep,key)
        if south_edge is None:
            band(width,.05+level*.005,.075,'paving')
        else:
            # Keep the original north sidewalk, markings and full carriageway.
            assert horiz and z+lane/2+1.2<=south_edge<=z+width/2
            slab(x,x1,z-width/2,south_edge,.05+level*.005,.075,'paving')
        band(lane,.076+level*.007,.046,'asphalt')
        roads.append([x,z,x1,z1,lane])
        if marks:
            length=x1-x if horiz else z1-z
            for i in range(int(length/4.9)):
                dis=2.35+4.9*i
                u=x+dis if horiz else x;v=z if horiz else z+dis
                if any(abs(v-cross)<4.3 for cross in (-98.42625,-58.12625,-34.7,6.87,47.23,50,104.91)) and not horiz:continue
                if horiz and any(abs(u-cross)<4.3 for cross in (-85.72,-64.1,79.85)):continue
                put('box'+xyz(2.31 if horiz else .129,.129 if horiz else 2.31,.009),'mark',u,v,.081+level*.007)
    road(-64.1,NORTH_EDGE+2,-64.1,-61.12625,9.6,6.5,marks=True)
    # Continue the sidewalk under the east edge of the tree pits up to the
    # sports slabs. Keep the existing carriageway and centre marks in place.
    slab(-59.3,-58.87,NORTH_EDGE+2,-61.12625,.05,.075,'paving')
    road(-182.2,47.23,-EAST,47.23,10.38,8.1,marks=True)
    road(54.45,NORTH_EDGE+2,54.45,ROAD_END,12.84,7.54,marks=True)
    road(-6.01,NORTH_EDGE+2,-6.01,ROAD_END,11.86,6.91,marks=True)
    road(58.22,-75,123.575,-75,10.4,5.8,level=1)
    road(EAST,-34.7,134.775,-34.7,8.67,5.77,level=1)
    road(EAST,6.87,103.5,6.87,9.2,4.6,level=1)
    road(110.5,6.87,134.145,6.87,9.2,4.6,level=1)
    road(EAST,50,140.5,50,10.76,6.16,level=1,marks=True,south_edge=TABLE_WALK)
    (west,first_end),(second_start,east)=TABLES['ranges']
    r=TABLES['endRim']
    for a,b in [(EAST,west-r),(east+r,140.5)]:
        slab(a,b,TABLE_WALK,55.38,.055,.075,'paving')
    slab(first_end+r,second_start-r,TABLE_WALK,2*TABLES['z']-TABLE_WALK,.112,.121,'paving')
    road(79.85,45.385,79.85,115.215,8.9,6.47,marks=True)
    road(-85.72,51.28,-85.72,120.895,11.64,6.24,marks=True)
    road(-85.3,104.91,-35.03,104.91,10.79,6.19,level=1)
    # Reconnect the old northern block at the outside edge of the new walk.
    for a,b,c,d in [(83.1,84.3,75.01,101.99),(35,122,114.145,118.655),
                    (-2.5,48.5,-78.15-NORTH,-73.85-NORTH),(46.05,47.95,-105-NORTH,-78.5-NORTH),
                    (79,102.3,19.275,22.725),(111.7,136.8,19.275,22.725),
                    (85.165,88.835,9.17,19.275),(88.835,102.3,12.525,15.475),
                    (111.7,132,12.525,15.475),(6,48.6,-95.8,-67.5),(-2.55,6,-87.3,-75.1),
                    (-98,-91,54.4,119.7),(-162.4,-98,54.4,62.22),(-69,-EAST,-54,42),
                    (66,134,-62.25,-59.35),(66,134,-41.65,-39.35),(67,134,-6.8,-3.92),
                    (67,EAST_WALK_EDGE,-39.35,42.7),(68,134,42.7,44.62),(84.3,124.5,75,75.26),
                    (75,77.45,86.25,99.5),(-80,-53.758,86.25,88.4),(53.758,75.43,86.25,90.35)]:
        slab(a,b,c,d,.112,.129,'paving')
    # Front walks and narrow paths between the sports buildings and road.
    for a,b,c,d in [(-81,-77.45,77.75,86.25),(-81,-55,88.4,90.35),(35.03,53.758,88.4,90.35),
                    (75,79.85,118.655,121.2),(-161.1,-98,119.2,121.7),(-98,-94,62.22,119.2),
                    (134.8,139,-63,-39.1),(-4.5,47,-149.2,-142),(2,48,-127.98,-123.5)]:
        slab(a,b,c,d,.101,.12,'paving')
    # Cast stone plinths and joints on the undecorated returns. Thick façade
    # masses get a footing and a small roof lip. Keep balconies clear.
    for k in [1905,1958,2015,2035,2057,2080,2093,2106,2121,2136,2148,2676,2715,2754,2790,2796,2872,2878]:
        (w,d,h),angle,[(x,y,_)]=read_box(lines[k],instance)
        z=-y-(NORTH if k in (2106,2121) else 0)
        if k in lobbies:
            lobbies[k]['block']=len(blocks)
        block(x,z,w,d,angle)
        if k==2015:
            # The first building's outer piers stand 360 mm proud of the body.
            # Extend either side of the new vestibule to the projecting sill.
            lobby=lobbies[k]; c=math.cos(math.radians(angle)); s=math.sin(math.radians(angle))
            for a,b in [(-w/2,-2.11-lobby['throat']/2),(-2.11+lobby['throat']/2,w/2)]:
                u=(a+b)/2; v=d/2+.212
                block(x+u*c+v*s,z-u*s+v*c,b-a,.48,angle)
        for top,t,extra,key in [(.296,.44,.094,'slate'),(.347,.051,.132,'stone')]:
            if k in lobbies or k in (2676,2715):
                # Keep low thresholds along the open gallery.
                top,t=(.077,.21) if key=='slate' else (.117,.04)
            put('box'+xyz(w+extra,d+extra,t)+' | rot'+xyz(0,0,angle),key,x,z,top-t/2)
        # Return the stone cornice and drain leaders around blank end walls.
        # All dimensions follow the rotated original, including the barrel clips.
        if k in (1905,1958,2015,2035,2057,2080,2093,2106,2121,2136,2148):
            c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
            for sign in (-1,1):
                u=sign*(w/2+.071)
                lo,hi=ends.get((k,sign),(-d/2,d/2))
                for lateral in (-1,1):
                    v=lateral*(d/2-.298)
                    if not lo<v<hi:continue
                    px,pz=x+u*c-v*s,z-u*s-v*c
                    put(f'cyl(.058,{h-.38:.6f},segs=12)','trim',px,pz,h/2+.19)
                    for i in range(round(h/3.48)):
                        put('cyl(.071,.05,segs=12)','slate',px,pz,.72+i*3.48)
                for i in range(1,round(h/3.48)):
                    if k in (1905,1958,2015):
                        v=(hi+lo)/2
                        put('box'+xyz(.043,hi-lo-.91,.056)+' | rot'+xyz(0,0,angle),
                            'trim',x+sign*(w/2+.0215)*c-v*s,z-sign*(w/2+.0215)*s-v*c,i*3.48-.046)
            put('box'+xyz(w+.108,d+.136,.06)+' | rot'+xyz(0,0,angle),'stone',x,z,h-.038)
    for k in [1917,1944,1970,2001,2071,2696,2735]:
        (w,d,h),angle,spots=read_box(lines[k],instance)
        # Separate cast coping on each of the original gallery parapets.
        cap='box'+xyz(w+(.035 if w<d else 0),d+(.035 if d<w else 0),.049)+' | rot'+xyz(0,0,angle)
        for x,y,z in spots:put(cap,'trim',x,-y,z+h/2+.0245)
    for k in [1916,1943,1969,2000]:
        (w,d,h),angle,spots=read_box(lines[k],instance)
        for x,y,z in spots:block(x,-y,w,d,angle)
    register_fixtures(lines,instance,block,obstacle,NORTH)
    for k in [2062,2679,2718]:
        (w,d,h),a,spots=read_box(lines[k],instance)
        for x,y,z in spots:
            if z-h/2<1.9:block(x,-y,w,d,a)
    for k,r in [(4700,.176),(4431,.26),(4426,.071),(4537,.195),(4560,.081),(4572,.54),(5028,.32),(5289,.32),(6051,.11)]:
        for x,y,z in positions(k):obstacle(x,-y-(NORTH if k in (4537,4560) else 0),r)
    for k,r in [(2925,.56),(2935,.66),(3059,5.87)]:
        for x,y,_ in positions(k):obstacle(x,-y,r)
    for x,y,z in positions(1772):
        u,v,level=dining_table_position(x,y)
        block(u,-v-NORTH,1.52,1.8,top=level+.812,base=level)
    edge=TABLE_FENCE; end=TABLE_RETURN
    for a,b in TABLES['ranges']:
        block((a+b)/2,edge,b-a-2*TABLE_INSET+.136,.136)
    block(TABLES['ranges'][-1][1]-TABLE_INSET,(edge+end)/2,.136,end-edge+.136)
    for x in TABLES['rows']:
        block(x,TABLES['z'],1.525,2.74)
        block(x,TABLES['z'],1.70,.017)
    # The west stand is a single assembly. The field supplies the base and
    # roof trusses, the grandstand group supplies the steps and window infill.
    block(-167.06,-37,12.70,111,top=3.16,base=-.009)
    garden_centres=[]
    for k in (4390,4393,4395,4397,4399):
        r=float(lines[k].split('cyl(')[1].split(',')[0]);[(x,y,_)]=positions(k)
        z=-y-(NORTH if k==4395 else 0)
        if k==4395:z=-65.51
        # Leave the full carriageway and both shoulders free, including shrubs.
        if k==4399:z=94.84
        if k==4390:r=5.24
        if k!=4395:garden_centres.append((x,z))
        # Radius is retained. Seat the original raised drums on the new lawn.
        put(f'cyl({r},.274,segs=48)','stone',x,z,.105)
        put(f'cyl({r-.32},.056,segs=48)','soil',x,z,.270)
        obstacle(x,z,r)
        for j in range(12):
            a=math.pi*j/6;radius=r-(.93 if r>3 else .88)
            put('sphere(1,segs=10) | scale(.716,.61576,.5728)','hedge',x+math.cos(a)*radius,z+math.sin(a)*radius,.648)
    for k in (4296,4306,4310,4386):
        height={4296:9.35,4306:7.56,4310:5.68,4386:11.3}[k]
        for x,y,_ in positions(k):
            z=-y
            # Set back the one tree pit opposite the break between the courts.
            if first_end-.71<x<second_start+.71 and 44.62<z<46.92:
                x,z=first_end-1.05,45.4
            if -60<=x<=61 and z<-34:z-=NORTH
            if x==-59.52 and -149<z<-63:
                x=-59.66  # 85 mm between the stone and the playing slab
            if abs(x)<EAST+1 and ROAD_END-1<z<56.8:continue
            if abs(x)<36 and 56.8<=z<127:continue
            if abs(x+139.18)<1.55 and 50<z<62.25:continue
            if z< NORTH_EDGE+1 or x>140 or z>=182:continue
            if any(abs(x-u)<w+1.13 and abs(z-v)<d+1.13 for u,v,w,d,*_ in blocks):continue
            if any(math.hypot(x-u,z-v)<r+.7 for u,v,r in circles):continue
            # Keep the new playing strip, both entries and the walk to the
            # courtyard clear. Tree pits are emitted from this same list.
            if west-2.2<x<east+2.2 and TABLE_WALK-1.6<z<60:continue
            if 64<x<84.3 and 85.9<z<90.65:continue
            if any(a<x<b and c<z<d for a,b,c,d in [(-77,-35,59,78),(35,77,59,78),(-164,-98,59,120),
                 (-160,-69,-125,42),(-59,-12,-148.5,-63.85),(5,48,-95.8,-67.5),
                 (78,97,-2.7,4.1),(91,99,-98,-90),(102,112,3,25),(35,73,128,183),
                 (-56,-40,132,135),(89,136,59,115)]):continue
            if any(abs(z-v)<w/2+.2 and a<x<b if v==d else abs(x-a)<w/2+.2 and v<z<d for a,v,b,d,w in roads):continue
            if min((math.hypot(x-u,z-v) for u,v,_ in trees),default=10)<2.45:continue
            trees.append([round(x,3),round(z,3),height]);obstacle(x,z,height*.032)
    for x,z in garden_centres:
        trees.append([x,z,8.35]);obstacle(x,z,8.35*.032)
    # The north pavilion is approached from the lawn. A low starter tread
    # keeps its first rise comparable with the three original treads.
    slab(93.87,96.13,-90.425,-90.075,.137,.146,'stone')
    slab(81.87,84.13,4.455,4.805,.184,.129,'stone')
    for x,z,base in [(95,-94,-.009),(83,.88,.055)]:
        for i in range(3):
            centre=z+3.40-.347*i
            slab(x-1.13,x+1.13,centre-.175,centre+.175,.105+.19*i,.105+.19*i-base,'slate',False)
    # The two edges use the same stone margin as the rebuilt central court.
    for k in (2925,2935):
        for x,y,_ in positions(k):
            put('cyl(.778,.064,segs=32)','slate',x,-y,.162)
    put('pipe(5.997,5.71,.082,segs=64)','trim',110.4,88.5,.443)
    put('pipe(6.08,5.796,.113,segs=64)','slate',110.4,88.5,.185)
    for x,z,h in trees:
        if min(math.hypot(x-u,z-v) for u,v in garden_centres)<.2:continue
        if any(a<=x<=b and c<=z<=d and t>.01 for a,b,c,d,t in grades):
            y=max(t for a,b,c,d,t in grades if a<=x<=b and c<=z<=d)
            put('box(1.41,1.41,.094) | cut(box(1.2,1.2,.19))','stone',x,z,y+.04)
            put('box(1.2,1.2,.061)','soil',x,z,y+.024)
            if x==-59.66 and -149<z<-63:
                grades.append([x-.60,x+.60,z-.60,z+.60,y+.0545])
                for s in (-1,1):
                    u,v=x+s*.6525,z+s*.6525
                    grades.append([u-.0525,u+.0525,z-.705,z+.705,y+.087])
                    grades.append([x-.60,x+.60,v-.0525,v+.0525,y+.087])
    for i,((shape,key),spots) in enumerate(shapes.items()):
        site.append(f'inst({shape} | {mat(key)},at=[{",".join(spots)}],group="31 场地/衔接与铺装",name="i{270000+i}")')
    return site,dict(north=NORTH,perimeter=perimeter,roads=roads,grades=grades,blocks=blocks,circles=circles,trees=trees,
                     lobbies=list(lobbies.values()),entries=entry_plans(lines,instance), surfaces=floor_patches(lines,instance,NORTH),
                     tableTennis=TABLES,residences=RESIDENCES)
