// XMAS-01 (Claude Opus 5.6, 2026-12-24): put the nine Christmas objects on the shelf. usage: node tools/assets/christmas-v1.mjs <dir with ID.glb + ID.png>
// GLBs come from tools/blender/christmas_v1.py, pictures from tools/blender/thumbs_v703.py (turns in SHOTS below). Writes
// packages/asset-catalog/src/christmas-v1.json and copies the files to apps/web/public/imported-assets/christmas-v1/ under their own hashes.
// `node tools/assets/christmas-v1.mjs --shots` prints the job list for thumbs_v703.py.
import fs from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
// id: [name, longest side in tray units (1 = 7.2 cm), picture turn, picture pitch]
const ITEMS={
 XM_SANTA:['聖誕老人',1.9,14,8],XM_REINDEER:['聖誕馴鹿・紅鼻子',1.9,48,8],XM_SLEIGH:['聖誕雪橇・滿載禮物',2.4,58,16],
 XM_FIREPLACE:['聖誕壁爐・掛著襪子',2.4,14,10],XM_SNOWGLOBE:['聖誕水晶球・雪中小屋',1.1,0,12],XM_NUTCRACKER:['聖誕胡桃鉗士兵',1.7,18,8],
 XM_NATIVITY:['聖誕馬槽・聖家',2.4,10,20],XM_POINSETTIA:['聖誕紅盆栽',1.0,10,24],XM_STOCKING:['聖誕襪・小熊與拐杖糖',1.0,16,12],
}
if(process.argv[2]==='--shots'){console.log(JSON.stringify(Object.entries(ITEMS).map(([id,[,,turn,pitch]])=>({id,turn,pitch}))));process.exit(0)}
const dir=process.argv[2],out='apps/web/public/imported-assets/christmas-v1/',json='packages/asset-catalog/src/christmas-v1.json',maker='tools/blender/christmas_v1.py'
assert.ok(dir,'directory missing')
const sha=b=>createHash('sha256').update(b).digest('hex')
const before=new Map((fs.existsSync(json)?JSON.parse(fs.readFileSync(json,'utf8')):[]).map(r=>[r.id,r]))
fs.mkdirSync(out,{recursive:true})
const source=sha(fs.readFileSync(maker,'utf8').replaceAll('\r\n','\n')),rows=[]
for(const [id,[name,displaySize]] of Object.entries(ITEMS)){
 const glb=fs.readFileSync(`${dir}/${id}.glb`),png=fs.readFileSync(`${dir}/${id}.png`)
 assert.equal(glb.subarray(0,4).toString(),'glTF',id);assert.equal(png.subarray(1,4).toString(),'PNG',id)
 const doc=JSON.parse(glb.subarray(20,20+glb.readUInt32LE(12)).toString('utf8')),hash=sha(glb),version='xm-'+hash.slice(0,16)
 const triangles=doc.meshes.flatMap(m=>m.primitives).reduce((n,p)=>n+doc.accessors[p.indices].count/3,0)
 assert.ok(triangles<=30000&&glb.length<=3e6,`${id} ${triangles} triangles, ${glb.length} bytes`)
 const file=`${id}-${hash.slice(0,16)}.glb`,shot=`${id}-${sha(png).slice(0,16)}.png`
 fs.writeFileSync(out+file,glb);fs.writeFileSync(out+shot,png)
 rows.push({id,name,category:'節慶',displaySize,triangles,materials:doc.materials.length,symbol:'◆',color:'#36877d',version,thumbnail:'/imported-assets/christmas-v1/'+shot,clips:[],sourcePack:'聖誕節慶精緻系列',origin:maker,sourceSha256:source,sha256:hash,bytes:glb.length,skins:0,url:'/imported-assets/christmas-v1/'+file,license:'PROJECT-OWN',status:before.get(id)?.version===version?before.get(id).status:'IMPORTED_UNREVIEWED'})
}
// this folder belongs to this pack only: files of an earlier, never committed try are dropped
const live=new Set(rows.flatMap(r=>[r.url,r.thumbnail]).map(u=>u.split('/').pop()))
for(const f of fs.readdirSync(out))if(!live.has(f))fs.unlinkSync(out+f)
fs.writeFileSync(json,JSON.stringify(rows,null,2)+'\n')
console.log(rows.map(r=>`${r.id} ${r.name} ${r.triangles} ${(r.bytes/1e6).toFixed(2)}MB`).join('\n'))
