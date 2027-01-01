"""Public buildings with different construction systems, all using the main palette."""
from collections import defaultdict
import ast
from connections import dining_link, gym_link, GYM
from amenities import STANDS
from facade import Facades, Wall, xyz
from outer import bay, read_box

# Keyed by the old solid below each window. The source supplies jambs and
# lintels with actual open space between them. Retain the precise rail centres.
HALL = {
    # id: height, top light including framing, columns, azimuth(s)
    1404:(2.55,.55,4,None),1412:(2.57,.55,4,90),1420:(2.02,.51,4,-90),
    1430:(1.41,.38,2,-90),1479:(2.14,.40,4,-90),1486:(1.85,.40,4,-90),
    1489:(2.34,.40,4,-90),1553:(2.82,.64,4,None),1575:(2.82,.66,5,90),1578:(2.82,.66,5,90),
}

# Door leaves, fixed side lights, transoms and handle fixings keep their
# source divisions. The whole assembly moves behind the structural face.
SIDE_PORTALS = {1556:range(1561,1574), 1581:range(1590,1603)}
GYM_INTERIOR = {
    **dict.fromkeys((4745,4746,4747,4748,4749,4750,4751,4752,4778,4779,4791,4795,
                     4798,4801,4934),'tile'),
    **dict.fromkeys((4758,4759,4760,4762,4763,4774,4775,4782,4790),'frame'),
    **dict.fromkeys((4764,4765,4766,4767,4768,4769,4770),'slate'),
    **dict.fromkeys((4771,4772,4780,4781,4792,4793,4796,4797),'trim'),
    **dict.fromkeys((4773,4777,4784,4785,4786,4787,4788,4789),'shade'),
    **dict.fromkeys((4799,4935),'stone'),
    **dict.fromkeys((4800,),'slate'),
    **dict.fromkeys((4761,4776),'lamp'),
}


def public_finish(parcel, part, name, sub):
    if parcel=='dining':
        if part in (1392,): return 'roof'
        if part in (1441,1442,1444,1445): return 'blue'
        if part in (1466,1467): return 'paving'
        if name in ('meae9e3','mf6f6f2','mefefed'): return 'tile'
        if name in ('m2d3133','m363b40'): return 'frame'
        if part in (1498,1500,1563,1564,1571,1592,1593,1600): return 'clear'
        if part in (1501,1508,1567,1596): return 'window'
        if part in (1456,1457,1461,1462,1504,1505,1569,1570,1598,1599): return 'trim'
        if part in (1396,1397,1454,1455,1472,6156): return 'stone'
        if part in (1503,1506,1509,1568,1597): return 'blue'
    elif parcel=='gym':
        if sub.startswith('馆内'):
            return GYM_INTERIOR.get(part)
        if part in (4570,4590,4658,4666,4674): return 'blue'
        if part==4564: return 'paving'
        if name in ('md7dad7','meae9e3','mbdc3c2','refd5deda','mb8c6cf','mc3cfd6','mc5c9c9'): return 'tile'
        if name in ('ref6896ac','ref87b6ce','m82bfc9','m93b2b6'): return 'curtain'
        if name in ('refa2b2bc','m728fa3','m94abba','m99a8ad','m51616b'): return 'frame'
        if name in ('mb9baba','m9b9690'): return 'stone'
        if name in ('ma8b4ba','mccd2d3'): return 'roof'
        if name in ('mabb6b9','mc5cfd4','mc4cdd0'): return 'trim'
    elif parcel=='field':
        if part==4406: return 'track'
        if name in ('ref447957','ref79a65c','ref58885e'): return {'ref447957':'turfDark','ref79a65c':'turfLight','ref58885e':'turfEnd'}[name]
        if name in ('refd1c9c3','refded9d0','refd8d5cd','refd2cdca','meae9e3','md5cfc6'): return 'tile'
        if part in (4449,4451,4452): return 'blue'
        if part in (6067,6061): return 'window'
        if part in (6069,6070,6060): return 'frame'
        if part in (6068,4441,4453): return 'stone'
    elif parcel=='courts':
        if part in (4525,4526,4527,4528,4533,4556):
            return {4525:'courtEdge',4526:'courtRust',4527:'courtGold',4528:'courtKey',4533:'courtKey',4556:'courtGreen'}[part]
    elif parcel=='tables' and part==5362: return 'courtGreen'
    elif parcel=='bridge':
        if part==5297: return 'water'
        if name in ('m555b5e','m9b9690'): return 'stone'
        if name in ('m656b6d','m757c7d'): return 'slate'
    elif parcel in ('overpass','shelter','pavilions'):
        if name in ('meae9e3','mf6f6f2'): return 'tile'
        if name=='m9b9690': return 'stone'
        if name in ('m93b2b6','m8ea6a6'): return 'clear'
        if name=='m99a8ad': return 'slate'
        if name=='m6299c1': return 'blue'
        if name=='m51616b': return 'frame'
    return None


