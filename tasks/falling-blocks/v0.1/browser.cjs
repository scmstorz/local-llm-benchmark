// Host controller. Only the private input snapshot is served to a fresh, offline browser.
const { chromium } = require(process.argv[2]);
const fs = require("node:fs");
const input = JSON.parse(fs.readFileSync(0, "utf8"));
const home = "http://127.0.0.1:19874/";
const compact = v => String(v).slice(0,1800);
(async () => {
  const b = await chromium.launch({executablePath: process.argv[3], headless:true,
      args:["--disable-background-networking","--disable-sync","--no-first-run"]});
  try {
    let actions = input.actions;
    const [width,height] = actions[0]?.viewport || [1360,860];
    if (actions[0]?.viewport) actions=actions.slice(1);
    if (![width,height].every(x=>Number.isInteger(x)&&x>=240&&x<=2400)) throw Error("Viewport outside 240–2400");
    const ctx = await b.newContext({viewport:{width,height},offline:true,serviceWorkers:"block",acceptDownloads:false});
    const p = await ctx.newPage(), errors=[], log=[], results=[];
    p.setDefaultTimeout(1800);
    ctx.on("page",other=>{ if(other!==p)other.close().catch(()=>{}); });
    p.on("pageerror",err=>{if(errors.length<12)errors.push(compact(err));});
    p.on("console",msg=>{if(log.length<10&&msg.type()!=="debug")log.push(compact(msg.text()).slice(0,240));});
    p.on("dialog",d=>d.dismiss().catch(()=>{}));
    await ctx.route("**/*",route=>{
      const url = new URL(route.request().url());
      if (url.origin+"/" !== home) return route.abort();
      let name;
      try{name=decodeURIComponent(url.pathname.slice(1))||"index.html"}catch{return route.abort()}
      if (!Object.hasOwn(input.files,name)) {
        if(name!=="favicon.ico"&&errors.length<12)errors.push("Missing: "+name);
        return route.fulfill({status:404,body:""});
      }
      const file=input.files[name];
      return route.fulfill({contentType:file.mime,body:Buffer.from(file.data,"base64"),headers:{"Content-Security-Policy":input.csp}});
    });
    await p.goto(home,{waitUntil:"domcontentloaded",timeout:6000});
    await p.waitForTimeout(330);
    for(const a of actions){
      try{
        if("key" in a)await p.keyboard.press(a.key);
        else if("down" in a)await p.keyboard.down(a.down);
        else if("up" in a)await p.keyboard.up(a.up);
        else if("wait" in a)await p.waitForTimeout(Math.min(5000,Math.max(0,Number(a.wait))));
        else if("click" in a)Array.isArray(a.click)?await p.mouse.click(...a.click):await p.locator(a.click).first().click();
        else if("js" in a)results.push(compact(JSON.stringify(await p.evaluate(String(a.js)))));
        else throw Error("Unknown action");
      }catch(err){ if(errors.length<12)errors.push(compact(err)); }
    }
    await p.waitForTimeout(200);
    const page=await p.evaluate(()=>({
      text:document.body?.innerText.slice(0,2000),
      title:document.title,
      scrolling:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
      canvas:[...document.querySelectorAll("canvas")].slice(0,12).map(c=>[c.width,c.height]),
      controls:[...document.querySelectorAll("button,[role=button]")].slice(0,14).map(el=>(el.innerText||el.title||el.ariaLabel||"").slice(0,60))
    }));
    const png=(await p.screenshot({timeout:4500})).toString("base64");
    const viewer=await b.newPage();
    const preview=await viewer.evaluate(async data=>{
      const img=new Image();img.src="data:image/png;base64,"+data;await img.decode();
      const c=document.createElement("canvas");c.width=72;c.height=23;
      const g=c.getContext("2d");g.drawImage(img,0,0,72,23);
      let rows=[];
      for(let y=0;y<23;y++){
        let row="";
        for(let x=0;x<72;x++){
          const [r,gc,b]=g.getImageData(x,y,1,1).data;
          row+=" .:-=+*#%@"[Math.min(9,Math.floor(Math.sqrt((r*.25+gc*.6+b*.15)/256)*10))];
        }
        rows.push(row);
      }
      return rows;
    },png);
    console.log(JSON.stringify({page,errors,log,results,preview,png}));
  } finally {await b.close()}
})().catch(err=>{console.error(String(err).slice(0,500));process.exitCode=1;});
