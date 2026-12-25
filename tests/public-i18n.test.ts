import {describe,expect,it} from 'vitest';
import {readFileSync} from 'node:fs';
import {extract} from '../tools/i18n/extract.mjs';
import {devAssets} from '../packages/asset-catalog/src/index';
import {createTranslator,hasHan,isDictionary,type Dictionary} from '../apps/web/src/i18n/engine';
const CODES=['en','ja','zh-Hans','ko'] as const;
const read=(code:string):Dictionary=>JSON.parse(readFileSync(new URL(`../apps/web/src/i18n/locales/${code}.json`,import.meta.url),'utf8'));
const texts=[...extract(process.cwd()).keys()] as string[];
const slots=(text:string)=>(text.match(/\{\d\}/g)??[]).sort().join();
describe.each(CODES)('%s',code=>{
 const dictionary=read(code);
 it('is a whole language file with every text of the interface',()=>{
  expect(isDictionary(dictionary,['一方沙盤','語言'])).toBe(true);expect(texts.length).toBeGreaterThan(700);expect(texts).toContain('原始碼與授權');
  const senses=new Set(Object.keys(dictionary.ui).filter(key=>key.includes('@')).map(key=>key.split('@')[0]));
  expect(texts.filter(text=>!(text in dictionary.ui)&&!(text in dictionary.names)&&!senses.has(text))).toEqual([]);
  for(const [key,text] of Object.entries(dictionary.ui)){expect(text.trim(),key).not.toBe('');expect(slots(text),key).toBe(slots(key));}
 });
 it('can name every object in this release and every credit line',()=>{
  const translate=createTranslator(dictionary);
  // Eight weapons and traps still carry their pack's English name in every language.
  expect(devAssets.filter(asset=>!hasHan(asset.name)).map(asset=>asset.id).sort()).toEqual(['IMP_ARENA_weapon-rack','IMP_ARENA_weapon-spear','IMP_ARENA_weapon-sword','IMP_DUNGEON_shield-rectangle','IMP_DUNGEON_shield-round','IMP_DUNGEON_trap','IMP_DUNGEON_weapon-spear','IMP_DUNGEON_weapon-sword']);
  for(const asset of devAssets)for(const text of [asset.name,asset.category,asset.sourcePack,asset.provenance.author])if(text)translate(text);
  expect([...translate.missing]).toEqual([]);
 });
 if(code==='en'||code==='ko')it('leaves no Chinese character in any translation',()=>{expect([...Object.values(dictionary.ui),...Object.values(dictionary.names)].filter(hasHan)).toEqual([]);});
});
