// HOLIDAY-01 (Claude Opus 5.6, 2026-12-24): put the twenty objects for the holidays of Taiwan and the United States on the shelf.
// usage: node tools/assets/holidays-v1.mjs <dir with ID.glb + ID.png>
// GLBs come from tools/blender/holidays_v1.py (which borrows its kit from christmas_v1.py), the Statue of Liberty from liberty_v1.py, pictures from tools/blender/thumbs_v703.py. Writes
// packages/asset-catalog/src/holidays-v1.json and copies the files to apps/web/public/imported-assets/holidays-v1/ under their own hashes.
// `node tools/assets/holidays-v1.mjs --shots` prints the job list for thumbs_v703.py.
import fs from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
// id: [name, longest side in tray units (1 = 7.2 cm), picture turn, picture pitch]; names begin with the holiday so that searching for it finds them
const ITEMS={
 HD_LION:['春節舞獅',2.2,35,10],HD_FIRECRACKER:['春節鞭炮',1.8,12,8],HD_REDPACKET:['春節紅包與元寶',1.1,8,14],
 HD_SKYLANTERN:['元宵平安天燈',1.7,18,10],HD_TANGYUAN:['元宵花燈與湯圓',1.5,8,18],HD_TOMB:['清明掃墓・祖先之墓',2.2,12,22],
 HD_DRAGONBOAT:['端午龍舟競渡',2.8,22,20],HD_MAGPIE:['七夕鵲橋相會',2.4,8,10],HD_PUDU:['中元普渡供桌',1.8,12,20],
 HD_MOONCAKE:['中秋月餅柚子與玉兔',1.6,8,22],HD_DOUBLETEN:['國慶雙十牌樓',2.6,14,10],HD_FIREWORK:['跨年煙火',2.3,8,8],
 HD_CARNATION:['母親節康乃馨花束',1.3,10,14],HD_PUMPKIN:['萬聖節傑克南瓜燈',1.5,10,12],HD_TURKEY:['感恩節火雞',1.5,20,10],
 HD_HORN:['感恩節豐收羊角',1.7,8,20],HD_EASTER:['復活節彩蛋籃與兔子',1.3,10,20],HD_VALENTINE:['情人節玫瑰與巧克力',1.4,8,26],
 HD_STPATRICK:['聖派翠克節彩虹金罐',1.9,8,16],HD_LIBERTY:['獨立紀念日自由女神',3.2,14,8],
}
if(process.argv[2]==='--shots'){console.log(JSON.stringify(Object.entries(ITEMS).map(([id,[,,turn,pitch]])=>({id,turn,pitch}))));process.exit(0)}
const dir=process.argv[2],out='apps/web/public/imported-assets/holidays-v1/',json='packages/asset-catalog/src/holidays-v1.json',maker=id=>`tools/blender/${id==='HD_LIBERTY'?'liberty':'holidays'}_v1.py`
assert.ok(dir,'directory missing')
const sha=b=>createHash('sha256').update(b).digest('hex')
const before=new Map((fs.existsSync(json)?JSON.parse(fs.readFileSync(json,'utf8')):[]).map(r=>[r.id,r]))
fs.mkdirSync(out,{recursive:true})
const source=id=>sha(fs.readFileSync(maker(id),'utf8').replaceAll('\r\n','\n')),rows=[]
for(const [id,[name,displaySize]] of Object.entries(ITEMS)){
 const glb=fs.readFileSync(`${dir}/${id}.glb`),png=fs.readFileSync(`${dir}/${id}.png`)
 assert.equal(glb.subarray(0,4).toString(),'glTF',id);assert.equal(png.subarray(1,4).toString(),'PNG',id)
 const doc=JSON.parse(glb.subarray(20,20+glb.readUInt32LE(12)).toString('utf8')),hash=sha(glb),version='hd-'+hash.slice(0,16)
 const triangles=doc.meshes.flatMap(m=>m.primitives).reduce((n,p)=>n+doc.accessors[p.indices].count/3,0)
 assert.ok(triangles<=30000&&glb.length<=3e6,`${id} ${triangles} triangles, ${glb.length} bytes`)
 const file=`${id}-${hash.slice(0,16)}.glb`,shot=`${id}-${sha(png).slice(0,16)}.png`
 fs.writeFileSync(out+file,glb);fs.writeFileSync(out+shot,png)
 rows.push({id,name,category:'節慶',displaySize,triangles,materials:doc.materials.length,symbol:'◆',color:'#36877d',version,thumbnail:'/imported-assets/holidays-v1/'+shot,clips:[],sourcePack:'台美節日精緻系列',origin:maker(id),sourceSha256:source(id),sha256:hash,bytes:glb.length,skins:0,url:'/imported-assets/holidays-v1/'+file,license:'PROJECT-OWN',status:before.get(id)?.version===version?before.get(id).status:'IMPORTED_UNREVIEWED'})
}
// this folder belongs to this pack only: files of an earlier, never committed try are dropped
const live=new Set(rows.flatMap(r=>[r.url,r.thumbnail]).map(u=>u.split('/').pop()))
for(const f of fs.readdirSync(out))if(!live.has(f))fs.unlinkSync(out+f)
fs.writeFileSync(json,JSON.stringify(rows,null,2)+'\n')
console.log(rows.map(r=>`${r.id} ${r.name} ${r.triangles} ${(r.bytes/1e6).toFixed(2)}MB`).join('\n'))
