"""Plan data measured from Sculta solids, in the web viewer's +Z south frame."""
import ast
import re

from facade import xyz
from outer import read_box


def align_foundations(lines, instance):
    """Keep finished levels fixed. Take plinths down to the supporting surface."""
    for k, base in [(4405,-.009),(6049,-.009),(6050,-.009),(4525,-.009),
                    (4526,-.009),(4527,.1075),(5027,-.009),(2234,0),(2235,0),(2237,0),
                    (2238,0),(2239,0),(2488,0),(2924,-.009)]:
        line = lines[k]
        (w,d,h), _, points = read_box(line, instance)
        top = points[0][2]+h/2
        # Close the 45 mm gap between courts without moving either set of lines.
        if k==4526:
            d += .045
        if k==6050:
            d += .05
        if k==6049:
            # Run right up to the recessed spectator wall at X = -160.79.
            w = .79
        spots = [xyz((-160.395 if k==6049 else x), y+(.0225 if k==4526 else .025 if k==6050 else 0),
                     (base+top)/2) for x,y,z in points]
        line = re.sub(r'box\([^)]+\)', 'box'+xyz(w,d,top-base), line, count=1)
        if match:=instance.fullmatch(line):
            lines[k] = line.replace(match[2], ','.join(spots))
        else:
            lines[k] = re.sub(r' \| move\([^)]+\)', ' | move'+spots[0], line, count=1)

    # The gym's rounded extrusion is translated up 22 mm in the old source.
    # Extend its underside to the lawn without shifting the finished floor.
    assert '],0,0.178) | rot' in lines[4564]
    lines[4564] = lines[4564].replace('],0,0.178) | rot', '],-.031,0.178) | rot', 1)


def entry_plans(lines, instance):
    def polygon(k, index=0):
        ring = re.findall(r'extrude2d\((\[.*?\]),',lines[k])[index]
        return [[x,-y] for x,y in ast.literal_eval(ring)]
    return [dict(roof=polygon(k+1), shell=polygon(k), porch=polygon(k,1)) for k in (2163,2423)]


def register_fixtures(lines, instance, block, obstacle, north):
    """The height range belongs to the fixture, not its centre or parcel."""
    def boxes(k, shift=0, above=False):
        (w,d,h),a,spots=read_box(lines[k],instance)
        for x,y,z in spots:
            if above or z-h/2 < 1.9:
                block(x,-y-shift,w,d,a,top=z+h/2,base=z-h/2)

    # Entry leaves and corner curtain walls. Glass bands on the same vertical
    # plane share the lower pane's footprint. A separate plan cut opens the porch.
    for k in (2190,2210,2240,2445,2465,2489,5037,5039,5361,6033,6035,6037):
        boxes(k)
    for k in (1470,1472,1604):
        boxes(k,north)
    for key in (5381,5383,5412):
        boxes(key,above=True)
    for k,r in ((2251,.502),(2499,.563),(6056,.21)):
        match=instance.fullmatch(lines[k])
        places=ast.literal_eval('['+match[2]+']') if match else [ast.literal_eval(lines[k].split(' | move')[1].split(' | ')[0])]
        for x,y,_ in places:
            obstacle(x,-y,r)
    # Project the sloped back mesh only from the feet to head height. The
    # front of the main goal remains open as far as the net permits.
    for k in (4429,4439,6038,6046):
        pts=ast.literal_eval('['+instance.fullmatch(lines[k])[2]+']')
        for center in ([-114.5] if k in (4429,4439) else [-135.2,-93.8]):
            a=7.32 if center==-114.5 else 3.10
            z=-pts[0][1]
            depth=1.91 if a>4 else 1.14
            height=2.44 if a>4 else 1.848
            length=depth*min(1,1.78/height)
            block(center,z+(1 if z>0 else -1)*(depth-length)/2,a,length)
    for k in (4427,4438):
        for x,y,z in read_box(lines[k],instance)[2]:
            block(x,-y,.08,1.91)


def floor_patches(lines, instance, north):
    # OBB surfaces have no player padding. Order is immaterial at shared edges.
    patches=[]
    for k in (2234,2235,2236,2237,2238,2239,2488,4525,4526,4527,4556,6049,6050,5027,5031):
        (w,d,h),angle,spots=read_box(lines[k],instance)
        for x,y,z in spots:
            patches.append([x,-y-(north if 4525<=k<=4556 else 0),w/2,d/2,angle,round(z+h/2,6)])
    return patches
