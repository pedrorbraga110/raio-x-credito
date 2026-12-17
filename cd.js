/* CreditDash: comum a todas as abas.
   - navegação por seção (o menu vem pronto no HTML; aqui só marca a aba atual e põe o botão de busca)
   - busca global (Ctrl+K ou ⌘K): emissores, debêntures, fundos, gestores e abas, a partir de dados/busca.json
   - favoritos (watchlist) guardados no aparelho (localStorage 'creditdash-fav')
   - "Dados de DD/MM" sempre no canto do título (CD.asof)
   - botão Excel (.xlsx de verdade) acima de toda tabela e números alinhados à direita
   - CD.deb(): base de debêntures da aba Debêntures, aberta com a chave que a própria aba guardou no aparelho (sem chave, nada de rating ou spread aparece) */
(function(){
'use strict';
const W=window,Dc=document,CD=W.CD=W.CD||{};
const esc=CD.esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const norm=CD.norm=s=>String(s||'').normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
const nf=CD.nf=(v,d=2)=>v==null||!isFinite(v)?'–':(+v).toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d});
CD.pct=(v,d=2)=>v==null||!isFinite(v)?'–':nf(v,d)+'%';
/* R$ sem casas: bi só a partir de R$ 10 bi, senão mi (ou mil); sinal − tipográfico antes do R$ */
CD.brl=v=>{if(v==null||!isFinite(v))return'–';const a=Math.abs(v),s=v<0?'−':'';return s+(a>=1e10?'R$ '+nf(a/1e9,0)+' bi':a>=1e6?'R$ '+nf(a/1e6,0)+' mi':a>=1e3?'R$ '+nf(a/1e3,0)+' mil':'R$ '+nf(a,0))};
/* variação com sinal explícito (+0,12 / −0,05 / 0,00) */
CD.sgn=(v,d=2)=>v==null||!isFinite(v)?'–':Math.abs(v)<.5*10**-d?nf(0,d):(v>0?'+':'−')+nf(Math.abs(v),d);
CD.dmy=s=>{if(!s)return'';s=String(s);if(/^\d{4}-\d{2}-\d{2}/.test(s))return s.slice(8,10)+'/'+s.slice(5,7)+'/'+s.slice(0,4);return s};
CD.isoOf=s=>{s=String(s||'');if(/^\d{2}\/\d{2}\/\d{4}/.test(s))return s.slice(6,10)+'-'+s.slice(3,5)+'-'+s.slice(0,2);return s.slice(0,10)};
CD.dias=s=>{const t=Date.parse(CD.isoOf(s)+'T12:00:00');return isFinite(t)?Math.round((Date.now()-t)/864e5):null};
/* densidade: "compacto" (padrão) ou "confortável", lembrada no aparelho */
const DK='creditdash-dens';CD.dens=()=>{let v=null;try{v=localStorage.getItem(DK)}catch(e){}return v==='conf'?'conf':'compacto'};
Dc.documentElement.dataset.dens=CD.dens();
const page=(location.pathname.split('/').pop()||'index.html').toLowerCase();
CD.page=page;

/* ---------- favoritos ---------- */
const FK='creditdash-fav';
const favs=()=>{try{const a=JSON.parse(localStorage.getItem(FK)||'[]');return Array.isArray(a)?a:[]}catch(e){return[]}};
CD.fav={
  list:favs,
  id:o=>o.cnpj?String(o.cnpj).replace(/\D/g,'').padStart(14,'0'):'cd:'+o.cd,
  has(o){const i=CD.fav.id(o);return favs().some(x=>x.id===i)},
  toggle(o){const i=CD.fav.id(o);let a=favs();if(a.some(x=>x.id===i))a=a.filter(x=>x.id!==i);else a.push({id:i,n:o.n,cd:o.cd||null,cnpj:o.cnpj?String(o.cnpj).replace(/\D/g,'').padStart(14,'0'):null});try{localStorage.setItem(FK,JSON.stringify(a))}catch(e){}W.dispatchEvent(new CustomEvent('cd-fav'));return a.some(x=>x.id===i)},
  /* botão estrela: CD.fav.button({n,cd,cnpj}) devolve o HTML; o clique é tratado aqui */
  button(o){const on=CD.fav.has(o);return`<button type="button" class="cdstar" aria-pressed="${on}" data-fav='${esc(JSON.stringify({n:o.n,cd:o.cd||null,cnpj:o.cnpj||null}))}'><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 17l-5.4 2.9 1.1-6.1-4.5-4.2 6.1-.8z" fill="${on?'currentColor':'none'}" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg><span>${on?'Nos favoritos':'Favoritar'}</span></button>`}
};
/* watchlist de papéis (códigos de debêntures), guardada no aparelho */
const PK='creditdash-papeis';const paps=()=>{try{const a=JSON.parse(localStorage.getItem(PK)||'[]');return Array.isArray(a)?a:[]}catch(e){return[]}};
CD.pap={list:paps,has:c=>paps().includes(c),toggle(c){let a=paps();a=a.includes(c)?a.filter(x=>x!==c):[...a,c];try{localStorage.setItem(PK,JSON.stringify(a))}catch(e){}W.dispatchEvent(new CustomEvent('cd-pap'));return a.includes(c)}};
CD.fichaHref=o=>o.cd?'companhias.html#c-'+o.cd:'companhias.html#e-'+String(o.cnpj||'').replace(/\D/g,'').padStart(14,'0');
Dc.addEventListener('click',e=>{const b=e.target.closest('.cdstar[data-fav]');if(b){const o=JSON.parse(b.dataset.fav);const on=CD.fav.toggle(o);b.outerHTML=CD.fav.button(o);return}
  const a=e.target.closest('a[data-ficha]');if(a){try{localStorage.setItem('rx-tab','ger')}catch(x){}}});

