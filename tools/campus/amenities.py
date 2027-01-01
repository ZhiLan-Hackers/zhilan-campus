"""Sculta additions at the sports stands, gym forecourt and dining gallery."""
from collections import defaultdict
from math import atan2, degrees, hypot
import ast
from facade import xyz

# These approach flights are inferred, with the top fixed by the existing
# half-step aisles i6083 and i4947. The browser uses these very same values.
STANDS = {
    'field': dict(x=-161.55, z=-98.50, tread=.30, count=20, floor=.092,
                  top=3.54, width=1.24, aisleZ=-92.03, endX=-171.42),
    'gym': dict(x=-137.8, z=105.40, tread=.28, count=15, floor=6.005,
                top=8.545, width=1.2, endZ=115.995),
}


class Details:
    def __init__(self):
        self.parts=defaultdict(list)

    def put(self, key, profile, x, z, y):
        self.parts[key,profile].append(xyz(x,-z,y))

    def box(self, key, x, z, w, d, h, top):
        self.put(key,'box'+xyz(w,d,h),x,z,top-h/2)

    def emit(self, target, mat, start, group):
        for i,((key,profile),points) in enumerate(self.parts.items()):
            target.append(f'inst({profile} | {mat(key)},at=[{",".join(points)}],group="{group}",name="i{start+i}")')


def add_block(plan, x, z, w, d, base, top):
    plan['blocks'].append([round(x,5),round(z,5),round(w/2+.171,5),round(d/2+.171,5),0,top,base])


def stand_entrance(lines, replace, instance):
    """Terminate the north guard half a tread further west at the new stair."""
    for k in (4503,4504):
        m=instance.fullmatch(lines[k]); keep=[]; ends=[]
        for x,y,h in ast.literal_eval('['+m[2]+']'):
            if k==4503 and y==92.45 and x==-161.68:
                ends.append(xyz(x-.42,y,h+.095))
            elif k==4504 and y==92.51:
                ends.append(xyz(x-.21,y,h+.095))
            else:
                keep.append(xyz(x,y,h))
        assert len(ends)==(1 if k==4503 else 2)
        # Preserve the slope and the rear endpoints of both inclined rails.
        custom=('box(.043,.047,1.22)' if k==4503 else 'box'+xyz(hypot(8.82,3.99),.073,.05))
        profile=custom+m[1][m[1].index(')')+1:]
        replace[k]=[lines[k].replace(m[2],','.join(keep)),
                    f'inst({profile},at=[{",".join(ends)}],group="{m[3]}",name="i{282600+k-4503}")']


def stands(parcels, plan, mat):
    plan['stands']=STANDS
    # Anchor the field posts to the turf. The painted goal lines are separate.
    foot=Details()
    for x in [-118.16,-110.84]:
        for z in [-92.25,9.25]:
            foot.put('trim','cyl(.094,.032,segs=16)',x,z,.152)
    foot.emit(parcels['field'],mat,282500,'20 西田径场/球门脚座')
    for i,(name,g) in enumerate(STANDS.items()):
        a=Details();x,z,t,n,w,h,y=[g[key] for key in ('x','z','tread','count','width','top','floor')]
        run=t*n;rise=(h-y)/n
        if name=='field':
            a.box('paving',x,z-1.10,2.58,2.20,.145,y)
            plan['grades'].append([x-1.29,x+1.29,z-2.2,z,y])
            a.box('stone',-161.84,-92.44,1.00,.12,.38,3.54)
            # Complete the low end of the stair and its first landing.
            support=h-rise-.105
            a.box('tile',x,z+run-t/2,w,t,support+.009,support)
            add_block(plan,-166.51,-92.49,8.89,.135,3.54,8.78)
            a.box('slate',x,z+run*.5,w-.22,run,.22,y)
        for j in range(n):
            v=z+t*(j+.5);level=y+rise*(j+1)
            a.box('slate',x,v,w,t,rise+.105,level)
            a.box('trim',x,v-t*.39,w-.092,.032,.004,level+.004)
            if j%2==0 or j==n-1:
                for side in [-1,1]:
                    a.put('frame','cyl(.023,.91,segs=10)',x+side*(w/2-.048),v,level+.455)
        angle=degrees(atan2(h-y,run));length=hypot(h-y,run)
        for side in [-1,1]:
            u=x+side*(w/2-.048)
            a.put('frame',f'cyl(.034,{length:.7f},segs=12) | rot'+xyz(0,90-angle,-90),
                  u,z+run/2,(h+y+rise)/2+.913)
            a.put('tile','box'+xyz(length,.104,.165)+' | rot'+xyz(0,-angle,-90),
                  u,z+run/2,(h+y+rise)/2-.26)
            add_block(plan,u,z+run/2,.068,run,y,h+1.02)
        if name=='field':
            # The rails bear on the east face of the upper columns. Carry
            # each wing to its end posts. The lights clear the rear coping
            # on the spectator side, above head height on the highest row.
            for z0,z1,start,end in ((-90.3,-49.4,-91.21,-47.29),
                                    (-45.4,-28.6,-45.45,-28.55),
                                    (-24.5,16.2,-26.71,17.21)):
                for j in range(5):
                    v=z0+(z1-z0)*j/4
                    a.box('frame',-171.6095,v,1.30,.087,.071,10.20)
                    a.box('lamp',-171.08,v,.186,.104,.068,10.129)
                a.box('frame',-172.3095,(start+end)/2,.10,end-start,.11,10.20)
        group=('20 西田径场/北端上看台梯' if name=='field' else '19 体育馆/馆内/南看台补配梯')
        a.emit(parcels[name],mat,282000+i*100,group)


