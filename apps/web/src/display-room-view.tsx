import {useEffect,useLayoutEffect,useMemo,useRef,useState,type PointerEvent as ReactPointerEvent} from 'react';
import {Canvas} from '@react-three/fiber';
import {ACESFilmicToneMapping} from 'three';
import {devAssets,originalShelfName,type CatalogAsset} from '../../../packages/asset-catalog/src/index';
import {CanvasLifecycle} from './canvas-lifecycle';
import {shelfGroups} from './shelf-groups';
import {BAY_SLOTS,PAGE,ROOM_FOV,baysUsed,mixShelves,pageCount,roomView,slotsFor,toggleChosen,type Pace} from './display-room';
import {DisplayRoomScene,prefersReducedMotion} from './display-room-scene';
import {searchable,useLanguage} from './i18n';
import './display-room.css';
                                                                             
const byId=new Map(devAssets.map(a=>[a.id as string,a as CatalogAsset]));
const picture=(a:CatalogAsset)=>a.thumbnail?<img src={a.thumbnail} alt="" draggable={false}/>:<b style={{color:a.color}}>{a.symbol}</b>;
                                                                                                                
const beside=(stage:HTMLElement,tray:HTMLElement|null)=>!!tray&&tray.offsetLeft>=stage.offsetWidth-1;
export type DisplayRoomProps={assets:readonly CatalogAsset[];roomId:string|null;favourites:readonly string[];initial:readonly string[];limit:number;notice:string|null;
              onCarry:(ids:string[])=>void;                           onLeave:(ids:string[])=>void};
