import animals from './animals-v2.json' with {type:'json'};
import previousAnimals from './animals-v1.json' with {type:'json'};
import previousPuppet from './dev-puppet-v1.json' with {type:'json'};
import imported from './imported-v1.json' with {type:'json'};
import blenderCity from './blendercity-v1.json' with {type:'json'};
import sunMoonLake from './sunmoonlake-v1.json' with {type:'json'};
import twScenic from './twscenic-v1.json' with {type:'json'};
import olympians from './olympians-v1.json' with {type:'json'};
import megaKits from './megakits-v1.json' with {type:'json'};
import adventure from './adventure-v1.json' with {type:'json'};
import bits from './bits-v1.json' with {type:'json'};
import houshin from './houshin-v1.json' with {type:'json'};
import userModels from './usermodels-v1.json' with {type:'json'};
import glbSymbol from './glbsymbol-v1.json' with {type:'json'};
import pocketWorld from './pocketworld-v1.json' with {type:'json'};
import polyPizza from './polypizza-v1.json' with {type:'json'};
import twFarm from './twfarm-v1.json' with {type:'json'};
import cloth from './cloth-v1.json' with {type:'json'};
                                                                                                                                     
import christmas from './christmas-v1.json' with {type:'json'};
                                                                                                                                                         
import holidays from './holidays-v1.json' with {type:'json'};
import art593 from './art-v593.json' with {type:'json'};
import shots593 from './art-shots-v593.json' with {type:'json'};
                                                                          
import art703 from './art-v703.json' with {type:'json'};
import art702 from './art-v702.json' with {type:'json'};
import shots702 from './art-shots-v702.json' with {type:'json'};
import shots703 from './art-shots-v703.json' with {type:'json'};
import art50 from './art-v50.json' with {type:'json'};
import art41 from './art-v41.json' with {type:'json'};
import art40 from './art-v40.json' with {type:'json'};
import art35 from './art-v35.json' with {type:'json'};
import art34 from './art-v34.json' with {type:'json'};
import art32 from './art-v32.json' with {type:'json'};
import art31 from './art-v31.json' with {type:'json'};
import art27 from './art-v27.json' with {type:'json'};
import art26 from './art-v26.json' with {type:'json'};
import art20 from './art-v20.json' with {type:'json'};
import art15 from './art-v15.json' with {type:'json'};
import art14 from './art-v14.json' with {type:'json'};
import art13 from './art-v13.json' with {type:'json'};
import art12 from './art-v12.json' with {type:'json'};
import art11 from './art-v11.json' with {type:'json'};
import art10 from './art-v10.json' with {type:'json'};
import art9 from './art-v9.json' with {type:'json'};
import art8 from './art-v8.json' with {type:'json'};
import art6 from './art-v6.json' with {type:'json'};
import art5 from './art-v5.json' with {type:'json'};
import art4 from './art-v4.json' with {type:'json'};
import thirdArt from './art-v3.json' with {type:'json'};
import characterNames from './characters-zh.json' with {type:'json'};
import miniNames from './mini-zh.json' with {type:'json'};
import propNames from './props-zh.json' with {type:'json'};
import sceneryNames from './scenery-zh.json' with {type:'json'};
import furnitureNames from './furniture-zh.json' with {type:'json'};
import shots16 from './art-shots-v16.json' with {type:'json'};
import shots17 from './art-shots-v17.json' with {type:'json'};
import shots18 from './art-shots-v18.json' with {type:'json'};
import shots19 from './art-shots-v19.json' with {type:'json'};
import shots21 from './art-shots-v21.json' with {type:'json'};
import shots22 from './art-shots-v22.json' with {type:'json'};
import shots23 from './art-shots-v23.json' with {type:'json'};
import shots24 from './art-shots-v24.json' with {type:'json'};
import shots25 from './art-shots-v25.json' with {type:'json'};
import shots28 from './art-shots-v28.json' with {type:'json'};
import shots29 from './art-shots-v29.json' with {type:'json'};
import shots30 from './art-shots-v30.json' with {type:'json'};
import shots33 from './art-shots-v33.json' with {type:'json'};
import shots36 from './art-shots-v36.json' with {type:'json'};
import shots37 from './art-shots-v37.json' with {type:'json'};
import shots38 from './art-shots-v38.json' with {type:'json'};
import shots39 from './art-shots-v39.json' with {type:'json'};
import shots42 from './art-shots-v42.json' with {type:'json'};
import shots43 from './art-shots-v43.json' with {type:'json'};
import shots44 from './art-shots-v44.json' with {type:'json'};
import shots45 from './art-shots-v45.json' with {type:'json'};
import shots46 from './art-shots-v46.json' with {type:'json'};
import shots47 from './art-shots-v47.json' with {type:'json'};
import shots48 from './art-shots-v48.json' with {type:'json'};
import shots49 from './art-shots-v49.json' with {type:'json'};
import furnitureShots from './art-shots-v7.json' with {type:'json'};
import thirdShots from './art-shots-v3.json' with {type:'json'};
import secondArt from './art-v2.json' with {type:'json'};
import secondShots from './art-shots-v2.json' with {type:'json'};
import refinements from './art-v1.json' with {type:'json'};
import reshoots from './art-thumbs.json' with {type:'json'};
import partsTwo from './parts-v2.json' with {type:'json'};
import parts from './parts-v1.json' with {type:'json'};
import gobkit from './gobkit-v1.json' with {type:'json'};
import {provenanceFor,provenanceIssues,WITHDRAWN_PACKS,type Provenance} from './provenance';
import type {ColorVariant} from '../../protocol/src/index';
export * from './provenance';
export type LinearRgba=readonly [number,number,number,number];
                                                                                                                                  
