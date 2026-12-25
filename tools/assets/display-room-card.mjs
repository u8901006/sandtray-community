// DISPLAY-01：入口卡片的圖，直接拍陳列室本身。先開 dev server，再執行 node tools/assets/display-room-card.mjs <暫存 PNG>；接著轉成 card.webp。
import {chromium} from '@playwright/test';
const b=await chromium.launch({args:['--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']});const p=await (await b.newContext({viewport:{width:1440,height:900}})).newPage();
await p.goto('http://127.0.0.1:5173/');await p.locator('.viewport').getByRole('button',{name:'物件陳列室',exact:true}).click();await p.waitForFunction(()=>document.querySelector('.display-room')?.dataset.room==='ready');await p.mouse.move(720,450);await p.waitForTimeout(6000);
await p.addStyleTag({content:'.display-room *{visibility:hidden}.display-room canvas{visibility:visible!important}'});await p.screenshot({path:process.argv[2],clip:{x:405,y:165,width:630,height:300}});await b.close();
