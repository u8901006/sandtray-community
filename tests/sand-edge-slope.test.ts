import {describe,it,expect} from 'vitest';
import {createTrayHeightmap,strokeTray} from '../packages/sand-engine/src/tray';
import {edgeCap,sandHeightsY,sandVerticesXZ,sandIndex,surfaceY,u8ToY,CM_PER_UNIT,WALL_RISE_CM,EDGE_CLEAR_CM,EDGE_SLOPE,RIM_TOP_Y} from '../apps/web/src/tray-model';
import type {TrayConfig} from '../packages/protocol/src/index';
                                                                                                                                              
                                                                                                                                                   
const CAP_CM=WALL_RISE_CM-EDGE_CLEAR_CM,cm=(y:number)=>y*CM_PER_UNIT;
const STD:TrayConfig={shape:'rect',w:72,h:57,depth:7};
function full(config:TrayConfig){const hm=createTrayHeightmap(config);for(let k=0;k<hm.data.length;k++)if(hm.mask[k])hm.data[k]=255;return hm;}
const SHAPES:[string,TrayConfig][]=[['rect 72x57',STD],['square 60x60',{shape:'square',w:60,h:60,depth:7}],['circle 60x60',{shape:'circle',w:60,h:60,depth:7}],['octagon 60x60',{shape:'octagon',w:60,h:60,depth:7}],
 ['rect 30x30 d5',{shape:'rect',w:30,h:30,depth:5}],['rect 120x120 d10',{shape:'rect',w:120,h:120,depth:10}]];
                                                                                         
function edges(hm:ReturnType<typeof createTrayHeightmap>){
 const idx=sandIndex(hm),count=new Map<string,number>();
 for(let t=0;t<idx.length;t+=3)for(let e=0;e<3;e++){const a=idx[t+e],b=idx[t+(e+1)%3],key=a<b?`${a}_${b}`:`${b}_${a}`;count.set(key,(count.get(key)??0)+1);}
 return [...count].map(([key,n])=>{const [a,b]=key.split('_').map(Number);return {a,b,n};});
}
const dune=(hm:ReturnType<typeof createTrayHeightmap>)=>{const pts:[number,number][]=[];for(let i=0;i<=30;i+=2)for(let j=40;j<=74;j+=2)pts.push([i,j]);for(let n=0;n<120;n++)strokeTray(hm,'mound',pts);};

