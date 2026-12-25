import {describe,expect,it} from 'vitest';
import {Euler,Quaternion,Vector3} from 'three';
import {insideTray,STANDARD_ROOM_TRAYS,STANDARD_TRAY_CONFIG,type TrayConfig} from '../packages/protocol/src/index';
import {canRide,clampWalk,entrySpot,facingYaw,glideStep,rideEyeY,restPitch,stepOffSpot,throughTunnel,walkEyeY,walkKey,walkStep,wrapAngle,MIN_EYE,WALK_EYE,WALK_SPEED,WALL_GAP,type WalkKey} from '../apps/web/src/tray-walk';
import {helpCards} from '../apps/web/src/help-cards';
                                                                           
const keys=(...k:WalkKey[])=>new Set(k);
const trays:[string,TrayConfig][]=[['rect',STANDARD_TRAY_CONFIG],['square',{shape:'square',w:30,h:30,depth:5}],['circle',{shape:'circle',w:60,h:60,depth:7}],['octagon',{shape:'octagon',w:120,h:120,depth:10}]];
                                               
const looking=(yaw:number)=>new Vector3(0,0,-1).applyEuler(new Euler(0,yaw,0,'YXZ'));

describe('walking inside the tray',()=>{
 it.each(trays)('%s: never reaches the wall, whatever direction is held',(_,tray)=>{
  for(let a=0;a<16;a++){let s={...entrySpot(tray),yaw:a/16*Math.PI*2};for(let n=0;n<400;n++)s=walkStep(s,keys('forward'),.05,tray);
   expect(insideTray(tray,s.x,s.z)).toBe(true);
                               
   const r=Math.hypot(s.x,s.z),out=(r+WALL_GAP*.85)/r;expect(insideTray(tray,s.x*out,s.z*out)).toBe(true);}
 });
 it('walks the way the camera looks; strafing is to the camera’s right; diagonals are not faster',()=>{
  for(const yaw of [0,.7,2.1,-2.6]){const at={x:0,z:0,yaw},f=walkStep(at,keys('forward'),.1,STANDARD_TRAY_CONFIG),dir=looking(yaw);
   expect(f.x).toBeCloseTo(dir.x*WALK_SPEED*.1);expect(f.z).toBeCloseTo(dir.z*WALK_SPEED*.1);
   const right=new Vector3(1,0,0).applyEuler(new Euler(0,yaw,0)),s=walkStep(at,keys('right'),.1,STANDARD_TRAY_CONFIG);
   expect(s.x).toBeCloseTo(right.x*WALK_SPEED*.1);expect(s.z).toBeCloseTo(right.z*WALK_SPEED*.1);
   const d=walkStep(at,keys('forward','right'),.1,STANDARD_TRAY_CONFIG);expect(Math.hypot(d.x,d.z)).toBeCloseTo(WALK_SPEED*.1);}
 });
 it('opposite keys cancel, and one long frame cannot jump across the tray',()=>{
  const at={x:0,z:0,yaw:0};expect(walkStep(at,keys('forward','back'),.1,STANDARD_TRAY_CONFIG)).toEqual(at);
  expect(Math.abs(walkStep(at,keys('forward'),30,STANDARD_TRAY_CONFIG).z)).toBeLessThanOrEqual(WALK_SPEED*.1+1e-9);
  expect(walkStep(at,keys('turnLeft'),.1,STANDARD_TRAY_CONFIG).yaw).toBeGreaterThan(0);
 });
 it('tapping the sand walks there and stops exactly on the spot',()=>{
  let s:{x:number;z:number;yaw:number;done?:boolean}={x:-3,z:2,yaw:.4},n=0;while(!s.done&&n++<500)s=glideStep(s,{x:2,z:-1},.05);
  expect(s).toMatchObject({x:2,z:-1,yaw:.4,done:true});expect(n).toBeGreaterThan(10);
  expect(glideStep({x:1,z:1,yaw:0},{x:1,z:1},0).done).toBe(true);
 });
 it('eyes stay above the sand and above the water',()=>{expect(walkEyeY(.5)).toBe(.5+WALK_EYE);expect(walkEyeY(-.9,-.2)).toBeCloseTo(-.2+WALK_EYE);expect(walkEyeY(.3,-.2)).toBeCloseTo(.3+WALK_EYE);});
 it('entry stands on the seat side, looking across the tray',()=>{const s=entrySpot(STANDARD_TRAY_CONFIG);expect(s.z).toBeGreaterThan(1);expect(looking(s.yaw).z).toBeCloseTo(-1);});
 it('wraps angles into −π..π',()=>{for(const a of [-9,-3.2,0,3.2,50]){const w=wrapAngle(a);expect(Math.abs(w)).toBeLessThanOrEqual(Math.PI);expect(Math.cos(w)).toBeCloseTo(Math.cos(a));expect(Math.sin(w)).toBeCloseTo(Math.sin(a));}});
 it('maps WASD and arrows, and leaves other keys alone',()=>{expect(walkKey('W')).toBe('forward');expect(walkKey('ArrowLeft')).toBe('turnLeft');expect(walkKey('a')).toBe('left');expect(walkKey('Tab')).toBeUndefined();expect(walkKey('Escape')).toBeUndefined();});
});
describe('looking out of an object',()=>{
 it('looks where the model faces (its own +z) for any turn, and says null when it lies on its back',()=>{
  for(const turn of [0,45,90,180,-135]){const q=new Quaternion().setFromEuler(new Euler(0,turn*Math.PI/180,0)),front=new Vector3(0,0,1).applyQuaternion(q),dir=looking(facingYaw(q.toArray())!);
   expect(dir.x).toBeCloseTo(front.x);expect(dir.z).toBeCloseTo(front.z);}
  expect(facingYaw(new Quaternion().setFromEuler(new Euler(-Math.PI/2,0,0)).toArray())).toBeNull();
 });
 it('looks down more from higher up, never up at first, and never past about 26°',()=>{
  expect(restPitch(WALK_EYE)).toBeCloseTo(-.142,3);expect(restPitch(2.7)).toBeLessThan(restPitch(1)-.2);expect(restPitch(.14)).toBe(-.06);expect(restPitch(40)).toBe(-.45);
 });
 it('eye height follows size, and a buried or tiny object still sees over the sand',()=>{
  expect(rideEyeY(0,1.6,1,0)).toBeCloseTo(1.44);expect(rideEyeY(0,1.6,2,0)).toBeCloseTo(2.88);
  expect(rideEyeY(-1.4,1.6,1,0)).toBeCloseTo(MIN_EYE);expect(rideEyeY(.2,undefined,1,.2)).toBeCloseTo(.2+WALK_EYE);
 });
 it('steps off in front of the object, still inside the tray',()=>{const s=stepOffSpot(STANDARD_TRAY_CONFIG,0,0,0);expect(s.z).toBeLessThan(0);const edge=stepOffSpot(STANDARD_TRAY_CONFIG,4.9,3.9,Math.PI);expect(insideTray(STANDARD_TRAY_CONFIG,edge.x,edge.z)).toBe(true);});
 it('objects under a cloth cannot be looked out of',()=>{const items=[{id:'a'},{id:'b'}];expect(canRide('a',items,new Set())).toBe(true);expect(canRide('b',items,new Set(['b']))).toBe(false);expect(canRide('gone',items,new Set())).toBe(false);expect(canRide(undefined,items,new Set())).toBe(false);});
});
describe('through the tunnel',()=>{
 const inner=clampWalk(STANDARD_TRAY_CONFIG,1e3,0)[0],east=-Math.PI/2;
 it('crosses both ways at the opening and keeps the heading',()=>{
  expect(throughTunnel(STANDARD_ROOM_TRAYS,'dry',{x:inner,z:.2,yaw:east},keys('forward'))).toEqual({x:-inner,z:0,yaw:east});
  expect(throughTunnel(STANDARD_ROOM_TRAYS,'wet',{x:-inner,z:0,yaw:-east},keys('forward'))).toEqual({x:inner,z:0,yaw:-east});
 });
 it('does not cross from the outer wall, away from the opening, or walking the other way',()=>{
  expect(throughTunnel(STANDARD_ROOM_TRAYS,'dry',{x:-inner,z:0,yaw:-east},keys('forward'))).toBeNull();
  expect(throughTunnel(STANDARD_ROOM_TRAYS,'dry',{x:inner,z:2,yaw:east},keys('forward'))).toBeNull();
  expect(throughTunnel(STANDARD_ROOM_TRAYS,'dry',{x:inner,z:0,yaw:east},keys('back'))).toBeNull();
  expect(throughTunnel(STANDARD_ROOM_TRAYS,'dry',{x:0,z:0,yaw:east},keys('forward'))).toBeNull();
  expect(throughTunnel(STANDARD_ROOM_TRAYS,'dry',{x:inner,z:0,yaw:east},keys())).toBeNull();
 });
});
it('the help card names the button and does not interpret the work',()=>{
 for(const role of ['local','client','therapist'] as const){const text=helpCards(role,false).flatMap(c=>c.lines).join('');expect(text).toContain('走進沙盤');expect(text).not.toMatch(/代表|象徵|感覺到/);}
});
