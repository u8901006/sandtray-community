import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
                                                                                                                        
const hook=vi.hoisted(()=>({slots:[] as any[],at:0}));
vi.mock('react',()=>({useEffect(){},useRef(current:any){return hook.slots[hook.at++]??={current};},useState(first:any){const k=hook.at++;if(!(k in hook.slots))hook.slots[k]=first;return [hook.slots[k],(v:any)=>{hook.slots[k]=v;}];}}));
import {useSharedRoom} from '../apps/web/src/shared-room';
const rotation=[0,0,0,1] as [number,number,number,number],moved={position:[1,0,0] as [number,number,number],scale:1,rotation};
const base={roomId:'r',role:'client',participantId:'p',admitted:true,serverSeq:5,serverNow:100,sessionEpoch:1,controlEpoch:1,grants:{g:{objectId:'a',active:true,actions:['translate']}},leases:{} as any};
let ws:any,sent:any[],server:any,scene:any,held:string|null,release:(()=>void)[];
const emit=(type:string,fields={})=>ws.onmessage({data:JSON.stringify({type,...fields})});
const settle=async()=>{for(let i=0;i<20;i++)await new Promise(r=>setImmediate(r));};
const render=()=>{hook.at=0;return useSharedRoom('r');};
const types=()=>sent.map(m=>m.type);
beforeEach(async()=>{
 hook.slots.length=0;sent=[];held=null;release=[];server=structuredClone(base);scene={sceneRevision:1,objects:[{id:'a',revision:1,transform:{position:[0,0,0],scale:1,rotation}}]};
 vi.stubGlobal('location',{origin:'http://local'});
 vi.stubGlobal('WebSocket',class{static OPEN=1;readyState=1;constructor(){ws=this;}close(){}send(raw:string){const m=JSON.parse(raw);sent.push(m);
  if(m.type==='object.lock.acquire')emit('lock.changed',{objectId:'a',lease:{participantId:'p',leaseId:'l',fencingToken:7}});emit('operation.ack',{operationId:m.operationId});}});
 vi.stubGlobal('fetch',async(path:string)=>{const body=structuredClone(path.endsWith('/info')?server:scene);if(held&&path.endsWith(held))await new Promise<void>(r=>release.push(r));return {ok:true,status:200,json:async()=>body};});
 await render().connect();emit('room.snapshot');emit('room.state',{state:server,sceneRevision:1});await settle();
});
afterEach(async()=>{held=null;release.forEach(r=>r());await settle();vi.unstubAllGlobals();});
                                                                                           
const slowSnapshot=async()=>{held='/snapshot';scene.sceneRevision=2;emit('room.snapshot');emit('room.state',{state:{...server,serverSeq:6},sceneRevision:2});await settle();expect(release.length).toBeGreaterThan(0);};

