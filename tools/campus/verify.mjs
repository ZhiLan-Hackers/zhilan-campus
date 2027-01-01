import assert from 'node:assert/strict';
import * as T from 'three';
import {validateBytes} from 'gltf-validator';
import {parse} from './glb.mjs';
import {EXT,matrixOf} from './instances.mjs';

// The Khronos validator does not inspect instancing attributes. Decode each
// instance from the final bytes, including its original parent transforms.
export function walk(bytes,visit,expected){
  const {doc,values}=parse(bytes), used=new Set(), totals=new Map();
  const meshData=doc.meshes.map(m=>m.primitives.map(p=>{
    const xyz=values(p.attributes.POSITION), index=values(p.indices);
    const a=doc.accessors[p.attributes.POSITION];
    const bounds=new T.Box3(new T.Vector3(...a.min),new T.Vector3(...a.max));
    assert(xyz.every(Number.isFinite)&&index.length%3===0&&index.every(i=>i<xyz.length/3));
    return {xyz,index,bounds,material:doc.materials[p.material],name:m.name};
  }));
  function descend(id,parent,part){
    const node=doc.nodes[id];
    assert(node&&!used.has(id));used.add(id);
    const local=matrixOf(node),world=parent.clone().multiply(local);
    const attrs=node.extensions?.[EXT]?.attributes;
    if(attrs)assert(node.mesh!=null);
    if(node.mesh!=null){
      const n=attrs?doc.accessors[attrs.TRANSLATION].count:1;
      function read(key,type){
        if(attrs?.[key]==null)return;
        const a=doc.accessors[attrs[key]];
        assert(a.type===type&&a.count===n&&a.componentType===5126);
        const array=values(attrs[key]);assert(array.every(Number.isFinite));return array;
      }
      const t=read('TRANSLATION','VEC3'),r=read('ROTATION','VEC4'),s=read('SCALE','VEC3');
      const batch=expected?.get(id);
      if(expected)assert(batch && batch.mesh===node.mesh && batch.list.length===n,'Lost instance at '+id);
      const matrix=new T.Matrix4(),raw=new T.Matrix4(),pos=new T.Vector3(),q=new T.Quaternion(),sc=new T.Vector3(1,1,1);
      const tally=totals.get(part);
      for(let i=0;i<n;i++){
        if(t)pos.fromArray(t,i*3);
        if(s)sc.fromArray(s,i*3);
        if(r)q.fromArray(r,i*4);
        assert(Math.abs(q.lengthSq()-1)<1e-5 && sc.x*sc.y*sc.z!==0,'Invalid instance');
        matrix.compose(pos,q,sc).premultiply(local);
        if(batch){
          raw.multiplyMatrices(batch.parent,batch.list[i]);
          for(let k=0;k<16;k++)assert(Math.abs(matrix.elements[k]-raw.elements[k])<.00005,
            'Instance transform changed '+part+'/'+id+'/'+i+'/'+k);
        }
        matrix.premultiply(parent);
        assert(matrix.determinant()!==0 && matrix.elements.every(Number.isFinite));
        tally.instances++;
        for(const primitive of meshData[node.mesh]){
          tally.triangles+=primitive.index.length/3;
          visit?.(part,primitive,matrix,node,id,i);
        }
      }
    }
    for(const child of node.children??[])descend(child,world,part);
  }
  for(const id of doc.scenes[doc.scene].nodes){
    const name=doc.nodes[id].name;assert(!totals.has(name));
    totals.set(name,{instances:0,triangles:0});descend(id,new T.Matrix4(),name);
  }
  assert.equal(used.size,doc.nodes.length);
  if(expected)assert.equal(expected.size,doc.nodes.filter(n=>n.mesh!=null).length);
  return Object.fromEntries(totals);
}

export async function validate(bytes){
  const {issues}=await validateBytes(bytes,{maxIssues:0});
  assert(!issues.truncated);
  const failed=issues.messages.filter(m=>m.severity<2);
  assert.equal(failed.length,0,JSON.stringify(failed.slice(0,5)));
  return {errors:issues.numErrors,warnings:issues.numWarnings,information:issues.numInfos};
}
