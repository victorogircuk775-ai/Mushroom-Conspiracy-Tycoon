// Віддає всі дані гри як JSON: картинки в base64 і таблиці.
//
// Розбирати chapter2_60.html регулярками не варто — там і `ім'я: "b64"`,
// і `["ім'я","b64"]`, і картинки, зібрані циклом у Image. Тому гру просто
// відкриваємо в браузері й забираємо готові словники.
//
//   node tools/unity_dump.js && python3 tools/unity_export.py dump.json
//
const {chromium}=require('/opt/node22/lib/node_modules/playwright');
const fs=require('fs');
const G='file:///home/user/Mushroom-Conspiracy-Tycoon/chapter2_60.html';
(async()=>{
  const b=await chromium.launch({executablePath:'/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
    args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
  const p=await b.newPage({viewport:{width:900,height:600}});
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  await p.goto(G); await p.waitForTimeout(4000);
  const d=await p.evaluate(()=>{
    const imgs=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>
      [k, (v && v.src ? v.src.split(',')[1] : v)]));
    const safe=o=>JSON.parse(JSON.stringify(o, (k,v)=>typeof v==="function"?undefined:v));
    return {
      b64:{
        sheets: SHEETS_B64, npc: NPC_B64, shop: SHOP_B64, item: ITEM_B64,
        foe: imgs(FOE_SHEETS), critter: imgs(CRITTER_SHEETS),
      },
      sfx: SFX_B64,
      data:{
        OBJECTS: safe(OBJECTS), ITEMS: safe(ITEMS), THOUGHTS: safe(THOUGHTS),
        NPC_INFO: safe(NPC_INFO), SHOP_STOCK: safe(SHOP_STOCK),
        SHOP_TITLE: safe(SHOP_TITLE), SHOP_GREET: safe(SHOP_GREET),
        ORC_KIND: safe(ORC_KIND), CRITTERS: safe(CRITTERS),
        PLACES: PLACES.map(x=>({name:x.name, ...safe(x)})),
        TILE: typeof TILE!=="undefined"?TILE:null,
        ZOOM: typeof ZOOM!=="undefined"?ZOOM:null,
      },
      sizes: Object.fromEntries(Object.entries({...SHEETS_B64}).map(([k])=>[k,null])),
    };
  });
  fs.writeFileSync('dump.json', JSON.stringify(d));
  console.log('помилки:', errs.length?errs:'немає',
    '| аркушів:', Object.keys(d.b64.sheets).length,
    'npc:', Object.keys(d.b64.npc).length,
    'предметів:', Object.keys(d.b64.item).length,
    'ворогів:', Object.keys(d.b64.foe).length,
    'звірят:', Object.keys(d.b64.critter).length,
    'звуків:', Object.keys(d.sfx).length);
  await b.close();
})();
