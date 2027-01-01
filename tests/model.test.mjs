import {test} from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,readFileSync,readdirSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {parse} from '../tools/campus/glb.mjs';
import {validate,walk} from '../tools/campus/verify.mjs';
import {EXT} from '../tools/campus/instances.mjs';

// A GitHub source archive has no index, even if unzipped inside another checkout.
function* archiveFiles(dir=''){
  for(const item of readdirSync(dir||'.',{withFileTypes:true})){
    const path=dir+item.name;
    if(item.isDirectory()){
      if(['node_modules','build'].includes(path)||item.name==='__pycache__')continue;
      yield* archiveFiles(path+'/');
    }else yield path;
  }
}

function verifyFiles(files){
  for(const path of files){
    assert.match(path,/^(?:campus\.glb|model\/.+|tools\/.+|tests\/.+|README\.md|THREE-LICENSE|package(?:-lock)?\.json|\.git(?:ignore|attributes)|\.github\/workflows\/models\.yml)$/);
    assert.doesNotMatch(path,/\.(?:html?|css|vue|tsx|jsx|sql|sqlite|db|pem|key)$/i);
  }
}

test('checkout or ZIP contains only the model and its toolchain',()=>{
  const files=existsSync('.git')
    ?execFileSync('git',['ls-files','-z'],{encoding:'utf8'}).split('\0').filter(Boolean)
    :[...archiveFiles()];
  assert(files.includes('campus.glb')&&files.includes('model/main.mjs'));
  verifyFiles(files);
  for(const file of ['index.html','model/page.html','tools/site.css','server/api.js']){
    assert.throws(()=>verifyFiles([file]),assert.AssertionError);
  }
  for(const file of readdirSync('model/main')){
    assert.match(file,/^(?:building|core|stairs|grounds|landscape|figure|terrace)\.js$/);
    const code=readFileSync('model/main/'+file,'utf8');
    assert.doesNotMatch(code,/\b(?:document|window|navigator|localStorage)\.[a-zA-Z_$]|\b(?:matchMedia|requestAnimationFrame|addEventListener|fetch)\s*\(|WebGLRenderer|@@/);
  }
  assert.match(readFileSync('model/upstream.sha','utf8'),/^[0-9a-f]{40}\n$/);
});

test('downloadable GLB is self-contained and preserves model instances',async()=>{
  const bytes=readFileSync('campus.glb');
  const {doc}=parse(bytes);
  assert.deepEqual(doc.extensionsRequired,[EXT]);
  for(const resource of [...doc.buffers,...doc.images])assert(!resource.uri);
  assert(doc.images.length>0);
  const totals=walk(bytes);
  assert.equal(Object.keys(totals).length,28);
  assert(totals['教学主楼与庭院'].instances>290000);
  for(const name of ['gym','dining','field','office','library','overpass','tables','chengyun','annex-1','annex-2',
    ...Array.from({length:5},(_,i)=>'residence-'+(i+1))])assert(totals[name].instances>0,name);
  assert(!totals['east-wing']&&!totals['west-wing']);
  for(const name of ['campus_stopSign','campus_stopMap','campus_service']){
    const m=doc.materials.find(m=>m.name===name);assert(m?.pbrMetallicRoughness.baseColorTexture,name);
  }
  assert.equal((await validate(bytes)).errors,0);
});

test('reject damaged header and nonfinite instance transforms',()=>{
  const bytes=readFileSync('campus.glb');
  const {doc,values}=parse(bytes);
  const node=doc.nodes.find(n=>n.extensions?.[EXT]);
  values(node.extensions[EXT].attributes.TRANSLATION)[0]=NaN;
  assert.throws(()=>walk(bytes));
  bytes[0]=0;assert.throws(()=>parse(bytes));
});
