// Inspect the exported Sculta vertices rather than trusting plan coordinates.
// Usage: node tools/campus/check-geometry.mjs build/parts build/source
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import * as T from 'three';

const [directory,assets='build/source']=process.argv.slice(2);
if(!directory)throw Error('Expected a Sculta GLB directory');
const load=(base,file)=>readFileSync(resolve(base,file));
const {parcels}=JSON.parse(load(assets,'parcels.json'));
const manifest=parcels.filter(id=>!['east-wing','west-wing'].includes(id));
const plan=JSON.parse(load(assets,'plan.json'));
const counts={parcels:0,entities:0,prototypes:0,incompleteContactChecks:0};
const checks=[];
function near(note,a,b,tolerance=.00005){
 assert.ok(Math.abs(a-b)<=tolerance,note+' measured '+a+' expected '+b);
 checks.push([note,+a.toFixed(6),+b.toFixed(6)]);
}
function readParts(id,meshes){
 const data=load(directory,id+'.glb'),end=20+data.readUInt32LE(12);
 const j=JSON.parse(data.toString('utf8',20,end));
 const result=new Map();
 function visit(node,parent){
  const n=j.nodes[node],m=new T.Matrix4();
  if(n.matrix)m.fromArray(n.matrix);
  else m.compose(new T.Vector3(...(n.translation||[0,0,0])),new T.Quaternion(...(n.rotation||[0,0,0,1])),new T.Vector3(...(n.scale||[1,1,1])));
  m.premultiply(parent);
  if(n.mesh!=null){
   const box=new T.Box3(),point=new T.Vector3();
   for(const part of j.meshes[n.mesh].primitives){
    const a=j.accessors[part.attributes.POSITION],v=j.bufferViews[a.bufferView];
    assert(a.componentType===5126&&a.type==='VEC3'&&!v.byteStride&&!a.sparse);
    const start=end+8+(a.byteOffset||0)+(v.byteOffset||0);
    const points=meshes?.has(n.name)?[]:null;
    for(let i=0;i<a.count;i++){
     const p=start+12*i;
     box.expandByPoint(point.set(data.readFloatLE(p),data.readFloatLE(p+4),data.readFloatLE(p+8)).applyMatrix4(m));
     if(points)points.push(point.clone());
    }
    if(points){
     const index=j.accessors[part.indices],view=j.bufferViews[index.bufferView];
     const Type=({5121:Uint8Array,5123:Uint16Array,5125:Uint32Array})[index.componentType];
     assert(Type&&!index.sparse&&!view.byteStride&&index.count%3===0);
     const ids=new Type(data.buffer,data.byteOffset+end+8+(index.byteOffset||0)+(view.byteOffset||0),index.count);
     const faces=meshes.get(n.name);
     for(let k=0;k<ids.length;k+=3)faces.push(new T.Triangle(points[ids[k]],points[ids[k+1]],points[ids[k+2]]));
    }
   }
   assert(!result.has(n.name));result.set(n.name,box);
  }
  for(const k of n.children||[])visit(k,m);
 }
 for(const n of j.scenes[j.scene||0].nodes)visit(n,new T.Matrix4());
 return result;
}
assert.equal(manifest.length,27);
for(const id of manifest){
 const check=JSON.parse(load(directory,id+'.json'));
 assert(check.strict&&check.WT==='ok'&&check.B===0&&check.NM===0,id+' topology');
 const bytes=load(directory,id+'.glb');
 const gltf=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)));
 const nodes=gltf.nodes.filter(n=>n.mesh!=null).length;
 assert.equal(check.entities,nodes,id+' instance count');
 assert.equal(check.sourceSHA256,createHash('sha256').update(load(assets,id+'.sculta')).digest('hex'),id+' source');
 assert.equal(check.sha256,createHash('sha256').update(load(directory,id+'.glb')).digest('hex'),id+' verified bytes');
 counts.parcels++;counts.entities+=nodes;counts.prototypes+=check.prototypes;
 if(check.lint.CONTACT_CHECK_INCOMPLETE)counts.incompleteContactChecks++;
}
const [site,tables,field,courts,bridge,pavilions,pond,approach,dining]=
 ['site','tables','field','courts','overpass','pavilions','chengyun','approach','dining'].map(id=>readParts(id));
