import assert from 'node:assert/strict';
import * as T from 'three';

export const EXT='EXT_mesh_gpu_instancing';
const temp=new T.Matrix4(), translation=new T.Vector3(), scale=new T.Vector3(), rotation=new T.Quaternion();
export const identity=new T.Matrix4();
export function canDecompose(matrix){
  matrix.decompose(translation,rotation,scale);rotation.normalize();
  assert(scale.x*scale.y*scale.z!==0 && matrix.elements.every(Number.isFinite));
  temp.compose(translation,rotation,scale);
  return temp.elements.every((v,i)=>Math.abs(v-matrix.elements[i])<.000002);
}
function instancing(assembly,matrices){
  const n=matrices.length, t=new Float32Array(n*3), r=new Float32Array(n*4), s=new Float32Array(n*3);
  for(const [i,m] of matrices.entries()){
    assert(canDecompose(m),'Instance transform is not TRS');
    translation.toArray(t,i*3);rotation.toArray(r,i*4);scale.toArray(s,i*3);
  }
  const attributes={TRANSLATION:assembly.attr(t,'VEC3',true)};
  if(!r.every((v,i)=>v===(i%4===3?1:0)))attributes.ROTATION=assembly.attr(r,'VEC4');
  if(!s.every(v=>v===1))attributes.SCALE=assembly.attr(s,'VEC3');
  return {[EXT]:{attributes}};
}
export function instanceNode(assembly,mesh,parent,list){
  const node={mesh};
  const mat=list.length===1?parent.clone().multiply(list[0]):parent;
  const grouped=list.length>1||!canDecompose(mat);
  const transform=grouped?parent:mat;
  if(!transform.equals(identity))node.matrix=transform.toArray();
  if(grouped)node.extensions=instancing(assembly,list);
  return node;
}
export function matrixOf(n){
  const m=new T.Matrix4();
  return n.matrix?m.fromArray(n.matrix):m.compose(new T.Vector3(...(n.translation??[0,0,0])),
    new T.Quaternion(...(n.rotation??[0,0,0,1])),new T.Vector3(...(n.scale??[1,1,1])));
}