export type CatalogAsset={id:string;name:string;category:string;symbol:string;color:string;url:string;version:string;thumbnail?:string;displaySize?:number;clips:{id:string;name:string;durationMs:number}[];sourcePack?:string;colorVariantOriginal?:LinearRgba;provenance:Provenance};
type RawAsset=Omit<CatalogAsset,'provenance'>&{provenance?:Provenance;license?:string;author?:string};
                                                                           
                                                                           
                                                                        
export const COLOR_VARIANT_ASSET_IDS:ReadonlySet<string>=new Set([
  'IMP_ULTIMATE_Casual_Male','IMP_ULTIMATE_Casual_Female',
  'IMP_ULTIMATE_Casual2_Male','IMP_ULTIMATE_Casual2_Female',
  'IMP_ULTIMATE_Suit_Male','IMP_ULTIMATE_Suit_Female',
  'IMP_ULTIMATE_Worker_Male','IMP_ULTIMATE_OldClassy_Male',
  'IMP_ULTIMATE_Doctor_Male_Young','IMP_ULTIMATE_Soldier_Male',
  'IMP_ULTIMATE_Knight_Male','IMP_ULTIMATE_Wizard',
]);
export const ORIGINAL_SKIN_LINEAR:LinearRgba=[0.013410447165369987,0.013410447165369987,0.013410447165369987,1];
                                                                                                                         
const withProvenance=(asset:RawAsset):CatalogAsset=>({...asset,...(COLOR_VARIANT_ASSET_IDS.has(asset.id)?{colorVariantOriginal:asset.colorVariantOriginal??ORIGINAL_SKIN_LINEAR}:{}),provenance:asset.provenance??provenanceFor(asset)});
const practiceAssets:RawAsset[] = [
  {id:'DEV_ROCK',name:'圓石',category:'自然',symbol:'●',color:'#9caba3',url:'/dev-assets/rock.glb',version:'dev-v1',clips:[]},
  {id:'DEV_HOUSE',name:'小屋',category:'建築',symbol:'⌂',color:'#c59477',url:'/dev-assets/house.glb',version:'dev-v1',clips:[]},
  {id:'DEV_ARCH',name:'拱門',category:'建築',symbol:'∩',color:'#c5b697',url:'/dev-assets/arch.glb',version:'dev-v1',clips:[]},
                                                                                                  
                                                                                
  {id:'DEV_PUPPET',name:'練習玩偶',category:'練習',symbol:'♟',color:'#8d7ae5',url:'/dev-assets/puppet-v2.glb',version:'puppet-v2',clips:[{id:'clip-0',name:'待機',durationMs:1000},{id:'clip-1',name:'原地行走',durationMs:800}]},
];
const originalShelf:RawAsset[]=[...practiceAssets,...imported,...animals,...blenderCity,...sunMoonLake,...twScenic,...olympians,...megaKits,...adventure,...bits,...userModels,...glbSymbol,...pocketWorld,...polyPizza,...twFarm,...cloth,...gobkit,...parts,...partsTwo,...christmas,...holidays,...(houshin as RawAsset[])];
                                                                                             
