                                                                     
import {useEffect,useMemo,useRef,type MutableRefObject} from 'react';
import {useFrame,useThree} from '@react-three/fiber';
import {BackSide,Color,PerspectiveCamera,Quaternion,Vector3,type Object3D} from 'three';
import type {RoomTrays,TrayId} from '../../../packages/protocol/src/index';
import type {RoomMood} from './room-moods';
import {WALK_FOV,WALK_NEAR,PITCH_LIMIT,STEP_LENGTH,WALK_SKY,clampWalk,entrySpot,facingYaw,glideStep,isMoving,rideEyeY,restPitch,stepOffSpot,throughTunnel,walkEyeY,walkKey,walkStep,worldX,wrapAngle,type Walk,type WalkKey,type WalkSpot} from './tray-walk';
import {otherTray} from './telescope';

                                                       
export type WalkControl={keys:Set<WalkKey>;goTo:(tray:TrayId,x:number,z:number)=>void;stepOff:()=>void;wake:()=>void};
export const createWalkControl=():WalkControl=>({keys:new Set(),goTo:()=>{},stepOff:()=>{},wake:()=>{}});
type RideItem={position:readonly number[];rotation:readonly number[];scale:number;height:number|undefined};

export function TrayWalkCamera({walk,trays,ride,groundAt,waterY,tunnel,reduced,control,onWalk,onStep}:{walk:Walk;trays:RoomTrays;ride:RideItem|null;groundAt:(tray:TrayId,x:number,z:number)=>number;waterY?:number;tunnel:boolean;reduced:boolean;control:MutableRefObject<WalkControl>;onWalk:(next:{tray:TrayId;objectId:string|null})=>void;onStep:(underWater:boolean)=>void}){
 const {camera,gl,scene,invalidate}=useThree();
 const spot=useRef<WalkSpot>(entrySpot(trays[walk.tray]));const pitch=useRef<number|null>(null),look=useRef(0);
 const tray=useRef(walk.tray),riding=useRef<string|null>(walk.objectId);const goal=useRef<{x:number;z:number}|null>(null);
 const walked=useRef(0),node=useRef<Object3D|null>(null);const world=useMemo(()=>({p:new Vector3(),q:new Quaternion()}),[]);
 const now=useRef({trays,ride,groundAt,waterY,tunnel,reduced,onWalk,onStep});now.current={trays,ride,groundAt,waterY,tunnel,reduced,onWalk,onStep};
 const water=(id:TrayId)=>id==='wet'?now.current.waterY:undefined;

                                                                  
 const seenTick=useRef<number|null>(null);
 useEffect(()=>{if(seenTick.current===walk.tick){if(!walk.objectId){riding.current=null;node.current=null;invalidate();}return;}seenTick.current=walk.tick;
  tray.current=walk.tray;riding.current=walk.objectId;node.current=null;goal.current=null;look.current=0;pitch.current=null;walked.current=0;
  if(!walk.objectId)spot.current=entrySpot(now.current.trays[walk.tray]);invalidate();},[walk,invalidate]);

                                        
 useEffect(()=>{if(!(camera instanceof PerspectiveCamera))return;const before={fov:camera.fov,near:camera.near,order:camera.rotation.order};
  camera.fov=WALK_FOV;camera.near=WALK_NEAR;camera.updateProjectionMatrix();invalidate();
  return()=>{camera.rotation.order=before.order;camera.fov=before.fov;camera.near=before.near;camera.updateProjectionMatrix();delete gl.domElement.dataset.walkPose;invalidate();};},[camera,gl,invalidate]);

                                                    
 function ridePose(){const item=now.current.ride;if(!item||!riding.current)return null;
  if(!node.current?.parent){node.current=null;scene.traverse(o=>{if(o.userData.sandtrayObjectId===riding.current)node.current=o;});}
  const p=node.current?node.current.position:world.p.fromArray(item.position as number[]),q=node.current?node.current.quaternion:world.q.fromArray(item.rotation as number[]);
  return {x:p.x,y:p.y,z:p.z,yaw:facingYaw(q.toArray()),item};}
 function stepOff(){const pose=ridePose();const yaw=wrapAngle((pose?.yaw??0)+look.current);
  if(pose)spot.current=stepOffSpot(now.current.trays[tray.current],pose.x,pose.z,yaw);riding.current=null;node.current=null;look.current=0;now.current.onWalk({tray:tray.current,objectId:null});}

 useEffect(()=>{const c=control.current;c.wake=invalidate;c.stepOff=()=>{if(riding.current)stepOff();invalidate();};
  c.goTo=(id,x,z)=>{if(riding.current)stepOff();const [gx,gz]=clampWalk(now.current.trays[id],x,z);
   if(id!==tray.current||now.current.reduced){tray.current=id;spot.current={x:gx,z:gz,yaw:spot.current.yaw};goal.current=null;now.current.onWalk({tray:id,objectId:null});}
   else goal.current={x:gx,z:gz};invalidate();};
  return()=>{c.keys.clear();c.wake=()=>{};c.goTo=()=>{};c.stepOff=()=>{};};},[control,invalidate]);

                                                             
 useEffect(()=>{const el=gl.domElement,keys=control.current.keys;let drag:{id:number;x:number;y:number}|null=null;
  const typing=(t:EventTarget|null)=>!!(t as HTMLElement|null)?.closest?.('input,select,textarea,[contenteditable=true],dialog');
  const down=(e:KeyboardEvent)=>{if(e.ctrlKey||e.metaKey||e.altKey||typing(e.target))return;const key=walkKey(e.key);if(!key)return;e.preventDefault();goal.current=null;keys.add(key);invalidate();};
  const up=(e:KeyboardEvent)=>{const key=walkKey(e.key);if(key)keys.delete(key);};
  const clear=()=>{keys.clear();drag=null;};const hidden=()=>{if(document.hidden)clear();};
  const start=(e:PointerEvent)=>{if(e.button!==0||!e.isPrimary)return;drag={id:e.pointerId,x:e.clientX,y:e.clientY};};
  const move=(e:PointerEvent)=>{if(!drag||drag.id!==e.pointerId)return;const dx=(e.clientX-drag.x)*.0042,dy=(e.clientY-drag.y)*.0042;drag={id:e.pointerId,x:e.clientX,y:e.clientY};
                                                   
   if(riding.current)look.current=wrapAngle(look.current+dx);else spot.current={...spot.current,yaw:wrapAngle(spot.current.yaw+dx)};
   pitch.current=Math.max(-PITCH_LIMIT,Math.min(PITCH_LIMIT,(pitch.current??0)+dy));invalidate();};
  const end=(e:PointerEvent)=>{if(drag?.id===e.pointerId)drag=null;};
  const touch=el.style.touchAction;el.style.touchAction='none';
  window.addEventListener('keydown',down);window.addEventListener('keyup',up);window.addEventListener('blur',clear);document.addEventListener('visibilitychange',hidden);
  el.addEventListener('pointerdown',start);window.addEventListener('pointermove',move);window.addEventListener('pointerup',end);window.addEventListener('pointercancel',end);
  return()=>{clear();el.style.touchAction=touch;window.removeEventListener('keydown',down);window.removeEventListener('keyup',up);window.removeEventListener('blur',clear);document.removeEventListener('visibilitychange',hidden);
   el.removeEventListener('pointerdown',start);window.removeEventListener('pointermove',move);window.removeEventListener('pointerup',end);window.removeEventListener('pointercancel',end);};
 },[gl,control,invalidate]);

                                   
 useEffect(()=>{invalidate();},[ride,trays,waterY,invalidate]);
 useFrame((_,delta)=>{const s=now.current,keys=control.current.keys;
                                                                             
  if(riding.current&&keys.size){const turn=Number(keys.has('turnLeft'))-Number(keys.has('turnRight'));
   if([...keys].some(k=>k!=='turnLeft'&&k!=='turnRight'))stepOff();else look.current=wrapAngle(look.current+turn*1.3*Math.min(delta,.1));}
  let eyeY:number,yaw:number,x:number,z:number;
  const pose=riding.current?ridePose():null;
  if(pose){({x,z}=pose);yaw=(pose.yaw??0)+look.current;eyeY=rideEyeY(pose.y,pose.item.height,pose.item.scale,s.groundAt(tray.current,x,z));spot.current={x,z,yaw};}
  else{const before=spot.current;let next=isMoving(keys)?walkStep(before,keys,delta,s.trays[tray.current]):before;
   if(goal.current&&!isMoving(keys)){const g=glideStep(before,goal.current,delta);next={x:g.x,z:g.z,yaw:g.yaw};if(g.done)goal.current=null;}
   else if(isMoving(keys)){const across=s.tunnel?throughTunnel(s.trays,tray.current,next,keys):null;if(across){tray.current=otherTray(tray.current);next=across;walked.current=0;s.onWalk({tray:tray.current,objectId:null});}
    else walked.current+=Math.hypot(next.x-before.x,next.z-before.z);}
   if(goal.current)walked.current+=Math.hypot(next.x-before.x,next.z-before.z);
   spot.current=next;({x,z,yaw}=next);const ground=s.groundAt(tray.current,x,z),level=water(tray.current);eyeY=walkEyeY(ground,level);
   if(walked.current>=STEP_LENGTH){walked.current=0;s.onStep(level!==undefined&&level>ground+.02);}}
  pitch.current??=restPitch(eyeY-Math.max(s.groundAt(tray.current,x,z),water(tray.current)??-Infinity));
  camera.position.set(worldX(s.trays,tray.current,x),eyeY,z);camera.rotation.set(pitch.current,yaw,0,'YXZ');
  const r=(v:number)=>Math.round(v*1000)/1000;gl.domElement.dataset.walkPose=JSON.stringify({tray:tray.current,object:riding.current,x:r(x),y:r(eyeY),z:r(z),yaw:r(yaw),pitch:r(pitch.current)});
  if(keys.size||goal.current)invalidate();
 });
 return null;
}

