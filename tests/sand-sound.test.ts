import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import {createSandSound,readSound,sandVoice,strokeLevel,writeSound,IDLE_SUSPEND_MS,MASTER_GAIN,SOUND_KEY} from '../apps/web/src/sand-sound';
                                                      
function fakeAudio(){
 const made={contexts:0,sources:[] as {loop:boolean;started:boolean;stopped:boolean}[],closed:0,suspended:0,resumed:0};
 const param=()=>({value:0,setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){},setTargetAtTime(){},cancelScheduledValues(){}});
 const node=(extra:object={})=>({connect(next:unknown){return next;},disconnect(){},...extra});
 const factory=()=>{made.contexts++;const context={state:'running',currentTime:0,sampleRate:100,destination:{},
  createGain:()=>node({gain:param()}),createBiquadFilter:()=>node({type:'',frequency:param(),Q:param()}),createBuffer:(_:number,n:number)=>({getChannelData:()=>new Float32Array(n)}),
  createBufferSource:()=>{const s={loop:false,started:false,stopped:false,...node(),start(){s.started=true;},stop(){s.stopped=true;}};made.sources.push(s);return s;},
  resume:async()=>{made.resumed++;context.state='running';},suspend:async()=>{made.suspended++;context.state='suspended';},close:async()=>{made.closed++;}};return context as unknown as AudioContext;};
 return {made,factory};
}
beforeEach(()=>{vi.useFakeTimers();});afterEach(()=>{vi.useRealTimers();});
describe('sand sound',()=>{
 it('is off by default and makes nothing while off',()=>{const {made,factory}=fakeAudio(),s=createSandSound(factory);expect(s.enabled).toBe(false);s.start('dig',false,[0,0]);s.move([5,5]);s.end();s.step(false);s.place(false);expect(made.contexts).toBe(0);expect(readSound(undefined)).toBe(false);expect(readSound({getItem:()=>null})).toBe(false);});
 it('one looping source per stroke, stopped at the end; the device rests afterwards',()=>{const {made,factory}=fakeAudio(),s=createSandSound(factory);s.setEnabled(true);expect(made.contexts).toBe(0);
  s.start('dig',false,[0,0]);expect(made.sources).toHaveLength(1);expect(made.sources[0]).toMatchObject({loop:true,started:true,stopped:false});
  vi.advanceTimersByTime(IDLE_SUSPEND_MS*2);expect(made.suspended).toBe(0);
  s.end();expect(made.sources[0].stopped).toBe(true);vi.advanceTimersByTime(IDLE_SUSPEND_MS+10);expect(made.suspended).toBe(1);
  s.step(false);expect(made.resumed).toBe(1);expect(made.contexts).toBe(1);});
 it('starting again without an end never leaves the first stroke playing',()=>{const {made,factory}=fakeAudio(),s=createSandSound(factory);s.setEnabled(true);s.start('dig',false,[0,0]);s.start('mound',false,[0,0]);expect(made.sources.map(x=>x.stopped)).toEqual([true,false]);});
 it('turning it off mid-stroke stops the sound and closes the context',()=>{const {made,factory}=fakeAudio(),s=createSandSound(factory);s.setEnabled(true);s.start('dig',false,[0,0]);s.setEnabled(false);expect(made.sources[0].stopped).toBe(true);expect(made.closed).toBe(1);s.start('dig',false,[0,0]);expect(made.sources).toHaveLength(1);});
 it('a device that refuses audio never breaks the tray',()=>{const s=createSandSound(()=>{throw new Error('NotAllowedError');});s.setEnabled(true);expect(()=>{s.start('dig',false,[0,0]);s.move([1,1]);s.end();s.step(true);s.place(true);s.dispose();}).not.toThrow();});
 it('stays quiet: every voice through the master is far below full scale; water sounds lower',()=>{for(const tool of ['dig','mound','smooth','spray'] as const){for(const wet of [false,true])expect(sandVoice(tool,wet).gain*MASTER_GAIN).toBeLessThan(.2);if(tool!=='spray')expect(sandVoice(tool,true).frequency).toBeLessThan(sandVoice(tool,false).frequency);}
  expect(strokeLevel(0)).toBeGreaterThan(0);expect(strokeLevel(1e9)).toBe(1);expect(strokeLevel(-5)).toBe(strokeLevel(0));});
 it('remembers the choice on this device and survives blocked storage',()=>{const map=new Map<string,string>(),store={getItem:(k:string)=>map.get(k)??null,setItem:(k:string,v:string)=>{map.set(k,v);}};writeSound(store,true);expect(map.get(SOUND_KEY)).toBe('1');expect(readSound(store)).toBe(true);writeSound(store,false);expect(readSound(store)).toBe(false);
  const blocked={getItem:()=>{throw new Error('SecurityError');},setItem:()=>{throw new Error('SecurityError');}};expect(readSound(blocked)).toBe(false);expect(()=>writeSound(blocked,true)).not.toThrow();});
});
