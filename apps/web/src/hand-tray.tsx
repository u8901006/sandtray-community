import type {PointerEvent as ReactPointerEvent} from 'react';
import {resolveAsset} from '../../../packages/asset-catalog/src/index';
                                                           
export function HandTray({held,armed,busy,onArm,onGrab,onAll,onReturn}:{held:readonly string[];armed:string|undefined;busy:boolean;onArm:(id:string)=>void;onGrab:(id:string,e:ReactPointerEvent<HTMLButtonElement>)=>void;onAll:()=>void;onReturn:()=>void}){
 const name=armed&&held.includes(armed)?resolveAsset(armed)?.name:undefined;
 return <div className="hand-tray" role="group" aria-label="手邊的物件" data-testid="hand-tray"><div className="hand-head"><span>{name?`點沙面，放下「${name}」`:'點一件，再點沙面放下'}</span><button className="primary" disabled={busy} onClick={onAll}>{held.length>1?`${held.length} 件都擺進去`:'擺進去'}</button><button disabled={busy} onClick={onReturn}>放回櫃上</button></div>
  <div className="hand-items">{held.map(id=>{const a=resolveAsset(id);return a?<button key={id} aria-pressed={armed===id} aria-label={'手邊的「'+a.name+'」'} title={a.name} disabled={busy} onPointerDown={e=>onGrab(id,e)} onClick={()=>onArm(id)}>{a.thumbnail?<img src={a.thumbnail} alt="" draggable={false}/>:<b style={{color:a.color}}>{a.symbol}</b>}</button>:null;})}</div></div>;
}
