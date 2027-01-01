// Assemble Sculta GLB buffers without re-triangulating or welding buildings.
import assert from 'node:assert/strict';
import {siteFinish} from '../../model/finishes.mjs';
import {identity,instanceNode,matrixOf,canDecompose} from './instances.mjs';
const GLB=0x46546c67, JSON_CHUNK=0x4e4f534a, BIN=0x004e4942;
const words=(...xs)=>Buffer.from(Uint32Array.from(xs).buffer);
const types={5121:Uint8Array,5123:Uint16Array,5125:Uint32Array,5126:Float32Array};
const stride={SCALAR:1,VEC2:2,VEC3:3,VEC4:4};
export function parse(bytes){
  assert.equal(bytes.readUInt32LE(0),GLB);assert.equal(bytes.readUInt32LE(4),2);
  assert.equal(bytes.readUInt32LE(8),bytes.length);assert.equal(bytes.readUInt32LE(16),JSON_CHUNK);
  const end=20+bytes.readUInt32LE(12), doc=JSON.parse(bytes.toString('utf8',20,end));
  assert.equal(bytes.readUInt32LE(end+4),BIN);assert.equal(bytes.readUInt32LE(end),bytes.length-end-8);
  const data=bytes.subarray(end+8);
  assert.equal(doc.buffers.length,1);assert(!doc.buffers[0].uri);
  assert(data.length>=doc.buffers[0].byteLength && data.length-doc.buffers[0].byteLength<4);
  function values(id){
    const a=doc.accessors[id],view=doc.bufferViews[a.bufferView],Type=types[a.componentType];
    assert(!a.sparse&&!view.byteStride&&view.buffer===0&&Type&&stride[a.type]);
    const offset=(view.byteOffset??0)+(a.byteOffset??0),count=a.count*stride[a.type];
    assert((a.byteOffset??0)+count*Type.BYTES_PER_ELEMENT<=view.byteLength);
    return new Type(data.buffer,data.byteOffset+offset,count);
  }
  return {doc,data,values};
}

