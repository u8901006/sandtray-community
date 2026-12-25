                                                                               
                                                           
                                                                                           
import {CM_PER_UNIT,clampToTray,type RoomTrays,type TrayConfig,type TrayId} from '../../../packages/protocol/src/index';
import {trayOffsets} from './tray-layout';
import {otherTray} from './telescope';

                                                     
export const WALK_EYE=1;
                            
export const WALL_GAP=.35;
                                             
export const WALK_SPEED=1.7,TURN_SPEED=1.3;
export const WALK_FOV=62,WALK_NEAR=.03;
export const PITCH_LIMIT=1.2;
                                             
export const RIDE_EYE_SHARE=.9,MIN_EYE=.14;
                                  
export const TUNNEL_HALF_WIDTH=.6;
                      
export const STEP_LENGTH=.55;

                                     
export type Walk={tray:TrayId;objectId:string|null;tick:number};
export type WalkSpot={x:number;z:number;yaw:number};
export type WalkKey='forward'|'back'|'left'|'right'|'turnLeft'|'turnRight';

const KEYS:Record<string,WalkKey>={w:'forward',s:'back',a:'left',d:'right',arrowup:'forward',arrowdown:'back',arrowleft:'turnLeft',arrowright:'turnRight'};
export const walkKey=(key:string):WalkKey|undefined=>KEYS[key.toLowerCase()];

                                           
export function clampWalk(tray:TrayConfig,x:number,z:number):[number,number]{
 const inset=2*WALL_GAP*CM_PER_UNIT;
 return clampToTray({...tray,w:tray.w-inset,h:tray.h-inset} as TrayConfig,x,z);
}
                              
export function entrySpot(tray:TrayConfig):WalkSpot{
 const [x,z]=clampWalk(tray,0,tray.h/CM_PER_UNIT/2*.72);return {x,z,yaw:0};
}
                                     
export function walkStep(spot:WalkSpot,keys:ReadonlySet<WalkKey>,dt:number,tray:TrayConfig):WalkSpot{
 const on=(k:WalkKey)=>Number(keys.has(k)),time=Math.min(Math.max(0,dt),.1);
 const yaw=wrapAngle(spot.yaw+(on('turnLeft')-on('turnRight'))*TURN_SPEED*time);
 const f=on('forward')-on('back'),s=on('right')-on('left');if(!f&&!s)return {...spot,yaw};
 const k=WALK_SPEED*time/Math.hypot(f,s);
 const [x,z]=clampWalk(tray,spot.x+(-Math.sin(yaw)*f+Math.cos(yaw)*s)*k,spot.z+(-Math.cos(yaw)*f-Math.sin(yaw)*s)*k);
 return {x,z,yaw};
}
export const isMoving=(keys:ReadonlySet<WalkKey>)=>keys.size>0;
export function wrapAngle(a:number){const t=Math.PI*2,r=((a+Math.PI)%t+t)%t-Math.PI;return r;}
                                 
export function glideStep(spot:WalkSpot,to:{x:number;z:number},dt:number):WalkSpot&{done:boolean}{
 const dx=to.x-spot.x,dz=to.z-spot.z,left=Math.hypot(dx,dz),go=WALK_SPEED*1.4*Math.min(Math.max(0,dt),.1);
 return left<=go||left<1e-6?{x:to.x,z:to.z,yaw:spot.yaw,done:true}:{x:spot.x+dx/left*go,z:spot.z+dz/left*go,yaw:spot.yaw,done:false};
}
                                  
export const walkEyeY=(ground:number,waterY?:number)=>Math.max(ground,waterY??-Infinity)+WALK_EYE;
                                                               
export function rideEyeY(y:number,height:number|undefined,scale:number,ground:number){
 const eye=height===undefined?y+WALK_EYE:y+height*scale*RIDE_EYE_SHARE;return Math.max(eye,ground+MIN_EYE);
}
                                                   
export const restPitch=(eyeAboveGround:number)=>-Math.min(.45,Math.max(.06,Math.atan2(eyeAboveGround,7)));
                                                          
export function facingYaw([x,y,z,w]:readonly number[]):number|null{
 const fx=2*(x*z+w*y),fz=1-2*(x*x+y*y);return Math.hypot(fx,fz)<1e-3?null:Math.atan2(-fx,-fz);
}
                            
export function stepOffSpot(tray:TrayConfig,x:number,z:number,yaw:number):WalkSpot{
 const [cx,cz]=clampWalk(tray,x-Math.sin(yaw)*.7,z-Math.cos(yaw)*.7);return {x:cx,z:cz,yaw};
}
                                                               
export function throughTunnel(trays:RoomTrays,from:TrayId,spot:WalkSpot,keys:ReadonlySet<WalkKey>):WalkSpot|null{
 const f=Number(keys.has('forward'))-Number(keys.has('back')),s=Number(keys.has('right'))-Number(keys.has('left')),out=from==='dry'?1:-1;
 const heading=-Math.sin(spot.yaw)*f+Math.cos(spot.yaw)*s;if(heading*out<=.3||Math.abs(spot.z)>TUNNEL_HALF_WIDTH)return null;
 const edge=clampWalk(trays[from],out*1e3,0)[0];if(Math.abs(spot.x-edge)>.12)return null;
 const [x]=clampWalk(trays[otherTray(from)],-out*1e3,0);return {x,z:0,yaw:spot.yaw};
}
export const worldX=(trays:RoomTrays,tray:TrayId,x:number)=>trayOffsets(trays)[tray]+x;

                                                        
export const canRide=(id:string|undefined,items:readonly {id:string}[],covered:ReadonlySet<string>)=>!!id&&items.some(i=>i.id===id)&&!covered.has(id);

                                                             
export const WALK_SKY={
 day:{zenith:'#7fb4dc',horizon:'#e6f1f1',haze:'#dfe0d2',cloud:.55,stars:0,disc:'#fff6dc',direction:[5,6,-7]},
 golden:{zenith:'#8a86b8',horizon:'#ffc48f',haze:'#e6b78d',cloud:.5,stars:0,disc:'#ffe2a8',direction:[8,2,-7]},
 night:{zenith:'#0f1830',horizon:'#3b4d78',haze:'#26314c',cloud:.18,stars:1,disc:'#eef3ff',direction:[-5,5.5,-8]},
} as const;