/* ---------- base de debêntures (protegida por senha na aba Debêntures) ---------- */
CD.deb=()=>CD._deb||(CD._deb=(async()=>{
  const u8=x=>Uint8Array.from(atob(x),c=>c.charCodeAt(0));
  const gun=async b=>JSON.parse(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).text());
  let t;try{t=await fetch('debentures.html',{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.text()})}catch(e){return{st:'erro'}}
  const m=t.match(/const P='([^']*)'/);if(!m||!m[1])return{st:'erro'};
  const P=m[1];
  if(!P.startsWith('ENC1:'))return{st:'ok',d:await gun(u8(P))};
  let sv=null;try{sv=JSON.parse(localStorage.getItem('creditdash-chave'))}catch(e){}
  const[,,x]=P.split(':'),r=u8(x),salt=r.slice(0,16),iv=r.slice(16,28),ct=r.slice(28);
  if(!sv||sv.s!==btoa(String.fromCharCode(...salt)))return{st:'trancado'};
  try{const k=await crypto.subtle.importKey('raw',u8(sv.k),'AES-GCM',false,['decrypt']);return{st:'ok',d:await gun(new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv},k,ct)))}}catch(e){return{st:'trancado'}}
})());
/* destrava a área restrita sem sair da página: mesma derivação da aba Debêntures (PBKDF2 → AES-GCM); guarda só a chave derivada */
CD.destrava=async pw=>{
  const u8=x=>Uint8Array.from(atob(x),c=>c.charCodeAt(0)),b64=a=>btoa(String.fromCharCode(...a));
  const t=await fetch('debentures.html',{cache:'no-cache'}).then(r=>r.text());const m=t.match(/const P='(ENC1:[^']*)'/);if(!m)return false;
  const[,it,x]=m[1].split(':'),r=u8(x),salt=r.slice(0,16),iv=r.slice(16,28),ct=r.slice(28);
  const raw=new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt,iterations:+it},await crypto.subtle.importKey('raw',new TextEncoder().encode(pw),'PBKDF2',false,['deriveBits']),256));
  try{await crypto.subtle.decrypt({name:'AES-GCM',iv},await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['decrypt']),ct)}catch(e){return false}
  try{localStorage.setItem('creditdash-chave',JSON.stringify({s:b64(salt),k:b64(raw)}))}catch(e){}
  CD._deb=null;return true};
CD.trancado=(o)=>`<form class="cdlock" data-cdlock><p class="mut">Spread, rating e negócios ficam na área restrita. Digite a senha para liberar neste aparelho (vale também para a aba Debêntures).</p><p style="display:flex;gap:6px;flex-wrap:wrap;align-items:center"><input type="password" autocomplete="current-password" aria-label="Senha da área restrita" placeholder="Senha" style="min-height:34px;padding:4px 10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font:inherit"><button type="submit" class="tema" style="min-height:34px">Liberar</button><span class="mut sm" role="status"></span></p></form>`;
document.addEventListener('submit',async e=>{const f=e.target.closest('form[data-cdlock]');if(!f)return;e.preventDefault();const i=f.querySelector('input'),m=f.querySelector('[role=status]');if(!i.value)return;m.textContent='Abrindo…';
  let ok=false;try{ok=await CD.destrava(i.value)}catch(x){}
  if(ok){m.textContent='Liberado. Recarregando…';location.reload()}else{m.textContent='Senha incorreta.';i.select()}});

