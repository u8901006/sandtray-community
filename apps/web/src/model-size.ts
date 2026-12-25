import {Box3,Vector3,type Mesh,type Object3D} from 'three';
                                                                                                                             
                                                                                                                          
                                                               
export const DEFAULT_DISPLAY_SIZE=1.6;
export function normalizedScale(size:{x:number;y:number;z:number},displaySize?:number):number{
 return (displaySize??DEFAULT_DISPLAY_SIZE)/Math.max(size.x,size.y,size.z);
}
                                                                                                                        
                                                                                                                        
                                                                                                                      
                                                                                                                
                                                                                                                             
export function modelBounds(root:Object3D):Box3{
 root.updateMatrixWorld(true);
 return new Box3().setFromObject(root);
}
                                                                                                                                    
                                                                                                                             
                                                                                                                                     
export function modelFloor(root:Object3D,bounds:Box3):number{
 let tilted=false,skinned=false;
 root.traverse(o=>{if(!(o as Mesh).isMesh)return;if((o as {isSkinnedMesh?:boolean}).isSkinnedMesh)skinned=true;
                                                                                                            
  const e=o.matrixWorld.elements,row=[Math.abs(e[1]),Math.abs(e[5]),Math.abs(e[9])].sort((a,b)=>b-a);if(row[1]>row[0]*1e-3)tilted=true;});
 return tilted&&!skinned?new Box3().setFromObject(root,true).min.y:bounds.min.y;
}
                                                                                                                                     
                                                                                                                                     
                                                                                                                                  
                                                                                      
export function fitToTray(instance:Object3D,wrapper:Object3D,normalize:boolean,displaySize?:number){
 if(!normalize){const size=modelBounds(instance).getSize(new Vector3());return {drawn:size.clone(),local:size};}
 const bounds=modelBounds(instance),size=bounds.getSize(new Vector3()),center=bounds.getCenter(new Vector3());const scale=normalizedScale(size,displaySize);
 if(!Number.isFinite(scale))throw new Error('Invalid model bounds');
 wrapper.scale.setScalar(scale);instance.position.sub(new Vector3(center.x,modelFloor(instance,bounds),center.z));
 return {drawn:size.clone().multiplyScalar(scale),local:size};
}
