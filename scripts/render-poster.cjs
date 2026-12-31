const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright-core');
const template=path.join(__dirname,'..','templates','poster-studio.html');
const themes={'Retro Earth Tone':'earth','Kinetic Editorial':'navy','Swiss Grid':'swiss','Minimal Bold':'bold','Neo-Brutalist':'neo','Experimental Type':'experimental'};
async function main(){
  const input=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
  const destination=process.argv[3];
  if(!themes[input.style] || !input.quote_text) throw Error('Invalid poster data');
  const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{channel:'chrome'})});
  try{
    const page=await browser.newPage({viewport:{width:1200,height:900}});
    const errors=[];page.on('pageerror', e=>errors.push(e.message)); 
    await page.goto(pathToFileURL(template).href);
    await page.fill('#quote',input.quote_text);
    await page.fill('#emphasis','');
    await page.selectOption('#theme',themes[input.style]);
    const data=await page.locator('canvas').evaluate(canvas=>({width:canvas.width,height:canvas.height,quote:document.querySelector('#quote').value,png:canvas.toDataURL('image/png')}));
    if(errors.length||data.width!==1080||data.height!==1350||data.quote!==input.quote_text)throw Error('Poster validation failed: '+errors.join('; '));
    const b=Buffer.from(data.png.split(',')[1],'base64');
    if(b.length<10000||b.readUInt32BE(16)!==1080||b.readUInt32BE(20)!==1350||b.subarray(0,8).toString('hex')!=='89504e470d0a1a0a')throw Error('Invalid PNG output');
    fs.writeFileSync(destination,b,{flag:'wx'});
    console.log('Render validated: 1080×1350, exact quote, '+b.length+' bytes');
  }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1});
