                                                                                                     
import {useState} from 'react';
import {setLanguage,useFailedLanguage,useLanguage} from './index';
import {LANGUAGES,LOAD_FAILED,type Language} from './languages';
import './picker.css';
export function LanguagePicker({className=''}:{className?:string}){
 const language=useLanguage(),failed=useFailedLanguage(),[busy,setBusy]=useState(false);
 return <label className={'language-picker '+className} data-failed={failed??undefined} title="語言（只改變你的畫面）">
  <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="7.25"/><path d="M2.75 10h14.5M10 2.75c2.4 2.1 3.4 4.5 3.4 7.25s-1 5.15-3.4 7.25c-2.4-2.1-3.4-4.5-3.4-7.25s1-5.15 3.4-7.25Z"/></svg>
  <select aria-label="語言" value={language} disabled={busy} onChange={e=>{setBusy(true);void setLanguage(e.target.value as Language).finally(()=>setBusy(false));}}>
   {LANGUAGES.map(l=><option key={l.code} value={l.code} lang={l.code} translate="no">{l.label}</option>)}
  </select>
  {failed&&<span role="alert" lang={failed} translate="no">{LOAD_FAILED[failed]}</span>}
 </label>;
}