function supports(part){
 const {x,z}=part.getCenter(new T.Vector3());
 return [...site.values(),...approach.values()].filter(b=>b.min.x<=x&&b.max.x>=x&&b.min.z<=z&&b.max.z>=z&&b.max.y<=part.min.y+.0001);
}
function supported(name,part){
 const top=Math.max(...supports(part).map(b=>b.max.y));near(name+' base',part.min.y,top);
}
for(const id of ['i5375','i5411'])for(let i=0;i<4;i++)supported(id+'_'+i,bridge.get(id+'_'+i));
for(let i=0;i<2;i++){
 supported('pavilion '+i,pavilions.get('i5027_'+i));
 near('gate kerb '+i,approach.get('i92015_'+i).max.y,.131);
}
// Check the relocated strip against the actual north wing and the carriageway,
// independently of the viewer's visual and collision coordinate transforms.
const tt=plan.tableTennis,wing=pond.get('p2754');
const street=plan.roads.find(([a,b,c,d])=>a<91&&c>135&&b===50&&d===50);
assert(street&&tt.rows.length===10&&tt.ranges.length===2);
const platforms=tt.ranges.map(([a,b],i)=>{
 const support=tables.get('i280000_'+i),court=tables.get('i280001_'+i);
 supported('table slab '+i,support);
 near('table kerb '+i,support.max.y,tt.rimHeight);
 near('playing mat base '+i,court.min.y,support.max.y);
 near('court west '+i,court.min.x,a);near('court east '+i,court.max.x,b);
 near('north edge '+i,court.min.z,tt.z-tt.width/2);
 near('south edge '+i,court.max.z,tt.z+tt.width/2);
 assert(support.min.z-street[1]-street[4]/2>=1.2&&support.max.z<wing.min.z-.25);
 assert(support.min.x>=wing.min.x&&support.max.x<=wing.max.x);
 for(const [x,z] of plan.trees)assert(x<support.min.x-1||x>support.max.x+1||z<support.min.z-1||z>support.max.z+1);
 return support;
});
near('court crosswalk',platforms[1].min.x-platforms[0].max.x,2.90);
for(let i=0;i<10;i++){
 const top=tables.get('i5364_'+i),court=tables.get('i280001_'+Math.floor(i/5));
 near('table X '+i,(top.min.x+top.max.x)/2,tt.rows[i]);
 near('table Z '+i,(top.min.z+top.max.z)/2,tt.z);
 near('table length '+i,top.max.z-top.min.z,2.74);
 near('table width '+i,top.max.x-top.min.x,1.525);
 near('playing level '+i,court.max.y,plan.tableTennis.height);
 for(const side of [0,1]){
  const leg=tables.get('i280012_'+(i*2+side));
  near('end foot '+i+'/'+side,leg.min.y,court.max.y);
  near('underside '+i+'/'+side,leg.max.y,top.min.y);
  assert(leg.min.x>court.min.x&&leg.max.x<court.max.x&&leg.min.z>court.min.z&&leg.max.z<court.max.z);
 }
}
supported('athletics slab',field.get('p4405'));
near('stand edge',field.get('p6049').max.x,field.get('p4405').min.x);
near('shelter seam',field.get('p6049').max.z,field.get('p6050').min.z);
near('stand grade',field.get('p6049').max.y,field.get('p4405').max.y);
for(let i=0;i<14;i++)near('bollard '+i,field.get('i6056_'+i).min.y,field.get('p6050').max.y);
near('court seam',courts.get('p4525').max.z,courts.get('p4526').min.z);
for(let i=0;i<6;i++)near('basketball surface '+i,courts.get('i4527_'+i).min.y,courts.get('p4525').max.y);
for(let i=3061;i<3070;i++){
 const fish=pond.get('p'+i),water=pond.get('p3060');
 assert(fish.max.y<water.max.y&&fish.min.y>water.min.y,'fish '+i+' must be submerged');
}
near('upper hall',dining.get('p1395').max.y,plan.dining.upper);
near('hall turn',dining.get('p1396').max.y,plan.dining.turn);
near('first tread',dining.get('p6156').max.y,plan.dining.floor+plan.dining.rise,.0011);
for(let i=0;i<5;i++)near('hall column '+i,dining.get('i1470_'+i).min.y,dining.get('i1472_'+i).max.y);
const gym=readParts('gym');
const boards=[...gym].filter(([name])=>/^i470[4-8]_/.test(name)).map(([,box])=>box).sort((a,b)=>a.min.x-b.min.x);
assert.equal(boards.length,100);
for(let i=1;i<boards.length;i++)near('gym board joint '+i,boards[i-1].max.x,boards[i].min.x,1e-7);
near('gym floor start',boards[0].min.z,plan.gym.courtStart);
near('gym stair landing end',gym.get('i115043').max.z,plan.gym.courtStart);
const bridgePlan=plan.overpass;
for(let run=0;run<4;run++)for(let k=0;k<bridgePlan.steps;k++){
 const tread=bridge.get('i5406_'+(2*bridgePlan.steps*run+2*bridgePlan.steps-1-k));
 near('bridge lower flight '+run+'/'+k,tread.max.y,bridgePlan.lowerLanding+k*bridgePlan.rise);
}
for(let k=0;k<30;k++){
 const edge=dining.get('i1398_'+k),step=dining.get(k===0?'p6156':'i1397_'+(k-1));
 near('dining nosing '+k,edge.min.x,step.min.x);
 near('dining nosing base '+k,edge.min.y,step.max.y);
}
const stand=plan.stands.field;
near('west stand support',field.get('i282002').max.z,stand.z+stand.count*stand.tread);
near('west stand last step',field.get('i282002').max.y,field.get('i282004_19').min.y);
for(const id of ['i282600','i282601_0','i282601_1'])assert(field.get(id).max.x<stand.x-.25,'rail obstructs stand entrance');
// The two former alleys must be closed all the way up. Use opposing rays
// against the actual triangles, as rotated bounding boxes overlap too early.
function hitDistance(triangles,origin,dir){
 const ray=new T.Ray(origin,dir),hit=new T.Vector3();let d=Infinity;
 for(const f of triangles)if(ray.intersectTriangle(f.a,f.b,f.c,false,hit))d=Math.min(d,origin.distanceTo(hit));
 return d;
}
// Each id anchors the generated paving in a vestibule. The narrow fifth
// entrance uses the existing arcade slab and has no sidelights or canopy.
const groundMesh=new Map([...site].filter(([,b])=>plan.lobbies.some(l=>b.max.y<l.floor&&
 b.min.x<=l.x+1&&b.max.x>=l.x-1&&b.min.z<=l.z+1&&b.max.z>=l.z-1))
 .map(([key])=>[key,[]]));