describe('RIM-01: a dune slopes down to the wall (display only)',()=>{
 for(const [name,config] of SHAPES)it(`${name}: a fully piled tray stays under the wall at its open edges and outside the shape, and is never above the cap`,()=>{
  const hm=full(config),y=sandHeightsY(hm),cap=edgeCap(hm);let open=0,outside=0,worstOpen=0,worstOut=0;
  for(const {a,b,n} of edges(hm))if(n===1){open++;for(const v of [a,b]){worstOpen=Math.max(worstOpen,cm(y[v]));expect(cm(y[v]),`open edge vertex ${v}`).toBeLessThanOrEqual(CAP_CM+1e-4);expect(y[v],`rim ${v}`).toBeLessThan(RIM_TOP_Y);}}
  for(let k=0;k<y.length;k++){if(!hm.mask[k]){outside++;worstOut=Math.max(worstOut,cm(y[k]));expect(cm(y[k]),`outside cell ${k}`).toBeLessThanOrEqual(CAP_CM+1e-4);expect(y[k]).toBeLessThan(RIM_TOP_Y);}
   else expect(y[k],`cell ${k}`).toBeLessThanOrEqual(cap[k]+1e-6);}
  expect(open).toBeGreaterThan(50);
 });
 for(const [name,config] of SHAPES.slice(0,4))it(`${name}: no triangle edge is steeper than 45 degrees (edges touching a cell outside the shape are bounded separately)`,()=>{
  const hm=full(config),y=sandHeightsY(hm),xz=sandVerticesXZ(hm);let worstIn=0,worstOut=0,nIn=0,nOut=0,at='';
  for(const {a,b} of edges(hm)){const run=Math.hypot(xz[a*2]-xz[b*2],xz[a*2+1]-xz[b*2+1]);if(run<1e-9)continue;
   const slope=Math.abs(y[a]-y[b])/run;
   if(hm.mask[a]&&hm.mask[b]){nIn++;if(slope>worstIn){worstIn=slope;}expect(slope,`sand-sand edge ${a}-${b}`).toBeLessThanOrEqual(EDGE_SLOPE+1e-3);}
   else{nOut++;if(slope>worstOut){worstOut=slope;at=`${a}-${b} run ${(run*CM_PER_UNIT).toFixed(3)} cm`;}}}
  expect(nIn).toBeGreaterThan(1000);
                                                                                                                                     
                                                                                                                                                     
                                                                                                          
  if(config.shape==='rect'||config.shape==='square')expect(nOut).toBe(0);else expect(worstOut).toBeLessThan(.5);                                           
 });
 for(const [name,config] of SHAPES.filter(([n])=>n.startsWith('rect 30')||n.startsWith('rect 120')))it(`${name}: no sand-sand edge steeper than 45 degrees`,()=>{
  const hm=full(config),y=sandHeightsY(hm),xz=sandVerticesXZ(hm);let worst=0;
  for(const {a,b} of edges(hm)){const run=Math.hypot(xz[a*2]-xz[b*2],xz[a*2+1]-xz[b*2+1]);if(run<1e-9)continue;worst=Math.max(worst,Math.abs(y[a]-y[b])/run);}
  expect(worst).toBeLessThanOrEqual(EDGE_SLOPE+1e-3);
 });
 for(const [name,config] of SHAPES)it(`${name}: the middle of a fully piled tray still reaches about 9 cm`,()=>{
                                                                                                                                                    
  const top=cm(Math.max(...sandHeightsY(full(config))));expect(top).toBeGreaterThan(8.9);expect(top).toBeLessThanOrEqual(config.depth===7?9.0001:9.05);
 });

 it('the middle of a dune is not changed: the cap is out of reach there, the peak is 9 cm and the dune is symmetric',()=>{
  const hm=createTrayHeightmap(STD),cap=edgeCap(hm);for(let n=0;n<200;n++)strokeTray(hm,'mound',[[72,57]]);                                                                                               
  for(let j=40;j<=74;j++)for(let i=50;i<=94;i++)expect(cm(cap[j*144+i])).toBeGreaterThanOrEqual(9);
  const y=sandHeightsY(hm);expect(cm(y[57*144+72])).toBeGreaterThan(8.5);expect(cm(y[57*144+72])).toBeLessThanOrEqual(9.0001);                                                                                                                                                  
  for(let d=1;d<=15;d++)expect(Math.abs(y[57*144+72+d]-y[57*144+72-d])).toBeLessThan(1e-6);
 });
 it('digging against the wall is unaffected: hollow keeps its depth, nothing rises above the original surface',()=>{
  const hm=createTrayHeightmap(STD);for(let n=0;n<40;n++)strokeTray(hm,'dig',[[0,57]]);
  const y=sandHeightsY(hm);for(const k of [57*144,57*144+1,56*144,58*144])expect(Math.abs(y[k]-u8ToY(hm.data[k],7))*CM_PER_UNIT).toBeLessThan(.3);
  expect(Math.min(...[57*144,57*144+1,56*144,58*144].map(k=>y[k]))).toBeLessThan(-.5/CM_PER_UNIT);                         
  for(let k=0;k<y.length;k++)expect(y[k]).toBeLessThanOrEqual(1e-9);
 });
 it('a dune piled against the wall slopes up from the wall: at most 2.5 cm at the wall, over 8 cm 20 cells in, never falling on the way',()=>{
  const hm=createTrayHeightmap(STD);dune(hm);const y=sandHeightsY(hm),r=57*144;
  expect(hm.data[r]).toBe(255);expect(cm(y[r])).toBeLessThanOrEqual(CAP_CM+1e-4);expect(cm(y[r])).toBeGreaterThan(1);                                 
  expect(cm(y[r+20])).toBeGreaterThan(8);
  for(let i=1;i<=14;i++)expect(y[r+i],`cell ${i}`).toBeGreaterThanOrEqual(y[r+i-1]-1e-6);
 });
 it('object seating agrees with the drawn mesh on the slope, and behind the blue wall an object stands on the sand, not on the wall top',()=>{
  const hm=createTrayHeightmap(STD);dune(hm);const y=sandHeightsY(hm),z=((57+.5)/114-.5)*(57/7.2);
  for(const i of [2,6,10])expect(Math.abs(surfaceY(hm,((i+.5)/144-.5)*10,z)-y[57*144+i]),`cell ${i}`).toBeLessThan(1e-6);
  const behind=surfaceY(hm,-(72/7.2/2)+.01,z);expect(behind).toBeGreaterThan(0);expect(behind).toBeLessThanOrEqual(CAP_CM/CM_PER_UNIT+1e-6);
 });
 it('edgeCap is cached per heightmap and is 0 outside the shape',()=>{
  for(const [,config] of SHAPES.slice(0,4)){const hm=createTrayHeightmap(config),a=edgeCap(hm);expect(edgeCap(hm)).toBe(a);
   let out=0;for(let k=0;k<a.length;k++)if(!hm.mask[k]){out++;expect(a[k]).toBe(0);}else expect(a[k]).toBeGreaterThan(0);
   if(config.shape!=='rect'&&config.shape!=='square')expect(out).toBeGreaterThan(100);}
 });
});