const SKY_VERTEX=`varying vec3 vDir;void main(){vDir=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}`;
const SKY_FRAGMENT=`varying vec3 vDir;uniform vec3 uZenith,uHorizon,uHaze,uDisc,uSun;uniform float uCloud,uStars;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){return noise(p)*0.55+noise(p*2.1+7.3)*0.3+noise(p*4.3+3.1)*0.15;}
void main(){
 vec3 d=normalize(vDir);float up=max(d.y,0.0);
 vec3 color=mix(uHorizon,uZenith,pow(smoothstep(0.0,0.75,up),0.7));
 color=mix(color,uHaze,smoothstep(0.0,-0.18,d.y));
 float toSun=max(dot(d,uSun),0.0);
 color+=uDisc*(pow(toSun,90.0)*0.22+pow(toSun,8.0)*0.10);
 if(d.y>0.03&&uCloud>0.0){
  vec2 p=d.xz/(d.y+0.22)*1.35;float c=smoothstep(0.50,0.82,fbm(p+vec2(4.0,1.5)))*uCloud*smoothstep(0.03,0.22,d.y);
  color=mix(color,mix(uDisc,vec3(1.0),0.35)*mix(0.55,1.0,1.0-uStars*0.55),c);
 }
 if(uStars>0.0&&d.y>0.02){
  vec2 g=vec2(atan(d.x,d.z)*38.0,asin(clamp(d.y,-1.0,1.0))*46.0),cell=floor(g);float h=hash(cell);
  vec2 at=fract(g)-vec2(0.2+0.6*hash(cell+3.7),0.2+0.6*hash(cell+9.1));
  color+=vec3(0.95,0.97,1.0)*step(0.90,h)*smoothstep(0.16,0.02,length(at))*(0.35+0.65*fract(h*57.0))*smoothstep(0.02,0.2,d.y);
 }
 color=mix(color,uDisc,smoothstep(0.9985,0.9990,toSun));
 gl_FragColor=vec4(color,1.0);
 #include <colorspace_fragment>
 gl_FragColor.rgb+=(hash(gl_FragCoord.xy)-0.5)/255.0;
}`;
                                           