readParts('site',groundMesh);
const groundTriangles=[...groundMesh.values()].flat();
for(const [num,body,paving] of [[1,2015,103004],[2,1958,102002],[3,1905,101002],[4,2035,104002],[5,2057,105000]]){
 const lobby=plan.lobbies.find(l=>l.body===body),gallery=body===2057;
 const tag='vestibule '+num+' ',name=offset=>'i'+(paving+offset);
 const threshold=gallery?'i2061_0':name(-2);
 const mesh=new Map([[name(-1),[]],[threshold,[]],['p'+body,[]]]);
 const parts=readParts('residence-'+num,mesh);
 const part=(offset,index)=>parts.get(name(offset)+(index==null?'':'_'+index));
 const sill=parts.get(threshold),floor=part(0),dado=gallery?2:6;
 const a=lobby.angle*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
 const doorway=[...mesh.get(threshold),...mesh.get('p'+body)];
 for(const u of [-lobby.clear/4,0,lobby.clear/4])for(const v of [-.001,-.000005,0,.000005,.001]){
  const origin=new T.Vector3(lobby.x+u*c+v*s,1,lobby.z-u*s+v*c);
  near(tag+'door plane '+u+'/'+v,1-hitDistance(doorway,origin,new T.Vector3(0,-1,0)),lobby.floor);
 }
 near(tag+'threshold',sill.max.y,lobby.floor);
 near(tag+'paving base',floor.min.y,sill.max.y);
 near(tag+'paving top',floor.max.y,lobby.floor+.014);
 for(const side of [0,1]){
  near(tag+'jamb '+side,part(1,side).min.y,sill.max.y);
  near(tag+'panel '+side,part(dado,side).min.y,floor.max.y);
  near(tag+'cap '+side,part(dado+1,side).min.y,part(dado,side).max.y);
  near(tag+'rear door '+side,part(dado+2,side).min.y,floor.max.y);
  near(tag+'ceiling lamp '+side,part(dado+9,side).max.y,part(dado+8,side).min.y);
 }
 near(tag+'lintel',part(1,0).max.y,part(dado+5).min.y);
 near(tag+'transom sill',part(dado+5).max.y,part(dado+7).min.y);
 near(tag+'transom head',part(dado+7).max.y,part(dado+6).min.y);
 if(!gallery){
  near(tag+'porch lamp',part(18).max.y,part(16).min.y);
  near(tag+'canopy',part(16).max.y,part(17).min.y);
  near(tag+'sill support',part(-1).max.y,sill.min.y);
  // The second plinth straddles paving and lawn. Test its underside on both.
  for(const depth of [.17,.59]){
   const x=lobby.x+depth*s,z=lobby.z+depth*c;
   const grade=1-hitDistance(groundTriangles,new T.Vector3(x,1,z),new T.Vector3(0,-1,0));
   const d=hitDistance(mesh.get(name(-1)),new T.Vector3(x,-1,z),new T.Vector3(0,1,0));
   near(tag+'plinth '+depth,d-1,grade);
  }
 }
}
assert.equal(plan.residenceLinks.length,2);
for(const [i,{body,wing,roof}] of plan.residenceLinks.entries()){
 const shell=286000+100*i,side=i===0?[wing,body]:[body,wing];
 const mesh=new Map([shell,shell+1,shell+3,shell+4,body,body+1,wing,wing+1].map(k=>['p'+k,[]]));
 for(const k of [shell+8,shell+10])mesh.set('i'+k,[]);
 const main=readParts('residence-'+(i+1),mesh),annex=readParts('annex-'+(2-i),mesh);
 const slab=main.get('p'+(shell+1)),part=main.get('p'+shell),foot=main.get('p'+(shell+2));
 supported('residence '+body+' link',foot);
 near('link wall base '+body,foot.max.y,part.min.y);
 near('link roof base '+body,part.max.y,slab.min.y);
 near('main roof '+body,slab.max.y,main.get('p'+(body+1)).max.y);
 near('wing roof '+wing,slab.max.y,annex.get('p'+(wing+1)).max.y);
 for(const end of [0,1]){
  near('parapet '+body+'/'+end,main.get('p'+(shell+3+end)).min.y,slab.max.y);
  const [x,z]=roof[end],[u,v]=roof[3-end];
  const dir=new T.Vector3(v-z,0,x-u).normalize().multiplyScalar(end===0?1:-1);
  for(const t of [.12,.5,.88])for(let j=0;j<=6;j++){
   const point=new T.Vector3(x+t*(u-x),j===6?20.946:1.65+3.48*j,z+t*(v-z));
   const other=side[end]+(j===6?1:0),joint=shell+(j===6?1:0);
   const a=hitDistance(mesh.get('p'+other),point.clone().addScaledVector(dir,-.15),dir);
   const b=hitDistance(mesh.get('p'+joint),point.clone().addScaledVector(dir,.15),dir.clone().negate());
   near('residence joint '+body+'/'+end+'/'+t+'/'+j,Math.max(Math.abs(a-.15),Math.abs(b-.15),Math.abs(a+b-.30)),0);
  }
  // Opposite turns of the two L-shaped roofs. Probe 85 mm inside the
  // outside corner so a shortened parapet cannot stop just shy of the rim.
  const origin=new T.Vector3(end?x:u,21.3,end?z:v);
  origin.addScaledVector(new T.Vector3(u-x,0,v-z).normalize(),end ? .085 : -.085);
  const name='i'+(shell+8+2*end);
  const r=hitDistance(mesh.get(name),origin.clone().addScaledVector(dir,-.07),dir);
  const s=hitDistance(mesh.get('p'+(shell+4-end)),origin.clone().addScaledVector(dir,.07),dir.clone().negate());
  near('roof corner '+body+'/'+end,Math.max(Math.abs(r-.07),Math.abs(s-.07)),0);
  near('roof return base '+body+'/'+end,(main.get(name)||annex.get(name)).min.y,slab.max.y);
 }
}
// Inspect every table setting and all lower and upper bench feet, including
// the two sets moved clear of the returning stair. No obsolete ground block.
const boxes=(model,re)=>[...model].filter(([n])=>re.test(n)).map(([,b])=>b);
const tops=boxes(dining,/^i(1772|285772)_/),trays=boxes(dining,/^i6150_/),feet=boxes(dining,/^i(1779|285779)_/);
assert.equal(tops.length,128);assert.equal(trays.length,111);assert.equal(feet.length,4*tops.length);
for(const [i,tray] of trays.entries()){
 const top=tops.filter(b=>b.min.x<tray.min.x&&b.max.x>tray.max.x&&b.min.z<tray.min.z&&b.max.z>tray.max.z&&Math.abs(b.max.y-tray.min.y)<.001);
 assert.equal(top.length,1,'unseated tray '+i);near('tray '+i,tray.min.y,top[0].max.y);
}
for(const [i,foot] of feet.entries())near('bench foot '+i,foot.min.y,foot.min.y>4?plan.dining.upper:plan.dining.floor);
for(const box of tops){
 const {x,z}=box.getCenter(new T.Vector3());
 assert(plan.blocks.some(([u,v,w,d,,top,base])=>Math.abs(x-u)<.0001&&Math.abs(z-v)<.0001&&w>.92&&d>1.06&&Math.abs(base+.812-box.max.y)<.0001),'unblocked table');
}
const runs=boxes(dining,/^(i1397_|p6156$)/);
assert.equal(runs.length,30);
for(const item of boxes(dining,/^i(177[2-9]|178[01]|615[0-5])_/))assert(!runs.some(step=>step.intersectsBox(item)),'stair occupied');
for(const k of [8,16])near('east table relocated '+k,dining.get('i1772_'+k).max.y,plan.dining.upper+.812);
// Contact at the sides of real rectangular beams, not just a matching height.
const beams=boxes(field,/^i28201[12](_|$)/),columns=boxes(field,/^(i451[2456]_|i4522_|p4524$)/);
assert.equal(beams.length,3);assert.equal(columns.length,17);
for(const [i,column] of columns.entries()){
 const rail=beams.find(b=>b.max.z>column.min.z&&b.min.z<column.max.z&&b.min.y>=column.min.y&&b.max.y<=column.max.y);
 near('rail at column '+i,rail.min.x,column.max.x);
}
for(let i=0;i<15;i++){
 const lamp=field.get('i282010_'+i),arm=field.get('i282009_'+i);
 const beam=beams.find(b=>b.min.z<arm.min.z&&b.max.z>arm.max.z&&b.min.y<arm.min.y&&b.max.y>=arm.max.y-.00001);
 near('light arm '+i,beam.max.x,arm.min.x);near('light body '+i,arm.min.y,lamp.max.y);
 assert(lamp.min.x>field.get('i4506_0').max.x&&lamp.min.y>7.91+2&&arm.min.x<lamp.min.x&&arm.max.x>lamp.max.x&&arm.min.z<lamp.max.z&&arm.max.z>lamp.min.z);
}
near('west stand inner edge',field.get('p6049').min.x,-160.79);
const beds=[...site.values()].filter(b=>Math.abs(b.min.x+60.365)<.0001&&b.max.z< -63&&Math.abs(b.max.y-.137)<.0001);
assert.equal(beds.length,11);
for(const [i,bed] of beds.entries()){
 const surface=bed.max.z<courts.get('p4525').max.z?'p4525':'p4526';
 near('tree border '+i,courts.get(surface).min.x-bed.max.x,.085);assert(bed.min.x> -60.85);
}
for(const [b,tag,height] of [[gym.get('p4564'),'gym',.2],[pond.get('p2924'),'Chengyun',.13]]){
 supported(tag+' foundation',b);near(tag+' finished level',b.max.y,height);
}
for(let i=0;i<6;i++){
 const tread=pavilions.get('i5031_'+i);
 const plinth=[...site.values()].find(b=>Math.abs(tread.min.x-b.min.x)<.00005&&Math.abs(tread.min.z-b.min.z)<.00005&&Math.abs(tread.max.z-b.max.z)<.00005);
 supported('pavilion stair support '+i,plinth);near('pavilion stair '+i,plinth.max.y,tread.min.y);
}
const last=gym.get('i282100_14');
near('south aisle trim left',last.min.x-gym.get('i115067').max.x,.006);
near('south aisle trim right',gym.get('i115066').min.x-last.max.x,.006);
const grid=boxes(approach,/^i285400/);assert.equal(grid.length,1);
for(const pole of boxes(site,/^i28560[01]_/))assert(!pole.intersectsBox(grid[0]),'light pole on keep-clear grid');
console.log(JSON.stringify({counts,measurements:checks.length,checks},null,2));
