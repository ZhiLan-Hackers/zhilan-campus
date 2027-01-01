"""South entrance, roadside furnishings and pool details in the shared palette."""
from math import cos, sin, pi, sqrt
from amenities import Details, add_block
from facade import xyz


def lions(a,plan):
    # Paired carved figures, in metres. Their paws rest on opposing sides.
    for side in (-1,1):
        x,z=side*14.79,124.13
        for w,d,h,top,finish in [(1.87,2.14,.16,.267,'slate'),(1.75,2.02,.123,.39,'stone'),
                                (1.51,1.81,.688,1.078,'carving'),(1.68,1.98,.087,1.165,'slate'),
                                (1.83,2.10,.142,1.307,'stone'),(1.60,1.91,.128,1.435,'carving')]:
            a.put(finish,'box'+xyz(w,d,h)+' | bevel(vertical,.062,segs=2)',x,z,top-h/2)
        # Shallow relief in the front of each stone pedestal.
        a.box('stone',x,z+.908,1.19,.034,.476,.966)
        a.box('carving',x,z+.929,1.06,.032,.355,.905)
        for u in [-.397,0,.397]:
            a.put('stone','box(.16,.034,.16) | rot(0,45,0)',x+u,z+.955,.725)
        def oval(u,v,y,w,d,h,finish='carving',n=12):
            a.put(finish,f'sphere(1,segs={n}) | scale'+xyz(w,d,h),x+u*side,z+v,y)
        oval(0,-.19,1.952,.568,.645,.545)
        oval(0,.092,2.28,.486,.476,.66)
        for s in (-1,1):
            oval(s*.392,-.284,1.868,.272,.372,.408)
            oval(s*.398,-.075,1.55,.226,.30,.143)
            oval(s*.31,.41,1.94,.164,.176,.419)
            if s<0:
                oval(s*.30,.649,1.645,.215,.228,.213,'stone')
            y=1.87 if s<0 else 1.564
            oval(s*.314,.561,y,.193,.254,.133)
            for j in (-1,0,1):oval(s*.314+j*.097,.739,y-.029,.062,.095,.083,'stone',8)
        oval(0,.16,2.923,.546,.50,.527,'stone')
        oval(0,.383,2.942,.488,.407,.456)
        # Crown and cheek curls follow the facial oval, with a shorter inner row.
        for j in range(15):
            angle=2*pi*j/15
            oval(.54*cos(angle),.237,2.942+.493*sin(angle),.138,.156,.134,'stone',10)
        for s in (-1,1):
            oval(s*.41,.299,3.278,.17,.138,.203)
            oval(s*.358,.506,2.85,.148,.176,.185,'stone')
            oval(s*.193,.727,3.012,.113,.065,.094,'slate')
            oval(s*.190,.781,3.015,.05,.022,.051,'frame',10)
            oval(s*.192,.732,3.115,.182,.085,.066,'stone')
            oval(s*.115,.731,2.794,.176,.152,.108,'stone')
        oval(0,.706,2.669,.259,.115,.056,'slate')
        oval(0,.651,2.598,.264,.157,.093)
        oval(0,.839,2.878,.128,.078,.079,'carving')
        oval(0,.541,2.304,.137,.104,.15,'stone')
        a.put('stone','torus(.446,.042,segs=24) | scale(1,.92,1)',x,z+.095,2.338)
        add_block(plan,x,z,1.87,2.14,.107,3.65)


