                                                                                    
                                                                    
                                   
import type {TrayTool} from './sandtray-surface';

export const SOUND_KEY='sandtray.sandSound';
                                
export const MASTER_GAIN=.35;
                           
export const IDLE_SUSPEND_MS=1500;
export type Voice={frequency:number;q:number;gain:number};
                                                     
export function sandVoice(tool:TrayTool,underWater:boolean):Voice{
 const dry:Record<TrayTool,Voice>={dig:{frequency:1500,q:.7,gain:.5},mound:{frequency:3200,q:.6,gain:.34},smooth:{frequency:2300,q:.5,gain:.24},spray:{frequency:5600,q:.8,gain:.2}};
 const v=dry[tool];return underWater&&tool!=='spray'?{frequency:v.frequency*.32,q:v.q*2.2,gain:v.gain*.9}:v;
}
                                              
export const strokeLevel=(speed:number)=>.3+.7*Math.min(1,Math.max(0,speed)/90);

export function readSound(storage:Pick<Storage,'getItem'>|undefined){try{return storage?.getItem(SOUND_KEY)==='1';}catch{return false;}}
export function writeSound(storage:Pick<Storage,'setItem'>|undefined,on:boolean){try{storage?.setItem(SOUND_KEY,on?'1':'0');}catch{/* 私密視窗：這次有效，下次回到預設關 */}}

type Live={context:AudioContext;master:GainNode;noise:AudioBuffer};
   
                                                              
                              
   
export function createSandSound(factory:()=>AudioContext=()=>new AudioContext()){
 let on=false,live:Live|null=null,idle:ReturnType<typeof setTimeout>|undefined;
 let stroke:{source:AudioBufferSourceNode;filter:BiquadFilterNode;gain:GainNode;voice:Voice;cell:readonly [number,number];at:number}|null=null;
 function wake():Live|null{
  if(!on)return null;clearTimeout(idle);
  try{
   if(!live){const context=factory(),master=context.createGain();master.gain.value=MASTER_GAIN;master.connect(context.destination);
    const noise=context.createBuffer(1,Math.floor(context.sampleRate*2),context.sampleRate),data=noise.getChannelData(0);
                              
    for(let i=0;i<data.length;i++)data[i]=(Math.random()*2-1)*(Math.random()<.04?1:.32);
    live={context,master,noise};}
   if(live.context.state==='suspended')void live.context.resume().catch(()=>{});
   return live;
  }catch{live=null;return null;}
 }
 function rest(){clearTimeout(idle);idle=setTimeout(()=>{if(!stroke&&live?.context.state==='running')void live.context.suspend().catch(()=>{});},IDLE_SUSPEND_MS);}
 function burst(voice:Voice,seconds:number){const l=wake();if(!l)return;
  try{const {context,master,noise}=l,now=context.currentTime,source=context.createBufferSource(),filter=context.createBiquadFilter(),gain=context.createGain();
   source.buffer=noise;filter.type='bandpass';filter.frequency.value=voice.frequency;filter.Q.value=voice.q;
   gain.gain.setValueAtTime(0,now);gain.gain.linearRampToValueAtTime(voice.gain,now+.012);gain.gain.exponentialRampToValueAtTime(.0008,now+seconds);
   source.connect(filter).connect(gain).connect(master);source.onended=()=>{source.disconnect();filter.disconnect();gain.disconnect();};
   source.start(now,Math.random()*1.5);source.stop(now+seconds+.02);}catch{/* 沒有聲音也照常操作 */}
  rest();
 }
 function end(){const s=stroke;stroke=null;if(!s||!live)return;
  try{const now=live.context.currentTime;s.gain.gain.cancelScheduledValues(now);s.gain.gain.setTargetAtTime(0,now,.05);s.source.onended=()=>{s.source.disconnect();s.filter.disconnect();s.gain.disconnect();};s.source.stop(now+.35);}catch{/* 同上 */}
  rest();
 }
 return {
  get enabled(){return on;},
  setEnabled(next:boolean){if(on===next)return;on=next;if(next)return;end();clearTimeout(idle);const closing=live;live=null;void closing?.context.close().catch(()=>{});},
  start(tool:TrayTool,underWater:boolean,cell:readonly [number,number]){end();const l=wake();if(!l)return;
   try{const {context,master,noise}=l,now=context.currentTime,voice=sandVoice(tool,underWater),source=context.createBufferSource(),filter=context.createBiquadFilter(),gain=context.createGain();
    source.buffer=noise;source.loop=true;filter.type='bandpass';filter.frequency.value=voice.frequency;filter.Q.value=voice.q;
    gain.gain.setValueAtTime(0,now);gain.gain.setTargetAtTime(voice.gain*strokeLevel(0),now,.04);
    source.connect(filter).connect(gain).connect(master);source.start(now,Math.random()*1.5);stroke={source,filter,gain,voice,cell,at:now};}catch{stroke=null;}
  },
  move(cell:readonly [number,number]){const s=stroke;if(!s||!live)return;const now=live.context.currentTime,dt=now-s.at;if(dt<.03)return;
   const speed=Math.hypot(cell[0]-s.cell[0],cell[1]-s.cell[1])/dt;s.cell=cell;s.at=now;
   try{s.gain.gain.setTargetAtTime(s.voice.gain*strokeLevel(speed),now,.05);s.filter.frequency.setTargetAtTime(s.voice.frequency*(.85+.3*strokeLevel(speed)),now,.06);}catch{/* 同上 */}
  },
  end,
                  
  step(underWater:boolean){burst(underWater?{frequency:620,q:1.6,gain:.3}:{frequency:1900,q:.6,gain:.2},underWater?.3:.17);},
                
  place(underWater:boolean){burst(underWater?{frequency:420,q:1.8,gain:.5}:{frequency:700,q:.7,gain:.45},underWater?.4:.2);},
  dispose(){on=false;end();clearTimeout(idle);const closing=live;live=null;void closing?.context.close().catch(()=>{});},
 };
}
export type SandSound=ReturnType<typeof createSandSound>;
