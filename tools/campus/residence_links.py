"""Close the two marked gaps without shifting the original building footprints."""
from math import hypot
from facade import Facades, Wall, polygon, xyz
from outer import bay, faces, read_box


def crossing(a, b):
    """Intersection of two wall axes in the Sculta XY plane."""
    t=((b.x-a.x)*b.s-(b.y-a.y)*b.c)/(a.c*b.s-a.s*b.c)
    return a.point(t,0,0)[:2]


def shorten(lines, replacements, instance, key, boundary, keep_north, name, mat):
    """Stop the existing return at the corner. Keep the far parapet intact."""
    (w,d,h),angle,points=read_box(lines[key],instance)
    x,y,z=points.pop(int(keep_north))
    axis=Wall(x,y,angle+90)
    # Run returns to the *inside* edge of the new 170 mm parapet. The thin
    # blue fascia on the outside of the gable ends at the external corner.
    if key!=1962:
        boundary=Wall(*boundary.point(0,-.17,0)[:2],boundary.angle)
    t=axis.project(*crossing(axis,boundary))[0]
    start,end=(t,d/2) if keep_north else (-d/2,t)
    assert start<end and -d/2<t<d/2
    group=instance.fullmatch(lines[key])[3]
    finish=mat('blue' if key==1962 else 'tile')
    def piece(length,point,number):
        profile='box'+xyz(w,length,h)+Wall(x,y,angle).rotation()
        return f'inst({profile} | {finish},at=[{xyz(*point)}],group="{group}",name="i{number}")'
    replacements[key]=[piece(d,points[0],key),piece(end-start,axis.point((start+end)/2,0,z),name)]


def join_residences(lines, instance, mat, parcels, windows, replacements):
    # From west to east. The two ends of each gap have different rotations.
    # Continue the existing long elevations, intersecting the actual gables.
    ends={};links=[]
    # On the west wing, the old 640 mm parapet sank 98 mm into the roof.
    # Keep the cap at 21.554 m and seat all four sides on the finished roof.
    for key in (2095,2096):
        (w,d,_),_,points=read_box(lines[key],instance)
        match=instance.fullmatch(lines[key])
        coords=','.join(xyz(x,y,21.283) for x,y,_ in points)
        lines[key]=f'inst(box{xyz(w,d,.542)} | {mat("tile")},at=[{coords}],group="{match[3]}",name="i{key}")'
    for i,(left,right) in enumerate(((2093,2015),(1958,2080))):
        body=(2015,1958)[i];parcel='residence-'+str(i+1)
        group=('13 东区 · 一号楼/西翼衔接','14 东区 · 二号楼/东翼衔接')[i]
        west=faces(lines[left],instance)[2][0]
        east=faces(lines[right],instance)[3][0]
        front=faces(lines[left],instance)[0][0]
        back=faces(lines[right],instance)[1][0]
        sw,se,ne,nw=(crossing(a,b) for a,b in ((west,front),(east,front),(east,back),(west,back)))
        ring=[sw,se,ne,nw]
        links.append(dict(body=body,wing=(2093,2080)[i],roof=[[x,-y] for x,y in ring]))
        start=286000+i*100
        for j,(part,axis,sign,bound,keys) in enumerate(((left,west,1,back,(2096,) if i==0 else (1961,1962)),
                                                       (right,east,-1,front,(2018,) if i==0 else (2083,)))):
            # Local Y points north. Retain drain leaders and stone bands on
            # just the uncovered length of the gable.
            d=read_box(lines[part],instance)[0][1]
            t=sign*axis.project(*crossing(axis,bound))[0]
            ends[part,sign]=(t,d/2) if sign==1 else (-d/2,t)
            for k,key in enumerate(keys):
                shorten(lines,replacements,instance,key,bound,sign==1,start+8+j*2+k,mat)
        f=Facades(mat)
        for j,(face,a,b) in enumerate(((front,sw,se),(back,ne,nw))):
            length=hypot(a[0]-b[0],a[1]-b[1])
            wall=Wall((a[0]+b[0])/2,(a[1]+b[1])/2,face.angle)
            width=(1.87,3.376)[i]
            assert width+.6<length
            for level in range(6):
                bay(f,wall,start,(0,(1.9488 if j==0 else 2.01)+3.48*level),width,
                    1.914 if j==0 else 1.89,2+i,(.73,) if j==0 else (),group,body)
            # The inside face follows the same small angle change as the
            # outer one. Butt each parapet directly to the return at the end.
            inner=Wall(*wall.point(0,-.17,0)[:2],wall.angle)
            rim=[a,b,crossing((east,west)[j],inner),crossing((west,east)[j],inner)]
            parcels[parcel].append(f'p{start+3+j} = extrude2d({polygon(rim)},21.012,21.554) | {mat("tile")} | group("{group}")')
        for key,z0,z1,finish in ((start,.117,20.88,'tile'),(start+1,20.88,21.012,'roof'),
                                 (start+2,-.009,.117,'slate')):
            shape=f'extrude2d({polygon(ring)},{z0},{z1})'+f.cut_ops(key)
            parcels[parcel].append(f'p{key} = {shape} | {mat(finish)} | group("{group}")')
        parcels[parcel].extend(f.emit(start+20))
        windows.setdefault(parcel,[]).extend(f.manifest)
    return links,ends
