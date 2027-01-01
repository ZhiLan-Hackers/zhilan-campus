const campusLaneEnd=56.3;
const campusNorth=campusPlan.north;
const campusBeds=campusPlan.beds;
const tableTennis=campusPlan.tableTennis;
// The east verge used to run across the drive mouths and the dormitory
// vestibules. Allow for foliage beyond the core of the planted hedge.
function vergeGap(X,Z){
 const radius=2.3;
 for(const [x,z,u,v,w] of campusPlan.roads){
  const t=clamp(((X-x)*(u-x)+(Z-z)*(v-z))/((u-x)**2+(v-z)**2),0,1);
  if(Math.hypot(X-x-t*(u-x),Z-z-t*(v-z))<w/2+radius)return true;
 }
 return campusPlan.lobbies.some(l=>{
  const a=l.angle*PI/180,c=Math.cos(a),s=Math.sin(a);
  const along=(X-l.x)*s+(Z-l.z)*c, across=(X-l.x)*c-(Z-l.z)*s;
  return along>=-radius&&along<6&&Math.abs(across)<radius+l.clear/2;
 });
}
function campusTrees(){
 const seed=rng;rng=871295;
 for(const [i,[X,Z]] of campusBeds.entries()){
  tree(X,Z,6.8+rand()*1.62);
  for(let k=0;k<16;k++){
   const a=k*PI/8;
   put(treeGeo,hues[(i+k)%5],X+1.51*Math.cos(a),first.y+.62+rand()*.12,Z+.64*Math.sin(a),1.07,.56+rand()*.24,.89,a,.07);
  }
  put(planeGeo,contact,X,first.y+.008,Z,8.3,5.3,1,0,-PI/2);
 }
 rng=seed;
}
function campusVerge(){
 const seed=rng;rng=9399;
 for(const [X,Z,h] of campusPlan.trees){
  const H=campusHeight(X,Z)??first.garden.y;
  tree(X,Z,h*(.95+.1*rand()),H,true);
  put(planeGeo,contact,X,H+.009,Z,h*.94,h*.91,1,0,-PI/2);
  put(planeGeo,contact,X,H+.012,Z,1.45,1.45,1,0,-PI/2);
 }
 for(const [X,Z,W,D] of [[-131,62,60,7],[0,119,56,8],[-55,68,47,21],[55,68,47,21],[104,75,43,5],[104,102,43,6]]){
  put(planeGeo,contact,X,groundHeight(X,Z)+.012,Z,W,D,1,0,-PI/2);
 }
 rng=seed;
}
// Bucket only nearby walls and plants for each movement or landing query.
const campusCells=new Map();
function campusCell(x,z){return (Math.floor(x/12)+24)*64+Math.floor(z/12)+24}
function campusBound(a,b,c,d,hit){
 for(let i=Math.floor(a/12);i<=Math.floor(b/12);i++)for(let j=Math.floor(c/12);j<=Math.floor(d/12);j++){
  const n=campusCell(i*12,j*12);
  if(!campusCells.has(n))campusCells.set(n,[]);
  campusCells.get(n).push(hit);
 }
}
const campusLobbies=new Map(campusPlan.lobbies.map(l=>{
 const c=Math.cos(l.angle*PI/180),s=Math.sin(l.angle*PI/180);
 // Positive v is outside the entrance. Keep the walls, jambs and locked rear
 // doors solid, and open just the short vestibule cut in the original shell.
 return [l.block,(X,Z,feet=false)=>{
  const u=Math.abs((X-l.x)*c-(Z-l.z)*s),v=(X-l.x)*s+(Z-l.z)*c;
  if(feet)return v>=-l.depth&&v<=l.extra+.77&&u<=(v<-.68?l.room:l.throat)/2?l.floor+(v<-.8?.014:0):null;
  const span=v<-.86?l.room:v<l.extra-.36?l.throat:l.clear;
  return v>=-l.depth+.28&&v<=l.extra+.8&&u<span/2-.195;
 }];
}));
for(const [id,[x,z,w,d,a,top=Infinity,base=-Infinity]] of campusPlan.blocks.entries()){
 const lobby=campusLobbies.get(id);
 const c=Math.cos(a*PI/180),s=Math.sin(a*PI/180),W=Math.abs(w*c)+Math.abs(d*s),D=Math.abs(w*s)+Math.abs(d*c);
 campusBound(x-W,x+W,z-D,z+D,(X,Z,H)=>H<top&&H+1.78>base&&Math.abs((X-x)*c-(Z-z)*s)<w&&Math.abs((X-x)*s+(Z-z)*c)<d&&!lobby?.(X,Z));
}
for(const {roof} of campusPlan.residenceLinks){
 const xs=roof.map(p=>p[0]),zs=roof.map(p=>p[1]),pad=.263; // sill + pedestrian
 campusBound(Math.min(...xs)-pad,Math.max(...xs)+pad,Math.min(...zs)-pad,Math.max(...zs)+pad,
  (X,Z)=>entryContains(roof,X,Z,pad));
}
for(const [x,z,r] of campusPlan.circles)campusBound(x-r,x+r,z-r,z+r,(X,Z)=>(X-x)**2+(Z-z)**2<r*r);
// Look up the real rotated treads and platforms before the pavement below.
const campusSurfaces=campusPlan.surfaces.map(([x,z,w,d,angle,h])=>{
 const c=Math.cos(angle*PI/180),s=Math.sin(angle*PI/180);
 return (X,Z)=>Math.abs((X-x)*c-(Z-z)*s)<=w+.00051&&Math.abs((X-x)*s+(Z-z)*c)<=d+.00051?h:-Infinity;
});
function entryContains(points,X,Z,pad){
 let inside=false;
 for(let i=0,j=points.length-1;i<points.length;j=i++){
  const [a,b]=points[j],[c,d]=points[i];
  if((b>Z)!==(d>Z)&&X<a+(c-a)*(Z-b)/(d-b))inside=!inside;
  const t=clamp(((X-a)*(c-a)+(Z-b)*(d-b))/((c-a)**2+(d-b)**2),0,1);
  if((X-a-t*(c-a))**2+(Z-b-t*(d-b))**2<pad*pad)return pad>0;
 }
 return inside;
}
function campusOutside(X,Z){return Math.abs(X)>first.moat.E-.001||Z<first.rear.line-10.7||Z>=campusLaneEnd}
function campusBridgeHeight(X,Z){
 const u=Math.abs(X-107);
 if(u<=4.7&&Math.abs(Z-14)<1.17){
  const k=u/.29375,i=Math.floor(k);
  return 1.283-.004375*(i*i+(2*i+1)*(k-i));
 }
 return null;
}
const overpass=campusPlan.overpass,dining=campusPlan.dining;
const overpassAxis=Z=>Math.min(...overpass.z.map(z=>Math.abs(Z-z)));
function overpassTop(X,Z){
 const u=Math.abs(X-overpass.x),dist=overpassAxis(Z);
 const {z:[north,south],halfSpan,halfDeckEnd,halfStair,bend,landingEnd,stairEnd,end,deck,lowerLanding,midLanding,steps,tread,rise}=overpass;
 if(u<=halfSpan&&Z>=north-halfDeckEnd&&Z<=south+halfDeckEnd)return deck;
 if(dist>halfStair||u> end||u<=halfSpan)return null;
 if(u<bend)return deck-(Math.floor((u-halfSpan)/tread)+1)*rise-.004;
 if(u<landingEnd)return midLanding;
 // The outermost tread is flush with the lower landing (i5406_35).
 if(u<stairEnd)return lowerLanding+Math.min(steps-1,Math.floor((stairEnd-u)/tread))*rise;
 return lowerLanding;
}
function diningTop(X,N,H){
 const {bounds:[west,east,north,south],cutout:[lip,,holeN,holeS],start,tread,count,width,lowerZ,upperZ,turnEnd,floor,turn,upper,rise}=dining;
 if(X<west||X>east||N<north||N>south)return null;
 const end=start+tread*count, inRun=center=>Math.abs(N-center)<=width/2;
 if(X>=end&&X<=turnEnd&&N>=holeN&&N<=holeS&&H>=turn-.35&&H<upper-.34)return turn;
 if(X>=start&&X<end){
  const i=clamp(Math.floor((X-start)/tread),0,count-1);
  if(inRun(upperZ)){
   const h=upper-i*rise;if(H>=h-.335)return h;
  }
  if(inRun(lowerZ))return floor+(i+1)*rise;
 }
 if(H>=upper-.335&&(X<lip||X>turnEnd||N<holeN||N>holeS))return upper;
 return floor;
}
const gymLink=campusPlan.gym;
const {gym:gymStand,field:westStand}=campusPlan.stands;
function standHeight(X,Z,g){
 const {x,z,tread,count,floor,top,width}=g;
 if(Math.abs(X-x)<=width/2&&Z>=z&&Z<z+tread*count){
  return floor+(1+Math.floor((Z-z)/tread))*(top-floor)/count;
 }
 if(g===gymStand&&Math.abs(X-x)<.6&&Z>=109.6&&Z<g.endZ)
  return top+.171*Math.floor((Z-109.6)/.4);
 if(g===westStand&&Z>=-92.50&&Z<=-91.68&&X<=-161.34&&X>=g.endX)
  return top+.19*Math.floor((-161.34-X)/.42);
 return null;
}
function gymHeight(X,Z){
 const gallery=standHeight(X,Z,gymStand);if(gallery!==null)return gallery;
 const {door,turn,stairZ,returnZ,flightStart,rise,tread,count,floor}=gymLink;
 const span=tread*count,aisleEnd=turn+.93;
 if(Z>=61.77&&Z<62.63&&Math.abs(X-door)<1.06)return floor;
 if(Z>=62.22&&Z<stairZ-.98&&X>door-1.07&&X<aisleEnd)return floor;
 if(Z>=stairZ-.98&&Z<returnZ&&X>door-1.07&&X<=aisleEnd){
  const k=clamp(Math.floor((X-flightStart)/tread)+1,0,count);
  return floor+k*rise;
 }
 if(Math.abs(X-turn)<.94&&Z>=returnZ&&Z<returnZ+span)
  return floor+(count+1+Math.floor((Z-returnZ)/tread))*rise;
 if(Z>=returnZ+span&&Z<gymLink.courtStart&&Math.abs(X-turn)<.97)return floor+2*count*rise;
 if(Z>=gymLink.courtStart&&Z<=109.385&&(Z>=72.78||Math.abs(X-turn)<.97)&&X>=-141.19&&X<=-120.81)return 6.005;
 return null;
}
function campusHeight(X,Z,reference){
 if(!campusOutside(X,Z))return null;
 const A=Math.abs(X),Y=first.y,N=Z+campusNorth;
 const H=(reference??Y)-Y,bridge=overpassTop(X,Z);
 // The public road remains a separate surface beneath the bridge and its stairs.
 const crossing=campusBridgeHeight(X,Z)??(bridge!==null&&(H>=bridge-.335)?bridge:null);
 if(crossing!==null)return Y+crossing;
 for(const lobby of campusLobbies.values()){
  const floor=lobby(X,Z,true);if(floor!==null)return Y+floor;
 }
 let patch=-Infinity;
 for(const level of campusSurfaces)patch=Math.max(patch,level(X,Z));
 if(patch!==-Infinity)return Y+patch;
 if(Z>=108.56&&Z<=126.8&&A>=34.56&&A<=34.89)return Y+.131;
 if(Z>=88.4&&Z<108.56&&A>=34.56&&A<=35.03)return Y+.036;
 if(Z>=108.56&&Z<=126.8&&A<34.56)return Y+.107;
 if(Z>=126.8&&Z<136.695&&A<=32.5)return Y+.094;
 if(Z>=campusLaneEnd&&Z<88.4&&A<first.moat.P||Z>=88.4&&Z<=108.56&&A<=34.56)return Y;
 const {z:courtZ,width,ranges,sideRim,endRim}=tableTennis;
 if(Math.abs(Z-courtZ)<=width/2&&ranges.some(([a,b])=>a<=X&&X<=b))
  return Y+tableTennis.height;
 if(Math.abs(Z-courtZ)<=width/2+sideRim&&ranges.some(([a,b])=>a-endRim<=X&&X<=b+endRim))
  return Y+tableTennis.rimHeight;
 if(A>=53.758&&A<=77.45&&Z>=56.3&&Z<=86.25)return Y+.008;
 const hall=diningTop(X,N,H);if(hall!==null)return Y+hall;
 if(X>=5.97&&X<=46.54&&N>=-71.18&&N<=-44.82)return Y+dining.floor;
 const west=standHeight(X,Z,westStand);if(west!==null)return Y+west;
 const gym=gymHeight(X,Z);if(gym!==null)return Y+gym;
 if(X>=-161.7&&X<=-100.3&&Z>=62.22&&Z<=118.35)return Y+.20;
 if(X>=-160&&X<=-69&&Z>=-125&&Z<=42){
  const radius=Math.hypot(X+114.5,Math.max(0,Math.abs(Z+41.5)-38));
  return Y+(radius<=37.45?.136:radius<=45.45?.114:.092);
 }
 if(X>=84.3&&X<124.5&&Z>=75.26&&Z<=102)return Y+.13;
 if(X>91&&X<135.5&&Z>102&&Z<103.9||Z>75&&Z<102&&X>124.5&&X<126.39)return Y+.18;
 if(X>=125.9&&X<=127.79&&Z>=-102.9&&Z<=-63.7)return Y+.16;
 for(const [a,b] of [[83,.88],[95,-94]]){
  const dz=Z-b;
  if(Math.abs(X-a)<2.55&&Math.abs(dz)<=2.535)return Y+.675;
  if(Math.abs(X-a)<1.13&&dz>2.535&&dz<3.575)return Y+(dz<2.88?.675:dz<3.225?.485:.295);
 }
 let top=-.009;
 for(const [a,b,c,d,h] of campusPlan.grades)if(X>=a&&X<=b&&Z>=c&&Z<=d)top=Math.max(top,h);
 return Y+top;
}
function campusWalkable(X,Z,landing=false,reference,from=null){
 if(!campusOutside(X,Z))return true;
 if(X< -196.7||X>144||Z< -154.2||Z>184.2)return false;
 const surface=campusHeight(X,Z,reference),H=surface-first.y;
 // A legal short walk into a vestibule is not a flight path through its roof.
 if(landing&&reference>first.y+2.4){
  for(const lobby of campusLobbies.values())if(lobby(X,Z))return false;
 }
 if(campusCells.get(campusCell(X,Z))?.some(test=>test(X,Z,H)))return false;
 if(campusBeds.some(([a,b])=>Math.abs(X-a)<2.48&&Math.abs(Z-b)<1.49))return false;
 const A=Math.abs(X);
 if(A>36.6&&A<75.3&&Z>60.35&&Z<77.5){
  const {shell,porch}=campusPlan.entries[X<0?0:1];
  if(entryContains(shell,X,Z,.171)&&!entryContains(porch,X,Z,-.171))return false;
 }
 if(Z>=110.6&&Z<=121.5&&A>=13.05&&A<=27.39||Math.hypot(X+8.89,Z-118.7)<3.04)return false;
 if(Math.abs(Z-120.44)<=.31&&X>=-13.6&&X<=13.4&&(X<-3.01||X>3.14))return false;
 if(Z>=116.9&&Z<=120.7&&Math.abs(Math.abs(X-.067)-3.296)<.32)return false;
 // The hall has a real, opened west doorway, a serving counter and a rear stair.
 const N=Z+campusNorth;
 if(X>10.71&&X<46.74&&N>-71.19&&N<-44.81){
  const {cutout:[lip,back,holeN,holeS],start,tread,count,width,lowerZ,upperZ,floor,turn,upper}=dining;
  const end=start+tread*count, stepMargin=.17;
  const inRun=center=>Math.abs(N-center)<width/2-stepMargin;
  const stairs=(X>=start&&X<end&&(inRun(lowerZ)&&H<turn+.12||inRun(upperZ)&&H>=turn+.10));
  const landing=X>=end&&X<back-.17&&N>holeN+.16&&N<holeS-.16&&Math.abs(H-turn)<.011;
  const approach=X>start-.59&&X<start&&inRun(lowerZ);
  const upperFloor=H>=upper-.1&&X>11.34&&X<46.10&&N> -70.56&&N< -45.44&&
    (X<lip-.18||N<holeN-.22||N>holeS+.22||X>back+.22||X<=lip&&inRun(upperZ));
  if(!stairs&&!landing&&!upperFloor){
   if(H>floor+.01||N< -70.56||N> -49.65||X>46.10||X>40.4&&N> -51.96&&!approach)return false;
   if(X<12.08&&Math.abs(N+57.77)>.718)return false;
  }
 }
 if(X>9.69&&X<10.74&&N> -54.8&&N< -46.25)return false;
 if(X> -162.1&&X< -99.9&&Z>61.82&&Z<118.8){
  if(gymHeight(X,Z)===null)return false;
  if(Z>=109.385&&Math.abs(X-gymStand.x)>.394)return false;
  const {door,turn,stairZ,returnZ,flightStart,tread,count}=gymLink;
  if(Z<63.5&&Math.abs(X-door)>.747)return false;
  if(Z>=63.5&&Z<returnZ&&X<door-.94)return false;
  if(X>flightStart-.18&&X<flightStart+tread*count+.18&&Z<returnZ&&Math.abs(Z-stairZ)>.692)return false;
  if(Z>=returnZ&&Z<=73.15&&Math.abs(X-turn)>.714)return false;
  if(Math.abs(X+131)<1.04&&Math.abs(Math.abs(Z-91)-16.04)<1.04)return false;
 }
 if(X> -58.2&&X< -12.8&&Math.abs(N+51.43)<.21&&[-52.42,-41.14,-29.86,-18.58].some(a=>Math.abs(X-a)<5.12))return false;
 if(Math.hypot(X-94,Z-1.2)<1.64||Math.abs(X-72)<2.36&&Math.abs(Z-1.78)<1.12)return false;
 for(const [a,b] of [[83,.88],[95,-94]]){
  const dx=Math.abs(X-a),dz=Z-b;
  if(dx<2.73&&Math.abs(dz)<2.71&&(dx>2.35||dz< -2.34||dz>2.34&&dx>1.02))return false;
  if(Math.abs(dz)<2.1&&dx<2.1&&(dx>1.63||dz< -1.62))return false;
 }
 // Keep both parapets solid. A dry crossing exists only on the bridge itself.
 if(Math.abs(X-107)<3.62&&Math.abs(Z-14)<10.03&&Math.abs(Z-14)>=1.02)return false;
 if(Math.abs(X-107)<=4.92&&Math.abs(Z-14)>1.02&&Math.abs(Z-14)<1.65)return false;
 const {x:bridgeX,z:[north,south],halfSpan,halfDeckEnd,halfStair,bend,end,deck,medianZ,medianHalf}=overpass;
 const dist=overpassAxis(Z),span=Math.abs(X-bridgeX),bridge=overpassTop(X,Z);
 const onBridge=bridge!==null&&Math.abs(H-bridge)<.001;
 if(Math.abs(Z-medianZ)<medianHalf+.165&&!(onBridge&&H>=deck-.01))return false;
 if(X> -55.14&&X< -40.86&&Z>132.9&&Z<133.381)return false;
 if(Math.abs(Z-133.64)<.453&&[-53.115,-49.705,-46.295,-42.885].some(u=>Math.abs(X-u)<1.5))return false;
 if(Z>=north-halfDeckEnd-.19&&Z<=south+halfDeckEnd+.19&&span<end+.19){
  if(onBridge){
   if(span>1.83&&dist>=halfStair-.31&&(span>halfSpan||dist>halfDeckEnd-.23||north<Z&&Z<south))return false;
   if(span<=halfSpan&&(Z<north-halfDeckEnd+.23||Z>south+halfDeckEnd-.23))return false;
  }else if(dist<halfStair+.16){
   // i5408 is a sloping slab. Test the lowest point over the pedestrian's
   // footprint, including between canopy posts. The high half stays open.
   const {landingEnd,stairEnd,lowerBeamCenter,beamThickness,rise,tread}=overpass;
   if(span>landingEnd-.17&&span<stairEnd+.17){
    const slope=rise/tread;
    const underside=lowerBeamCenter+((landingEnd+stairEnd)/2-span-.17)*slope-beamThickness*Math.hypot(1,slope)/2;
    if(underside<H+1.78)return false;
   }
   // The four stair landings and bridge heads each have supports at street level.
   if(Math.hypot(span-1.45,dist)<.827||Math.hypot(span-(bend+overpass.landingEnd)/2,dist)<.73)return false;
  }
 }
 if(!landing&&Number.isFinite(reference)&&Math.abs(surface-reference)>.335&&from&&Math.hypot(X-from[0],Z-from[1])<.55)return false;
 return true;
}