export class Assembly {
  doc={asset:{version:'2.0',generator:'Sculta 0.4.6 / Zhilan campus assembly'},
    scene:0,scenes:[{name:'常德芷兰实验学校',nodes:[]}],nodes:[],meshes:[],materials:[],accessors:[],bufferViews:[],buffers:[{}]};
  chunks=[];
  views=[];
  expected=new Map();
  node(item,mesh,parent,list){
    const index=this.doc.nodes.push(item)-1;
    this.expected.set(index,{mesh,parent,list});
    return index;
  }
  length=0;
  push(bytes){
    const start=this.length,pad=(4-bytes.length%4)%4;
    this.chunks.push(bytes,Buffer.alloc(pad));this.length+=bytes.length+pad;return start;
  }
  view(bytes,target){
    const byteOffset=this.push(bytes);
    this.views[this.doc.bufferViews.length]=bytes;
    return this.doc.bufferViews.push({buffer:0,byteOffset,byteLength:bytes.length,target})-1;
  }
  attr(array,type,bounds=false){
    const doc=this.doc, step=stride[type], count=array.length/step;
    assert(Number.isInteger(count)&&count>0&&array.every(Number.isFinite));
    const bufferView=this.view(Buffer.from(array.buffer,array.byteOffset,array.byteLength),type==='SCALAR'?34963:34962);
    const a={bufferView,componentType:array instanceof Float32Array?5126:array instanceof Uint16Array?5123:5125,type,count};
    if(bounds){
      a.min=Array(step).fill(Infinity);a.max=Array(step).fill(-Infinity);
      for(let i=0;i<array.length;i++){
        const k=i%step; a.min[k]=Math.min(a.min[k],array[i]);a.max[k]=Math.max(a.max[k],array[i]);
      }
    }
    return doc.accessors.push(a)-1;
  }
  // A prototype may consist of multiple independently certified shells.
  // Concatenation preserves the index boundaries, normals and all triangles.
  prototype(solids){
    const arrays=solids.map(({bytes})=>{
      const {doc:j,values}=parse(bytes);
      assert.equal(j.nodes.length,1);
      const n=j.nodes[0];assert(!n.matrix&&!n.translation&&!n.rotation&&!n.scale);
      const [p,...extra]=j.meshes[n.mesh].primitives;assert(!extra.length && (p.mode??4)===4);
      const v=values(p.attributes.POSITION),normal=values(p.attributes.NORMAL),ix=values(p.indices);
      assert(v.length===normal.length && ix.length%3===0 && ix.every(i=>3*i<v.length));
      return {v,normal,ix};
    });
    const size=arrays.reduce((n,x)=>n+x.v.length,0);
    const positions=new Float32Array(size),normals=new Float32Array(size);
    const IndexType=size/3<65535?Uint16Array:Uint32Array;
    const indices=new IndexType(arrays.reduce((n,x)=>n+x.ix.length,0));
    let base=0,offset=0;
    for(const {v,normal,ix} of arrays){
      positions.set(v,base);normals.set(normal,base);
      for(const i of ix)indices[offset++]=base/3+i;
      base+=v.length;
    }
    const attributes={POSITION:this.attr(positions,'VEC3',true),NORMAL:this.attr(normals,'VEC3')};
    return {attributes,indices:this.attr(indices,'SCALAR'),triangles:indices.length/3};
  }
  addParcel(id,bytes){
    const {doc:part,data,values}=parse(bytes),d=this.doc;
    assert(part.asset.extras.sculta_yup&&!part.textures&&!part.animations&&!part.extensionsUsed);
    const off=this.push(data),v=d.bufferViews.length,a=d.accessors.length,m=d.materials.length,g=d.meshes.length;
    for(const view of part.bufferViews)d.bufferViews.push({...view,byteOffset:(view.byteOffset??0)+off});
    for(const acc of part.accessors)d.accessors.push({...acc,bufferView:acc.bufferView+v});
    siteFinish(this,id,part,values);
    d.materials.push(...part.materials);
    for(const mesh of part.meshes){
      for(const p of mesh.primitives){
        p.indices+=a;p.material+=m;
        for(const key of Object.keys(p.attributes))if(key!=='TEXCOORD_0')p.attributes[key]+=a;
      }
      d.meshes.push(mesh);
    }
    // Retain the hierarchy of named buildings. Group identical sibling
    // prototypes, preserving the original part names in the standalone GLBs.
    const visited=new Set();
    let count=0;
    const siblings=ids=>{
      const children=[],batches=new Map();
      for(const id of ids){
        const source=part.nodes[id];assert(source&&!visited.has(id));visited.add(id);
        if(source.mesh==null){
          const nested=siblings(source.children);
          children.push(d.nodes.push({...source,children:nested})-1);
        }else{
          assert(!source.children);count++;
          if(!canDecompose(matrixOf(source))){
            children.push(this.node({...source,mesh:g+source.mesh},g+source.mesh,identity,[matrixOf(source)]));
            continue;
          }
          if(!batches.has(source.mesh))batches.set(source.mesh,[]);
          batches.get(source.mesh).push(source);
        }
      }
      for(const [mesh,items] of batches){
        const list=items.map(matrixOf);
        const node=items.length===1?{...items[0],mesh:g+mesh}:
          instanceNode(this,g+mesh,identity,list);
        children.push(this.node(node,g+mesh,identity,list));
      }
      return children;
    };
    const children=siblings(part.scenes[part.scene??0].nodes);
    assert.equal(visited.size,part.nodes.length);
    d.scenes[0].nodes.push(d.nodes.push({name:id,children})-1);
    return count;
  }
  bytes(){
    this.doc.buffers[0].byteLength=this.length;
    const json=Buffer.from(JSON.stringify(this.doc)),pad=Buffer.alloc((4-json.length%4)%4,32),size=json.length+pad.length;
    return Buffer.concat([words(GLB,2,28+size+this.length,size,JSON_CHUNK),json,pad,words(this.length,BIN),...this.chunks]);
  }
}
