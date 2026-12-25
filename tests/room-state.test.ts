import {describe,expect,it} from 'vitest';
import {applyScenePatch,isStaleInfo,mergeTraySceneRevision,sameAuthority} from '../apps/web/src/room-state';
const trays=[{id:'dry'}];
const scene=()=>({sceneRevision:4,trays,objects:[{id:'a',revision:1,trayId:'wet'},{id:'b',revision:0,trayId:'dry'}] as any[]});
describe('OPT-100-1 room kept current from the socket',()=>{
 it('applies the very next patch: update in place, append, delete, legacy tray',()=>{
  const updated=applyScenePatch(scene(),{sceneRevision:5,upserts:[{id:'a',revision:2,trayId:'wet'} as any],deletedIds:[]})!;
  expect(updated.objects.map(o=>[o.id,o.revision])).toEqual([['a',2],['b',0]]);expect(updated.sceneRevision).toBe(5);
  expect(applyScenePatch(scene(),{sceneRevision:5,upserts:[{id:'c'}],deletedIds:[]})!.objects.at(-1)).toEqual({id:'c',trayId:'dry'});
  expect(applyScenePatch(scene(),{sceneRevision:5,upserts:[],deletedIds:['a']})!.objects.map(o=>o.id)).toEqual(['b']);
                                                                                              
  expect(updated.trays).toBe(trays);
 });
 it('leaves the scene alone for an old, skipped or content-free patch, so the revision still shows what is missing',()=>{
  const s=scene(),object={id:'a'};
  for(const sceneRevision of [3,4,6])expect(applyScenePatch(s,{sceneRevision,upserts:[object],deletedIds:[]})).toBe(s);
  expect(applyScenePatch(s,{sceneRevision:5,upserts:[],deletedIds:[]})).toBe(s);expect(applyScenePatch(null,{sceneRevision:1,upserts:[object],deletedIds:[]})).toBeNull();
 });
 it('a tray change moves the revision by one step only when live; without push it keeps the old jump',()=>{
  const s=scene();expect(mergeTraySceneRevision(s,5,true)!.sceneRevision).toBe(5);expect(mergeTraySceneRevision(s,6,true)).toBe(s);
  expect(mergeTraySceneRevision(s,6,false)!.sceneRevision).toBe(6);expect(mergeTraySceneRevision(s,4,false)).toBe(s);
 });
 it('drops an /info answer older than the pushed state, never one of another room or an equal, newer one',()=>{
  const now={roomId:'r',serverSeq:7};expect(isStaleInfo(now,{roomId:'r',serverSeq:6})).toBe(true);
  expect(isStaleInfo(now,{roomId:'r',serverSeq:7})).toBe(false);expect(isStaleInfo(now,{roomId:'q',serverSeq:1})).toBe(false);expect(isStaleInfo(null,{roomId:'r',serverSeq:0})).toBe(false);
                                                                                              
  const timed={roomId:'r',serverSeq:7,serverNow:50};expect(isStaleInfo(timed,{...timed,serverNow:49})).toBe(true);expect(isStaleInfo(timed,{...timed,serverNow:50})).toBe(false);expect(isStaleInfo(timed,{...timed,serverNow:51})).toBe(false);
 });
 it('sees every authority change and ignores clocks',()=>{
  const a={role:'client',grants:{},leases:{},serverSeq:1,serverNow:1,clockOffset:3,ready:true,exportConsent:undefined};
  expect(sameAuthority(a,{role:'client',leases:{},grants:{},serverSeq:9,serverNow:9})).toBe(true);
  expect(sameAuthority(a,{...a,peerOnline:false})).toBe(false);expect(sameAuthority(a,{...a,grants:{g:{active:true}}})).toBe(false);expect(sameAuthority(null,a)).toBe(false);
 });
});
