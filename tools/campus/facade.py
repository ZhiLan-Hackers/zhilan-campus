"""Sculta window assemblies measured on the source façades, in metres."""
import ast
from collections import defaultdict
from math import cos, radians, sin
import re


def xyz(*values):
    return '('+','.join(f'{v:.7f}'.rstrip('0').rstrip('.') or '0' for v in values)+')'


def box(*size):
    return 'box'+xyz(*size)


def bounds(points):
    return tuple(fn(p[i] for p in points) for i in (0, 1) for fn in (min, max))


def polygon(points):
    return '['+','.join(xyz(*p) for p in points)+']'


class Wall:
    """Local u runs along the façade, positive depth points outside."""
    def __init__(self, x, y, angle=0):
        self.x, self.y, self.angle = x, y, angle
        self.c = cos(radians(angle))
        self.s = sin(radians(angle))

    def point(self, u, depth, z):
        return (self.x+self.c*u+self.s*depth, self.y+self.s*u-self.c*depth, z)

    def project(self, x, y):
        x, y = x-self.x, y-self.y
        return self.c*x+self.s*y, self.s*x-self.c*y

    def rotation(self):
        return f' | rot(0,0,{self.angle:.7f})' if self.angle else ''

    def profile(self, points, inner, outer, u=0, z=0):
        return (f'extrude2d({polygon(points)},{inner},{outer}) | rot(90,0,0)'
                f'{self.rotation()} | move{xyz(*self.point(u, 0, z))}')


class Facades:
    def __init__(self, mat):
        self.mat = mat
        self.parts = defaultdict(list)
        self.cuts = defaultdict(lambda: defaultdict(list))
        self.manifest = []

    def component(self, wall, finish, size, u, depth, z, group):
        self.parts[(group, finish, box(*size)+wall.rotation())].append(wall.point(u, depth, z))

    def cut(self, wall, body, size, u, depth, z):
        self.cuts[body][box(*size)+wall.rotation()].append(wall.point(u, depth, z))

    def window(self, wall, body, outline, lights, group, *, cut=.34, inset=.244, apron=.43, sill=True):
        l,r,b,t = outline
        w,h = r-l,t-b
        assert w>.25 and h>.25 and .06<inset<cut
        mid,z = (l+r)/2,(b+t)/2
        if body is not None:
            self.cut(wall,body,(w,cut+.13,h),mid,(.13-cut)/2,z)

        def part(finish, size, u, depth, height):
            self.component(wall,finish,size,u,depth,height,group)

        # Tile returns line the solid recess. Frame rails sit behind that line.
        jamb = .027 if w<1.25 else .035
        for u in (l+jamb/2,r-jamb/2):
            part('trim',(jamb,inset+.024,h-.038),u,-inset/2+.003,z)
        if sill:
            part('stone',(w+.12,inset+.108,.052),mid,-inset/2+.027,b-.012)
            part('trim',(w+.09,.117,.062),mid,.025,t+.012)
        if body is None:
            part('trim',(w-.026,inset+.04,.039),mid,-inset/2,t-.018)
        if apron:
            part('blue',(w-.054,.048,apron),mid,.023,b-apron/2-.039)

        # The thin face fills the original window area. Rails hide overlapping
        # edges and keep each glass field tied to the original divisions.
        depth = -inset
        line = .046 if w<2.5 else .055
        rim = .048 if w<2.5 else .060
        for u in (l+.5*rim+.021,r-.5*rim-.021):
            part('frame',(rim,.079,h-.036),u,depth,z)
        for v in (b+.037,t-.037):
            part('frame',(w-.066,.077,rim),mid,depth,v)

        edges = defaultdict(list)
        for i,(a,d,lo,hi) in enumerate(lights):
            lo,hi = max(b+.041,lo),min(t-.041,hi)
            a,d = max(l+.044,a),min(r-.044,d)
            if hi-lo<.015 or d-a<.015:
                continue
            tint = 'windowLight' if hi-lo<.67 or (round(mid*25+z*10)+i)%7==0 else 'window'
            part(tint,(d-a+.013,.019,hi-lo+.016),(a+d)/2,depth-.017,(hi+lo)/2)
            edges[('u',round(a,6))].append((lo,hi))
            edges[('u',round(d,6))].append((lo,hi))
            edges[('z',round(lo,6))].append((a,d))
            edges[('z',round(hi,6))].append((a,d))
        for (axis,p),segments in edges.items():
            # Left/right edges of adjacent panes define a single central bar.
            other = sorted(v for (a,v) in edges if a==axis and .014<v-p<.097)
            if not other:
                continue
            q = other[0]
            for lo,hi in segments:
                if not any(abs(lo-x)<.031 and abs(hi-y)<.031 for x,y in edges[axis,q]):
                    continue
                a,w2=(p+q)/2,hi-lo+line
                if axis=='z':
                    part('frame',(w2,.069,q-p+.019),(lo+hi)/2,depth-.002,a)
                else:
                    part('frame',(q-p+.019,.075,w2),a,depth-.002,(lo+hi)/2)

        self.manifest.append({'body':body,'center':wall.point(mid,0,z),'angle':wall.angle,
                              'width':round(w,5),'height':round(h,5),'cutDepth':cut if body is not None else None,
                              'glassInset':inset+.0075,'lights':len(lights)})

    def split_window(self, wall, body, outline, columns, group, *, top_share=.24, **kw):
        l,r,b,t = outline
        w=(r-l-.11)/columns
        top=t-(t-b)*top_share
        lights=[]
        for i in range(columns):
            a=l+.055+w*i;d=a+w
            lights.append((a+.026,d-.026,b+.052,top-.025 if top_share else t-.052))
            if top_share:
                lights.append((a+.026,d-.026,top+.025,t-.052))
        self.window(wall,body,outline,lights,group,**kw)

    def cut_ops(self, part):
        return ''.join(f' | cut({profile},at=[{",".join(xyz(*p) for p in positions)}])'
                       for profile,positions in self.cuts.get(part,{}).items())

    def emit(self, first):
        return [f'inst({profile} | {self.mat(finish)},at=[{",".join(xyz(*p) for p in positions)}],'
                 f'group="{group}",name="i{first+j}")'
                for j,((group,finish,profile),positions) in enumerate(self.parts.items())]


