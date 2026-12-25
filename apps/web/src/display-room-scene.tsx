import {useEffect,useMemo,useRef,useState,type RefObject} from 'react';
import {useFrame,useThree} from '@react-three/fiber';
import {DoubleSide,FrontSide,Group,Mesh,MeshBasicMaterial,MeshStandardMaterial,NoColorSpace,PMREMGenerator,RepeatWrapping,SRGBColorSpace,Texture,TextureLoader,Vector3,type DataTexture,type Material,type PerspectiveCamera} from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js';
import {resolveAsset,modelUrlFor,supportsColorVariants,type CatalogAsset} from '../../../packages/asset-catalog/src/index';
import {acquireAsset} from './asset-pool';
import {Model} from './catalog-model';
import {contactShadowTexture} from './room-lighting';
import {BAY_SLOTS,NICHE_TURN,ROOM,createBudget,createPacer,nicheCorners,nicheScale,roomPose,type NicheSize,type Pace,type RoomView} from './display-room';
                                                                                                         
                                                            
export const prefersReducedMotion=()=>typeof matchMedia==='function'&&matchMedia('(prefers-reduced-motion: reduce)').matches;
const PATH='/environments/display-room-v1/';
type Look={color:string;map?:'oak'|'linen'|'floor';repeat?:number;rough:number;metal?:number;bump?:number;double?:boolean;glow?:number};
const LOOKS:Record<string,Look>={
 oak:{color:'#fbf1e2',map:'oak',repeat:1.15,rough:.5,bump:.5},'oak-dark':{color:'#6b543f',map:'oak',repeat:1.15,rough:.7},linen:{color:'#b3b9a8',map:'linen',repeat:5,rough:1,bump:.5},
 brass:{color:'#c79a55',rough:.28,metal:1},plaster:{color:'#cbcfbf',rough:1},ceiling:{color:'#ece7dc',rough:1},floor:{color:'#b89b7d',map:'floor',repeat:.55,rough:.55,bump:.5},
 rug:{color:'#e0d9ca',map:'linen',repeat:3,rough:1,bump:1.2},curtain:{color:'#f0ebe0',map:'linen',repeat:6,rough:1,double:true},frame:{color:'#e6dfd2',rough:.55},leaf:{color:'#6f8a5c',rough:.6,double:true},
 stem:{color:'#8a7355',rough:.9},clay:{color:'#cda184',rough:.9},glaze:{color:'#b3bfb5',rough:.3},cream:{color:'#ebe1d1',rough:.45},ink:{color:'#6c716e',rough:.35},cushion:{color:'#a9b5a3',map:'linen',repeat:4,rough:1,bump:.8},
 wicker:{color:'#c6a980',rough:.9},sand:{color:'#e6d6b8',rough:1},'tray-blue':{color:'#6b9cbd',rough:.6},garden:{color:'#ffffff',rough:1,glow:1.12},lantern:{color:'#ffe3bd',rough:1,glow:1.25}};
                                                                                                                                                            