export function DisplayRoom({assets,roomId,favourites,initial,limit,notice,onCarry,onLeave}:DisplayRoomProps){
 const dialog=useRef<HTMLDialogElement>(null),stage=useRef<HTMLDivElement>(null),top=useRef<HTMLDivElement>(null),bottom=useRef<HTMLDivElement>(null),basket=useRef<HTMLDivElement>(null);
 const buttons=useRef(new Map<number,HTMLElement>()),drag=useRef(0),swipe=useRef<{x:number;y:number;id:number;moved:boolean}|null>(null);
 const [chosen,setChosen]=useState<string[]>(()=>initial.filter(id=>assets.some(a=>a.id===id)).slice(0,limit));
 const [group,setGroup]=useState('all'),[category,setCategory]=useState<string|null>(null),[search,setSearch]=useState(''),[page,setPage]=useState(0),[bay,setBay]=useState(0),[active,setActive]=useState<string|null>(null);
 const [message,setMessage]=useState(''),[room,setRoom]=useState<'loading'|'ready'|'plain'>('loading'),[lost,setLost]=useState(false),[box,setBox]=useState({w:1280,h:760,top:120,bottom:120});
 const reduced=useMemo(prefersReducedMotion,[]);
 useEffect(()=>{const d=dialog.current;if(d&&!d.open)d.showModal?.();},[]);
 useLayoutEffect(()=>{const measure=()=>{const s=stage.current;if(!s)return;const next={w:s.clientWidth,h:s.clientHeight,top:top.current?.offsetHeight??0,bottom:beside(s,bottom.current)?0:bottom.current?.offsetHeight??0};setBox(b=>b.w===next.w&&b.h===next.h&&b.top===next.top&&b.bottom===next.bottom?b:next);};
  measure();const watch=new ResizeObserver(measure);for(const el of [stage.current,top.current,bottom.current])if(el)watch.observe(el);return()=>watch.disconnect();},[]);
 const view=useMemo(()=>roomView(box.w,box.h,box.top,box.bottom),[box]);

 const groups=useMemo(()=>shelfGroups(assets.map(a=>a.category)),[assets]),current=groups.find(g=>g.group.id===group);
 const mixed=useMemo(()=>mixShelves(assets as readonly (CatalogAsset&{status?:string})[]),[assets]),starred=useMemo(()=>favourites.map(id=>assets.find(a=>a.id===id)).filter(a=>a!==undefined),[favourites,assets]);
 const language=useLanguage();
 const found=useMemo(()=>{const word=search.trim().toLowerCase();
  const rows:readonly CatalogAsset[]=word?mixed:group==='fav'?starred:current?assets.filter(a=>category?a.category===category:current.categories.includes(a.category)):mixed;
  return word?rows.filter(a=>(searchable(a.name)+' '+searchable(a.category)+' '+originalShelfName(a.id)).toLowerCase().includes(word)):rows;},[search,mixed,assets,starred,current,category,group,language]);
 const pages=pageCount(found.length),at=Math.min(page,pages-1),shown=useMemo(()=>{const rows=found.slice(at*PAGE,(at+1)*PAGE),slots=slotsFor(rows.length);return rows.map((asset,i)=>({asset,slot:slots[i]}));},[found,at]);
 const bays=useMemo(()=>baysUsed(shown.map(s=>s.slot)),[shown]),bayNow=bays.includes(bay)?bay:bays[0]??1,single=view.mode==='bay';
 const cabinets=(pages-1)*3+Math.max(1,baysUsed(slotsFor(found.length-(pages-1)*PAGE)).length);
 const chosenSet=useMemo(()=>new Set(chosen),[chosen]);
 const browse=(change:()=>void)=>{change();setPage(0);setBay(0);setActive(null);};
 const canBack=at>0||single&&bays.indexOf(bayNow)>0,canNext=at<pages-1||single&&bays.indexOf(bayNow)<bays.length-1;
 function step(dir:1|-1){setActive(null);
  if(single){const i=bays.indexOf(bayNow)+dir;if(i>=0&&i<bays.length){setBay(bays[i]);return;}}
  const next=at+dir;if(next<0||next>=pages)return;setPage(next);if(single){const n=Math.min(PAGE,found.length-next*PAGE),used=baysUsed(slotsFor(n));setBay(dir>0?used[0]:used[used.length-1]);}}
 useEffect(()=>{const key=(e:KeyboardEvent)=>{if((e.target as HTMLElement).tagName==='INPUT')return;if(e.key==='PageDown'){e.preventDefault();step(1);}else if(e.key==='PageUp'){e.preventDefault();step(-1);}};window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key);});

 function pick(asset:CatalogAsset,slot:number){
  const {list,full}=toggleChosen(chosen,asset.id,limit);if(full){setMessage(limit<=0?'沙盤已經放滿 100 件，先拿走幾件再來選。':`一次最多帶 ${limit} 件，可以先帶這些過去，再回來選。`);return;}
  setChosen(list);const added=list.length>chosen.length;setMessage(added?`選了「${asset.name}」，共 ${list.length} 件。`:`放回「${asset.name}」，還有 ${list.length} 件。`);
                                                                             
  const from=buttons.current.get(slot)?.getBoundingClientRect(),to=basket.current?.getBoundingClientRect();
  if(added&&asset.thumbnail&&from&&to&&!reduced&&dialog.current){const img=document.createElement('img');img.src=asset.thumbnail;img.alt='';img.className='room-flight';const d=Math.min(from.width,from.height)*.8;Object.assign(img.style,{left:from.x+from.width/2-d/2+'px',top:from.y+from.height*.4-d/2+'px',width:d+'px',height:d+'px'});dialog.current.appendChild(img);
   const x=Math.min(to.right-40,to.x+34+list.length*60)-(from.x+from.width/2),y=to.y+to.height/2-(from.y+from.height*.4);
   img.animate([{transform:'none',opacity:.95},{transform:`translate(${x*.55}px,${y*.35-24}px) scale(.8)`,opacity:.95,offset:.5},{transform:`translate(${x}px,${y}px) scale(${Math.min(1,48/d)})`,opacity:.2}],{duration:520,easing:'cubic-bezier(.4,0,.3,1)'}).finished.finally(()=>img.remove());}
 }
 function down(e:ReactPointerEvent){if(!single||e.button!==0)return;swipe.current={x:e.clientX,y:e.clientY,id:e.pointerId,moved:false};}
 function move(e:ReactPointerEvent){const s=swipe.current;if(!s||s.id!==e.pointerId)return;const dx=e.clientX-s.x;if(!s.moved&&Math.abs(dx)<10)return;
  if(!s.moved){s.moved=true;stage.current?.setPointerCapture(e.pointerId);}const edge=dx>0&&!canBack||dx<0&&!canNext;drag.current=-dx/box.w*(edge?.18:.75);invalidate.current();}
 function up(e:ReactPointerEvent){const s=swipe.current;if(!s||s.id!==e.pointerId)return;const dx=e.clientX-s.x;if(s.moved){drag.current=0;if(e.type==='pointerup'&&Math.abs(dx)>Math.min(90,box.w*.18))step(dx<0?1:-1);invalidate.current();setTimeout(()=>{if(swipe.current===s)swipe.current=null;},0);}else swipe.current=null;}
 const invalidate=useRef(()=>{});const [pace,setPace]=useState<Pace>(1);
 const chosenAssets=chosen.map(id=>byId.get(id)).filter(a=>a!==undefined),place=current?(category??current.group.label):group==='fav'?'收藏':'全部';
 return <dialog ref={dialog} className="display-room" aria-label="物件陳列室" data-testid="display-room" data-room={room} data-view={view.mode} data-pace={pace} onCancel={e=>{e.preventDefault();onLeave(chosen);}}>
  <div ref={stage} className="room-stage" onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onClickCapture={e=>{if(swipe.current?.moved){e.stopPropagation();e.preventDefault();}}}>
   <Canvas className="room-canvas" frameloop="demand" dpr={pace===3?.75:pace===2?1:[1,2]} gl={{toneMapping:ACESFilmicToneMapping,toneMappingExposure:1.05}} camera={{fov:ROOM_FOV,near:.1,far:30,position:[0,1.5,3]}} onCreated={s=>{invalidate.current=()=>s.invalidate();}} fallback={<p role="alert">這台裝置無法顯示 3D 房間，仍可用沙盤旁的物件架挑選。</p>}>
    <CanvasLifecycle onLost={()=>setLost(true)} onRestored={()=>setLost(false)}/>
    <DisplayRoomScene shown={shown} view={view} bay={bayNow} drag={drag} buttons={buttons} roomId={roomId} active={active} chosen={chosenSet} still={pace>1} onPace={p=>setPace(old=>p>old?p:old)} onReady={ok=>setRoom(ok?'ready':'plain')}/>
   </Canvas>
   <div className="room-niches" role="group" aria-label={`${place}，第 ${at+1} 頁`}>{shown.map(({asset,slot})=>{const on=chosenSet.has(asset.id),off=single&&Math.floor(slot/BAY_SLOTS)!==bayNow;
    return <button key={slot} ref={el=>{if(el)buttons.current.set(slot,el);else buttons.current.delete(slot);}} className={'room-niche'+(on?' chosen':'')} data-asset={asset.id} aria-pressed={on} aria-label={asset.name} tabIndex={off?-1:0} aria-hidden={off||undefined}
     onClick={()=>{if(off)setBay(Math.floor(slot/BAY_SLOTS));pick(asset,slot);}} onPointerEnter={e=>{if(e.pointerType!=='touch')setActive(asset.id);}} onPointerLeave={()=>setActive(a=>a===asset.id?null:a)} onFocus={e=>{if(e.currentTarget.matches(':focus-visible'))setActive(asset.id);}} onBlur={()=>setActive(a=>a===asset.id?null:a)}>
     <span className="room-check" aria-hidden="true">✓</span><span className="room-name">{asset.name}</span></button>;})}</div>
   {!found.length&&<p className="room-empty">櫃上沒有符合「{search.trim()}」的物件，換個說法找找看。</p>}
  </div>
  <div className={'room-veil'+(room==='loading'?'':' gone')} aria-hidden={room!=='loading'}><span>正在開燈…</span></div>
  <div ref={top} className="room-top">
   <div className="room-bar"><button className="room-back" onClick={()=>onLeave(chosen)}><span aria-hidden="true">←</span> 回沙盤</button><h2>物件陳列室</h2>
    <label className="room-search"><span aria-hidden="true">⌕</span><input type="search" aria-label="在陳列室找物件" placeholder="找一件物件…" value={search} onChange={e=>browse(()=>setSearch(e.target.value))}/></label></div>
   <div className="room-groups" role="group" aria-label="陳列室的大類"><button aria-pressed={!search&&group==='all'} onClick={()=>browse(()=>{setSearch('');setGroup('all');setCategory(null);})}>全部</button>
    {starred.length>0&&<button aria-pressed={!search&&group==='fav'} onClick={()=>browse(()=>{setSearch('');setGroup('fav');setCategory(null);})}>★ 收藏</button>}
    {groups.map(({group:g})=><button key={g.id} aria-pressed={!search&&group===g.id} onClick={()=>browse(()=>{setSearch('');setGroup(g.id);setCategory(null);})}>{g.label}</button>)}</div>
   {!search&&current&&current.categories.length>1&&<div className="room-kinds" role="group" aria-label={current.group.label+'的細分類'}>{current.categories.map(c=><button key={c} aria-pressed={category===c} onClick={()=>browse(()=>setCategory(category===c?null:c))}>{c}</button>)}</div>}
   {(notice||lost||room==='plain')&&<p className="room-alert" role="status">{lost?'3D 畫面暫時中斷，正在恢復。你選好的物件都還在。':notice??'房間的佈置沒有載入，物件照樣可以選。'}</p>}
  </div>
  <button className="room-turn back" aria-label="上一櫃" disabled={!canBack} onClick={()=>step(-1)}>‹</button><button className="room-turn next" aria-label="下一櫃" disabled={!canNext} onClick={()=>step(1)}>›</button>
  <div ref={bottom} className="room-bottom"><span className="room-page" data-testid="room-page">{single?`${place}・第 ${at*3+Math.max(0,bays.indexOf(bayNow))+1}／${cabinets} 櫃`:`${place}・第 ${at+1}／${pages} 頁`}</span>
   <div className="room-tray"><div ref={basket} className="room-chosen" role="group" aria-label="選好的物件">{chosenAssets.length?chosenAssets.map(a=><button key={a.id} aria-label={'放回「'+a.name+'」'} title={'放回「'+a.name+'」'} onClick={()=>{setChosen(list=>list.filter(id=>id!==a.id));setMessage(`放回「${a.name}」。`);}}>{picture(a)}<i aria-hidden="true">×</i></button>):<p>喜歡的物件，點一下就會放到這個托盤上。</p>}</div>
    <button className="primary room-carry" disabled={!chosen.length} onClick={()=>onCarry(chosen)}>{chosen.length?`帶 ${chosen.length} 件進沙盤`:'帶進沙盤'}</button></div>
   <span className="room-said" role="status">{message}</span></div>
 </dialog>;
}
