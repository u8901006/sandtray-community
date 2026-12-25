import {describe,it,expect} from 'vitest';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import rows from '../packages/asset-catalog/src/christmas-v1.json';
import {devAssets,modelUrlFor,provenanceIssues,resolveAsset,validAssetVersion} from '../packages/asset-catalog/src/index';
import {resolvePrivateModel} from '../apps/worker/src/asset-delivery';
import {categoryGroup} from '../apps/web/src/shelf-groups';
import {missingLocalAssetsReason} from './runtime/local-asset-gate';

                                                                                                           
const PUBLIC='apps/web/public';
const localGate=(paths:string[],what:string):{reason?:string;error?:unknown}=>{try{return {reason:missingLocalAssetsReason(paths,what)};}catch(error){return {error};}};
const skipWithout=(ctx:{skip:(note?:string)=>void},gate:{reason?:string;error?:unknown})=>{if(gate.error)throw gate.error;if(gate.reason){console.warn(gate.reason);ctx.skip(gate.reason);}};
const GATE=localGate(rows.flatMap(r=>[PUBLIC+r.url,PUBLIC+r.thumbnail]),'christmas-v1 GLBs and thumbnails');
const view=(b:Uint8Array)=>new DataView(b.buffer,b.byteOffset,b.byteLength);

describe('christmas-v1',()=>{
 it('adds the nine missing symbols to 節慶, each findable by 「聖誕」',()=>{
  expect(rows.map(r=>r.id).sort()).toEqual(['XM_FIREPLACE','XM_NATIVITY','XM_NUTCRACKER','XM_POINSETTIA','XM_REINDEER','XM_SANTA','XM_SLEIGH','XM_SNOWGLOBE','XM_STOCKING']);
  const others=new Set(devAssets.filter(a=>!a.id.startsWith('XM_')).map(a=>a.name));
  for(const r of rows){
   expect(r.name).toContain('聖誕');expect(others.has(r.name),r.name).toBe(false);
   expect(r.category).toBe('節慶');expect(categoryGroup(r.category).id).toBe('daily');
                                                       
   expect(r.status).toBe('ready');
  }
 });
 it('is project-owned and served to rooms only at the pinned version and hash',()=>{
  for(const r of rows){
   const asset=resolveAsset(r.id)!;expect(asset.version).toBe(r.version);expect(r.version).toBe('xm-'+r.sha256.slice(0,16));
   expect(asset.provenance.license).toBe('PROJECT-OWN');expect(provenanceIssues(asset)).toEqual([]);
   expect(validAssetVersion(r.id,r.version)).toBe(true);expect(validAssetVersion(r.id,'xm-0000000000000000')).toBe(false);
   expect(resolvePrivateModel(r.id,r.version)?.sha256).toBe(r.sha256);
   expect(modelUrlFor(asset,'room-1')).toBe(`/api/assets/${r.id}/${r.version}/model.glb?roomId=room-1`);
  }
 });
 it('ships the pinned, self-contained bytes within the 3 MB / 30k triangle budget',ctx=>{skipWithout(ctx,GATE);
  for(const r of rows){
   const b=readFileSync(PUBLIC+r.url),d=JSON.parse(new TextDecoder().decode(b.subarray(20,20+view(b).getUint32(12,true))));
   expect(createHash('sha256').update(b).digest('hex'),r.id).toBe(r.sha256);expect(b.length).toBe(r.bytes);
   expect(b.length,r.id).toBeLessThanOrEqual(3_000_000);
   expect(d.buffers).toHaveLength(1);expect(d.buffers[0].uri).toBeUndefined();expect(d.images,r.id).toBeUndefined();expect(d.animations).toBeUndefined();expect(d.skins).toBeUndefined();
   let triangles=0,floor=Infinity;
   for(const p of d.meshes.flatMap((m:{primitives:unknown[]})=>m.primitives)){
    const a=d.accessors[p.attributes.POSITION];expect([...a.min,...a.max].every(Number.isFinite),r.id).toBe(true);
    floor=Math.min(floor,a.min[1]);triangles+=d.accessors[p.indices].count/3;
    const glass=/_(glass|shine)$/.test(d.materials[p.material].name);
                                                                                          
    expect(p.attributes.COLOR_0,`${r.id} ${d.materials[p.material].name}`).toBeTypeOf('number');
    expect(d.materials[p.material].alphaMode??'OPAQUE',r.id).toBe(glass?'BLEND':'OPAQUE');
   }
   expect(triangles,r.id).toBe(r.triangles);expect(triangles,r.id).toBeLessThanOrEqual(30_000);
   expect(Math.abs(floor),r.id+' stands on the sand').toBeLessThan(1e-3);
   const png=readFileSync(PUBLIC+r.thumbnail);expect([view(png).getUint32(16),view(png).getUint32(20)]).toEqual([256,256]);
  }
 });
});