/* ---------- dados compartilhados ---------- */
const JS={};CD.json=u=>JS[u]||(JS[u]=fetch(u,{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.json()}).catch(()=>null));
/* Radar de Ofertas (mesmo endereço github.io): lê a versão publicada */
CD.radar=()=>CD._rad||(CD._rad=fetch('../radar-de-ofertas/',{cache:'no-cache'}).then(r=>r.text()).then(t=>{const m=t.match(/<script type="text\/plain" id="raw">([\s\S]*?)<\/script>/);if(!m)return null;
  const raw=m[1].trim().split('\n---\n'),dic={};raw[0].split('\n').forEach(l=>{const i=l.indexOf('=');dic[l.slice(0,i)]=l.slice(i+1).split('|')});
  const AB={'~F':'FUNDO DE INVESTIMENTO EM DIREITOS CREDITÓRIOS','~I':'FUNDO DE INVESTIMENTO IMOBILIÁRIO','~R':'RESPONSABILIDADE LIMITADA','~S':'SECURITIZADORA','~V':'FUNDO DE INVESTIMENTO'};
  const ex=s=>s.replace(/~[FIRSV]/g,x=>AB[x]).replace(/\s+/g,' ').trim(),dt=s=>s?('20'+s.slice(0,2)+'-'+s.slice(2,4)+'-'+s.slice(4,6)):'';
  const at=(t.match(/Dados de ([^<"]{6,40})/)||[])[1]||'';
  const L=raw[1].split('\n').map(l=>{const c=l.split('|');const S=(c[11]||'').split('^').filter(Boolean).map(x=>{const q=x.split('~');return{n:q[0],v:+q[1]||0,ix:q[2]||'',tx:q[3]||'',ve:q[4]||''}});const f=S.find(x=>x.tx)||S[0]||{};
    return{id:c[0],req:dt(c[1]),st:(dic.st||[])[+c[2]]||'',tipo:(dic.tp||[])[+c[3]]||'',em:ex(c[4]||''),ld:(dic.ld||[])[+c[5]]||'',vol:+c[9]||0,ns:+c[10]||0,tx:f.tx||'',ix:f.ix||'',ve:f.ve||''}});
  return{L,at}}).catch(()=>null));
/* agenda de eventos das debêntures (scripts/agenda_base.py): series{código: ...prêmio} e eventos[[data, código, evento, valor_rs, pct_saldo]] */
CD.agenda=()=>CD._age||(CD._age=fetch('dados/agenda_base.json.gz',{cache:'no-cache'}).then(r=>{if(!r.ok)throw 0;return r.arrayBuffer()}).then(b=>{const u=new Uint8Array(b);return u[0]===0x1f&&u[1]===0x8b?new Response(new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'))).json():JSON.parse(new TextDecoder().decode(u))}).catch(()=>null));
/* nome para comparar: sem acento, sem S.A., Ltda., Cia. */
const nrm=CD.nrm=s=>norm(s).replace(/\b(s a|sa|ltda|cia|companhia|em recuperacao judicial|holding|participacoes|e participacoes)\b/g,' ').replace(/\s+/g,' ').trim();
const temNome=(txt,n)=>{n=nrm(n);if(n.length<4)return false;return(' '+nrm(txt)+' ').includes(' '+n+' ')};
CD.temNome=temNome;
/* tudo que a base tem de um emissor o={n,rs,cd,cnpj} */
CD.papeisDe=(o,cad,deb)=>{const cn=o.cnpj?String(o.cnpj).replace(/\D/g,'').padStart(14,'0'):'',n=nrm(o.n),r=new Set();
  if(cad)for(const[c,k]of Object.entries(cad.d))if((cn&&k[1]===cn)||(n&&nrm(k[0])===n))r.add(c);
  if(deb)for(const b of deb.B){const bc=((b.s||{}).cnpj||'').replace(/\D/g,'').padStart(14,'0');if((o.cd&&b.cd===o.cd)||(cn&&bc===cn))r.add(b.c)}
  return r};
CD.ofertasDe=(o,rad)=>{if(!rad)return[];const rs=nrm(o.rs),n=o.n;return rad.L.filter(x=>{const e=nrm(x.em);return(rs&&e===rs)||(rs&&rs.length>8&&e.startsWith(rs))||temNome(x.em,n)}).sort((a,b)=>b.req.localeCompare(a.req))};
CD.noticiasDe=(o,mor)=>{if(!mor)return[];const out=[];for(const d of mor.dias||[]){for(const k of['empresas','cvm']){for(const it of d[k]||[]){const e=it.e||'';if(nrm(e)===nrm(o.n)||temNome(e,o.n)||(o.rs&&it.rs&&nrm(it.rs)===nrm(o.rs)))out.push({d:d.d,e,r:it.r,tipo:it.tipo||'',l:it.l||(it.f&&it.f[0]&&it.f[0].l)||'',f:it.f&&it.f[0]?it.f[0].f:(it.tipo||'CVM')})}}}return out};
/* spread × duration (mesmo método da aba): spread = a + b·ln(duration), outliers fora; setor com 6+ papéis tem curva própria; barato/caro fora de ±1 desvio robusto */
const med=v=>{const a=v.slice().sort((x,y)=>x-y),n=a.length;return n?(n%2?a[(n-1)/2]:(a[n/2-1]+a[n/2])/2):0};CD.med=med;
const rsd=v=>{const m=med(v);return 1.4826*med(v.map(x=>Math.abs(x-m)))};const cv=(f,x)=>f.a+f.b*Math.log(Math.max(x,.1));
function fit(P){if(P.length<3)return null;const ym=med(P.map(p=>p.y)),ys=Math.max(rsd(P.map(p=>p.y)),.15);let Q=P.filter(p=>Math.abs(p.y-ym)<=3*ys),f=null;if(Q.length<3)Q=P;
  for(let k=0;k<4;k++){if(Q.length<3)break;const lx=Q.map(p=>Math.log(Math.max(p.x,.1))),mx=lx.reduce((s,v)=>s+v,0)/lx.length,my=Q.reduce((s,p)=>s+p.y,0)/Q.length;let sxx=0,sxy=0;Q.forEach((p,i)=>{sxx+=(lx[i]-mx)**2;sxy+=(lx[i]-mx)*(p.y-my)});const b=sxx>1e-9?sxy/sxx:0;f={a:my-b*mx,b};
    const s=rsd(P.map(p=>p.y-cv(f,p.x))),Q2=P.filter(p=>Math.abs(p.y-cv(f,p.x))<=2.5*Math.max(s,.05));if(Q2.length===Q.length)break;Q=Q2}
  if(f)f.s=rsd(P.map(p=>p.y-cv(f,p.x)));return f}
CD.matriz=deb=>{if(!deb)return null;if(deb._mx)return deb._mx;const U=deb.B.filter(b=>!b.sa&&b.ix==='IPCA SPREAD'&&b.dur!=null&&b.dur/252>=.5&&b.spi!=null).map(b=>({b,x:b.dur/252,y:b.spi/100,st:b.st||'Sem setor'}));
  const FM=fit(U),G={};U.forEach(p=>(G[p.st]=G[p.st]||[]).push(p));const FS={};
  if(FM)for(const k in G){const P=G[k],sp=P.length?Math.max(...P.map(p=>p.x))-Math.min(...P.map(p=>p.x)):0;let f=P.length>=6&&sp>=1.5?fit(P):null;if(!f||f.b<=-3||f.b>=3){f={a:FM.a+med(P.map(p=>p.y-cv(FM,p.x))),b:FM.b};f.s=P.length>2?rsd(P.map(p=>p.y-cv(f,p.x))):FM.s}FS[k]=f}
  const R={};U.forEach(p=>{const f=FS[p.st]||FM;if(!f)return;const fy=cv(f,p.x),r=p.y-fy,tol=Math.max(f.s||0,.05);R[p.b.c]={fy,r,k:r>tol?1:r<-tol?-1:0}});
  return deb._mx={R,FM,FS,U}};
/* variação do spread na janela da base (p.p.): último ponto menos o primeiro do histórico */
CD.dSpread=b=>{const h=b&&b.hs;if(!h||h.length<2)return null;return h[h.length-1][1]-h[0][1]};
CD.sinal=k=>k===1?'<span class="sg b" title="Spread acima da curva de pares (mais de 1 desvio)">barato</span>':k===-1?'<span class="sg c" title="Spread abaixo da curva de pares (mais de 1 desvio)">caro</span>':'';

/* ---------- Banco Central: API ao vivo no navegador, com reserva em dados/bcb.json (coleta/bcb.py) ---------- */
const bcbVivo=async u=>{const ac=new AbortController(),t=setTimeout(()=>ac.abort(),7000);try{const r=await fetch(u,{signal:ac.signal});if(!r.ok)throw 0;return await r.json()}finally{clearTimeout(t)}};
CD.bcbRes=()=>CD.json('dados/bcb.json');
/* lista do SGS no formato da API ([{data,valor}]): a API ao vivo, ou a reserva quando a API falha ou vem com data mais antiga que a reserva */
CD.sgs=async(n,k)=>{const di=x=>x.data.split('/').reverse().join('-'),hj=new Date().toISOString().slice(0,10);
  const res=async()=>{const R=await CD.bcbRes();const L=(R&&R.sgs&&R.sgs[n]||[]).filter(x=>di(x)<=hj).sort((a,b)=>di(a)<di(b)?-1:1);return L.length?{L:L.slice(-k),gen:R.gen}:null};
  let V=null;try{const L=await bcbVivo(`https://api.bcb.gov.br/dados/serie/bcdata.sgs.${n}/dados/ultimos/${k}?formato=json`);if(Array.isArray(L)&&L.length)V=L.slice().sort((a,b)=>di(a)<di(b)?-1:1)}catch(e){}
  const C=await res().catch(()=>null);
  if(V&&(!C||di(V.at(-1))>=di(C.L.at(-1))))return V;
  if(!C)throw new Error('Banco Central sem resposta');CD.bcbReserva=C.gen;return C.L};
/* itens da PTAX (OData CotacaoMoedaPeriodo, campo value); sem a API, a reserva */
CD.ptax=async u=>{try{const j=await bcbVivo(u);if(!j||!j.value||!j.value.length)throw 0;return j.value}
  catch(e){const R=await CD.bcbRes();if(!R||!R.ptax||!R.ptax.length)throw e;CD.bcbReserva=R.gen;return R.ptax}};

/* ---------- dados de DD/MM ---------- */
CD.asof=(txt,velho)=>{const go=()=>{const h=Dc.querySelector('.hero');if(!h)return;let s=h.querySelector('.cdasof');if(!s){s=Dc.createElement('span');s.className='cdasof';h.appendChild(s)}s.textContent=txt;s.classList.toggle('velho',!!velho)};Dc.readyState==='loading'?Dc.addEventListener('DOMContentLoaded',go):go()};
/* data (aaaa-mm-dd, dd/mm/aaaa ou aaaamm) -> "Dados de dd/mm/aaaa" */
CD.asofData=(d,pre='Dados de',lim=4)=>{const M=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];let s=String(d||'');
  if(/^\d{6}$/.test(s))return CD.asof(pre.replace(/de$/,'de')+' '+M[+s.slice(4)-1]+'/'+s.slice(0,4));
  const iso=CD.isoOf(s);CD.asof(pre+' '+CD.dmy(iso),(CD.dias(iso)||0)>lim)};

/* ---------- Excel (.xlsx) ---------- */
const crcT=(()=>{const t=new Uint32Array(256);for(let n=0;n<256;n++){let c=n;for(let k=0;k<8;k++)c=c&1?0xEDB88320^(c>>>1):c>>>1;t[n]=c>>>0}return t})();
const crc=b=>{let c=0xFFFFFFFF;for(let i=0;i<b.length;i++)c=crcT[(c^b[i])&255]^(c>>>8);return(c^0xFFFFFFFF)>>>0};
function zip(files){const te=new TextEncoder(),parts=[],cen=[];let off=0;
  for(const[name,str]of files){const nm=te.encode(name),dt=te.encode(str),c=crc(dt);
    const h=new DataView(new ArrayBuffer(30));h.setUint32(0,0x04034b50,true);h.setUint16(4,20,true);h.setUint16(6,0x0800,true);h.setUint16(8,0,true);h.setUint32(14,c,true);h.setUint32(18,dt.length,true);h.setUint32(22,dt.length,true);h.setUint16(26,nm.length,true);
    parts.push(new Uint8Array(h.buffer),nm,dt);
    const ce=new DataView(new ArrayBuffer(46));ce.setUint32(0,0x02014b50,true);ce.setUint16(4,20,true);ce.setUint16(6,20,true);ce.setUint16(8,0x0800,true);ce.setUint32(16,c,true);ce.setUint32(20,dt.length,true);ce.setUint32(24,dt.length,true);ce.setUint16(28,nm.length,true);ce.setUint32(42,off,true);
    cen.push(new Uint8Array(ce.buffer),nm);off+=30+nm.length+dt.length}
  const cs=cen.reduce((s,a)=>s+a.length,0),e=new DataView(new ArrayBuffer(22));e.setUint32(0,0x06054b50,true);e.setUint16(8,files.length,true);e.setUint16(10,files.length,true);e.setUint32(12,cs,true);e.setUint32(16,off,true);
  return new Blob([...parts,...cen,new Uint8Array(e.buffer)],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'})}
const xe=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])).replace(/[\x00-\x08\x0b\x0c\x0e-\x1f]/g,'');
/* "1.234,56" "12,34%" "(1.234)" "−0,50" "2,10x" -> número; textos com escala (mi, bi) ficam como texto */
CD.numBR=s=>{s=String(s).trim().replace(/−/g,'-');if(!s||/[a-wyzA-WYZ]{2,}/.test(s.replace(/R\$|bps?|p\.?p\.?/g,'')))return null;
  const m=s.match(/^\(?([+-]?)\s*(?:R\$\s*)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d+))?\s*(%|x|bps?|p\.?p\.?|d)?\)?$/);if(!m)return null;
  let v=parseFloat(m[2].replace(/\./g,'')+(m[3]?'.'+m[3]:''));if(m[1]==='-'||/^\(.*\)$/.test(s))v=-v;return v};
CD.xlsx=(rows,nome)=>{const col=i=>{let s='';i++;while(i){const r=(i-1)%26;s=String.fromCharCode(65+r)+s;i=Math.floor((i-1)/26)}return s};
  const sd=rows.map((r,ri)=>`<row r="${ri+1}">`+r.map((v,ci)=>{const ref=col(ci)+(ri+1),n=ri>0&&typeof v!=='number'?CD.numBR(v):(typeof v==='number'?v:null);
    return n!=null&&isFinite(n)?`<c r="${ref}"><v>${n}</v></c>`:v==null||v===''?'':`<c r="${ref}" t="inlineStr"${ri===0?' s="1"':''}><is><t xml:space="preserve">${xe(v)}</t></is></c>`}).join('')+'</row>').join('');
  const ws=`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews><sheetData>${sd}</sheetData></worksheet>`;
  const f=[['[Content_Types].xml','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>'],
    ['_rels/.rels','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>'],
    ['xl/workbook.xml','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="CreditDash" sheetId="1" r:id="rId1"/></sheets></workbook>'],
    ['xl/_rels/workbook.xml.rels','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'],
    ['xl/styles.xml','<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders><cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="2"><xf/><xf fontId="1" applyFont="1"/></cellXfs></styleSheet>'],
    ['xl/worksheets/sheet1.xml',ws]];
  const a=Dc.createElement('a');a.href=URL.createObjectURL(zip(f));a.download=(nome||'creditdash')+'.xlsx';Dc.body.appendChild(a);a.click();setTimeout(()=>{URL.revokeObjectURL(a.href);a.remove()},1000)};
const cellTxt=c=>{const k=c.cloneNode(true);k.querySelectorAll('.sr,svg,button').forEach(x=>x.remove());k.querySelectorAll('br').forEach(b=>b.replaceWith(' · '));return k.textContent.replace(/\s+/g,' ').replace(/ · $/,'').trim()};
CD.tableRows=t=>{const R=[];for(const tr of t.rows){if(tr.hidden||tr.closest('tfoot.cdskip'))continue;R.push([...tr.cells].map(cellTxt))}return R};
const nomeArq=t=>{const h=(t.closest('section,.card,.box,div')||Dc).querySelector('h2,h3');const base=(Dc.title.replace(/^CreditDash\s*·\s*/,'')||'creditdash')+(h&&h.textContent.trim()&&!t.closest('.hero')?' - '+h.textContent.trim():'');return('CreditDash - '+base).normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^\w .,()-]+/g,' ').replace(/\s+/g,' ').trim().slice(0,90)};

/* ---------- tabelas: botão Excel + números à direita ---------- */
const NUMRX=/^[(+\-−]?\s*(R\$\s*)?(\d{1,3}(\.\d{3})+|\d+)(,\d+)?\s*(%|x|bps?|p\.?p\.?|mi|bi|mil|d|anos)?\)?$/;
let tid=0;const rules=new Map();
function enhance(){
  for(const t of Dc.querySelectorAll('table')){
    if(t.closest('.cdk-bg')||t.dataset.cdx==='0')continue;
    const body=t.tBodies[0];if(!body||body.rows.length<2)continue;
    if(!t.id)t.id='cdt'+(++tid);
    if(!t.dataset.cdx){t.dataset.cdx='1';const box=t.closest('.scroll')||t;const d=Dc.createElement('div');d.className='cdx';d.innerHTML='<button type="button" title="Copiar a tabela inteira para colar no Excel">Copiar</button><button type="button" title="Baixar esta tabela em Excel">Excel ⤓</button>';d.firstChild.onclick=()=>CD.copiar(CD.tableRows(t),'Tabela copiada');d.lastChild.onclick=()=>CD.xlsx(CD.tableRows(t),nomeArq(t));box.parentNode.insertBefore(d,box)}
    /* colunas numéricas: amostra das primeiras linhas */
    const rs=[...body.rows].slice(0,25),nc=Math.max(...rs.map(r=>r.cells.length));const cols=[];
    for(let i=0;i<nc;i++){let n=0,t2=0;for(const r of rs){const c=r.cells[i];if(!c||c.colSpan>1)continue;const x=c.textContent.trim();if(!x||/^[–—-]$/.test(x))continue;t2++;if(NUMRX.test(x))n++}if(t2&&n/t2>=.6)cols.push(i+1)}
    const k=cols.join(',');if(rules.get(t.id)!==k)rules.set(t.id,k)}
  let css='';for(const[id,k]of rules){if(!k||!Dc.getElementById(id))continue;css+=k.split(',').map(i=>`#${id} td:nth-child(${i}),#${id} th:nth-child(${i})`).join(',')+'{text-align:right}'}
  let st=Dc.getElementById('cdnum');if(!st){st=Dc.createElement('style');st.id='cdnum';Dc.head.appendChild(st)}
  const full=css?`@media(min-width:601px){:root:not([data-formato=cel]) ${css.replace(/\}(?=.)/g,'} :root:not([data-formato=cel]) ')}}`:'';if(st.textContent!==full)st.textContent=full}
let tmr=0;const later=()=>{clearTimeout(tmr);tmr=setTimeout(enhance,250)};

/* ---------- navegação ---------- */
function marca(){const nav=Dc.querySelector('nav.gnav');if(!nav)return;
  if(page==='debentures.html'){const mx=/^#matriz$/i.test(location.hash);nav.querySelectorAll('a[data-k]').forEach(a=>{const on=a.dataset.k===(mx?'matriz':'debentures');a.classList.toggle('on',on);on?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current')})}}
function navBusca(){const hd=Dc.querySelector('header.brand');if(!hd||hd.querySelector('.cdk'))return;
  const mac=/Mac|iPhone|iPad/.test(navigator.platform||navigator.userAgent);
  const b=Dc.createElement('button');b.type='button';b.className='cdk';b.setAttribute('aria-label','Buscar emissor, código, fundo ou gestor');b.innerHTML=`<svg width="15" height="15" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M15.5 15.5l5 5" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg><span class="t">Buscar</span><kbd>${mac?'⌘':'Ctrl'} K</kbd>`;b.onclick=abre;const f=hd.querySelector('#formato,#tema');f?hd.insertBefore(b,f):hd.appendChild(b);
  /* densidade: alterna compacto / confortável */
  const dz=Dc.createElement('button');dz.type='button';dz.className='tema cddens';const pd=()=>{const c=Dc.documentElement.dataset.dens==='compacto';dz.innerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 10h16M4 14h16M4 18h16" stroke="currentColor" stroke-width="2" fill="none"/></svg><span class="tema-l">${c?'Compacto':'Confortável'}</span>`;dz.title=c?'Mudar para o modo confortável (linhas maiores)':'Mudar para o modo compacto (mais linhas na tela)';dz.setAttribute('aria-pressed',c)};pd();
  dz.onclick=()=>{const v=Dc.documentElement.dataset.dens==='compacto'?'conf':'compacto';Dc.documentElement.dataset.dens=v;try{localStorage.setItem(DK,v)}catch(e){}pd();W.dispatchEvent(new Event('resize'))};
  f?hd.insertBefore(dz,f):hd.appendChild(dz)}

/* ---------- busca global ---------- */
const PAGS=[['Início','index.html','o que mudou hoje'],['Morning','morning.html','notícias do dia'],['Curva','curva.html','juros pré, real e implícita'],['Mercado','mercado.html','cotações'],['Ofertas','ofertas.html','primário: ofertas na CVM'],['Debêntures','debentures.html','base e negócios'],['Spread × duration','debentures.html#matriz','matrix pricing'],['Ativos bancários','bancarios.html','LF, CDB e DPGE'],['Companhias','companhias.html','financeiros das cias abertas'],['Comparar','companhias.html#cmp','empresas lado a lado'],['Fundos','fundos.html','captação e PL'],['Detentores','detentores.html','quem carrega cada papel']];
let IX=null,box=null,sel=0,itens=[];
const carrega=()=>IX||(IX=fetch('dados/busca.json',{cache:'no-cache'}).then(r=>r.json()).then(j=>{
  j.E.forEach(e=>{e.h=norm([e[1],e[2],e[3],e[4]].join(' '));e.hn=norm(e[1])});j.D.forEach(d=>d.h=norm(d[0]));j.F.forEach(f=>f.h=norm(f[0]+' '+f[1]));j.Gh=j.G.map(norm);CD._ix=j;return j}).catch(()=>null));
function abre(){if(!box){box=Dc.createElement('div');box.className='cdk-bg';box.hidden=true;box.innerHTML='<div class="cdk-box" role="dialog" aria-modal="true" aria-label="Busca"><input type="search" placeholder="Emissor, código da debênture, fundo ou gestor" aria-label="Buscar" autocomplete="off" spellcheck="false"><div class="cdk-r" role="listbox"></div><div class="cdk-f"><span>↑ ↓ para escolher</span><span>Enter abre</span><span>Esc fecha</span></div></div>';Dc.body.appendChild(box);
    const i=box.querySelector('input');i.addEventListener('input',()=>{sel=0;busca()});
    i.addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();sel=Math.max(0,Math.min(itens.length-1,sel+(e.key==='ArrowDown'?1:-1)));pinta()}else if(e.key==='Enter'){const a=itens[sel];if(a){e.preventDefault();a.click()}}});
    box.addEventListener('click',e=>{if(e.target===box)fecha()});
    box.querySelector('.cdk-r').addEventListener('click',e=>{const a=e.target.closest('a');if(!a)return;if(a.dataset.ficha!=null)try{localStorage.setItem('rx-tab','ger')}catch(x){}const u=new URL(a.href,location.href);if(u.pathname===location.pathname&&u.hash){e.preventDefault();fecha();if(location.hash===u.hash)W.dispatchEvent(new HashChangeEvent('hashchange'));else location.hash=u.hash}else fecha()})}
  box.hidden=false;const i=box.querySelector('input');i.value='';sel=0;busca();i.focus();carrega().then(()=>busca())}
function fecha(){if(box)box.hidden=true}
CD.busca=abre;
function busca(){const R=box.querySelector('.cdk-r'),q=norm(box.querySelector('input').value),toks=q.split(' ').filter(Boolean);
  const grp=(t,L)=>L.length?`<h4>${t}</h4>`+L.join(''):'';
  const it=(href,b,s,i,f)=>`<a href="${esc(href)}" role="option"${f?' data-ficha':''}><b>${esc(b)}</b><span>${esc(s||'')}</span><i>${esc(i||'')}</i></a>`;
  const em=e=>it(CD.fichaHref({cd:e[5],cnpj:e[4]}),e[1],[e[3],e[2]!==e[1]?e[2]:''].filter(Boolean).join(' · '),e[5]?'ficha':'ficha · sem DFP',1);
  let h='';
  if(!toks.length){const F=favs();h+=grp('Favoritos',F.map(f=>it(CD.fichaHref(f),f.n,'','ficha',1)));h+=grp('Abas',PAGS.map(p=>it(p[1],p[0],p[2],'aba')));}
  else{const ok=s=>toks.every(t=>s.includes(t));const sc=(hn,h2)=>(hn.startsWith(q)?0:(' '+hn).includes(' '+toks[0])?1:2)+(h2.length/1e4);
    const P=PAGS.filter(p=>ok(norm(p[0]+' '+p[2])));
    const j=CD._ix;
    if(j){const E=j.E.filter(e=>ok(e.h)).sort((a,b)=>sc(a.hn,a.h)-sc(b.hn,b.h)||(b[6]||0)-(a[6]||0)).slice(0,8);
      const Dd=toks.length===1&&q.length>=3?j.D.filter(d=>d.h.startsWith(q.replace(/ /g,''))).slice(0,6):[];
      const Fu=q.length>=3?j.F.filter(f=>ok(f.h)).sort((a,b)=>(b[3]||0)-(a[3]||0)).slice(0,6):[];
      const G=q.length>=3?j.G.map((g,i)=>[g,j.Gh[i]]).filter(g=>ok(g[1])).slice(0,4):[];
      h+=grp('Emissores',E.map(em));
      h+=grp('Debêntures',Dd.map(d=>{const e=j.E[d[1]];return it('debentures.html#'+d[0].toLowerCase(),d[0],e?e[1]:'',d[2]||'papel')}));
      h+=grp('Fundos',Fu.map(f=>it('fundos.html#q='+encodeURIComponent(f[2]||f[0]),f[0],f[1],CD.brl((f[3]||0)*1e6))));
      h+=grp('Gestores',G.map(g=>it('detentores.html#q='+encodeURIComponent(g[0]),g[0],'debêntures que carrega','detentores')));}
    else h+='<p class="vz">Carregando o índice…</p>';
    h+=grp('Abas',P.map(p=>it(p[1],p[0],p[2],'aba')));
    if(j&&!h.includes('<a '))h='<p class="vz">Nada encontrado. Tente o nome comercial, a razão social, o CNPJ ou o código (ex.: PETR26).</p>'}
  R.innerHTML=h;itens=[...R.querySelectorAll('a')];pinta()}
function pinta(){itens.forEach((a,i)=>a.classList.toggle('on',i===sel));const a=itens[sel];if(a)a.scrollIntoView({block:'nearest'})}
const _c=carrega;CD.indice=()=>_c().then(j=>{CD._ix=j;return j});
Dc.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='k'||e.key==='K')){e.preventDefault();if(box&&!box.hidden)fecha();else{abre();CD.indice().then(()=>{if(box&&!box.hidden)busca()})}}else if(e.key==='Escape'&&box&&!box.hidden){fecha()}});