export function WalkSky({mood}:{mood:RoomMood}){
 const {invalidate}=useThree();
 const uniforms=useMemo(()=>({uZenith:{value:new Color()},uHorizon:{value:new Color()},uHaze:{value:new Color()},uDisc:{value:new Color()},uSun:{value:new Vector3(0,1,0)},uCloud:{value:0},uStars:{value:0}}),[]);
 useEffect(()=>{const s=WALK_SKY[mood];uniforms.uZenith.value.set(s.zenith);uniforms.uHorizon.value.set(s.horizon);uniforms.uHaze.value.set(s.haze);uniforms.uDisc.value.set(s.disc);uniforms.uSun.value.set(s.direction[0],s.direction[1],s.direction[2]).normalize();uniforms.uCloud.value=s.cloud;uniforms.uStars.value=s.stars;invalidate();},[mood,uniforms,invalidate]);
 return <mesh renderOrder={-10} frustumCulled={false} raycast={()=>null}><sphereGeometry args={[200,32,20]}/><shaderMaterial vertexShader={SKY_VERTEX} fragmentShader={SKY_FRAGMENT} uniforms={uniforms} side={BackSide} depthWrite={false} toneMapped={false}/></mesh>;
}

const PAD:readonly [WalkKey,string,string][]=[['turnLeft','向左轉身','↶'],['forward','往前走','↑'],['back','往後退','↓'],['turnRight','向右轉身','↷']];
                               
