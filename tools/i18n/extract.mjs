// I18N-01 (2026-12-25): every Chinese text the web app can show, as translation keys. `{0}` stands for a value filled in at run time.
// Used by the coverage test (tests/i18n.test.ts): a new text without a translation fails there.
import ts from 'typescript';
import {readFileSync,readdirSync} from 'node:fs';
import {join,relative,sep} from 'node:path';
const CJK=/[\u3400-\u9fff]/;
export const tidy=text=>text.replace(/\s+/g,' ').trim();
/** JSX drops line breaks with the indentation around them, and keeps spaces inside a line. */
const jsxText=raw=>raw.split(/\r?\n/).map((line,i,all)=>{let t=line;if(i>0)t=t.replace(/^\s+/,'');if(i<all.length-1)t=t.replace(/\s+$/,'');return t;}).filter(Boolean).join(' ');
export function keysOf(file,source){
 const tree=ts.createSourceFile(file,source,ts.ScriptTarget.Latest,true,file.endsWith('x')?ts.ScriptKind.TSX:ts.ScriptKind.TS),found=new Map();
 const add=(key,node)=>{key=tidy(key);if(CJK.test(key)&&!found.has(key))found.set(key,tree.getLineAndCharacterOfPosition(node.getStart()).line+1);};
 const plain=node=>ts.isStringLiteral(node)||ts.isNoSubstitutionTemplateLiteral(node);
 const plus=node=>ts.isBinaryExpression(node)&&node.operatorToken.kind===ts.SyntaxKind.PlusToken;
 const flat=node=>ts.isParenthesizedExpression(node)&&plus(node.expression)?flat(node.expression):plus(node)?[...flat(node.left),...flat(node.right)]:[node];
 const pattern=parts=>{let n=0;return parts.map(p=>typeof p==='string'?p:`{${n++}}`).join('');};
 const visit=node=>{
  if(ts.isImportDeclaration(node)||ts.isTypeNode(node))return;
  if(ts.isJsxElement(node)||ts.isJsxFragment(node)){
   let run=[];const flush=()=>{if(run.some(p=>typeof p==='string'&&CJK.test(p)))add(pattern(run),node);run=[];};
   for(const child of node.children){
    if(ts.isJsxText(child)){const t=jsxText(child.text);if(t)run.push(t);}
    else if(ts.isJsxExpression(child)&&child.expression){if(plain(child.expression))run.push(child.expression.text);else if(/<[A-Za-z>]/.test(child.expression.getText()))flush();else run.push(null);visit(child.expression);}
    else if(!ts.isJsxExpression(child)){flush();visit(child);}
   }
   flush();if(ts.isJsxElement(node))visit(node.openingElement);return;
  }
  if(plus(node)){const parts=flat(node);if(parts.some(p=>plain(p)&&CJK.test(p.text)||ts.isTemplateExpression(p)))add(pattern(parts.flatMap(p=>plain(p)?[p.text]:ts.isTemplateExpression(p)?[p.head.text,...p.templateSpans.flatMap(s=>[null,s.literal.text])]:[null])),node);for(const p of parts)if(!plain(p))visit(p);return;}
  if(ts.isTemplateExpression(node)){add(pattern([node.head.text,...node.templateSpans.flatMap(s=>[null,s.literal.text])]),node);for(const s of node.templateSpans)visit(s.expression);return;}
  if(plain(node)){add(node.text,node);return;}
  ts.forEachChild(node,visit);
 };
 visit(tree);return found;
}
/** Language names and the engine itself; status-tone.ts only compares words with a status, it shows none of them. */
const NOT_SHOWN=/\/i18n\/(?:engine|languages)\.ts$|\/status-tone\.ts$/;
const walk=dir=>readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(join(dir,e.name)):/\.tsx?$/.test(e.name)&&!/\.d\.ts$/.test(e.name)?[join(dir,e.name)]:[]);
export function extract(root,dirs=['apps/web/src','packages/asset-catalog/src','packages/protocol/src']){
 const all=new Map();
 for(const dir of dirs)for(const path of walk(join(root,dir))){const file=relative(root,path).split(sep).join('/');if(NOT_SHOWN.test(file))continue;
  for(const [key,line] of keysOf(file,readFileSync(path,'utf8'))){if(!all.has(key))all.set(key,[]);all.get(key).push(file+':'+line);}}
 return all;
}
if(process.argv[1]&&import.meta.url.endsWith(process.argv[1].split(sep).join('/').split('/').pop())){const all=extract(process.cwd());for(const [k,v] of all)console.log(k+'\t'+v[0]);}