MOVE = re.compile(r' \| move\(([^)]+)\)')
ANGLE = re.compile(r' \| rot\(0,0,([^)]+)\)')


def frame(line):
    outer, inner = re.search(r'extrude2d\((\[.*?\]),[^,]+,[^,]+,holes=(\[.*\])\) \| rot',line).groups()
    x,y,z = map(float,MOVE.search(line)[1].split(','))
    assert z==0
    m=ANGLE.search(line)
    return Wall(x,y,float(m[1]) if m else 0),bounds(ast.literal_eval(outer)),[
        bounds(p) for p in ast.literal_eval(inner)]


ENTRY_FRAMES = {
    2365:(2370,),2377:(2382,),2388:(2394,2396),2362:(2374,2385,2401),
    2607:(2611,2615,2616,2619,2620),2642:(2646,2649,2650,2651,*range(2654,2662)),
}
ENTRY_DROP = ({2288,2534,2364,2376,2387,2404,2609,2610,2613,2614,2617,2618,
               2641,2644,2645,2647,2653,2663,2402,3166,3182,3183,3184,3185,3140,3150,3170} |
              {n for group in ENTRY_FRAMES.values() for n in group} |
              set(range(2366,2370)) | {2372,2373,2384} | set(range(2378,2382)) |
              set(range(2389,2394)) | {2395,2398,2399,2400} |
              set(range(3144,3148)) | set(range(3154,3158)) | set(range(3174,3178)))