function bakedOnly(material:MeshStandardMaterial){
 material.customProgramCacheKey=()=>'display-room-baked-v1';
 material.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader
  .replace('#include <lights_fragment_begin>','vec3 geometryPosition=-vViewPosition;vec3 geometryNormal=normal;vec3 geometryViewDir=normalize(vViewPosition);vec3 geometryClearcoatNormal=vec3(0.0);vec3 iblIrradiance=vec3(0.0);vec3 irradiance=vec3(0.0);vec3 radiance=vec3(0.0);vec3 clearcoatRadiance=vec3(0.0);')
  .replace('#include <lights_fragment_maps>','irradiance+=texture2D(lightMap,vLightMapUv).rgb*lightMapIntensity;\n#if defined(USE_ENVMAP)&&defined(ENVMAP_TYPE_CUBE_UV)\n radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*clamp(dot(irradiance,vec3(0.106)),0.32,1.0);\n#endif');};
}
type RoomSet={root:Group;probe:DataTexture;dispose:()=>void};
async function loadRoom(anisotropy:number):Promise<RoomSet>{
 const textures:Texture[]=[],loader=new TextureLoader(),load=async(url:string,color=false)=>{const t=await loader.loadAsync(url);textures.push(t);t.colorSpace=color?SRGBColorSpace:NoColorSpace;return t;};
 const release=()=>textures.forEach(t=>t.dispose());
                                                                
 const [gltf,probe,cabinet,room,oak,oakN,linen,linenN,garden,floor,floorN]=await Promise.all([new GLTFLoader().loadAsync(PATH+'room.glb'),new HDRLoader().loadAsync(PATH+'room.hdr'),load(PATH+'light-cabinet.webp',true),load(PATH+'light-room.webp',true),
  load(PATH+'oak.webp',true),load(PATH+'oak-n.webp'),load(PATH+'linen.webp',true),load(PATH+'linen-n.webp'),load(PATH+'garden.webp',true),load('/environments/tray-room-v1/table.webp',true),load('/environments/tray-room-v1/table-n.webp')]).catch(error=>{release();throw error;});
 for(const t of [cabinet,room]){t.channel=1;t.flipY=false;t.needsUpdate=true;}
 for(const t of [oak,oakN,linen,linenN,floor,floorN]){t.wrapS=t.wrapT=RepeatWrapping;t.anisotropy=anisotropy;}
 garden.flipY=false;garden.needsUpdate=true;
 const maps={oak:[oak,oakN],linen:[linen,linenN],floor:[floor,floorN]} as const,tiled:Texture[]=[],made=new Map<string,Material>(),old=new Set<Material>();
 const tile=(t:Texture,repeat:number)=>{const c=t.clone();c.repeat.set(repeat,repeat);c.needsUpdate=true;tiled.push(c);return c;};
 gltf.scene.traverse(node=>{if(!(node instanceof Mesh))return;const source=node.material as Material;old.add(source);
                                                                                                                      
  const inCabinet=/cabinet/i.test(node.name)||/cabinet/i.test(node.parent?.name??''),key=(inCabinet?'c:':'r:')+source.name;
  let material=made.get(key);
  if(!material){const look=LOOKS[source.name]??LOOKS.plaster;
   if(look.glow)material=new MeshBasicMaterial({color:look.color,map:source.name==='garden'?garden:null,side:DoubleSide});
   else{const pair=look.map?maps[look.map]:undefined,m=new MeshStandardMaterial({color:look.color,roughness:look.rough,metalness:look.metal??0,side:look.double?DoubleSide:FrontSide,lightMap:inCabinet?cabinet:room,lightMapIntensity:ROOM.lightScale*Math.PI,
     map:pair?tile(pair[0],look.repeat??1):null,normalMap:pair&&look.bump?tile(pair[1],look.repeat??1):null});
    if(look.bump)m.normalScale.setScalar(look.bump);bakedOnly(m);material=m;}
   made.set(key,material);}
  node.material=material;node.raycast=()=>{};
                                                                                                                       
  if(source.name==='lantern')node.visible=false;});
 old.forEach(m=>m.dispose());
 return {root:gltf.scene,probe,dispose:()=>{release();tiled.forEach(t=>t.dispose());probe.dispose();made.forEach(m=>m.dispose());gltf.scene.traverse(n=>{if(n instanceof Mesh)n.geometry.dispose();});}};
}
function RoomShell({onReady}:{onReady:(ok:boolean)=>void}){
 const {gl,scene,invalidate}=useThree();const [set,setSet]=useState<RoomSet>();const ready=useRef(onReady);ready.current=onReady;
 useEffect(()=>{let live=true,own:RoomSet|undefined,release=()=>{};
  loadRoom(Math.min(8,gl.capabilities.getMaxAnisotropy())).then(async room=>{if(!live){room.dispose();return;}own=room;
   const generator=new PMREMGenerator(gl),target=generator.fromEquirectangular(room.probe);generator.dispose();scene.environment=target.texture;scene.environmentIntensity=1;release=()=>{scene.environment=null;target.dispose();};
   setSet(room);invalidate();ready.current(true);
  }).catch(()=>{if(live)ready.current(false);});
  return()=>{live=false;setSet(undefined);release();own?.dispose();};
 },[gl,scene,invalidate]);
 return set?<primitive object={set.root} dispose={null}/>:null;
}

export type ShownObject={asset:CatalogAsset;slot:number};
                                                                                                       
