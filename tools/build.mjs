import {spawnSync} from 'node:child_process';
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {packageMain} from './campus/main.mjs';
import {routes,accessCheck} from './campus/routes.mjs';
import {walk,validate} from './campus/verify.mjs';
import {sha} from './campus/solids.mjs';

process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const source='build/source',output='build/parts';
const json=file=>JSON.parse(readFileSync(file));
const store=(file,data)=>writeFileSync(file,JSON.stringify(data,null,2)+'\n');
function run(cmd,args,capture=false){
  const r=spawnSync(cmd,args,{stdio:['ignore',capture?'pipe':'inherit','inherit'],maxBuffer:8_000_000});
  if(r.error)throw r.error;
  if(r.status!==0)throw Error(cmd+' failed, exit '+r.status);
  return r.stdout;
}
mkdirSync(output,{recursive:true});
run('python',['-X','utf8','tools/campus/prepare.py','model/Campus.sculta',source]);
run(process.execPath,['tools/campus/export.mjs',source,output]);
const geometry=JSON.parse(run(process.execPath,['tools/campus/check-geometry.mjs',output,source],true));
assert(geometry.measurements>=1368);
store('build/geometry.json',geometry);
const plan=json(source+'/plan.json'),catalog=json(source+'/parcels.json');
const {assembly,model,report}=packageMain(plan,output);
assert.equal(report.storeys,7);assert(report.classes>=71 && report.offices>=31 && report.halls>=2);
assert.equal(report.solids>=1000,true);assert(report.instances>=290000);
assert.equal(plan.residenceLinks.length,2);assert.equal(plan.lobbies.length,5);assert.equal(plan.tableTennis.rows.length,10);
const expected={[report.name]:report.instances};
const alternatives=['east-wing','west-wing'];
assert.equal(catalog.parcels.length,29);
for(const id of catalog.parcels){
  const bytes=readFileSync(output+'/'+id+'.glb'),check=json(output+'/'+id+'.json');
  assert(check.strict&&check.WT==='ok'&&!check.NM&&!check.B);
  assert.equal(sha(bytes),check.sha256);
  assert.equal(sha(readFileSync(source+'/'+id+'.sculta')),check.sourceSHA256);
  if(alternatives.includes(id))continue;
  expected[id]=check.entities;
  assert.equal(assembly.addParcel(id,bytes),check.entities);
}
const bytes=assembly.bytes();
const checker=accessCheck(routes(model,plan));
const parts=walk(bytes,checker.add,assembly.expected);
assert.deepEqual(Object.keys(parts),Object.keys(expected));
for(const [name,count] of Object.entries(expected))assert.equal(parts[name].instances,count,name);
assert.equal(parts[report.name].triangles,report.triangles);
const summary={upstream:readFileSync('model/upstream.sha','utf8').trim(),
  sha256:sha(bytes),bytes:bytes.length,models:Object.keys(parts).length,
  instances:Object.values(parts).reduce((n,p)=>n+p.instances,0),
  triangles:Object.values(parts).reduce((n,p)=>n+p.triangles,0),
  geometry:geometry.measurements,partialContactChecks:geometry.counts.incompleteContactChecks,
  gltf:await validate(bytes),clearance:checker.finish()};
assert(summary.clearance.samples>=31491);
console.log('Verified campus',summary);
store('build/manifest.json',{...summary,main:report,parts,alternatives});
writeFileSync('build/campus.glb',bytes);
