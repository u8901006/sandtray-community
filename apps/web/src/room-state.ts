                                                                                                                                           
                                                                                                  
import type {Transform} from '../../../packages/protocol/src/index';
type SceneObject={id:string;trayId?:string};
export interface LiveScene {sceneRevision:number;objects:SceneObject[]}
                                                                                                         
                                                                                                                                        
                                               
export function isStaleInfo(current:{roomId?:string;serverSeq?:number;serverNow?:number}|null|undefined,next:{roomId:string;serverSeq:number;serverNow?:number}){return !!current&&current.roomId===next.roomId&&(next.serverSeq<(current.serverSeq??0)||next.serverSeq===current.serverSeq&&(next.serverNow??0)<(current.serverNow??0));}
const TIMING=new Set(['serverSeq','serverNow','clockOffset','ready']);
const authority=(value:object)=>JSON.stringify(Object.entries(value).filter(([key,v])=>!TIMING.has(key)&&v!==undefined).sort(([a],[b])=>a<b?-1:1));
                                                                               
export function sameAuthority(a:object|null|undefined,b:object){return !!a&&authority(a)===authority(b);}
   
                                                                                                                                        
                                                                                                                                            
                      
   
export function applyScenePatch<T extends LiveScene>(scene:T|null,patch:{sceneRevision:number;upserts:SceneObject[];deletedIds:string[]}):T|null{
 if(!scene||patch.sceneRevision!==scene.sceneRevision+1||!patch.upserts.length&&!patch.deletedIds.length)return scene;
 const objects=scene.objects.filter(o=>!patch.deletedIds.includes(o.id));
 for(const object of patch.upserts){const next={...object,trayId:object.trayId??'dry'},at=objects.findIndex(o=>o.id===object.id);if(at<0)objects.push(next);else objects[at]=next;}
 return {...scene,sceneRevision:patch.sceneRevision,objects};
}
   
                                                                                                                                                
                                                                                                                                              
                                                                    
   
export function afterTakeover<T extends {revision:number}>(seen:T,stopped:T|undefined):T{return stopped&&stopped.revision===seen.revision+1?stopped:seen;}
                                                                                                                                   
                                                             
export function reapplyChange(seen:Transform,wanted:Transform,now:Transform,dragged:boolean):Transform{
 return {position:dragged?wanted.position:wanted.position.map((v,i)=>v===seen.position[i]?now.position[i]:v) as Transform['position'],
  rotation:wanted.rotation.every((v,i)=>v===seen.rotation[i])?now.rotation:wanted.rotation,scale:wanted.scale===seen.scale?now.scale:wanted.scale};
}
                                                                                                                                          
export function mergeTraySceneRevision<T extends LiveScene>(scene:T|null,sceneRevision:number,live:boolean):T|null{
 if(!scene||scene.sceneRevision>=sceneRevision||live&&sceneRevision!==scene.sceneRevision+1)return scene;
 return {...scene,sceneRevision};
}