const artVersions=[...refinements,...secondArt,...thirdArt,...art4,...art5,...art6,...art8,...art9,...art10,...art11,...art12,...art13,...art14,...art15,...art20,...art26,...art27,...art31,...art32,...art34,...art35,...art40,...art41,...art50,...art593,...art702,...(art703 as RawAsset[])];
const refinedById=new Map(artVersions.map(row=>[row.id,row]));
const reshotById=new Map([...reshoots,...secondShots,...thirdShots,...shots16,...shots17,...shots18,...shots19,...shots21,...shots22,...shots23,...shots24,...shots25,...shots28,...shots29,...shots30,...shots33,...shots36,...shots37,...shots38,...shots39,...shots42,...shots43,...shots44,...shots45,...shots46,...shots47,...shots48,...shots49,...furnitureShots,...shots593,...shots702,...(shots703 as {id:string;version:string;thumbnail:string}[])].map(row=>[row.id,row]));
const shelfNames:Record<string,string>={...furnitureNames,...sceneryNames,...characterNames,...propNames,...miniNames};
const earlierNames=new Map(originalShelf.filter(a=>shelfNames[a.id]).map(a=>[a.id,a.name]));
export function originalShelfName(id:string){return earlierNames.get(id)??'';}
const originalIds=new Set(originalShelf.map(row=>row.id));
const previousSculptures=[...originalShelf.filter(row=>refinedById.has(row.id)),...artVersions.filter(row=>refinedById.get(row.id)?.version!==row.version)];
export const devAssets:CatalogAsset[]=[
 ...[...originalShelf,...Array.from(refinedById.values()).filter(row=>!originalIds.has(row.id))].map(asset=>{
  const row=refinedById.get(asset.id)??asset;
  const shot=reshotById.get(row.id);
  return shot?.version===row.version?{...row,thumbnail:shot.thumbnail,name:shelfNames[row.id]??row.name}:shelfNames[row.id]?{...row,name:shelfNames[row.id]}:row;
 })
].map(withProvenance);
export const assetById=new Map(devAssets.map(asset=>[asset.id,asset]));
                                                                                   
export const readyAssetCount=new Set(devAssets.filter(asset=>(asset as {status?:string}).status==='ready').map(asset=>asset.id)).size;
const assetVersions=new Map<string,Map<string,CatalogAsset>>();
for(const asset of [...previousAnimals.map(withProvenance),...previousPuppet.map(withProvenance),...previousSculptures.map(withProvenance),...devAssets]){
 let versions=assetVersions.get(asset.id);if(!versions){versions=new Map();assetVersions.set(asset.id,versions);}versions.set(asset.version,asset);
}
export function resolveAsset(id:string,version?:string):CatalogAsset|undefined{return version===undefined?assetById.get(id):assetVersions.get(id)?.get(version);}
                                                                                                                          
export function validAssetVersion(id:string,version:string){const asset=resolveAsset(id,version);return asset!==undefined&&provenanceIssues(asset).length===0&&!WITHDRAWN_PACKS.has(asset.provenance.sourcePack??'');}
export function supportsColorVariants(id:string,version:string){const asset=resolveAsset(id,version);return asset!==undefined&&COLOR_VARIANT_ASSET_IDS.has(asset.id)&&asset.colorVariantOriginal!==undefined;}
export function colorVariantOriginal(id:string,version:string):LinearRgba|undefined{return resolveAsset(id,version)?.colorVariantOriginal;}
export const COLOR_VARIANT_OPTIONS:readonly ColorVariant[]=['t1','t2','t3','t4','t5','t6','orig'];
export function clipDuration(id:string,clipId:string,version?:string){return resolveAsset(id,version)?.clips.find(clip=>clip.id===clipId)?.durationMs;}
export type DevAssetId=typeof devAssets[number]['id'];
                                                                                                    
                                                                                                       
                                                                                                      
                                                                                               
                                                                                                                
                                                                                                                               
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          
export type PinnedModel={id:string;version:string;sha256:string;bytes:number;url:string;privateSource?:string};
const pinnedList:PinnedModel[]=[];const pinned=new Set<string>();
for(const raw of [...imported,...animals,...previousAnimals,...blenderCity,...sunMoonLake,...twScenic,...olympians,...megaKits,...adventure,...bits,...userModels,...glbSymbol,...pocketWorld,...polyPizza,...twFarm,...cloth,...gobkit,...parts,...partsTwo,...christmas,...holidays,...artVersions] as PinnedModel[]){const key=raw.id+'\0'+raw.version;if(pinned.has(key))continue;pinned.add(key);pinnedList.push({id:raw.id,version:raw.version,sha256:raw.sha256,bytes:raw.bytes,url:raw.url,privateSource:raw.privateSource});}
export const pinnedModels:readonly PinnedModel[]=pinnedList;
export function privateModelUrl(asset:Pick<CatalogAsset,'id'|'version'|'provenance'>,roomId:string):string|undefined{
 if(!asset.provenance.releasable||!pinned.has(asset.id+'\0'+asset.version))return undefined;
 return `/api/assets/${encodeURIComponent(asset.id)}/${encodeURIComponent(asset.version)}/model.glb?roomId=${encodeURIComponent(roomId)}`;
}
export function modelUrlFor(asset:Pick<CatalogAsset,'id'|'version'|'url'|'provenance'>,roomId:string|null|undefined):string{
 return (roomId?privateModelUrl(asset,roomId):undefined)??asset.url;
}