/* ---------- atalhos de teclado e copiar linhas ---------- */
const AT=[['Ctrl K','busca global (emissor, papel, fundo, gestor)'],['/','busca da aba'],['↑ ↓ ou j k','linha anterior / seguinte da tabela'],['Enter','abre a linha'],['Shift + clique','marca linhas para copiar'],['Ctrl C','copia as linhas marcadas (cola no Excel)'],['Esc','limpa a marcação, fecha janelas e, nas abas com filtros, limpa os filtros'],['?','esta lista']];
CD.atalhos=extra=>{if(extra)AT.push(...extra)};
const digitando=e=>{const t=e.target;return t&&(t.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))};
let hb=null;function ajuda(){if(!hb){hb=Dc.createElement('div');hb.className='cdk-bg';hb.hidden=true;hb.addEventListener('click',e=>{if(e.target===hb)hb.hidden=true});Dc.body.appendChild(hb)}
  hb.innerHTML=`<div class="cdk-box cdhelp" role="dialog" aria-modal="true" aria-label="Atalhos"><h3>Atalhos de teclado</h3><table>${AT.map(([k,v])=>`<tr><td><kbd>${esc(k)}</kbd></td><td>${esc(v)}</td></tr>`).join('')}</table><p class="mut">Esc fecha.</p></div>`;hb.hidden=!hb.hidden}
