// Read the final file with a consumer independent of our GLB writer and parser.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {loadImage} from '@napi-rs/canvas';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const bytes=readFileSync('build/campus.glb');
const manifest=JSON.parse(readFileSync('build/manifest.json'));
assert.equal(createHash('sha256').update(bytes).digest('hex'),manifest.sha256);

// Supply the loader's image decoder in this headless process.
globalThis.self=globalThis;
let decoded=0;
globalThis.createImageBitmap=async blob=>{
  const image=await loadImage(Buffer.from(await blob.arrayBuffer()));
  assert(image.width>0&&image.height>0);
  decoded++;
  return image;
};
const data=bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength);
const {scene,parser}=await new GLTFLoader().parseAsync(data,'');
assert.equal(scene.children.length,manifest.models);
assert.equal(decoded,parser.json.images.length);
const parts={};
for(const group of scene.children){
  let instances=0,triangles=0;
  group.traverse(mesh=>{
    if(!mesh.isMesh)return;
    const count=mesh.isInstancedMesh?mesh.count:1;
    instances+=count;
    triangles+=count*mesh.geometry.index.count/3;
    assert(mesh.material);
    if(mesh.material.map)assert(mesh.material.map.image);
  });
  parts[group.name]={instances,triangles};
}
assert.deepEqual(parts,manifest.parts);
console.log('GLTFLoader verified',scene.children.length,'sections and',decoded,'images');
