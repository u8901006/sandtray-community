                                                                                                                                          
import {useSyncExternalStore} from 'react';
import {createTranslator,isDictionary,type Dictionary,type Translator} from './engine';
import {LANGUAGES,pickLanguage,type Language} from './languages';
import {watchPage} from './page';
import en from './locales/en.json?url';
import ja from './locales/ja.json?url';
import hans from './locales/zh-Hans.json?url';
import ko from './locales/ko.json?url';
const KEY='sandtray.language',TITLE='一方沙盤',MENU='語言';
                                                                                                                                                
                                                                              
type Foreign=Exclude<Language,'zh-Hant'>;
const FILES:Record<Foreign,string>={en,ja,'zh-Hans':hans,ko},LOAD_MS=20000;
const spoiled=new Set<Foreign>();
                                                                                                                                                 
async function load(code:Foreign):Promise<Dictionary>{
 const again=spoiled.has(code);spoiled.add(code);const answer=await fetch(FILES[code],{signal:AbortSignal.timeout(LOAD_MS),cache:again?'reload':'default'});if(!answer.ok)throw new Error('language file '+answer.status);
 const file:unknown=await answer.json();if(!isDictionary(file,[TITLE,MENU]))throw new Error('language file incomplete');spoiled.delete(code);return file;
}
let failed:Foreign|null=null,language:Language='zh-Hant',translator:Translator|null=null,asked=0,page:ReturnType<typeof watchPage>|undefined;
const listeners=new Set<()=>void>(),ready=new Map<Language,Translator>();
export const currentLanguage=()=>language;
export const languageTag=()=>LANGUAGES.find(l=>l.code===language)!.tag;
                                                                                                                 
export const shown=(text:string)=>translator?translator(text):text;
                                                                                       
export const searchable=(text:string)=>{const read=shown(text);return read===text?text:text+' '+read;};
const subscribe=(listener:()=>void)=>{listeners.add(listener);return()=>{listeners.delete(listener);};};
export function useLanguage(){return useSyncExternalStore(subscribe,currentLanguage);}
                                                                       
export function useFailedLanguage(){return useSyncExternalStore(subscribe,()=>failed);}
const tell=()=>{for(const listener of listeners)listener();};
                                                                                                                            
export async function setLanguage(next:Language,remember=true):Promise<void>{
 const run=++asked;let made=ready.get(next)??null;if(failed){failed=null;tell();}
 if(next!=='zh-Hant'&&!made){try{made=createTranslator(await load(next));ready.set(next,made);}catch{if(run===asked){failed=next;tell();}return;}}
 if(run!==asked)return;
 language=next;translator=made;if(remember){try{localStorage.setItem(KEY,next);}catch{/* private mode: the choice lasts for this page */}clearAddress();}
 document.documentElement.lang=next;document.title=shown(TITLE);(page??=watchPage(document.body)).use(made);
 tell();
}
                                                                                                                                                                      
function clearAddress(){const address=new URL(location.href);if(!address.searchParams.has('lang'))return;address.searchParams.delete('lang');history.replaceState(history.state,'',address.pathname+address.search+address.hash);}
                                                                                                                           
export async function startLanguage(){
 let stored:string|null=null;try{stored=localStorage.getItem(KEY);}catch{/* private mode */}
 const next=pickLanguage({search:location.search,stored,browser:navigator.languages??[navigator.language]});
 const chosen=new URLSearchParams(location.search).has('lang');if(next!=='zh-Hant'||chosen)await setLanguage(next,chosen);
 if((import.meta as {env?:{DEV?:boolean}}).env?.DEV)Object.assign(window,{__i18nMissing:()=>[...(translator?.missing??[])]});
}
