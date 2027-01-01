// The architectural source uses Y up, Sculta-Pipe uses Z up. Feed each
// prototype to Sculta once. The GLB packer only arranges certified solids.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {loadSculta} from 'sculta-3d';

const engine=await loadSculta();
export const sha=data=>createHash('sha256').update(data).digest('hex');
export function forms(output){
  const session=engine.createSession();
  try {
    const src=readFileSync('model/forms.sculta','utf8');
    const r=session.eval(src,{strict:true,dialect:'pipe'});
    const names=[...src.matchAll(/^([A-Za-z]\w*)\s*= /gm)].map(m=>m[1]);
    assert(r.ok && names.length>=18);
    for(const name of names)assert.match(r.text,new RegExp('^- '+name+': .*WT=ok NM=0 B=0 ','m'));
    const bytes=Buffer.from(session.exportSceneBytes('glb'));
    writeFileSync(output+'/forms.glb',bytes);
    writeFileSync(output+'/forms.png',session.exportScenePngBytes(800,'front'));
    return bytes;
  }finally{session.free()}
}

// Input only. Never hand raw Three.js triangle soup to the output packer.
function surface(g,start,end){
  const xyz=g.attributes.position, vertices=[], faces=[], ids=new Map();
  function ix(i){
    const j=g.index?g.index.getX(i):i;
    if(!ids.has(j)){
      const x=xyz.getX(j), y=-xyz.getZ(j), z=xyz.getY(j);
      assert([x,y,z].every(Number.isFinite),'Invalid surface vertex');
      vertices.push('v '+x+' '+y+' '+z);ids.set(j,ids.size+1);
    }
    return ids.get(j);
  }
  for(let i=start;i<end;i+=3)faces.push('f '+ix(i)+' '+ix(i+1)+' '+ix(i+2));
  return Buffer.from(vertices.concat(faces).join('\n'));
}

export class Solids {
  cache=new Map();
  records=[];
  constructor(geometry){this.geometry=geometry}
  convert(g){
    if(this.cache.has(g))return this.cache.get(g);
    const {boxGeo,planeGeo,cylGeo,qu52}=this.geometry;
    let items;
    if(g===boxGeo) items=[this.compile('box(1,1,1)')];
    else if(g===planeGeo) items=[this.compile('box(1,0.001,1)')];
    else if(g===cylGeo) items=[this.compile('cyl(0.5,1,segs=12)')];
    else {
      const end=(g.index||g.attributes.position).count;
      // The sculpture consists of many overlapping sweeps. Test them separately
      // so that a welded contact never destroys a sleeve or a facial feature.
      const shells=g===qu52?g.userData.shells:[{start:0}];
      assert(end>0 && end%3===0 && shells[0].start===0);
      // Billboards, folded cloth and edging can cross other panels. Partition
      // those drawing batches at quad boundaries before thickening them.
      const sheets=g===this.geometry.sprig50||g===this.geometry.tall77||g.isBufferGeometry&&
        (g.type==='PlaneGeometry'||(g.userData.stair&&g.attributes.uv?.array.some(x=>x!==0)));
      const convertRange=(start,stop,i)=>{
        const data=surface(g,start,stop);
        const repairs=g===qu52?['',' | solidify(0.001)',' | remesh(voxel_size=0.012)',' | remesh(voxel_size=0.024)',' | remesh(voxel_size=0.05)']:
          ['',' | solidify(0.002)',' | solidify(0.0004)',...(g.type==='IcosahedronGeometry'?[' | remesh(voxel_size=0.02)',' | remesh(voxel_size=0.04)']:[])];
        try{
          return [this.compile('load("surface.obj",yup=false)',data,repairs,g.type+' '+end/3+' triangles, shell '+i)];
        }catch(error){
          if(!sheets||stop-start<=3)throw error;
          const mid=start+Math.max(3,6*Math.floor((stop-start)/12));
          if(mid===start)throw error;
          return convertRange(start,mid,i).concat(convertRange(mid,stop,i));
        }
      };
      items=shells.flatMap(({start},i)=>convertRange(start,shells[i+1]?.start??end,i));
    }
    this.cache.set(g,items);
    return items;
  }
  compile(shape, data, repairs=[''], label=shape){
    const session=engine.createSession();
    try{
      if(data)session.insertAsset('surface.obj',data);
      let error;
      for(const repair of repairs){
        const cmd='units("m")\nsolid = '+shape+repair;
        let result;
        try{result=session.eval(cmd,{strict:true,dialect:'pipe'})}
        catch(e){error=e.message;continue}
        assert(result.ok && /^- solid: .*WT=ok NM=0 B=0 /m.test(result.text),label+': topology');
        const bytes=Buffer.from(session.exportSceneBytes('glb'));
        const record={label,operation:shape+repair,sha256:sha(bytes),WT:'ok',NM:0,B:0};
        this.records.push(record);
        return {bytes,record};
      }
      throw Error(label+': '+error);
    }finally{session.free()}
  }
}
