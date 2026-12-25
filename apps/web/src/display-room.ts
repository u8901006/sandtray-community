import layout from './display-room-layout.json';
import {categoryGroup,SHELF_GROUPS,OTHER_GROUP} from './shelf-groups';
import {clampToTray,trayHalfUnits,type TrayConfig} from '../../../packages/protocol/src/index';
                                                                                      
                                                             
type Vec3=[number,number,number];
export type RoomBay={centre:Vec3;yaw:number;width:number;height:number;slots:Vec3[]};
                                                                                                                                   
export const ROOM=layout as unknown as {cols:number;rows:number;niche:Vec3;rail:number;lightScale:number;bays:RoomBay[]};
export const BAY_SLOTS=ROOM.cols*ROOM.rows,PAGE=BAY_SLOTS*ROOM.bays.length;
                                                                             
export const CARRY_MAX=20;
export const carryLimit=(placed:number)=>Math.max(0,Math.min(CARRY_MAX,100-placed));

                                                                                                                              
                                                                                                                    
export function slotsFor(n:number):number[]{
 const count=Math.min(Math.max(0,n),PAGE),{cols,rows,bays}=ROOM,middle=Math.floor(bays.length/2),use=count<=BAY_SLOTS?[middle]:bays.map((_,i)=>i);
 const need=Math.ceil(count/(use.length*cols)),first=need>=rows-1?0:1,slots:number[]=[];
 for(let row=first;row<first+need;row++)for(const bay of use)for(let col=0;col<cols;col++)slots.push(bay*BAY_SLOTS+row*cols+col);
 return slots.slice(0,count);
}
                                                                                     
export const baysUsed=(slots:readonly number[])=>[...new Set(slots.map(s=>Math.floor(s/BAY_SLOTS)))].sort((a,b)=>a-b);
export const pageCount=(n:number)=>Math.max(1,Math.ceil(n/PAGE));

type Shown={id:string;category:string;status?:string};
                                                             
export function mixShelves<T extends Shown>(assets:readonly T[]):T[]{
 const order=[...SHELF_GROUPS,OTHER_GROUP].map(g=>g.id),rows=new Map<string,T[]>(order.map(id=>[id,[]]));
 const ready=(a:T)=>a.status==='ready'?0:1;
 for(const a of [...assets].sort((x,y)=>ready(x)-ready(y)))rows.get(categoryGroup(a.category).id)!.push(a);
 const out:T[]=[];for(let i=0;out.length<assets.length;i++)for(const id of order){const a=rows.get(id)![i];if(a)out.push(a);}
 return out;
}

                                                                    
export function toggleChosen(list:readonly string[],id:string,limit:number):{list:string[];full:boolean}{
 if(list.includes(id))return {list:list.filter(x=>x!==id),full:false};
 return list.length>=limit?{list:[...list],full:true}:{list:[...list,id],full:false};
}

                                                                                                                                           
export function spreadOnTray(n:number,config:TrayConfig,taken:readonly (readonly [number,number])[]):[number,number][]{
 if(n<=0)return [];const half=trayHalfUnits(config);
 for(const gap of [2,1.6,1.25,.95,.7,.5]){
  const spots:[number,number][]=[],nx=Math.floor((half.x-.6)/gap),nz=Math.floor((half.z-.6)/gap);
  for(let j=-nz;j<=nz;j++)for(let i=-nx;i<=nx;i++){const x=i*gap,z=j*gap,[cx,cz]=clampToTray(config,x,z);
   if(Math.hypot(cx-x,cz-z)>1e-6||taken.some(([a,b])=>Math.hypot(a-x,b-z)<gap*.8))continue;spots.push([x,z]);}
  if(spots.length>=n)return spots.sort((a,b)=>Math.hypot(...a)-Math.hypot(...b)).slice(0,n).sort((a,b)=>a[1]-b[1]||a[0]-b[0]);
 }
                                                                                                                 
 return Array.from({length:n},(_,i)=>{const r=.35+.12*i,a=i*2.4,[x,z]=clampToTray(config,Math.cos(a)*r,Math.sin(a)*r);return [x,z] as [number,number];});
}

                                                                                                                                  
export type Pace=1|2|3;
                                                                                                                                                               
