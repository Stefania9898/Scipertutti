// Estrae l'elenco dei comprensori da index.html (uso: node extract.js index.html out.json)
const fs=require('fs');const s=fs.readFileSync(process.argv[2],'utf8');
function grab(name){const i=s.indexOf('const '+name+'=');if(i<0)throw new Error('manca '+name);let j=s.indexOf('=',i)+1;while(s[j]===' ')j++;
 if(s.startsWith('/*',j))j=s.indexOf('*/',j)+2;
 const open=s[j],close=open==='{'?'}':']';let d=0,k=j,q=null;for(;k<s.length;k++){const c=s[k];if(q){if(c==='\\'){k++;continue}if(c===q)q=null;continue}if(c==='"'||c==="'"||c==='`'){q=c;continue}if(c===open)d++;else if(c===close){d--;if(!d)break}}
 return eval('('+s.slice(j,k+1)+')')}
const T=null,AB="";const RG=grab('RG'),STATIONS=grab('STATIONS'),VKM=grab('VKM'),SCUOLE=grab('SCUOLE');
const out=[];const seen=new Set();const sc=s=>((SCUOLE.S||{})[s]||[]).map(x=>x.n);
for(const r in RG){for(const c of (RG[r].list||[])){if(seen.has(c.s))continue;seen.add(c.s);out.push({s:c.s,n:c.n,reg:RG[r].nome,km:c.km,sc:sc(c.s)})}}
for(const st of STATIONS){if(!seen.has(st.id)){seen.add(st.id);out.push({s:st.id,n:st.nome,reg:"Valle d'Aosta",km:VKM[st.id],sc:sc(st.id)})}}
fs.writeFileSync(process.argv[3],JSON.stringify(out));console.log('comprensori',out.length);
