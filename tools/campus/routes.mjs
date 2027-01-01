// Test only the model: local heights and clearances against actual exported faces.
import * as T from 'three';
import assert from 'node:assert/strict';

export function routes(model,campusPlan){
  const {dining,north:campusNorth}=campusPlan;
  const result=[];
  function route(name,path){
    let [x,z,y]=path[0];
    y=model.heightAt(x,z,y);
    const start=y,points=[[x,z,y]];
    assert(model.clearAt(x,z,y),name+' start');
    for(const [a,b,h] of path.slice(1).concat(path.slice(0,-1).reverse())){
      const n=Math.ceil(Math.hypot(a-x,b-z)/.0099),dx=(a-x)/n,dz=(b-z)/n;
      for(let i=0;i<n;i++){
        const last=[x,z],level=y;
        x+=dx;z+=dz;
        assert(model.clearAt(x,z,level,last),name+' blocked at '+[x,z,level]);
        y=model.heightAt(x,z,level);
        assert(Math.abs(y-level)<=.335,name+' step at '+[x,z,y]);
        if(i%5===0||i===n-1)points.push([x,z,y]);
      }
      if(h!==undefined)assert(Math.abs(y-h)<.011,name+' height at '+[x,z,y,h]);
    }
    assert(Math.abs(y-start)<.001,name+' return level');
    result.push({name,points});
  }
  const lz=dining.lowerZ-campusNorth,uz=dining.upperZ-campusNorth;
  route('餐英厅西门至二楼再返回',[[6,-81.19],[13,-81.19,.202],[39.8,-81.19,.202],[39.8,lz,.202],[45.3,lz,2.7],[45.3,uz,2.7],[39.8,uz,5.205],[39.8,-81.19,5.205],[14,-81.19,5.205]]);
  route('体育馆北门至南看台再返回',[[-139.18,52],[-139.18,64.57,.20],[-131,64.57,3.06],[-131,73.8,6.005],[-137.8,73.8,6.005],[-137.8,104.6,6.005],[-137.8,109.85,8.545],[-137.8,115.75,11.11]]);
  route('田径场至西看台再返回',[[-156,-100.1],[-161.55,-100.1,.092],[-161.55,-92.03,3.54],[-171.1,-92.03,7.91]]);
  for(const sign of [-1,1])for(const other of [-1,1]){
   route('天桥北侧'+sign+'至南侧'+other+'再返回',[[54+19*sign,132.54,.015],[54,132.54,6.11],[54,180.14,6.11],[54+19*other,180.14,.015]]);
  }
  for(const l of campusPlan.lobbies){
   const q=l.angle*Math.PI/180,point=t=>[l.x+Math.sin(q)*t,l.z+Math.cos(q)*t];
   route('首层门厅往返 '+l.body,[point(1.5),point(0),[...point(-4.3),.174]]);
  }
  route('乒乓球场西口沿乘云楼北墙往返',[[89.18,58.7],[89.18,59],[134.5,59,.15]]);
  route('一号楼前至球场中间通道往返',[[113.25,45],[113.25,50,.083],[113.25,53.7,.055],[113.25,57,.112],[113.25,59.5,.112]]);
  route('乒乓球场沿街人行道往返',[[90,53.7],[136,53.7,.055]]);
  route('两组球台内侧通道往返',[[91.9,54.99],[134.5,54.99,.15]]);
  route('一号楼西翼南立面往返',[[73,37.4],[83.7,37.4],[84.8,37.4]]);
  route('一号楼西翼北侧转角往返',[[83.6,24.3],[83.6,28.8],[88,28.8]]);
  route('二号楼东翼庭院至接头往返',[[122,-5],[122,-9.9],[123.9,-9.9]]);
  route('二号楼东翼北侧转角往返',[[121,-17],[121,-13.8],[126,-13.8]]);
  route('餐英厅靠桌侧至转台往返',[[40,-74.91],[45.3,-74.91,2.7]]);
  for(const Z of [131.8,179.4])for(const X of [43,65])route('天桥梯梁下净空 '+X+' / '+Z,[[X,Z-3],[X,Z+3,.015]]);
  assert.equal(result.length,25);
  return result;
}

export function accessCheck(routes){
  const cells=new Map(), step=2,half=.14, box=new T.Box3(), tri=new T.Triangle();
  const key=(u,v)=>u*1024+v;
  let samples=0;
  for(const {points} of routes)for(const [x,z] of points){
    const u=Math.floor(x/step),v=Math.floor(z/step);
    cells.set(key(u,v),{u,v,faces:[]});samples++;
  }
  function add(part,{xyz,index,bounds},matrix,node,id,i){
    box.copy(bounds).applyMatrix4(matrix);
    if(box.min.y>13||box.max.y<-.1)return;
    const targets=[];
    for(let u=Math.floor((box.min.x-half)/step);u<=Math.floor((box.max.x+half)/step);u++){
      for(let v=Math.floor((box.min.z-half)/step);v<=Math.floor((box.max.z+half)/step);v++){
        const cell=cells.get(key(u,v));if(cell)targets.push(cell);
      }
    }
    if(!targets.length)return;
    const vertices=[];
    for(let j=0;j<xyz.length;j+=3)vertices.push(new T.Vector3().fromArray(xyz,j).applyMatrix4(matrix));
    const label=part+'/'+(node.name??id)+'/'+i;
    for(let j=0;j<index.length;j+=3){
      const a=vertices[index[j]],b=vertices[index[j+1]],c=vertices[index[j+2]];
      const x0=Math.min(a.x,b.x,c.x)-half,x1=Math.max(a.x,b.x,c.x)+half;
      const z0=Math.min(a.z,b.z,c.z)-half,z1=Math.max(a.z,b.z,c.z)+half;
      const y0=Math.min(a.y,b.y,c.y),y1=Math.max(a.y,b.y,c.y);
      const face={a,b,c,x0,x1,y0,y1,z0,z1,label};
      for(const cell of targets){
        if(cell.u*step<=x1&&(cell.u+1)*step>=x0&&cell.v*step<=z1&&(cell.v+1)*step>=z0)cell.faces.push(face);
      }
    }
  }
  function finish(){
    const ray=new T.Ray(new T.Vector3(),new T.Vector3(0,-1,0)),hit=new T.Vector3();
    const issues=new Map();
    for(const {name,points} of routes)for(const [x,z,y] of points){
      ray.origin.set(x,y+.23,z);box.min.set(x-half,y+.225,z-half);box.max.set(x+half,y+1.78,z+half);
      let top=-Infinity;
      for(const f of cells.get(key(Math.floor(x/step),Math.floor(z/step))).faces){
        if(f.x0>x||f.x1<x||f.z0>z||f.z1<z||f.y1<y-.60||f.y0>y+1.781)continue;
        if(f.y0<=y+.23&&f.y1>=top&&ray.intersectTriangle(f.a,f.b,f.c,false,hit))top=Math.max(top,hit.y);
        if(f.y1>y+.225&&f.y0<y+1.78&&box.intersectsTriangle(tri.set(f.a,f.b,f.c)))issues.set(name+' obstruction '+f.label,[x,z,y]);
      }
      if(Math.abs(top-y)>.018)issues.set(name+' floor',[x,z,y,top]);
    }
    assert.equal(issues.size,0,JSON.stringify([...issues].slice(0,6)));
    return {routes:routes.length,samples,issues:issues.size};
  }
  return {add,finish};
}