export function WalkPanel({walk,name,control,onTray,onGround,onExit}:{walk:Walk;name:string|null;control:MutableRefObject<WalkControl>;onTray:()=>void;onGround:()=>void;onExit:()=>void}){
 const hold=(key:WalkKey)=>{const release=()=>{control.current.keys.delete(key);};
  return {onPointerDown:(e:React.PointerEvent<HTMLButtonElement>)=>{if(e.button!==0)return;e.currentTarget.setPointerCapture?.(e.pointerId);control.current.keys.add(key);control.current.wake();},onPointerUp:release,onPointerCancel:release,onLostPointerCapture:release,onContextMenu:(e:React.MouseEvent)=>e.preventDefault(),
   onKeyDown:(e:React.KeyboardEvent)=>{if(e.key===' '||e.key==='Enter'){e.preventDefault();control.current.keys.add(key);control.current.wake();}},onKeyUp:(e:React.KeyboardEvent)=>{if(e.key===' '||e.key==='Enter')release();},onBlur:release};};
 return <div className="walk-panel" role="group" aria-label="走進沙盤">
  <strong data-testid="walk-where">{name?'從「'+name+'」的位置看出去':walk.tray==='dry'?'站在乾沙盤裡':'站在濕沙盤裡'}</strong>
  <div className="walk-pad">{PAD.map(([key,label,glyph])=><button key={key} aria-label={label} title={label} {...hold(key)}><span aria-hidden="true">{glyph}</span></button>)}</div>
  <div className="walk-actions">{name?<button onClick={onGround}>回到沙上</button>:<button onClick={onTray}>{walk.tray==='dry'?'到濕沙盤':'到乾沙盤'}</button>}<button className="primary" onClick={onExit}>走出來</button></div>
  <small>點沙面走過去，點一件物件就從它那裡看出去。只有你的畫面改變。</small>
 </div>;
}