function NicheObject({asset,slot,load,roomId,active,chosen,still,onSettled}:{still:boolean;asset:CatalogAsset;slot:number;load:boolean;roomId:string|null;active:boolean;chosen:boolean;onSettled:(id:string)=>void}){
 const bay=ROOM.bays[Math.floor(slot/BAY_SLOTS)],position=bay.slots[slot%BAY_SLOTS],{invalidate}=useThree();
 const [size,setSize]=useState<NicheSize>();const [picture,setPicture]=useState<Texture>();
 const turn=useRef<Group>(null),card=useRef<Mesh>(null),grow=useRef({value:0,yaw:0,lift:0});const calm=useMemo(prefersReducedMotion,[]),reduced=calm||still;
 const shown=!!size;
 useEffect(()=>{if(shown||!asset.thumbnail)return;let live=true,own:Texture|undefined;new TextureLoader().loadAsync(asset.thumbnail).then(t=>{if(!live){t.dispose();return;}t.colorSpace=SRGBColorSpace;own=t;setPicture(t);invalidate();}).catch(()=>{});return()=>{live=false;setPicture(undefined);own?.dispose();};},[asset.thumbnail,shown,invalidate]);
 useEffect(()=>{invalidate();},[active,chosen,size,invalidate]);
 useFrame((_,delta)=>{const g=turn.current,s=grow.current;if(!g)return;const dt=Math.min(delta,.05),ease=reduced?1:1-Math.exp(-dt*9);
  const wanted=active?1.09:1,lift=chosen?.012:0;s.value+=(wanted-s.value)*ease;s.lift+=(lift-s.lift)*ease;
                                                                                                          
  if(active&&!reduced)s.yaw+=dt*.9;else{const rest=Math.round(s.yaw/(2*Math.PI))*2*Math.PI;s.yaw+=(rest-s.yaw)*ease;}
  g.scale.setScalar(Math.max(.001,s.value)*(size?nicheScale(size):1));g.rotation.y=NICHE_TURN+s.yaw;g.position.y=s.lift;
  if(Math.abs(wanted-s.value)>.002||Math.abs(lift-s.lift)>.0003||active&&!reduced||Math.abs(Math.sin(s.yaw/2))>.004)invalidate();});
 const radius=size?size.radius*nicheScale(size):0,shadow=useMemo(contactShadowTexture,[]);
 return <group position={position} rotation={[0,bay.yaw,0]}>
  {picture&&!shown&&<mesh ref={card} position={[0,.165,.02]} raycast={()=>null}><planeGeometry args={[.33,.33]}/><meshBasicMaterial map={picture} transparent opacity={.55} depthWrite={false} toneMapped={false}/></mesh>}
  {shown&&<mesh rotation={[-Math.PI/2,0,0]} position={[0,.001,0]} renderOrder={1} raycast={()=>null}><planeGeometry args={[radius*2.7,radius*2.7]}/><meshBasicMaterial color="#2e2218" alphaMap={shadow} transparent opacity={.55} depthWrite={false} polygonOffset polygonOffsetFactor={-2}/></mesh>}
  <group ref={turn} scale={.001}>{load&&<Model assetId={asset.id} assetVersion={asset.version} roomId={roomId} colorVariant={supportsColorVariants(asset.id,asset.version)?'t2':undefined}
   onLoad={(ok,_reason,measured)=>{if(ok===undefined)return;if(ok&&measured)setSize(measured);onSettled(asset.id);}}/>}</group>
 </group>;
}
const LANES=6,KEEP=96;
                                                                                                                                      
                                                                                                                          
function useModelQueue(shown:readonly ShownObject[],bay:number|null,roomId:string|null){
 const [started,setStarted]=useState<ReadonlySet<string>>(new Set());const settled=useRef(new Set<string>());const budget=useRef(createBudget(300,60000));
 const kept=useRef(new Map<string,()=>void>());const [tick,setTick]=useState(0);const key=shown.map(s=>s.asset.id).join('|');
 useEffect(()=>()=>{kept.current.forEach(release=>release());kept.current.clear();},[]);
 useEffect(()=>{settled.current=new Set();setStarted(new Set(shown.filter(s=>kept.current.has(s.asset.id)).map(s=>s.asset.id)));const t=setTimeout(()=>setTick(n=>n+1),220);return()=>clearTimeout(t);},[key]);
 useEffect(()=>{if(!tick)return;const waiting=shown.filter(s=>!started.has(s.asset.id));if(!waiting.length)return;
  const busy=shown.filter(s=>started.has(s.asset.id)&&!settled.current.has(s.asset.id)).length;if(busy>=LANES)return;
  const weight=(s:ShownObject)=>(bay!==null&&Math.floor(s.slot/BAY_SLOTS)!==bay?1e9:0)+((s.asset as {bytes?:number}).bytes??0);
  const wait=budget.current.take(Date.now());if(wait){const t=setTimeout(()=>setTick(n=>n+1),wait);return()=>clearTimeout(t);}
  const next=[...waiting].sort((a,b)=>weight(a)-weight(b))[0].asset,resolved=resolveAsset(next.id,next.version);
  if(resolved){const handle=acquireAsset(modelUrlFor(resolved,roomId));handle.promise.catch(()=>{});kept.current.set(next.id,handle.release);
   const visible=new Set(shown.map(s=>s.asset.id));for(const [id,release] of kept.current){if(kept.current.size<=KEEP)break;if(!visible.has(id)){release();kept.current.delete(id);}}}
  setStarted(s=>new Set(s).add(next.id));
 },[tick,started,key,bay]);
 return {started,settle:(id:string)=>{if(settled.current.has(id))return;settled.current.add(id);setTick(n=>n+1);}};
}

                                                                                                                                         
function Viewer({view,bay,drag,buttons,slots,still,onPace}:{still:boolean;onPace:(pace:Pace)=>void;view:RoomView;bay:number;drag:RefObject<number>;buttons:RefObject<Map<number,HTMLElement>>;slots:readonly number[]}){
 const {camera,gl,size,invalidate}=useThree();const calm=useMemo(prefersReducedMotion,[]),reduced=calm||still;const pacer=useRef(createPacer()),asked=useRef(0);const now=useRef({bay,x:0,y:0,enter:reduced?1:0,first:true});const aim=useRef({x:0,y:0});const point=useMemo(()=>new Vector3(),[]);const last=useRef('');
 useEffect(()=>{invalidate();},[view,bay,slots,size,invalidate]);
                                                                                     
 useEffect(()=>{if(reduced||view.mode!=='wide'||!matchMedia('(pointer:fine)').matches){aim.current={x:0,y:0};invalidate();return;}
  const move=(e:PointerEvent)=>{aim.current={x:(e.clientX/innerWidth-.5)*.34,y:(.5-e.clientY/innerHeight)*.10};invalidate();};window.addEventListener('pointermove',move);return()=>window.removeEventListener('pointermove',move);},[reduced,view.mode,invalidate]);
 useFrame((_,delta)=>{const at=performance.now();if(asked.current){const pace=pacer.current.frame(at-asked.current);if(pace>1)onPace(pace);}asked.current=0;const n=now.current,dt=Math.min(delta,.05),ease=reduced?1:1-Math.exp(-dt*7),wanted=bay+drag.current!;
  if(n.first){n.bay=wanted;n.first=false;}
  n.bay+=(wanted-n.bay)*(drag.current?1:ease);n.x+=(aim.current.x-n.x)*ease;n.y+=(aim.current.y-n.y)*ease;n.enter=reduced?1:Math.min(1,n.enter+dt/1.25);
  const pose=roomPose(view,n.bay),arrive=(1-n.enter)**3*1.1,c=Math.cos(pose.yaw),s=Math.sin(pose.yaw);
  camera.position.set(pose.position[0]+c*n.x+s*arrive,pose.position[1]+n.y,pose.position[2]-s*n.x+c*arrive);
  camera.rotation.set(0,pose.yaw+Math.atan2(n.x,view.distance)*.85,0);const p=camera as PerspectiveCamera;p.updateMatrixWorld();
  const state=[...camera.position.toArray(),camera.rotation.y,size.width,size.height,slots.join()].map(v=>typeof v==='number'?v.toFixed(4):v).join();
  if(state!==last.current){last.current=state;gl.domElement.dataset.roomPose=JSON.stringify({x:+camera.position.x.toFixed(3),y:+camera.position.y.toFixed(3),z:+camera.position.z.toFixed(3),yaw:+camera.rotation.y.toFixed(3)});
   for(const slot of slots){const el=buttons.current?.get(slot);if(!el)continue;let l=Infinity,r=-Infinity,t=Infinity,b=-Infinity;
    for(const corner of nicheCorners(slot)){point.set(...corner).project(camera);const x=(point.x+1)*size.width/2,y=(1-point.y)*size.height/2;l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y);}
    el.style.transform=`translate(${l.toFixed(1)}px,${t.toFixed(1)}px)`;el.style.width=(r-l).toFixed(1)+'px';el.style.height=(b-t).toFixed(1)+'px';}}
  if(n.enter<1||Math.abs(wanted-n.bay)>.0008||Math.abs(aim.current.x-n.x)>.0006||Math.abs(aim.current.y-n.y)>.0006){asked.current=at;invalidate();}});
 return null;
}
export function DisplayRoomScene({shown,view,bay,drag,buttons,roomId,active,chosen,still,onPace,onReady}:{still:boolean;onPace:(pace:Pace)=>void;shown:readonly ShownObject[];view:RoomView;bay:number;drag:RefObject<number>;buttons:RefObject<Map<number,HTMLElement>>;roomId:string|null;active:string|null;chosen:ReadonlySet<string>;onReady:(ok:boolean)=>void}){
 const queue=useModelQueue(shown,view.mode==='bay'?bay:null,roomId),slots=useMemo(()=>shown.map(s=>s.slot),[shown]);
 return <><color attach="background" args={['#d9d6c8']}/><ambientLight intensity={.35} color="#fff3e2"/><directionalLight position={[.8,4.2,2.6]} intensity={1.35} color="#fff0db"/>
  <RoomShell onReady={onReady}/><Viewer view={view} bay={bay} drag={drag} buttons={buttons} slots={slots} still={still} onPace={onPace}/>
  {shown.map(({asset,slot})=><NicheObject key={asset.id+'@'+slot} asset={asset} slot={slot} load={queue.started.has(asset.id)} roomId={roomId} active={active===asset.id} chosen={chosen.has(asset.id)} still={still} onSettled={queue.settle}/>)}</>;
}