def entry_facades(lines, mat, change_finish, instance):
    result = {}; reports = defaultdict(list)
    for kind,bodyids in [('office',(2365,2377,2388,2362)),('library',(2607,2642))]:
        f=Facades(mat)
        for bid in bodyids:
            for fid in ENTRY_FRAMES[bid]:
                wall,(l,r,b,t),lights=frame(lines[fid]);group='02 '+('办公楼' if kind=='office' else '图书馆')+'/入口立面/窗洞与分格'
                # The shallow end of the library wedge is backed by the
                # continuous main wall. Cut that return along with the wedge.
                inset=.205 if bid==2362 else .244
                f.window(wall,bid,(l+.014,r-.014,b+.017,t-.018),lights,group,
                         cut=.34,inset=inset,apron=.25 if bid in (2365,2377,2388,2642) else 0)
                if bid==2607:
                    f.cut(wall,2423,(r-l-.028,.47,t-b-.035),(l+r)/2,-.105,(b+t-.001)/2)

        for bid in bodyids:
            line=lines[bid]
            if m:=instance.fullmatch(line):
                # Cut the four original openings per band after positioning
                # each copy at its exact source storey height.
                positions=ast.literal_eval('['+m[2]+']')
                pieces=[]
                for j,(x,y,z) in enumerate(positions):
                    ops=''
                    for profile,spots in f.cuts[bid].items():
                        at=[xyz(*p) for p in spots if abs(p[2]-z)<.2]
                        if at:ops+=f' | cut({profile},at=[{",".join(at)}])'
                    shape=m[1].split(' | mat(')[0]
                    pieces.append(f'p{bid*10+j} = {shape} | move{xyz(x,y,z)}{ops} | {mat("tile")} | group("{m[3]}")')
                result[bid]=pieces
            else:
                line=change_finish(line,'tile').replace(' | group(',f.cut_ops(bid)+' | group(',1)
                result[bid]=[line]
        if kind=='library':
            result['libraryCuts']=f.cut_ops(2423)
        result[kind]=f.emit(95100 if kind=='office' else 95300)
        reports[kind].extend(f.manifest)

    for bid,side in [(2287,-1),(2533,1)]:
        line=lines[bid]
        x,y,z=map(float,MOVE.search(line)[1].split(','))
        n=(sin(radians(31))*(-side),-cos(radians(31)))
        line=line.replace('0.053','0.075',1)
        line=MOVE.sub(f' | move{xyz(x+n[0]*.012,y+n[1]*.012,z)}',line)
        result[bid]=[change_finish(line,'trim')]

    gf=Facades(mat); gate=Wall(13.36,-116.04,-90)
    root='23 南门/门翼窗洞与收口'
    gf.split_window(gate,3167,(-4.02,4.02,1.79,6.11),6,root,cut=.43,inset=.271,apron=.59)
    gate_layers=defaultdict(list)
    for paper,body,frameparts in [(3140,3137,range(3141,3144)),(3150,3148,range(3151,3154)),(3170,3167,range(3171,3174))]:
        line=lines[paper]
        pts=ast.literal_eval(re.search(r'extrude2d\((\[.*?\]),',line)[1])
        x,y,z=map(float,MOVE.search(line)[1].split(','))
        front=Wall(x,y)
        cutter=front.profile(pts,-.415,.28,z=z)
        gate_layers[body].append(f' | cut({cutter})')
        result.setdefault('gate',[]).append(f'p{paper+93000} = {front.profile(pts,-.299,-.276,z=z)}'
                                          f' | {mat("window")} | group("{root}")')
        for barid in frameparts:
            m=instance.fullmatch(lines[barid]); at=[xyz(a,b+.18,c) for a,b,c in ast.literal_eval('['+m[2]+']')]
            result[barid]=[f'inst({m[1].split(" | mat(")[0]} | {mat("frame")},at=[{",".join(at)}],group="{root}",name="i{barid}")']
        lo,hi,low,high=bounds(pts)
        reports['gate'].append({'body':body,'center':front.point(0,0,z),'angle':0,
                               'width':hi-lo,'height':high-low,'cutDepth':.415,'glassInset':.276,
                               'rounded':True})
    for bid,parts in gate_layers.items():
        line=change_finish(lines[bid],'tile')
        result[bid]=[line.replace(' | group(',gf.cut_ops(bid)+''.join(parts)+' | group(',1)]
    result['gate']+=gf.emit(95700)
    reports['gate'].extend(gf.manifest)
    return result,reports