const toast=t=>{let el=Dc.getElementById('cdtoast');if(!el){el=Dc.createElement('div');el.id='cdtoast';el.setAttribute('role','status');Dc.body.appendChild(el)}el.textContent=t;el.className='on';clearTimeout(el._t);el._t=setTimeout(()=>el.className='',1800)};CD.toast=toast;
const tsv=rows=>rows.map(r=>r.map(v=>String(v).replace(/[\t\n]/g,' ')).join('\t')).join('\n');
CD.copiar=async(rows,msg)=>{try{await navigator.clipboard.writeText(tsv(rows));toast(msg||`Copiado: ${rows.length-1} ${rows.length-1===1?'linha':'linhas'}`)}catch(e){toast('O navegador não deixou copiar')}};
const linhasDe=t=>[...t.rows].filter(r=>!r.hidden&&r.offsetParent!==null&&r.closest('tbody')&&!r.querySelector('td[colspan]'));
Dc.addEventListener('click',e=>{if(!e.shiftKey)return;const tr=e.target.closest&&e.target.closest('tbody tr');if(!tr||tr.closest('.cdk-bg'))return;e.preventDefault();e.stopPropagation();(W.getSelection&&W.getSelection().removeAllRanges());tr.classList.toggle('cdpick');const n=Dc.querySelectorAll('tr.cdpick').length;toast(n?`${n} ${n>1?'linhas marcadas':'linha marcada'}: Ctrl C copia`:'Nenhuma linha marcada')},true);
Dc.addEventListener('copy',e=>{const P=[...Dc.querySelectorAll('tr.cdpick')];if(!P.length)return;const sel=W.getSelection&&String(W.getSelection());if(sel&&sel.trim())return;const t=P[0].closest('table');const hd=t.tHead&&t.tHead.rows[0]?[[...t.tHead.rows[0].cells].map(cellTxt)]:[];
  e.preventDefault();e.clipboardData.setData('text/plain',tsv([...hd,...P.filter(r=>r.closest('table')===t).map(r=>[...r.cells].map(cellTxt))]));toast(`Copiado: ${P.length} ${P.length>1?'linhas':'linha'}`)});