def entrance_details(parcels,plan,mat):
    a=Details();lions(a,plan)
    a.emit(parcels['gate'],mat,285000,'23 南门/石狮与台座')
    a=Details()
    # Leave the main gate open for the existing uninterrupted axial walk.
    for s in [-1,1]:
        for index in range(3):
            x=s*(1.39+index*.862); z=123.08
            a.put('frame','box(.211,1.36,.134) | bevel(vertical,.053,segs=2)',x,z,.174)
            a.put('steel','box(.18,1.30,.837) | bevel(vertical,.058,segs=2)',x,z,.6595)
            a.put('frame','box(.196,1.33,.088) | bevel(vertical,.068,segs=2)',x,z,1.122)
            a.box('signal',x,z+.47,.122,.116,.012,1.178)
            a.box('steel',x,z+.46,.057,.054,.237,1.396)
            a.box('frame',x,z+.46,.156,.073,.204,1.549)
            a.box('window',x,z+.499,.129,.016,.167,1.529)
            add_block(plan,x,z,.211,1.36,.107,1.55)
        for j in range(8):
            x=s*(11.12+j*2.68); z=136.065
            a.put('slate','cyl(.287,.095,segs=20)',x,z,.1415)
            a.put('stone','sphere(.254,segs=16)',x,z,.431)
            plan['circles'].append([round(x,4),z,.457])
    a.box('frame',13.241,116.62,.191,5.23,2.53,5.033)
    a.box('screen',13.130,116.62,.039,4.99,2.3,4.92)
    # School-facing service counter and sign, on the inside of the west wing.
    a.box('frame',-19.94,110.78,2.67,.16,2.55,2.657)
    for x in (-20.579,-19.301):
        a.box('gateGlass',x,110.683,1.208,.047,2.34,2.555)
        a.box('steel',x,110.647,1.226,.029,.088,.846)
        a.box('trim',x+(1 if x<-19.94 else -1)*.47,110.613,.035,.058,.435,1.404)
    for x in (-21.823,-18.057):
        a.box('blue',x,110.778,.442,.066,.658,2.015)
    a.box('service',-19.94,110.731,3.20,.203,.561,3.31)
    a.box('slate',-19.94,110.39,3.60,.95,.084,3.47)
    a.box('stone',-19.94,110.39,3.64,.99,.034,3.504)
    a.box('lamp',-19.94,110.182,1.37,.12,.028,3.386)
    for x in (-22.38,-17.50):
        a.box('frame',x,110.806,.162,.12,.473,2.66)
        a.box('lamp',x,110.731,.106,.052,.402,2.624)
    a.emit(parcels['gate'],mat,285200,'23 南门/入校通道与门房')
    # Existing short fragments of the dedication are too incomplete to redraw.
    # Leave its gilt-edged mount legible without inventing a signature.
    a=Details()
    for x in (12.16,13.57,14.98):
        a.box('frame',x,121.76,.045,.055,1.986,12.686)
    for h in (11.937,12.261,12.61):
        a.box('bronze',13.57,121.806,3.07,.067,.041,h)
    a.emit(parcels['gate'],mat,285300,'23 南门/题签底架（字迹待核）')
    # Clipped diagonal bars on a darker forecourt, all below the gate threshold.
    a=Details(); z=131.67; half=10.35; length=4.44
    a.box('asphalt',0,z,2*half+.44,2*length+.39,.025,.119)
    plan['surfaces'].append([0,z,half+.22,length+.195,0,.119])
    for sign in (-1,1):
        a.box('warning',0,z+sign*length,2*half+.103,.103,.006,.125)
        a.box('warning',sign*half,z,.103,2*length,.006,.125)
        for j in range(-7,8):
            intercept=j*2.0
            lo=max(-half,intercept-length);hi=min(half,intercept+length)
            mid=(lo+hi)/2
            a.put('warning','box'+xyz(sqrt(2)*(hi-lo),.095,.005)+' | rot'+xyz(0,0,-sign*45),
                  mid,z+sign*(mid-intercept),.122+sign*.00045)
    a.emit(parcels['approach'],mat,285400,'31 场地/南门禁停网格')


