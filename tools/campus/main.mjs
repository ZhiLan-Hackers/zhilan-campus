import {writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import * as T from 'three';
import {createCanvas} from '@napi-rs/canvas';
import {createMain} from '../../model/main.mjs';
import {forms,Solids,sha} from './solids.mjs';
import {Assembly} from './glb.mjs';
import {EXT,identity,canDecompose,instanceNode} from './instances.mjs';

const round=n=>+n.toFixed(7);
// Only diffuse colours and signage travel with the static assembly. The source
// retains procedural tile, wood, glass, textile and water materials.
function finishes(assembly,model){
  const {doc}=assembly, indices=new Map(), textures=new Map(), samples=new Map();
  const {glass,smoked50,foliage50}=model.materials;
  const names=new Map(Object.entries(model.materials).map(([k,v])=>[v,k]));
  function texture(map){
    if(textures.has(map))return textures.get(map);
    const {width:w,height:h}=map.image, ratio=Math.min(1,384/Math.max(w,h));
    const canvas=createCanvas(Math.max(1,Math.round(w*ratio)),Math.max(1,Math.round(h*ratio)));
    canvas.getContext('2d').drawImage(map.image,0,0,canvas.width,canvas.height);
    const rgba=canvas.getContext('2d').getImageData(0,0,canvas.width,canvas.height).data;
    let opaque=true;
    for(let i=3;i<rgba.length;i+=4)if(rgba[i]!==255){opaque=false;break}
    const mimeType=opaque?'image/jpeg':'image/png';
    const image={mimeType,bufferView:assembly.view(opaque?canvas.toBuffer(mimeType,90):canvas.toBuffer(mimeType))};
    const source=(doc.images??=[]).push(image)-1;
    const id=(doc.textures??=[]).push({source})-1;textures.set(map,id);return id;
  }
  function sample(map){
    if(!samples.has(map)){
      const ctx=createCanvas(12,12).getContext('2d');ctx.drawImage(map.image,0,0,12,12);
      const bytes=ctx.getImageData(0,0,12,12).data, rgb=[0,0,0];let weight=0;
      for(let i=0;i<bytes.length;i+=4){
        weight+=bytes[i+3];for(let j=0;j<3;j++)rgb[j]+=bytes[i+j]*bytes[i+3];
      }
      samples.set(map,new T.Color().fromArray(rgb.map(v=>weight?v/weight/255:1)).convertSRGBToLinear());
    }
    return samples.get(map);
  }
  return (mat,g,instance)=>{
    const color=mat.color?.clone()??new T.Color(0x698da8);
    if(instance)color.multiply(instance);
    let opacity=mat.opacity, map;
    if(mat===glass){color.setHex(0x80b6ce);opacity=.30}
    else if(mat===smoked50){color.setHex(0x495f70);opacity=.78}
    else if(g===model.geometry.qu52)color.setHex(0xe2ddcd);
    else if(mat===foliage50)color.setHex(0x729153);
    else if(mat.map?.image?.getContext){
      if(g===model.geometry.planeGeo)map=texture(mat.map);
      else color.multiply(sample(mat.map));
    }
    const rgba=[...color.toArray().map(n=>round(Math.min(1,n))),opacity];
    const pbr={baseColorFactor:rgba,metallicFactor:mat.metalness??0,roughnessFactor:mat.roughness??(mat.isMeshPhongMaterial?.38:.78)};
    if(map!=null)pbr.baseColorTexture={index:map};
    const spec={pbrMetallicRoughness:pbr};
    if(opacity<1 || (mat.transparent && map!=null)){spec.alphaMode='BLEND';spec.doubleSided=true}
    if(mat.alphaTest>0 && map!=null){spec.alphaMode='MASK';spec.alphaCutoff=mat.alphaTest}
    const key=JSON.stringify(spec);
    if(!indices.has(key)){
      spec.name=names.get(mat)||mat.name||'finish-'+color.getHexString();
      indices.set(key,doc.materials.push(spec)-1);
    }
    return indices.get(key);
  };
}

function flatUV(assembly,prototype){
  const a=assembly.doc.accessors[prototype.attributes.POSITION];
  const buf=assembly.views[a.bufferView];
  const uv=new Float32Array(a.count*2);
  for(let i=0;i<a.count;i++){
    const x=buf.readFloatLE(12*i),y=buf.readFloatLE(12*i+4),z=buf.readFloatLE(12*i+8);
    uv[2*i]=.5+(z>0?x:-x);uv[2*i+1]=.5-y;
  }
  return assembly.attr(uv,'VEC2');
}

export function packageMain(plan,output){
  const model=createMain(forms(output),plan,{finePlants:false});
  const {geometry,world,materials}=model;
  const assembly=new Assembly(),{doc}=assembly, solids=new Solids(geometry);
  doc.extensionsUsed=doc.extensionsRequired=[EXT];
  const material=finishes(assembly,model),color=new T.Color();
  const protos=new Map(),batches=new Map(),meshes=new Map();
  let count=0, shadows=0, triangles=0;
  const named=new Map(Object.entries(geometry).map(([k,g])=>[g,k]));
  const worldMatrix=new T.Matrix4();
  world.traverseVisible(o=>{
    if(!o.isMesh)return;
    const g=o.geometry,mat=o.material,n=o.isInstancedMesh?o.count:1;
    if(mat===materials.contact || mat===materials.ao){shadows+=n;return}
    if(!protos.has(g)){
      const prototype=assembly.prototype(solids.convert(g));
      if(g===geometry.planeGeo)prototype.uv=flatUV(assembly,prototype);
      protos.set(g,prototype);
    }
    const proto=protos.get(g);
    for(let i=0;i<n;i++){
      if(o.instanceColor)o.getColorAt(i,color);
      const m=material(mat,g,o.instanceColor?color:null);
      const key=g.id+'_'+m;
      if(!meshes.has(key)){
        const attributes={...proto.attributes};
        if(doc.materials[m].pbrMetallicRoughness.baseColorTexture)attributes.TEXCOORD_0=proto.uv;
        const primitive={attributes,indices:proto.indices,material:m};
        meshes.set(key,doc.meshes.push({name:named.get(g)??g.type,primitives:[primitive]})-1);
      }
      // Preserve the original parent transform. Combining it with a rotated
      // instance under a nonuniform parent scale would skew railings and chairs.
      const matrix=new T.Matrix4();
      if(o.isInstancedMesh)o.getMatrixAt(i,matrix);
      worldMatrix.multiplyMatrices(o.matrixWorld,matrix);
      let parent=o.matrixWorld;
      if(canDecompose(worldMatrix)){
        parent=identity;matrix.copy(worldMatrix);
      }
      const mesh=meshes.get(key),id=mesh+'|'+(parent===identity?'':parent.elements.join(','))+(matrix.determinant()<0?'|mirror':'');
      if(!batches.has(id))batches.set(id,{mesh,parent,list:[]});
      batches.get(id).list.push(matrix);count++;triangles+=proto.triangles;
    }
  });
  const children=[];
  for(const {mesh,parent,list} of batches.values()){
    const node=instanceNode(assembly,mesh,parent,list);
    children.push(assembly.node(node,mesh,parent,list));
  }
  doc.scenes[0].nodes.push(doc.nodes.push({name:world.name,children})-1);
  const bytes=assembly.bytes();writeFileSync(output+'/main.glb',bytes);
  const report={name:world.name,base:model.first.y,classes:model.classes.length,offices:model.offices.length,
    halls:model.halls.length,storeys:model.plans.length+1,trees:plan.trees.length,
    instances:count,shadows,triangles,geometries:protos.size,solids:solids.records.length,
    textures:doc.textures?.length??0,bytes:bytes.length,sha256:sha(bytes)};
  console.log('Main building',report);
  writeFileSync(output+'/main.json',JSON.stringify({...report,checks:solids.records},null,2)+'\n');
  return {model,assembly,report};
}