Dc.addEventListener('keydown',e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;
  if(e.key==='Escape'){if(hb&&!hb.hidden){hb.hidden=true;return}if(box&&!box.hidden)return;Dc.querySelectorAll('tr.cdpick').forEach(r=>r.classList.remove('cdpick'));if(digitando(e))e.target.blur();W.dispatchEvent(new CustomEvent('cd-esc'));return}
  if(digitando(e))return;
  if(e.key==='?'){e.preventDefault();ajuda();return}
  if(e.key==='/'){const i=[...Dc.querySelectorAll('input[type=search]')].find(x=>!x.closest('.cdk-bg')&&x.offsetParent!==null);if(i){e.preventDefault();i.focus();i.select()}return}
  const dn=e.key==='ArrowDown'||e.key==='j',up=e.key==='ArrowUp'||e.key==='k';if(!dn&&!up)return;
  const tr=Dc.activeElement&&Dc.activeElement.closest&&Dc.activeElement.closest('tbody tr');if(!tr)return;
  let n=tr;do{n=dn?n.nextElementSibling:n.previousElementSibling}while(n&&(n.hidden||n.tabIndex<0&&!n.hasAttribute('tabindex')));if(!n)return;
  e.preventDefault();if(!n.hasAttribute('tabindex'))n.tabIndex=-1;n.focus({preventScroll:false});n.scrollIntoView({block:'nearest'});n.dispatchEvent(new CustomEvent('cd-row',{bubbles:true}))});

/* ---------- #q=texto: preenche a busca da aba ---------- */
function hashQ(){const m=location.hash.match(/^#q=(.+)$/);if(!m)return;const v=decodeURIComponent(m[1]);
  const i=[...Dc.querySelectorAll('input[type=search]')].find(x=>!x.closest('.cdk-bg'));if(!i)return;
  const set=()=>{if(i.value!==v)i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}))};set();[400,1200,2500,5000].forEach(t=>setTimeout(set,t))}

function init(){navBusca();marca();enhance();hashQ();
  if(page==='mercado.html')CD.asof('Ao vivo · B3 com cerca de 15 min de atraso');
  const b=Dc.querySelector('.cdk');if(b)b.onclick=()=>{abre();CD.indice().then(()=>{if(box&&!box.hidden)busca()})};
  new MutationObserver(later).observe(Dc.body,{childList:true,subtree:true});W.addEventListener('hashchange',marca);Dc.addEventListener('click',e=>{if(e.target.closest&&e.target.closest('#tbBase,#tbMx'))setTimeout(marca,0)})}
Dc.readyState==='loading'?Dc.addEventListener('DOMContentLoaded',init):init();
})();
