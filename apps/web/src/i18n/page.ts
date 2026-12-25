                                                                                                                     
                                                                                                                                     
                                                                                                                        
export const SHOWN_ATTRIBUTES=['aria-label','title','placeholder','alt','aria-description','aria-valuetext','aria-roledescription'] as const;
const SKIP='[translate="no"],script,style,textarea,noscript';
export function watchPage(root:HTMLElement){
 const texts=new WeakMap<Text,string>(),attributes=new WeakMap<Element,Map<string,string>>();
 let translate:((text:string,sense?:string)=>string)|null=null;
 const source=(node:Text)=>texts.get(node)??node.data;
                                                                                                                                            
 function sentence(first:Text){
  const run:Text[]=[];for(let node:Node|null=first;node&&node.nodeType===Node.TEXT_NODE;node=node.nextSibling)run.push(node as Text);
  const from=run.map(source),joined=from.join('');const to=translate?translate(joined,first.parentElement?.dataset.sense):joined;
  if(to===joined){run.forEach((node,i)=>{if(node.data!==from[i])node.data=from[i];texts.delete(node);});return;}
  run.forEach((node,i)=>{texts.set(node,from[i]);const next=i?'':to;if(node.data!==next)node.data=next;});
 }
 function texted(element:Element){for(let node=element.firstChild;node;node=node.nextSibling)if(node.nodeType===Node.TEXT_NODE&&node.previousSibling?.nodeType!==Node.TEXT_NODE)sentence(node as Text);}
 function attributed(element:Element,name:string){
  const from=attributes.get(element)?.get(name)??element.getAttribute(name);if(from===null)return;const to=translate?translate(from):from;
  if(to===from)attributes.get(element)?.delete(name);else{let kept=attributes.get(element);if(!kept)attributes.set(element,kept=new Map());kept.set(name,from);}
  if(element.getAttribute(name)!==to)element.setAttribute(name,to);
 }
 function tree(element:Element){
  if(element.closest(SKIP))return;
  const walker=document.createTreeWalker(element,NodeFilter.SHOW_ELEMENT,node=>(node as Element).matches(SKIP)?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_ACCEPT);
  for(let node:Node|null=element;node;node=walker.nextNode()){const at=node as Element;texted(at);for(const name of SHOWN_ATTRIBUTES)if(at.hasAttribute(name))attributed(at,name);}
 }
 function changed(records:MutationRecord[]){
  const parents=new Set<Element>(),named=new Map<Element,Set<string>>(),added=new Set<Element>();
                                                                                                                                         
  for(const record of records){
   if(record.type==='characterData'){texts.delete(record.target as Text);if(record.target.parentElement)parents.add(record.target.parentElement);}
   else if(record.type==='attributes'){const element=record.target as Element,name=record.attributeName!;attributes.get(element)?.delete(name);(named.get(element)??named.set(element,new Set()).get(element)!).add(name);}
   else{parents.add(record.target as Element);for(const node of record.addedNodes)if(node.nodeType===Node.ELEMENT_NODE)added.add(node as Element);}
  }
  for(const element of added)if(element.isConnected)tree(element);
  for(const element of parents)if(element.isConnected&&!element.closest(SKIP))texted(element);
  for(const [element,names] of named)if(element.isConnected&&!element.closest(SKIP))for(const name of names)attributed(element,name);
 }
 const observer=new MutationObserver(records=>{changed(records);observer.takeRecords();});
 return {
                                     
  use(next:((text:string,sense?:string)=>string)|null){
   const watching=translate!==null;if(watching)changed(observer.takeRecords());translate=next;
   if(next&&!watching)observer.observe(root,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:[...SHOWN_ATTRIBUTES]});
   tree(root);if(next)observer.takeRecords();else observer.disconnect();
  },
 };
}
