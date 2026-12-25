import {useEffect,useMemo,useState} from 'react';
import {useThree} from '@react-three/fiber';
import {Color,LinearFilter,LinearMipmapLinearFilter,RepeatWrapping,SRGBColorSpace,NoColorSpace,TextureLoader,Vector4,type BufferGeometry,type DataTexture,type Texture,type WebGLProgramParametersWithUniforms} from 'three';
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js';
import {createTrayTextures} from './tray-textures';
import type {TrayConfig} from '../../../packages/protocol/src/index';
                                                                                    
                                                                                
const ROOM='/environments/tray-room-v1/';
export type TrayTextures={id:string;sand:Texture;normal:Texture;wood:Texture;woodNormal?:Texture;woodRoughness?:Texture};
export type TableTextures={map:Texture;normal:Texture;roughness:Texture};
type RoomTextures={tray:TrayTextures;table:TableTextures;dispose:()=>void};
async function loadRoomTextures(anisotropy:number):Promise<RoomTextures>{
 const loader=new TextureLoader(),names=['sand','sand-n','tray-wood','tray-wood-n','tray-wood-r','table','table-n','table-r'];
 const settled=await Promise.allSettled(names.map(name=>loader.loadAsync(`${ROOM}${name}.webp`)));
 const loaded=settled.flatMap(r=>r.status==='fulfilled'?[r.value]:[]),dispose=()=>loaded.forEach(t=>t.dispose());
                                                          
 if(loaded.length!==names.length){dispose();throw new Error('tray room textures unavailable');}
 loaded.forEach((t,i)=>{t.wrapS=t.wrapT=RepeatWrapping;t.magFilter=LinearFilter;t.minFilter=LinearMipmapLinearFilter;t.anisotropy=anisotropy;t.colorSpace=[0,2,5].includes(i)?SRGBColorSpace:NoColorSpace;});
 const [sand,normal,wood,woodNormal,woodRoughness,map,tableNormal,roughness]=loaded;sand.repeat.set(3,2);normal.repeat.set(3,2);
 return {tray:{id:'room',sand,normal,wood,woodNormal,woodRoughness},table:{map,normal:tableNormal,roughness},dispose};
}
                                                                                            
export function useTrayTextures(rich:boolean):{tray:TrayTextures;table?:TableTextures}{
 const {gl,invalidate}=useThree();const [plain]=useState(createTrayTextures);const [room,setRoom]=useState<RoomTextures>();
 useEffect(()=>{const anisotropy=Math.min(8,gl.capabilities.getMaxAnisotropy());for(const map of [plain.sand,plain.normal,plain.wood])map.anisotropy=anisotropy;return()=>plain.dispose();},[plain,gl]);
 useEffect(()=>{if(!rich)return;let live=true,set:RoomTextures|undefined;
  loadRoomTextures(Math.min(8,gl.capabilities.getMaxAnisotropy())).then(r=>{if(!live){r.dispose();return;}set=r;setRoom(r);invalidate();}).catch(()=>{/* keep the procedural look */});
  return()=>{live=false;setRoom(undefined);set?.dispose();};},[rich,gl,invalidate]);
 return useMemo(()=>room?{tray:room.tray,table:room.table}:{tray:{id:'plain',...plain}},[room,plain]);
}
                                                                                               
export function loadRoomProbe():Promise<DataTexture>{return new HDRLoader().loadAsync(ROOM+'room.hdr');}

                                                                                                                                            
export function grainUv(geometry:BufferGeometry,config:Pick<TrayConfig,'shape'>,size:{x:number;z:number}){
 const g=geometry.index?geometry.toNonIndexed():geometry,p=g.getAttribute('position'),uv=g.getAttribute('uv');if(g!==geometry)geometry.dispose();
 for(let t=0;t<p.count;t+=3){
  const cx=(p.getX(t)+p.getX(t+1)+p.getX(t+2))/3,cz=(p.getZ(t)+p.getZ(t+1)+p.getZ(t+2))/3;
  const [ax,az]=railDirection(config.shape,size,cx,cz);
  for(let k=t;k<t+3;k++){const x=p.getX(k),z=p.getZ(k),along=x*ax+z*az,across=-x*az+z*ax;uv.setXY(k,along/3.4,(Math.abs(across)+p.getY(k))/1.5);}
 }
 uv.needsUpdate=true;return g;
}
                                                                        
