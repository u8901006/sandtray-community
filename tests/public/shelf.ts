import type {Page} from '@playwright/test';
import {categoryGroup} from '../../apps/web/src/shelf-groups';
import {assetById,licenseLabel,type CatalogAsset} from '../../packages/asset-catalog/src/index';
                                                                     
export async function openCategory(page:Page,category:string){
 await page.getByRole('button',{name:categoryGroup(category).label+'類',exact:true}).click();
 await page.getByRole('button',{name:category,exact:true}).click();
}
                                                                    
                                                              
                                           
export type PackPick={asset:CatalogAsset;original:boolean};
export function packPicks(rows:readonly {id:string;version:string;sourcePack:string}[],ids:readonly string[]):PackPick[]{
 const pick=(row:{id:string;version:string})=>{const asset=assetById.get(row.id)!;return {asset,original:asset.version===row.version};};
 const picks=ids.map(id=>{const row=rows.find(r=>r.id===id);if(!row)throw new Error(`${id} is not in this pack file`);return {pack:row.sourcePack,...pick(row)};});
 for(const pack of new Set(rows.map(r=>r.sourcePack))){
  if(picks.some(p=>p.pack===pack&&p.original))continue;
  const row=rows.find(r=>r.sourcePack===pack&&pick(r).original);
  if(!row)throw new Error(`${pack}: no shelf default is still the pack's own model`);
  picks.push({pack,...pick(row)});
 }
 return picks;
}
                                                                                    
export function creditLine({provenance:p}:CatalogAsset){return `出處：${p.author} · ${licenseLabel(p.license)}${p.requiresAttribution?` · ${p.attributionText}`:''}`;}
