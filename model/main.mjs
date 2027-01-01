// Upstream model files share one lexical scope. Supply geometry, textures and
// local binary assets as inputs, without a renderer, page or resource server.
import {readFileSync} from 'node:fs';
import * as THREE from 'three';
import {createCanvas} from '@napi-rs/canvas';

const read = (path, encoding) => readFileSync(new URL(path, import.meta.url), encoding);
const modules = ['core', 'building', 'stairs', 'terrace', 'grounds', 'figure', 'landscape'];
const source = modules.map(name => read('./main/'+name+'.js','utf8')).join('\n')
  + '\n' + read('./site.js','utf8');

function assemble() {
  const PI=Math.PI, clamp=(a,l,h)=>Math.min(h,Math.max(l,a)), V=(...a)=>new T.Vector3(...a);
  const Q_LOW=false, Q_MED=false, Q_HIGH=true, phone98=false, POST_CAPABLE=true;
  const sun={position:V(-60,102,28)};
  const mirrorFinish=new T.MeshStandardMaterial({color:0xb3ccd0,metalness:.84,roughness:.13});
  const pendingDetailTasks=[];
  function bookCover(subject,volume){
    return tex(144,208,(g,w,h)=>{
      g.fillStyle='#f5efdc'; g.fillRect(0,0,w,h);
      g.fillStyle=['#ad5344','#279caf','#d99837','#366b84','#757396','#4e8050','#894777','#b3582a','#508065']['语数英物化生政史地'.indexOf(subject)];
      g.fillRect(0,103,w,105); g.font='bold 43px sans-serif'; g.fillText(subject,19,76);
      g.fillStyle='#fff'; g.font='16px sans-serif'; g.fillText(volume,14,133,117);
    });
  }
  // MODEL SOURCE
  const cfg={...defaults};
  for(const [key,value] of Object.entries(parameters)){
    const rule=schema[key];
    if(!rule || !Number.isFinite(value) || value<rule[2] || value>rule[3]) throw RangeError(key);
    cfg[key]=value;
  }
  world=new T.Group(); world.name='教学主楼与庭院'; groups=new Map(); rng=12577;
  cloth(); dapple75.start(); plan();
  for(let f=0; f<=5; f++)standard(f);
  yardBase(); crown50(); indexCeilings85(); flush(); mountTracks();
  for(const detail of pendingDetailTasks){detail(); flush()}
  // Keep the detailed classroom prototypes separate from their placed LODs.
  // A first-person viewer would otherwise move four coincident rooms from (0,0,0).
  roomSets();
  for(const sample of sets)world.remove(sample);
  for(const r of offices)officeSet(r);
  for(const r of toilets)if(!r.loaded)wcInterior(r);
  for(const r of stores)if(!r.inside){r.inside=storeInterior(r); r.root.add(r.inside)}
  flush(); yardGarden(); yardTrees(); flush(); dapple75.finish();
  if(finePlants){autumn(); plant76(); for(const m of turf76)m.visible=true}
  lines75.set(BT,AF,I,O); width75.set(BS,AS,(first.moat.C+first.moat.E)/2,H);
  world.position.y=-first.y; world.updateMatrixWorld(true);
  return {
    world, schema, cfg, first, plans, classes, offices, halls, toilets, stores, sets,
    materials: {tile,blue,grass,glass,smoked50,foliage50,contact,ao},
    geometry: {boxGeo,planeGeo,cylGeo,corners,sprig50,tall77,crownCore75,qu52},
    heightAt:(x,z,y)=>groundHeight(x,z,y==null?undefined:y+first.y)-first.y,
    clearAt:(x,z,y,from)=>campusWalkable(x,z,!from,y==null?undefined:y+first.y,from),
  };
}

const body=assemble.toString();
const make=new Function('T','createCanvas','forms','occlusion','campusPlan','parameters','finePlants',
  '"use strict";\n'+body.slice(body.indexOf('{')+1,body.lastIndexOf('}')).replace('// MODEL SOURCE',()=>source));

export function createMain(forms, plan, {parameters={},finePlants=true}={}) {
  return make(THREE,createCanvas,Uint8Array.from(forms),read('./ao.bin'),plan,parameters,finePlants);
}