def reveal(f, wall, source, width, top, inset, group, *, bottom=.202, open_pair=False):
    """Line a pre-existing opening without closing its clear passage."""
    z=(bottom+top)/2
    for side in (-1,1):
        f.component(wall,'trim',(.035,inset+.038,top-bottom),side*(width-.035)/2,-inset/2+.011,z,group)
    f.component(wall,'stone',(width-.07,inset+.101,.046),0,-inset/2+.03,bottom-.020,group)
    f.component(wall,'trim',(width-.07,inset+.029,.040),0,-inset/2,top-.020,group)
    f.component(wall,'stone',(width+.106,.094,.049),0,.006,top+.026,group)
    f.manifest.append(dict(source=source,center=wall.point(0,0,z),angle=wall.angle,
                           width=width,height=top-bottom,glassInset=inset,door=True,open=open_pair))


def shift_door_source(line, dx, dy, change, instance, key):
    """Translate an original member as a unit, preserving the source mullion spacing."""
    finish=public_finish('dining',key,line.split('mat("')[1].split('"')[0],'')
    target=change(line,finish)
    item=instance.fullmatch(target)
    if not item:
        x,y,z=read_box(line,instance)[2][0]
        return target.replace(' | group(', ' | move'+xyz(dx(x,y),dy(x,y),0)+' | group(',1)
    pts=[xyz(x+dx(x,y),y+dy(x,y),z) for x,y,z in ast.literal_eval('['+item[2]+']')]
    return f'inst({item[1]},at=[{",".join(pts)}],group="{item[3]}",name="i{key}")'


