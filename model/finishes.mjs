import {createCanvas} from '@napi-rs/canvas';
import * as T from 'three';

function campusSign(name){
 const service=name==='campus_service',route=name==='campus_stopMap';
 const canvas=createCanvas(service?1024:512,route?704:180);
 const ctx=canvas.getContext('2d'),w=canvas.width,h=canvas.height;
 function label(t,y,size,ink){
  ctx.font='600 '+size+'px "Microsoft YaHei",sans-serif';ctx.fillStyle=ink;
  ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(t,w/2,y,w*.94);
 }
 ctx.fillStyle=route?'#efefe7':'#1c506b';ctx.fillRect(0,0,w,h);
 if(route){
  label('柳叶大道',62,46,'#1f516a');
  ctx.fillStyle='#ccdecf';ctx.fillRect(35,127,442,222);
  ctx.fillStyle='#769697';ctx.fillRect(109,161,294,54);ctx.fillRect(183,297,146,52);
  label('主楼',188,35,'#ffffff');label('南门',323,35,'#ffffff');
  ctx.fillStyle='#a5b2b5';ctx.fillRect(20,377,472,97);
  label('柳叶大道',425,38,'#193e51');
  ctx.fillStyle='#b64431';ctx.beginPath();ctx.arc(83,357,17,0,2*Math.PI);ctx.fill();
  // Partial line listing from the published route announcement, not a live feed.
  label('51 路',537,59,'#1f516a');label('经投集团 · 本站 · 新世纪花园',605,31,'#425968');
  label('2025 年线路示意',660,27,'#425968');
 }else label(service?'学 生 服 务 中 心':'芷兰学校',h/2,service?101:80,'#f5f0da');
 return canvas.toBuffer('image/png');
}

// Preserve the lettering and glazing that were assigned at load time.
export function siteFinish(assembly,id,part,values){
  const {doc}=assembly;
  for(const mat of part.materials){
    const {name,pbrMetallicRoughness:pbr}=mat;
    if(['campus_service','campus_stopSign','campus_stopMap'].includes(name)){
      const image={mimeType:'image/png',bufferView:assembly.view(campusSign(name))};
      const source=(doc.images??=[]).push(image)-1;
      pbr.baseColorTexture={index:(doc.textures??=[]).push({source})-1};
      pbr.baseColorFactor=[1,1,1,1];
    }else if(name==='campus_window'||name==='campus_windowLight'){
      const dorm=id.startsWith('residence-')||['annex-1','annex-2'].includes(id);
      const light=name==='campus_windowLight';
      const colors=dorm?[0x54788a,0x94b4c3]:id==='gate'?[0x2f4f5e,0x53717a]:
        id==='library'?[0x568789,0x84aba8]:[0x9aa9b2,0xadbcc4];
      pbr.baseColorFactor=[...new T.Color(colors[Number(light)]).toArray(),dorm?(light?.74:.81):1];
      if(dorm)mat.alphaMode='BLEND';
    }
  }
  for(const mesh of part.meshes)for(const p of mesh.primitives){
    if(!part.materials[p.material].pbrMetallicRoughness.baseColorTexture)continue;
    const pos=values(p.attributes.POSITION),norm=values(p.attributes.NORMAL),uv=new Float32Array(pos.length*2/3);
    const {min,max}=part.accessors[p.attributes.POSITION];
    for(let i=0;i<pos.length/3;i++){
      const u=(pos[3*i]-min[0])/(max[0]-min[0]);
      uv[2*i]=norm[i*3+2]<0?1-u:u;
      uv[2*i+1]=1-(pos[3*i+1]-min[1])/(max[1]-min[1]);
    }
    p.attributes.TEXCOORD_0=assembly.attr(uv,'VEC2');
  }
}