export function railDirection(shape:TrayConfig['shape'],size:{x:number;z:number},x:number,z:number):[number,number]{
 if(shape==='circle'){const r=Math.hypot(x,z)||1;return [-z/r,x/r];}
 if(shape==='octagon'){const a=Math.round(Math.atan2(z,x)/(Math.PI/4))*Math.PI/4;return [-Math.sin(a),Math.cos(a)];}
 return Math.abs(z)-size.z/2>Math.abs(x)-size.x/2?[1,0]:[0,1];
}

export type TableTray={x:number;halfX:number;halfZ:number;shape:TrayConfig['shape']};
                                                                                                                                
export const TABLE={margin:3.2,fade:7.5};
const SHAPE:Record<TrayConfig['shape'],number>={rect:0,square:0,circle:1,octagon:2};
export function TrayTable({textures,trays,y,background}:{textures:TableTextures;trays:TableTray[];y:number;background:string}){
 const {invalidate}=useThree();
 const uniforms=useMemo(()=>({uTrays:{value:[new Vector4(),new Vector4()]},uShapes:{value:[0,0]},uReach:{value:new Vector4()},uRoom:{value:new Color()}}),[]);
 const left=Math.min(...trays.map(t=>t.x-t.halfX)),right=Math.max(...trays.map(t=>t.x+t.halfX)),depth=Math.max(...trays.map(t=>t.halfZ));
 const width=(right-left)/2+TABLE.margin+TABLE.fade,length=depth+TABLE.margin+TABLE.fade,middle=(left+right)/2;
 useEffect(()=>{trays.forEach((t,i)=>{uniforms.uTrays.value[i].set(t.x,0,t.halfX,t.halfZ);uniforms.uShapes.value[i]=SHAPE[t.shape];});uniforms.uReach.value.set(middle,0,width,length);uniforms.uRoom.value.set(background);invalidate();});
 const compile=useMemo(()=>(shader:WebGLProgramParametersWithUniforms)=>{Object.assign(shader.uniforms,uniforms);
  shader.vertexShader=shader.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 vTable;')
   // Planks run left to right; one tile of the board is 11 units (about 80 cm).
   .replace('#include <uv_vertex>',`#include <uv_vertex>\n{vec4 t=modelMatrix*vec4(position,1.0);vTable=t.xz;}\n#ifdef USE_MAP\n vMapUv=vTable/11.0;\n#endif\n#ifdef USE_NORMALMAP\n vNormalMapUv=vTable/11.0;\n#endif\n#ifdef USE_ROUGHNESSMAP\n vRoughnessMapUv=vTable/11.0;\n#endif`);
  shader.fragmentShader=shader.fragmentShader.replace('#include <common>',`#include <common>
varying vec2 vTable;uniform vec4 uTrays[2];uniform int uShapes[2];uniform vec4 uReach;uniform vec3 uRoom;
float trayGap(vec4 t,int shape){vec2 p=abs(vTable-t.xy);
 if(shape==1)return length(p)-t.z;if(shape==2)return max(max(p.x,p.y),(p.x+p.y)*0.70710678)-t.z;
 vec2 q=p-t.zw;return length(max(q,0.0))+min(max(q.x,q.y),0.0);}`)
   // Soft contact shade where a tray meets the table (the sun's own shadow map adds the directional part).
   .replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
 float shade=1.0;for(int i=0;i<2;i++){float d=max(trayGap(uTrays[i],uShapes[i]),0.0);shade*=1.0-0.50*exp(-d*3.2)-0.22*exp(-d*0.8);}
 reflectedLight.directDiffuse*=mix(shade,1.0,0.35);reflectedLight.indirectDiffuse*=shade;reflectedLight.indirectSpecular*=shade;`)
   .replace('#include <opaque_fragment>',`float reach=length((vTable-uReach.xy)/uReach.zw);float melt=smoothstep(0.52,0.98,reach);
 #include <opaque_fragment>
 gl_FragColor.a=1.0-melt;`);
 },[uniforms]);
 return <mesh position={[middle,y,0]} rotation={[-Math.PI/2,0,0]} receiveShadow raycast={()=>null} renderOrder={-1} userData={{sandtrayTable:true}}>
  <planeGeometry args={[width*2,length*2]}/>
  <meshStandardMaterial map={textures.map} color="#dfe6ee" normalMap={textures.normal} normalScale={[.6,.6]} roughnessMap={textures.roughness} roughness={1} transparent depthWrite={false} envMapIntensity={.9} onBeforeCompile={compile} customProgramCacheKey={()=>'tray-table-v1'}/>
 </mesh>;
}