def dining_facades(lines, replace, f, change, instance):
    dining_link(lines, replace, f, change, instance)
    for base,(height,top,cols,angle) in HALL.items():
        (sx,sy,sz),_,locations=read_box(lines[base],instance)
        for x,y,z in locations:
            a=angle if angle is not None else (180 if y>58 else 0)
            face=Wall(x,y,a)
            wall=Wall(*face.point(0,min(sx,sy)/2,0)[:2],a)
            for row in range(2 if base==1430 else 1):
                bay(f,wall,None,(0,z+(sz+height)/2+row*1.67),max(sx,sy),height,cols,
                    (1-top/height,),'03 餐英厅/内退窗扇',base,depth=min(sx,sy),
                    inset=.123 if base==1430 else .162,panel=0 if row else .37,glazed=True)
    west='03 餐英厅/西门廊/双扇门与上亮'
    west_shift=.106
    for key,cy,width in [(1496,62.87,2.71),(1507,57.77,2.75)]:
        wall=Wall(10.895,cy,-90)
        reveal(f,wall,key,width,3.05,.164,west,open_pair=key==1507)
        # The old header was a solid block with small side lights embedded
        # in it. Keep the divisions over the leaves and make the glass visible.
        bay(f,wall,None,(0,2.731),width-.07,.592,4,(),west,key,
            depth=.25,inset=.164,panel=0,glazed=True)
        replace[key]=[]
    replace[1500]=[]
    for key in (1497,1498,1499,1501,1503,1506):
        replace[key]=[shift_door_source(lines[key],lambda x,y:west_shift,lambda x,y:0,change,instance,key)]
    # Hinge the original central pair inwards, including its hardware.
    for key in (1502,1504,1505,1508,1509):
        item=instance.fullmatch(lines[key]);stationary=[];swung=defaultdict(list)
        for x,y,z in ast.literal_eval('['+item[2]+']'):
            if abs(y-57.77)>1.02:
                stationary.append(xyz(x+west_shift,y,z));continue
            side=1 if y>57.77 else -1
            hinge=57.77+side*.931
            swung[side].append(xyz(10.96+west_shift-side*(y-hinge),hinge+side*(x-10.96),z))
        pieces=[]
        for sign,pts in [(0,stationary),*swung.items()]:
            if not pts: continue
            profile=item[1].replace(' | mat(',f' | rot(0,0,{90*sign}) | mat(')
            finish=public_finish('dining',key,item[1].split('mat("')[1].split('"')[0],'')
            pieces.append(f'inst({change(profile,finish)},at=[{",".join(pts)}],group="{item[3]}",name="i{201000+key*3+sign}")')
        replace[key]=pieces

    for source,members in SIDE_PORTALS.items():
        (dx,dy,h),_,places=read_box(lines[source],instance)
        for x,y,z in places:
            angle=90 if source==1581 else (180 if y>58 else 0)
            face=Wall(x,y,angle)
            wall=Wall(*face.point(0,min(dx,dy)/2,0)[:2],angle)
            side={0:'南',180:'北',90:'东'}[angle]
            reveal(f,wall,source,max(dx,dy),z-h/2,.169,f'03 餐英厅/{side}立面/门扇内退与门槛')
        for key in members:
            # Inset the whole old door set, handles included. East joinery
            # started 15 mm outward of the centre of the structural wall.
            replace[key]=[shift_door_source(lines[key],lambda x,y:-.059 if source==1581 else 0,
                                           lambda x,y:0 if source==1581 else (-.045 if y>58 else .045),
                                           change,instance,key)]

    # Low cast stone at exposed ground-floor returns. They end at the
    # jambs, leaving the existing thresholds and the rear stair clear.
    for key in (1478,1481,1483,1485,1488,1491,1552,1555,1574,1577,1580,1582):
        (dx,dy,_),_,places=read_box(lines[key],instance)
        for x,y,z in places:
            angle=(-90 if key<1500 else 90) if dx<dy else (180 if y>58 else 0)
            face=Wall(x,y,angle)
            wall=Wall(*face.point(0,min(dx,dy)/2,0)[:2],angle)
            f.component(wall,'stone',(max(dx,dy)-.016,.036,.325),0,.015,.364,'03 餐英厅/首层/石材踢脚')