def avenue(parcels,plan,mat):
    a=Details()
    for x in (51.32,56.68):
        a.box('frame',x,155.6,.156,42.9,.079,5.07)
        a.box('lamp',x,155.6,.084,42.85,.032,4.991)
    a.emit(parcels['overpass'],mat,285500,'市政/24 柳叶大道天桥/梁底灯带')
    a=Details()
    for s in (-1,1):
        for j in range(4):
            x=54+s*(22+10*j);z=135.29
            if abs(x)<35:continue
            a.put('slate','cyl(.202,.32,segs=16)',x,z,.175)
            a.put('frame','cone(.097,.055,7.38,segs=12)',x,z,4.025)
            a.put('frame','tube([(0,0,0),(0,-.61,.35),(0,-1.82,.46)],r=.052,segs=10)',x,z,7.635)
            a.box('frame',x,z+1.95,.38,.782,.083,8.146)
            a.box('lamp',x,z+1.95,.302,.724,.047,8.063)
            plan['circles'].append([x,z,.372])
        for j in range(5):
            x=54+s*(21.5+j*5.55);z=128.9
            if abs(x)<34.95:continue
            if min(hypot2(x-u,z-v) for u,v,_ in plan['trees'])<10.24:continue
            plan['trees'].append([x,z,6.95+j%3*.74]);plan['circles'].append([x,z,.454])
    for end,side in ((-197,-1),(149,1)):
        length=185; x=end+side*length/2
        a.box('paving',x,155.6,length,59.2,.21,.015)
        a.box('asphalt',x,155.6,length,37.81,.03,.043)
        a.box('lawn',x,155.6,length,2.95,.283,.3255)
        for j in range(17):
            a.box('hedge',end+side*(5.45+j*10.88),155.6,10.18,1.62,.58,.88)
        for v in (137.27,153.92,157.28,173.93):a.box('trim',x,v,length,.13,.024,.067)
        for j in range(34):
            for v in (142.35,149.7,161.5,168.85):
                a.box('trim',end+side*(2.7+j*5.42),v,3.25,.145,.02,.063)
    a.emit(parcels['site'],mat,285600,'31 场地/柳叶大道延伸段与路灯')
    a=Details()
    # A removable location plate and route-case at the west shelter. Text is
    # drawn by the offline viewer to keep it readable at different resolutions.
    a.box('frame',-55.97,133.463,.116,.104,2.74,2.755)
    a.box('stopSign',-55.97,133.54,1.39,.115,.49,2.962)
    a.box('frame',-55.97,133.54,1.29,.15,1.73,2.46)
    a.box('stopMap',-55.97,133.625,1.176,.024,1.615,2.394)
    add_block(plan,-55.97,133.54,1.39,.19,.015,2.96)
    a.emit(parcels['shelter'],mat,285700,'36 西侧站亭/可更换站牌')


def hypot2(x,z):
    return x*x+z*z


def pool(lines,replace,change,mat):
    # Lower the bed before submerging the fish. Surface remains at 457 mm.
    replace[3059]=[change(lines[3059],'stone').replace(' | mat(',
                     ' | cut(cyl(5.48,.34,segs=48,z0=-.077)) | mat(',1)]
    replace[3060]=[change(lines[3060],'poolWater').replace('5.48,0.042','5.48,0.265').replace('-88.5,0.436','-88.5,0.3245')]
    for k in range(3061,3070):
        line=lines[k]; y=.31+(k%4)*.009; tilt=-90+37*(k-3061)
        x,z,_=map(float,line.split(' | move(')[1].split(')')[0].split(','))
        tint='koi' if k%3 else 'koiLight'
        def piece(idx,shape):
            return f'p{idx} = {shape} | rot(0,0,{tilt}) | move'+xyz(x,z,y)+f' | {mat(tint)} | group("04 乘云楼/圆池/锦鲤")'
        replace[k]=[piece(k,'sphere(1,segs=12) | scale(.279,.085,.063)'),
                    piece(285800+k,'extrude2d([(-.225,0),(-.398,-.106),(-.357,0),(-.398,.106)],-.018,.018)')]