export function createPacer(){
 let slow:number[]=[];
 return {frame(ms:number):Pace{if(ms<120){slow=[];return 1;}slow=[...slow.slice(-4),ms];return slow.length<5?1:slow.every(v=>v>300)?3:2;}};
}
export const ROOM_FOV=40;
export type RoomView={mode:'wide'|'bay';distance:number;eye:number};
                                                                                                                                   
                                                                                                                                   
                                                
export function roomView(width:number,height:number,top:number,bottom:number):RoomView{
 const w=Math.max(1,width),h=Math.max(1,height),t=Math.tan(ROOM_FOV*Math.PI/360),aspect=w/h,free=Math.max(.3,(h-top-bottom)/h);
 const mid=ROOM.bays[Math.floor(ROOM.bays.length/2)],side=ROOM.bays[ROOM.bays.length-1],tall=(mid.height+.12)/(2*t*free);
 const reach=side.centre[0]+side.width/2*Math.cos(side.yaw),near=side.centre[2]+side.width/2*Math.abs(Math.sin(side.yaw))-mid.centre[2];
 const sideTall=(side.height+.10)/(2*t*free)+near,wide=Math.max((reach+.10)/(t*aspect)+near,tall,sideTall);
 const px=(d:number)=>ROOM.niche[0]*h/(2*t*d);
 const one=Math.max((mid.width/2+.05)/(t*aspect),tall);
                                                                                                                                      
 const mode=px(wide)>=84||px(wide)>=px(one)*.75?'wide':'bay',distance=Math.min(mode==='wide'?wide:one,6.2);
                                                                               
 const eye=mid.centre[1]+(top-bottom)/2/h*2*t*distance;
 return {mode,distance,eye};
}
const mix=(a:number,b:number,t:number)=>a+(b-a)*t;
                                                                                                       
export function roomPose(view:RoomView,bay:number):{position:Vec3;yaw:number}{
 const at=(i:number)=>{const b=ROOM.bays[i];return {x:b.centre[0]+Math.sin(b.yaw)*view.distance,z:b.centre[2]+Math.cos(b.yaw)*view.distance,yaw:b.yaw};};
 const middle=Math.floor(ROOM.bays.length/2);if(view.mode==='wide'){const p=at(middle);return {position:[p.x,view.eye,p.z],yaw:p.yaw};}
 const u=Math.min(ROOM.bays.length-1,Math.max(0,bay)),i=Math.min(ROOM.bays.length-2,Math.floor(u)),a=at(i),b=at(i+1),t=u-i;
 return {position:[mix(a.x,b.x,t),view.eye,mix(a.z,b.z,t)],yaw:mix(a.yaw,b.yaw,t)};
}
                                                                                                    
export function nicheCorners(slot:number):Vec3[]{
 const bay=ROOM.bays[Math.floor(slot/BAY_SLOTS)],[x,y,z]=bay.slots[slot%BAY_SLOTS],[w,h,d]=ROOM.niche,out=d*.47,c=Math.cos(bay.yaw),s=Math.sin(bay.yaw);
 return ([[-w/2,h],[w/2,h],[w/2,-ROOM.rail],[-w/2,-ROOM.rail]] as const).map(([dx,dy])=>[x+c*dx+s*out,y+dy,z-s*dx+c*out] as Vec3);
}
                                                                             
export const NICHE_TURN=.42;
export type NicheSize={height:number;radius:number;width?:number;depth?:number};
                                                                                               
export function nicheScale(size:NicheSize):number{
 const [w,h,d]=ROOM.niche,x=size.width??size.radius*2,z=size.depth??size.radius*2,c=Math.cos(NICHE_TURN),s=Math.sin(NICHE_TURN);
 return Math.min(h*.80/size.height,w*.86/(x*c+z*s),d*.84/(x*s+z*c));
}

                                                                                                                                
export function createBudget(max:number,windowMs:number){
 const used:number[]=[];
 return {/** 0 when one more may start now (and it is counted), otherwise the milliseconds to wait. */
  take(now:number){while(used.length&&now-used[0]>=windowMs)used.shift();if(used.length<max){used.push(now);return 0;}return Math.max(1,used[0]+windowMs-now);}};
}