it('a drop is committed under its own lock without waiting for a room read in flight',async()=>{
 const ui=render();ui.beginDrag('a');await settle();await slowSnapshot();
 const drop=ui.transform('a',moved);await settle();
 expect(types()).toEqual(['object.lock.acquire','object.transform.commit','object.lock.release']);
 expect(sent[1]).toMatchObject({leaseId:'l',fencingToken:7,expectedObjectRevision:1,transform:moved});
 held=null;release.forEach(r=>r());await drop;
});
it.each(['transform','animate'] as const)('%s without a held lock uses the lock at once, even when a read starts after it was taken',async kind=>{
 const ui=render();const send=ws.send.bind(ws);
                                                                                                                
 ws.send=(raw:string)=>{if(JSON.parse(raw).type==='object.lock.acquire'){held='/snapshot';emit('room.snapshot');}send(raw);};
 const done=kind==='transform'?ui.transform('a',moved):ui.animate('a',{clipId:'path',state:'playing'});await settle();expect(release.length).toBeGreaterThan(0);
 expect(types()).toEqual(['object.lock.acquire',kind==='transform'?'object.transform.commit':'animation.set','object.lock.release']);
 expect(sent[1]).toMatchObject({leaseId:'l',fencingToken:7});held=null;release.forEach(r=>r());await done;
});
it('a late /info with the same serverSeq cannot bring back authority the socket already reported expired',async()=>{
 held='/info';const read=render().refresh();await settle();
 emit('room.state',{state:{...server,serverNow:200,grants:{g:{...base.grants.g,active:false}}},sceneRevision:1});expect(render().info.grants.g.active).toBe(false);
 held=null;release.forEach(r=>r());await read;expect(render().info.grants.g.active).toBe(false);
});
it('a newer /info with the same serverSeq still brings a waiting client in',async()=>{
 server={...server,serverNow:300,waitingClient:'w'};await render().refresh();expect(render().info.waitingClient).toBe('w');
});
it('a heartbeat waiting for its ACK is not an unconfirmed change; any other command is',async()=>{
 ws.send=(raw:string)=>{sent.push(JSON.parse(raw));};
 for(const [type,unconfirmed] of [['presence.heartbeat',false],['sand.stroke',true],['object.create',true]] as const){
  const ui=render();const done=ui.send({type},{quiet:true});expect(ui.hasUnconfirmedOperations(),type).toBe(unconfirmed);
  emit('operation.ack',{operationId:sent.at(-1).operationId});await done;expect(ui.hasUnconfirmedOperations(),type).toBe(false);
 }
});
                                                                                                                                           
                                                                                                                         
describe('taking over an object whose animation is playing',()=>{
 const stopped={id:'a',revision:2,transform:{position:[.5,0,.25],scale:1,rotation},animation:{state:'stopped'}};
 let seq:number,refused:string[];
                                                                                                                                                      
 const worker=(at:any=stopped,patchSeq=0)=>{seq=10;refused=[];ws.send=(raw:string)=>{const m=JSON.parse(raw);sent.push(m);seq++;
  if(m.type==='object.lock.acquire'){scene={sceneRevision:2,objects:[at]};held='/snapshot';
   emit('permission.changed',{serverSeq:seq});emit('scene.patch',{serverSeq:patchSeq||seq,sceneRevision:2,upserts:[at],deletedIds:[]});emit('lock.changed',{serverSeq:seq,objectId:'a',lease:{participantId:'p',leaseId:'l',fencingToken:7}});emit('room.state',{state:{...server,serverSeq:seq},sceneRevision:2});}
  if(m.expectedObjectRevision!==undefined&&m.expectedObjectRevision!==at.revision){refused.push(m.type);emit('operation.rejected',{operationId:m.operationId,code:'REVISION_CONFLICT'});return;}
  emit('operation.ack',{operationId:m.operationId,serverSeq:seq,objectRevision:at.revision});};};
 const commit=()=>sent.find(m=>m.type==='object.transform.commit');
 const quarter=[0,Math.SQRT1_2,0,Math.SQRT1_2] as [number,number,number,number],still={position:[0,0,0] as [number,number,number],scale:1,rotation};
 it('turning or resizing it keeps the place where it stopped',async()=>{
  worker();await render().transform('a',{...still,rotation:quarter});expect(refused).toEqual([]);
  expect(commit()).toMatchObject({expectedObjectRevision:2,transform:{position:[.5,0,.25],rotation:quarter,scale:1}});
 });
 it('one position slider moves that axis only',async()=>{
  worker();await render().transform('a',{...still,position:[0,0,2]});expect(refused).toEqual([]);expect(commit().transform.position).toEqual([.5,0,2]);
 });
 it('a new path starts where it stopped',async()=>{
  worker();await render().animate('a',(o:any)=>({clipId:'path',state:'playing',path:{points:[o.transform.position,[1,0,0]]}}));expect(refused).toEqual([]);
  expect(sent.find(m=>m.type==='animation.set')).toMatchObject({expectedObjectRevision:2,path:{points:[[.5,0,.25],[1,0,0]]}});
 });
 it('a drop lands where the hand let go, also while the snapshot is still on its way',async()=>{
  worker();held='/snapshot';emit('room.snapshot');await settle();const ui=render();ui.beginDrag('a');await settle();
                                                                                                       
  const drop=ui.transform('a',moved);await settle();expect(release.length).toBeGreaterThan(0);
  expect(refused).toEqual([]);expect(commit()).toMatchObject({expectedObjectRevision:2,transform:moved});expect(types().at(-1)).toBe('object.lock.release');held=null;release.forEach(f=>f());await drop;
 });
 it.each([['by another command',stopped,9],['and more than the stop changed',{...stopped,revision:3},0]] as const)('a change made %s is still a conflict',async(_,at,patchSeq)=>{
  worker(at,patchSeq);const answer=render().transform('a',moved).then(()=>'saved',e=>e.message);await settle();expect(refused).toEqual(['object.transform.commit']);expect(commit().expectedObjectRevision).toBe(1);
  expect(types().at(-1)).toBe('object.lock.release');held=null;release.forEach(f=>f());expect(await answer).toContain('作品剛有更新');
 });
});
