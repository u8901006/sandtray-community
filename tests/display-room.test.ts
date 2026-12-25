import {describe,expect,it} from 'vitest';
import {BAY_SLOTS,CARRY_MAX,PAGE,ROOM,ROOM_FOV,baysUsed,carryLimit,createBudget,createPacer,mixShelves,nicheCorners,nicheScale,pageCount,roomPose,roomView,slotsFor,spreadOnTray,toggleChosen} from '../apps/web/src/display-room';
import {devAssets} from '../packages/asset-catalog/src/index';
import {categoryGroup} from '../apps/web/src/shelf-groups';
import {STANDARD_TRAY_CONFIG,insideTray,type TrayConfig} from '../packages/protocol/src/index';
                                                
describe('display room layout',()=>{
 it('has three cabinets of twelve niches, each niche inside its own cabinet',()=>{
  expect(ROOM.bays).toHaveLength(3);expect(PAGE).toBe(36);
  for(const bay of ROOM.bays){expect(bay.slots).toHaveLength(BAY_SLOTS);
   for(const [x,y,z] of bay.slots){const dx=x-bay.centre[0],dz=z-bay.centre[2],along=dx*Math.cos(bay.yaw)-dz*Math.sin(bay.yaw),out=dx*Math.sin(bay.yaw)+dz*Math.cos(bay.yaw);
    expect(Math.abs(along)+ROOM.niche[0]/2).toBeLessThan(bay.width/2);expect(Math.abs(y+ROOM.niche[1]/2-bay.centre[1])+ROOM.niche[1]/2).toBeLessThanOrEqual(bay.height/2+.01);expect(out).toBeLessThan(0);expect(out).toBeGreaterThan(-ROOM.niche[2]);}}
 });
 it('gives every object of a page its own niche and keeps a short page together at eye level',()=>{
  for(let n=0;n<=PAGE;n++){const s=slotsFor(n);expect(s).toHaveLength(n);expect(new Set(s).size).toBe(n);expect(s.every(i=>i>=0&&i<PAGE)).toBe(true);}
  expect(slotsFor(99)).toHaveLength(PAGE);expect(baysUsed(slotsFor(3))).toEqual([1]);expect(baysUsed(slotsFor(12))).toEqual([1]);expect(baysUsed(slotsFor(13))).toEqual([0,1,2]);
  expect(slotsFor(3).map(s=>Math.floor(s%BAY_SLOTS/ROOM.cols))).toEqual([1,1,1]);
  expect([pageCount(0),pageCount(36),pageCount(37)]).toEqual([1,1,2]);
 });
 it('stands where the shelves fit between the bars, with niches large enough to tap',()=>{
  for(const [w,h,top,bottom] of [[1920,1080,130,120],[1440,900,130,120],[1024,768,130,120],[1366,768,130,120],[1280,720,130,120],[768,1024,130,120],[390,844,150,120],[375,667,150,120],[320,640,150,120]] as const){
   const view=roomView(w,h,top,bottom),t=Math.tan(ROOM_FOV*Math.PI/360);
   for(const bay of view.mode==='wide'?[0,1,2]:[1]){const pose=roomPose(view,view.mode==='wide'?1:bay);
    for(let s=0;s<BAY_SLOTS;s++){const pts=nicheCorners(bay*BAY_SLOTS+s).map(([x,y,z])=>{const dx=x-pose.position[0],dz=z-pose.position[2],right=dx*Math.cos(pose.yaw)-dz*Math.sin(pose.yaw),ahead=-(dx*Math.sin(pose.yaw)+dz*Math.cos(pose.yaw));return [w/2+right/ahead/t*h/2,h/2-(y-pose.position[1])/ahead/t*h/2];});
     const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]),label=`${w}x${h} bay ${bay} niche ${s}`;
     expect(Math.min(...xs),label).toBeGreaterThanOrEqual(0);expect(Math.max(...xs),label).toBeLessThanOrEqual(w);expect(Math.min(...ys),label).toBeGreaterThanOrEqual(top-1);expect(Math.max(...ys),label).toBeLessThanOrEqual(h-bottom+1);
     expect(Math.max(...xs)-Math.min(...xs),label).toBeGreaterThanOrEqual(44);expect(Math.max(...ys)-Math.min(...ys),label).toBeGreaterThanOrEqual(44);}}}
  for(const [w,h] of [[1440,900],[1366,768],[1280,720],[1280,600]])expect(roomView(w,h,130,120).mode).toBe('wide');expect(roomView(375,812,150,120).mode).toBe('bay');expect(roomView(768,1024,130,120).mode).toBe('bay');
 });
 it('walks smoothly from one cabinet to the next',()=>{
  const view=roomView(375,812,150,120),half=roomPose(view,.5),a=roomPose(view,0),b=roomPose(view,1);
  expect(half.position[0]).toBeCloseTo((a.position[0]+b.position[0])/2);expect(half.yaw).toBeCloseTo(a.yaw/2);expect(roomPose(view,-3)).toEqual(a);expect(roomPose(view,9)).toEqual(roomPose(view,2));
 });
 it('scales any model to stand inside its niche',()=>{
  for(const size of [{height:3,radius:.4},{height:.05,radius:1.6},{height:1,radius:1}]){const k=nicheScale(size);expect(size.height*k).toBeLessThan(ROOM.niche[1]);expect(size.radius*k*2).toBeLessThan(ROOM.niche[0]);}
  const block=nicheScale({height:1,radius:1,width:2,depth:2})*2;expect(block*(Math.cos(.42)+Math.sin(.42))).toBeLessThan(ROOM.niche[2]);
 });
});
describe('choosing',()=>{
 it('adds, takes back, and refuses past the limit without losing anything',()=>{
  expect(toggleChosen(['a'],'b',3)).toEqual({list:['a','b'],full:false});expect(toggleChosen(['a','b'],'a',2)).toEqual({list:['b'],full:false});
  expect(toggleChosen(['a','b'],'c',2)).toEqual({list:['a','b'],full:true});expect([carryLimit(0),carryLimit(90),carryLimit(100),carryLimit(140)]).toEqual([CARRY_MAX,10,0,0]);
 });
 it('mixes the shelves so the first cabinets hold many kinds, keeping every object once and approved ones first',()=>{
  const mixed=mixShelves(devAssets as readonly ((typeof devAssets)[number]&{status?:string})[]);
  expect(mixed).toHaveLength(devAssets.length);expect(new Set(mixed.map(a=>a.id)).size).toBe(devAssets.length);
  expect(new Set(mixed.slice(0,PAGE).map(a=>categoryGroup(a.category).id)).size).toBe(new Set(mixed.map(a=>categoryGroup(a.category).id)).size);for(const kind of new Set(mixed.map(a=>categoryGroup(a.category).id))){const ready=mixed.filter(a=>categoryGroup(a.category).id===kind).map(a=>a.status==='ready');expect(ready,kind).toEqual([...ready].sort((a,b)=>Number(b)-Number(a)));}
 });
});
describe('setting everything down at once',()=>{
 const trays:TrayConfig[]=[STANDARD_TRAY_CONFIG,{shape:'circle',w:60,h:60,d:7},{shape:'octagon',w:50,h:50,d:7},{shape:'square',w:30,h:30,d:5}] as TrayConfig[];
 it('puts every object inside the frame, apart from each other and from what already stands there',()=>{
  const taken:[number,number][]=[[0,0],[1.5,1]];
  for(const tray of trays)for(const n of [1,2,7,CARRY_MAX]){const spots=spreadOnTray(n,tray,taken);expect(spots).toHaveLength(n);
   for(const [x,z] of spots)expect(insideTray(tray,x,z),`${tray.shape} ${n}`).toBe(true);
   for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)expect(Math.hypot(spots[i][0]-spots[j][0],spots[i][1]-spots[j][1])).toBeGreaterThan(.2);}
  const spots=spreadOnTray(8,STANDARD_TRAY_CONFIG,taken);for(const [x,z] of spots)for(const [a,b] of taken)expect(Math.hypot(a-x,b-z)).toBeGreaterThan(1);
 });
 it('still finds room on a crowded tray',()=>{
  const crowd=Array.from({length:80},(_,i)=>[-4.5+(i%10),-3.5+Math.floor(i/10)] as [number,number]);const spots=spreadOnTray(20,STANDARD_TRAY_CONFIG,crowd);
  expect(spots).toHaveLength(20);expect(spots.every(([x,z])=>insideTray(STANDARD_TRAY_CONFIG,x,z))).toBe(true);expect(spreadOnTray(0,STANDARD_TRAY_CONFIG,[])).toEqual([]);
 });
});
describe('pacing',()=>{
 it('eases off only after five slow frames in a row, and lowers the resolution only when they are very slow',()=>{
  const p=createPacer();expect([16,400,16,130,130,130,130].map(p.frame)).toEqual([1,1,1,1,1,1,1]);expect(p.frame(130)).toBe(2);expect(p.frame(16)).toBe(1);
  const q=createPacer();expect([900,900,900,900,900].map(q.frame)).toEqual([1,1,1,1,3]);
 });
});
describe('download budget',()=>{
 it('never starts more than the allowance in any window, and says how long to wait',()=>{
  const b=createBudget(3,1000);expect([b.take(0),b.take(10),b.take(20)]).toEqual([0,0,0]);expect(b.take(500)).toBe(500);expect(b.take(999)).toBe(1);expect(b.take(1000)).toBe(0);expect(b.take(1005)).toBe(5);expect(b.take(1010)).toBe(0);
 });
});
