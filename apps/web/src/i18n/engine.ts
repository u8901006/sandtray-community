                                                                                             
                                                                                                                                     
                                                                                                                        
export type Dictionary={ui:Record<string,string>;names:Record<string,string>};
export type Translator={/** sense: which meaning, where one Chinese word has several (「自然」 is a shelf and a skin tone). */(text:string,sense?:string):string;                                                           missing:Set<string>};
const table=(value:unknown):value is Record<string,string>=>typeof value==='object'&&value!==null&&!Array.isArray(value)&&Object.keys(value).length>0&&Object.values(value).every(text=>typeof text==='string');
                                                                                                                                       
export function isDictionary(value:unknown,needed:readonly string[]=[]):value is Dictionary{
 if(typeof value!=='object'||value===null)return false;const {ui,names}=value as Partial<Dictionary>;
 return table(ui)&&table(names)&&needed.every(key=>Object.prototype.hasOwnProperty.call(ui,key)&&ui[key].trim()!=='');
}
const HAN=/[\u3400-\u9fff]/;
export const hasHan=(text:string)=>HAN.test(text);
const escape=(text:string)=>text.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
const tidy=(text:string)=>text.replace(/\s+/g,' ').trim();
                                                                                                     
const JOINTS=[' — ','。','；',' · ','・','，','：','、',' '];
const DEEPEST=8;
type Pattern={strict:RegExp;loose:RegExp;greedy:RegExp;order:number[];text:string;weight:number};
const MEMO_LIMIT=20000;
export function createTranslator(dictionary:Dictionary):Translator{
 const patterns:Pattern[]=[];
 for(const [key,text] of Object.entries(dictionary.ui))if(/\{\d\}/.test(key)){const order:number[]=[];
  const source=(value:string)=>new RegExp('^'+tidy(key).split(/(\{\d\})/).map(part=>/^\{\d\}$/.test(part)?value:escape(part)).join('')+'$');
  for(const slot of key.matchAll(/\{(\d)\}/g))order.push(Number(slot[1]));
                                                                                                                    
  patterns.push({strict:source('([^「」。]*?)'),loose:source('(.*?)'),greedy:source('(.*)'),order,text,weight:key.replace(/\{\d\}/g,'').length});}
                                     
 patterns.sort((a,b)=>b.weight-a.weight);
 const memo=new Map<string,{text:string;whole:boolean}>(),missing=new Set<string>();
 const own=(table:Record<string,string>,key:string)=>Object.prototype.hasOwnProperty.call(table,key)?table[key]:undefined;
 function find(key:string,depth:number):{text:string;whole:boolean}{
  if(!hasHan(key))return {text:key,whole:true};
  const known=memo.get(key);if(known)return known;
  let result:{text:string;whole:boolean}|undefined;
  const exact=own(dictionary.ui,key)??own(dictionary.names,key);
  if(exact!==undefined)result={text:exact,whole:true};
                                               
  if(!result){const numbered=/^(.+?) (\d+)$/.exec(key);if(numbered){const name=find(numbered[1],depth+1);if(name.whole)result={text:name.text+' '+numbered[2],whole:true};}}
                                      
  if(!result&&key.includes('・')){const parts=key.split('・').map(part=>find(part,depth+1));if(parts.every(part=>part.whole))result={text:parts.map(part=>part.text).join(' · '),whole:true};}
  if(!result&&depth<DEEPEST)search:for(const kind of ['strict','loose','greedy'] as const)for(const pattern of patterns){const found=pattern[kind].exec(key);if(!found)continue;
   const values:string[]=[];let whole=true;pattern.order.forEach((slot,i)=>{const value=find(found[i+1].trim(),depth+1);values[slot]=value.text;whole&&=value.whole;});
   if(whole){result={text:pattern.text.replace(/\{(\d)\}/g,(_,slot)=>values[Number(slot)]??''),whole};break search;}}
  if(!result&&depth<DEEPEST)for(const joint of JOINTS)if(key.includes(joint)&&key!==joint){result=split(key,joint,depth);if(result)break;}
  result??={text:key,whole:false};
  if(memo.size>=MEMO_LIMIT)memo.clear();memo.set(key,result);return result;
 }
                                                                                                                                                    
 function split(key:string,joint:string,depth:number){
  const pieces=key.split(joint),out:string[]=[],mark=own(dictionary.ui,joint)??joint;
  for(let i=0;i<pieces.length;){
   let took=0;for(let n=pieces.length-i;n>1&&!took;n--){const text=own(dictionary.ui,pieces.slice(i,i+n).join(joint).trim());if(text!==undefined){out.push(text);took=n;}}
   if(!took){took=1;const piece=pieces[i].trim();
                                               
    const ended=joint==='。'&&i<pieces.length-1&&piece?find(piece+joint,depth+1):undefined;
    if(ended?.whole){out.push(ended.text);i++;if(i<pieces.length&&pieces[i].trim())out.push(' ');continue;}
    if(piece){const value=find(piece,depth+1);if(!value.whole)return undefined;out.push(value.text);}
   }
   i+=took;if(i<pieces.length)out.push(mark);
  }
  return {text:tidy(out.join('')),whole:true};
 }
                                                                                       
 function inSense(key:string,sense:string){
  const whole=own(dictionary.ui,key+'@'+sense);if(whole!==undefined)return {text:whole,whole:true};
  const at=key.indexOf('：'),label=at>0?own(dictionary.ui,key.slice(0,at)+'@'+sense):undefined;if(label===undefined)return undefined;
  const rest=find(key.slice(at+1).trim(),1);return rest.whole?{text:tidy(label+(own(dictionary.ui,'：')??'：')+rest.text),whole:true}:undefined;
 }
 const translate=((text:string,sense?:string)=>{if(!hasHan(text))return text;const key=tidy(text),found=(sense?inSense(key,sense):undefined)??find(key,0);if(!found.whole){missing.add(key);return text;}
  return (/^\s/.test(text)?' ':'')+found.text+(/\s$/.test(text)?' ':'');}) as Translator;
 translate.missing=missing;return translate;
}