def gym_interior(lines, replace, gym, instance):
    root='19 体育馆/馆内/'
    group=root+'舞台侧墙与显示屏/内退窗'
    replace.update({key:[] for key in (4753,4754,4755)})
    for x,y,z in read_box(lines[4753],instance)[2]:
        wall=Wall(-143.63,y,90)
        bay(gym,wall,None,(0,z),1.64,1.64,2,(.671,),group,4753,
            depth=.54,inset=.267,panel=.26,glazed=True)
    for x,y,z in read_box(lines[4746],instance)[2]:
        wall=Wall(-143.63,y,90)
        group=root+'舞台侧墙与显示屏/墙裙'
        gym.component(wall,'blue',(7.37,.032,.742),0,.016,6.406,group)
        gym.component(wall,'stone',(7.39,.064,.055),0,.031,6.803,group)

    # The bases support the original steps and seats. Face the sports floor
    # without narrowing either approach to the north staircase.
    for key in (4798,4801,4934):
        for x,y,z in read_box(lines[key],instance)[2]:
            end=key==4934
            angle=(180 if y<-91 else 0) if end else -90
            offset=3.2
            face=Wall(x,y,angle)
            wall=Wall(*face.point(0,offset,0)[:2],angle)
            width=9.4 if end else (10.8 if key==4801 else 14.2)
            group=root+'看台/墙裙与压顶'
            gym.component(wall,'blue',(width-.036,.040,.84),0,.018,6.441,group)
            gym.component(wall,'stone',(width-.012,.072,.058),0,.032,6.89,group)
            # Only interrupt the south trim at the new stair. Leave the
            # wainscot and the facing on the other stands continuous.
            half=(width-.018)/2
            intervals=[(-half,half)]
            stair=STANDS['gym']
            if end and angle==180 and abs(x-stair['x'])<half:
                centre=x-stair['x']
                gap=stair['width']/2+.006  # include the two stair stringers
                intervals=[(-half,centre-gap),(centre+gap,half)]
            for left,right in intervals:
                gym.component(wall,'trim',(right-left,.071,.068),(left+right)/2,.034,8.437,group)

    # Perimeter angles under each acoustic cloud follow its original size.
    group=root+'屋架吊板与高棚灯/吊板边框'
    for key in (4772,4777):
        for x,y,z in read_box(lines[key],instance)[2]:
            for s in (-1,1):
                gym.component(Wall(x,y),'slate',(.044,3.18,.066),s*1.568,0,z-.038,group)
                gym.component(Wall(x,y),'slate',(3.092,.044,.066),0,s*1.568,z-.038,group)

    # Angle frames and a slatted face sit on each original vent casing.
    for key in (4781,4793):
        (dx,dy,h),_,places=read_box(lines[key],instance)
        for x,y,z in places:
            angle=-90 if key==4793 else (180 if y<-91 else 0)
            face=Wall(x,y,angle)
            wall=Wall(*face.point(0,min(dx,dy)/2,0)[:2],angle)
            w=max(dx,dy)-.092; h2=h-.114
            group=root+'风口/边框与百叶'
            gym.component(wall,'frame',(w,.028,h2),0,.013,z,group)
            for s in (-1,1):
                gym.component(wall,'slate',(.038,.043,h2),s*(w-.038)/2,.032,z,group)
                gym.component(wall,'slate',(w-.076,.043,.038),0,.032,z+s*(h2-.038)/2,group)
            for n in range(1,5 if key==4781 else 8):
                count=5 if key==4781 else 8
                gym.component(wall,'slate',(w-.082,.031,.025),0,.036,z-h2/2+h2*n/count,group)

    # Give the court-facing columns a low tiled guard and stone cap, above
    # the playing surface and below the lowest window band.
    for key in (4778,4791):
        (dx,dy,_),_,places=read_box(lines[key],instance)
        for x,y,z in places:
            angle=-90 if key==4791 else (180 if y<-91 else 0)
            face=Wall(x,y,angle)
            wall=Wall(*face.point(0,(dx if key==4791 else dy)/2,0)[:2],angle)
            w=dy if key==4791 else dx
            group=root+'内柱/墙裙与柱脚'
            gym.component(wall,'blue',(w-.014,.032,.835),0,.015,6.403,group)
            gym.component(wall,'stone',(w+.018,.063,.054),0,.026,6.843,group)


def public_facades(lines, mat, change, instance):
    replace={k:[] for a,b in [(1407,1410),(1415,1418),(1423,1426),(1434,1437),
                              (1458,1460),(1463,1465),(1468,1469),(1492,1495),
                              (1510,1517),(1557,1560),(1583,1589),(4574,4576),
                              (4592,4593),(4598,4602)] for k in range(a,b+1)}
    f=Facades(mat)
    dining_facades(lines,replace,f,change,instance)
    gym=Facades(mat);wall=Wall(-131,-62.22,180);group='19 体育馆/北门柱廊/双扇门'
    for x,y,z in read_box(lines[4574],instance)[2]:
        if x == GYM["door"]: continue
        u=wall.project(x,y)[0]
        # This is a 240 mm curtain wall. The cutters extend beyond its inner face.
        bay(gym,wall,4569,(u,1.545),1.93,2.69,2,(.095,.82),group,4574,
            depth=.316,inset=.142,panel=0,door=True,glazed=True)
        for side in (-1,1):
            gym.component(wall,'trim',(.027,.043,.45),u+side*.116,-.091,1.32,group)
    gym_link(lines, replace, gym, wall, change, instance)
    gym_interior(lines,replace,gym,instance)
    replace[4569]=[change(lines[4569],'tile').replace(' | group(',gym.cut_ops(4569)+' | group(')]
    return replace,{'gym':gym,'dining':f}