def flag_platform(parcels, plan, mat):
    a=Details()
    for width,depth,finish,top,thick in ((7.65,2.44,'slate',.153,.064),
            (7.57,2.36,'vermilion',.271,.118),(7.02,1.82,'vermilion',.424,.153)):
        a.box(finish,-124.1,58.99,width,depth,thick,top)
        plan['surfaces'].append([-124.1,58.99,width/2,depth/2,0,top])
    for x in (-121.79,-124.1,-126.41):
        a.put('stone','cyl(.256,.081,segs=24)',x,58.99,.4645)
    for x in (-130.26,-117.94):
        for j in range(4):
            a.box('wood',x,59.12+j*.117,2.26,.101,.06,.565)
        for u in (x-.81,x+.81):
            a.box('slate',u,59.295,.116,.47,.393,.505)
            a.box('frame',u,59.295,.24,.52,.048,.16)
        add_block(plan,x,59.295,2.26,.49,.112,.565)
    a.emit(parcels['gym'],mat,282200,'19 体育馆/旗杆与升旗台')


def upper_gallery(parcels, plan, mat, lines, instance):
    """Use the established table design without assigning this room to a group."""
    a=Details();d=plan['dining'];north=plan['north'];offset=d['upper']-.203
    group='03 餐英厅/楼上/开放区（推定）'
    for k in range(1772,1782):
        m=instance.fullmatch(lines[k]);coords=[]
        for x,y,z in ast.literal_eval('['+m[2]+']'):
            if not any(abs(x-u)<.79 for u in (16.965,22.295,27.625,32.955,38.285)):continue
            if not any(abs(y-v)<.65 for v in (52.49,54.38,63,64.89,66.78)):continue
            coords.append(xyz(x,y+north,z+offset))
            if k==1772:add_block(plan,x,-y-north,1.52,1.8,d['upper'],d['upper']+.814)
        parcels['dining'].append(f'inst({m[1]},at=[{",".join(coords)}],group="{group}",name="i{284000+k}")')
    for x in (15.675,21.005,26.335,31.665,36.995,42.325):
        for v in (53.64,59.95,65.88):
            z=-v-north
            a.box('tile',x,z,.49,.49,4.73,9.935)
            a.box('blue',x,z,.526,.526,.805,6.01)
            a.box('stone',x,z,.563,.563,.064,6.074)
            add_block(plan,x,z,.563,.563,d['upper'],9.935)
        a.box('tile',x,-58-north,.53,25.54,.32,9.935)
        for v in (48.75,56.85,62.8,68.6):
            a.box('frame',x,-v-north,.41,1.26,.075,9.615)
            a.box('lamp',x,-v-north,.35,1.20,.027,9.54)
    for v in (47.85,68.77):
        for u in (17.55,28.70,39.85):
            a.box('blue',u,-v-north,6.28,.11,.60,5.805)
            a.box('stone',u,-v-north,6.34,.16,.068,5.873)
            add_block(plan,u,-v-north,6.34,.16,5.205,5.873)
    a.emit(parcels['dining'],mat,282300,group)


def enrich(parcels, plan, mat, lines, instance):
    stands(parcels,plan,mat)
    flag_platform(parcels,plan,mat)
    upper_gallery(parcels,plan,mat,lines,instance)
