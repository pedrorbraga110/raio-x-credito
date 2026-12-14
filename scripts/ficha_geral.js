/* ===== Visão geral: ficha única do emissor (financeiros, dívida no mercado, curva, detentores, ofertas, agenda, notícias, fatos) ===== */
const G2=(v,d=2)=>CD.nf(v,d),Gp=v=>v==null||!isFinite(v)?'–':CD.nf(v,2)+'%',Gr=v=>CD.brl(v);
const Gd=(v,s=' p.p.')=>v==null||!isFinite(v)?'–':`<span class="${v>0.005?'up':v<-0.005?'dn':''}">${v>0?'+':''}${CD.nf(v,2)}${s}</span>`;
const IXG={'IPCA+':'IPCA+','DI+':'DI+','% DI':'% DI','Pré':'Pré'};
const gstyle=`<style>.gk2{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:10px;overflow:hidden;margin:12px 0}.gk2>div{background:var(--bg);padding:12px 14px}.gk2 b{display:block;font:600 22px/1.15 'Space Grotesk',Inter,sans-serif;white-space:nowrap}.gk2 span{font-size:13px;color:var(--mut)}
table.gt{min-width:640px}table.gt th{text-align:left;font-size:12px;color:var(--mut);font-weight:600;border-bottom:1px solid var(--line);padding:8px 10px;white-space:nowrap}table.gt td{padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap;text-align:left}table.gt th{text-align:left}table.gt td.n,table.gt th.n{text-align:right!important}table.gt td.w{white-space:normal;min-width:220px}
.gcols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:12px 32px}.gb{display:grid;gap:6px;margin:10px 0}.gb div{display:grid;grid-template-columns:minmax(120px,1.2fr) 2fr auto;gap:10px;align-items:center;font-size:14px}.gb div span:first-child{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.gb i{display:block;height:10px;border-radius:3px;background:var(--gold)}.gb b{font-weight:600;font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
ul.gn{list-style:none;padding:0;margin:8px 0;max-width:100ch}ul.gn li{padding:8px 0;border-bottom:1px solid var(--line)}ul.gn li small{color:var(--mut);display:block;font-size:12.5px}ul.gn a{color:var(--ink)}
.gsv{width:100%;max-width:900px;height:auto;display:block}.gsv text{font:12px Inter,sans-serif;fill:var(--mut)}.glk{font-size:14px;font-weight:600;color:var(--acc)}.gmut{color:var(--mut);font-size:14px}.gbtn{min-height:36px;padding:6px 12px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);font:500 14px Inter,sans-serif;cursor:pointer}
.cdlock{border:1px dashed var(--line);border-radius:10px;padding:10px 14px;margin:10px 0}.gsig{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}</style>`;
const gsec=(id,t,sub)=>`<h2>${t}</h2>${sub?`<p class="gmut" style="margin:0 0 6px">${sub}</p>`:''}<div id="${id}"><p class="gmut">Carregando…</p></div>`;
function geralShell(c){const fin=c&&c.ps&&!c.fin;
  return gstyle+(fin?`<h2>Leitura de crédito</h2>${gLeitura(c)}`:'')+gsec('g-deb','Dívida no mercado','Debêntures em circulação, pelo cadastro do SND e pela taxa indicativa ANBIMA.')+gsec('g-gru','Grupo econômico','Controladas com 50% ou mais do capital, pelo Formulário de Referência, e a dívida em debêntures de cada uma.')+gsec('g-cur','Curva do emissor','Spread sobre NTN-B × duration das séries IPCA+, contra a curva de pares do setor.')+gsec('g-hol','Quem carrega','Posição dos fundos nas debêntures do emissor, pela carteira mensal (CDA) da CVM.')+gsec('g-ofe','Ofertas públicas','Ofertas registradas na CVM, pelo Radar de Ofertas.')+gsec('g-age','Agenda')+gsec('g-not','No Morning','Notícias do clipping diário que citam o emissor (últimos 20 dias úteis).')+(c&&c.cd?gsec('g-fat','Fatos relevantes recentes'):'')}
function gLeitura(c){const f=c.fl,o=c.last,L=[];
  f.r.forEach(x=>L.push(`<span class="sg c">${esc(x[0])}</span>`));f.a.forEach(x=>L.push(`<span class="sg a">${esc(x[0])}</span>`));
  if(o.lev!=null&&o.lev>2.5&&o.lev<=3.5)L.push(`<span class="sg a" title="Covenant financeiro mais comum nas escrituras de debêntures: dívida líquida/EBITDA até 3,0x ou 3,5x">DL/EBITDA ${xx(o.lev)}: perto do covenant usual (3,0x a 3,5x)</span>`);
  const rd=readings(c).slice(0,4);
  return`${verdict(c)}${L.length?`<div class="gsig">${L.join('')}</div>`:''}${rd.length?`<ul class="rd">${rd.map(x=>`<li>${esc(x)}</li>`).join('')}</ul>`:''}<p><button class="gbtn" data-go="fin">Abrir o Financeiro completo</button> <button class="gbtn" data-go="emp">Empresa e controladores</button></p>`}
async function geralFill(c,o,alive){
  const put=(id,h)=>{if(!alive())return;const el=document.getElementById(id);if(el)el.innerHTML=h};
  const [cad,deb,AG]=await Promise.all([CD.json('dados/deb_cadastro.json'),CD.deb(),CD.agenda()]);if(!alive())return;const AS=(AG&&AG.series)||{};
  const D=deb&&deb.st==='ok'?deb.d:null;const P=CD.papeisDe(o,cad,D);const BY={};if(D)D.B.forEach(b=>BY[b.c]=b);
  const MX=D?CD.matriz(D):null;
  /* grupo econômico (scripts/grupos.py): controladas com debêntures e controladora */
  CD.json('dados/grupos.json').then(GR=>{if(!alive())return;const cn=o.cnpj?String(o.cnpj).replace(/\D/g,'').padStart(14,'0'):'';
    const L=GR&&o.cd&&GR.G[o.cd]||[],pa=GR&&cn&&GR.pai[cn];let h='';
    if(pa)h+=`<p>Controlada por <a class="glk" href="${esc(CD.fichaHref({cd:pa[0]}))}" data-ficha>${esc(pa[1])}</a> (${Gp(pa[2])} do capital).</p>`;
    if(L.length){const cd=L.filter(x=>x[5]>0),tot=cd.reduce((s,x)=>s+x[6],0);
      h+=(cd.length?`<div class="gk2"><div><b>${Gr(tot*1e6)}</b><span>Debêntures das controladas</span></div><div><b>${cd.length}</b><span>${cd.length===1?'Controlada com debêntures':'Controladas com debêntures'}</span></div><div><b>${L.reduce((s,x)=>s+x[5],0)}</b><span>Séries em circulação</span></div></div>`:'')
       +`<div class="scroll"><table class="gt"><tr><th>Controlada</th><th class="n">Participação</th><th class="n">Séries</th><th class="n">Estoque</th></tr>${L.map(x=>`<tr><td><a class="glk" href="${esc(CD.fichaHref({cd:x[2],cnpj:x[0]}))}" data-ficha>${esc(x[1])}</a>${x[4]?` <span class="gmut">via ${esc(x[4])}</span>`:''}</td><td class="n">${Gp(x[3])}</td><td class="n">${x[5]||'–'}</td><td class="n">${x[6]?Gr(x[6]*1e6):'–'}</td></tr>`).join('')}</table></div><p class="note">Participação direta ou, com "via", pela controlada intermediária (participações multiplicadas). O Formulário de Referência não traz o CNPJ das controladas: o nome é casado com o cadastro de emissores, então controladas com nome muito diferente podem faltar.</p>`}
    if(!h)h='<p class="gmut">Nenhuma controlada com debêntures ou capital aberto no Formulário de Referência.</p>';
    put('g-gru',h)});
  /* dívida no mercado */
  const rows=[...P].map(cd=>{const k=cad&&cad.d[cd],b=BY[cd];return{c:cd,ix:k?k[3]:(b&&IXG[b.ix])||'',rem:k?k[4]:(b&&b.rem)||'',v:k?k[5]:(b&&b.v)||'',est:k&&k[6]!=null?k[6]*1e6:(b&&b.est)||null,estm:k&&k[9]!=null?k[9]*1e6:null,ti:k?k[8]:(b&&b.ti),lei:k?k[7]:(b&&b.lei),b,sp:b&&b.spi!=null?b.spi/100:null,ds:b?CD.dSpread(b):null,rt:b&&b.rt,rtx:b&&b.rtx,mx:MX&&MX.R[cd],pr:AS[cd]&&AS[cd].premio_resgate,prt:AS[cd]&&AS[cd].premio_tipo}}).filter(r=>r.est==null||r.est>0)
    .sort((a,b)=>(a.v||'').split('/').reverse().join('').localeCompare((b.v||'').split('/').reverse().join('')));
  const zer=[...P].filter(cd=>cad&&cad.d[cd]&&cad.d[cd][6]===0);
  if(!rows.length)put('g-deb',zer.length?`<p class="gmut">Nenhuma debênture em circulação. ${zer.length===1?'A série':'As '+zer.length+' séries'} deste emissor no cadastro (${esc(zer.slice(0,6).join(', '))}${zer.length>6?'…':''}) ${zer.length===1?'está':'estão'} sem quantidade em mercado no SND: resgatadas, convertidas, trocadas em reestruturação ou canceladas. Carteiras antigas dos fundos ainda podem mostrar posição nelas.</p>`:'<p class="gmut">Nenhuma debênture em circulação deste emissor no cadastro do SND.</p>');
  else{const tot=rows.reduce((s,r)=>s+(r.est||0),0),hoje=new Date();
    const anos=r=>{const[d,m,y]=(r.v||'').split('/').map(Number);return y?(new Date(y,m-1,d)-hoje)/315576e5:null};
    const pw=rows.filter(r=>r.est&&anos(r)!=null),prz=pw.length?pw.reduce((s,r)=>s+r.est*anos(r),0)/pw.reduce((s,r)=>s+r.est,0):null;
    const ips=rows.filter(r=>r.sp!=null).map(r=>r.sp),rts=[...new Set(rows.map(r=>r.rt).filter(Boolean))];
    const k=[[Gr(tot),'Estoque em circulação'],[String(rows.length),rows.length===1?'Série':'Séries'],[prz!=null?G2(prz)+' anos':'–','Prazo médio ponderado até o vencimento']];
    if(D){k.push([ips.length?Gp(CD.med(ips)):'–','Spread mediano s/ NTN-B (IPCA+)']);k.push([rts.length?esc(rts.join(' · ')):'Sem rating','Rating (agências)'])}
    const lock=D?'':CD.trancado();
    const th=`<tr><th>Código</th><th>Indexador</th><th>Remuneração</th><th>Vencimento</th><th class="n">Estoque</th><th class="n">Taxa ANBIMA</th><th>Prêmio de resgate</th>${D?'<th class="n">Spread s/ NTN-B</th><th class="n">Var. na semana</th><th>Sinal</th><th>Rating</th>':''}</tr>`;
    const tr=rows.map(r=>`<tr><td><a class="glk" href="debentures.html#${esc(r.c.toLowerCase())}">${esc(r.c)}</a>${r.lei?' <span class="pill">12.431</span>':''}</td><td>${esc(r.ix||'–')}</td><td>${esc(r.rem||'–')}</td><td>${esc(r.v||'–')}</td><td class="n">${r.est!=null?Gr(r.est):'–'}</td><td class="n">${r.ti!=null?Gp(r.ti):'–'}</td><td title="${esc(r.prt||'')}">${esc(r.pr||'–')}</td>${D?`<td class="n">${r.sp!=null?Gp(r.sp):'–'}</td><td class="n">${Gd(r.ds)}</td><td>${r.mx?CD.sinal(r.mx.k):''}</td><td title="${esc(r.rtx||'')}">${esc(r.rt||'–')}</td>`:''}</tr>`).join('');
    put('g-deb',`<div class="gk2">${k.map(x=>`<div><b>${x[0]}</b><span>${x[1]}</span></div>`).join('')}</div>${lock}<div class="scroll"><table class="gt">${th}${tr}</table></div><p class="note">Taxa ANBIMA e spread em % ao ano, com duas casas. Spread s/ NTN-B: taxa indicativa contra a NTN-B de referência do mesmo dia. Var. na semana em pontos percentuais (vermelho = spread abriu). Barato/caro: spread acima/abaixo da curva de pares do setor em mais de um desvio robusto (mesmo método do Spread × duration).</p>`);
    /* agenda: juros, amortizações e vencimentos (agenda de eventos) + prêmio de resgate por série */
    const hj=new Date().toISOString().slice(0,10),lim=new Date(Date.now()+366*864e5).toISOString().slice(0,10);
    const EV=AG?AG.eventos.filter(e=>P.has(e[1])&&e[0]>=hj&&e[0]<=lim):[];
    const pr=rows.filter(r=>AS[r.c]);
    put('g-age',(AG?(EV.length?`<div class="scroll"><table class="gt"><tr><th>Data</th><th>Código</th><th>Evento</th><th class="n">Valor estimado</th><th class="n">% do saldo</th></tr>${EV.slice(0,40).map(e=>`<tr><td>${CD.dmy(e[0])}</td><td><a class="glk" href="debentures.html#${esc(e[1].toLowerCase())}">${esc(e[1])}</a></td><td>${e[2]==='Vencimento'?'<span class="sg a">Vencimento</span>':e[2]==='Amortização'?'<span class="sg n">Amortização</span>':esc(e[2])}</td><td class="n">${e[3]!=null?Gr(e[3]):'–'}</td><td class="n">${e[4]!=null?Gp(e[4]):'–'}</td></tr>`).join('')}</table></div>${EV.length>40?`<p class="note">Mais ${EV.length-40} eventos nos próximos 12 meses.</p>`:''}`:'<p class="gmut">Nenhum pagamento previsto nos próximos 12 meses.</p>'):'<p class="gmut">Agenda de eventos indisponível.</p>')
      +(pr.length?`<h3 style="margin-top:18px">Resgate antecipado</h3><div class="scroll"><table class="gt"><tr><th>Código</th><th>Prêmio</th><th>Tipo</th><th>Fonte</th></tr>${pr.map(r=>{const a=AS[r.c];return`<tr><td>${esc(r.c)}</td><td class="w">${esc(a.premio_resgate||(a.resgate_antecipado?'sem informação':'sem cláusula'))}</td><td>${esc(a.premio_tipo||'–')}</td><td class="w">${esc(a.premio_fonte||'–')}</td></tr>`}).join('')}</table></div>`:'')
      +'<p class="note">Agenda pelo cadastro do SND, próximos 12 meses: só o principal tem valor (juros vêm só com a data) e amortização “percentual variável” é estimada em parcelas iguais. Prêmio de resgate pela escritura na CVM, quando a série tem.</p>')}
  if(!rows.length)put('g-age','<p class="gmut">Sem debêntures em circulação.</p>');
  /* curva */
  const ipc=rows.filter(r=>r.b&&r.b.ix==='IPCA SPREAD'&&r.sp!=null&&r.b.dur!=null);
  if(!D)put('g-cur',CD.trancado());else if(!ipc.length)put('g-cur','<p class="gmut">Sem séries IPCA+ com taxa indicativa ANBIMA.</p>');
  else{const st=ipc[0].b.st||'Sem setor',pr=MX?MX.U.filter(p=>p.st===st&&!P.has(p.b.c)):[],f=MX&&(MX.FS[st]||MX.FM);
    const pts=[...pr.map(p=>({x:p.x,y:p.y,e:0,c:p.b.c})),...ipc.map(r=>({x:r.b.dur/252,y:r.sp,e:1,c:r.c}))];
    const W=880,H=300,m={l:52,r:16,t:14,b:36},xs=pts.map(p=>p.x),ys=pts.map(p=>p.y);let x0=0,x1=Math.max(...xs)*1.05||1,y0=Math.min(0,...ys),y1=Math.max(...ys)*1.1||1;
    {const so=ys.slice().sort((a,b)=>a-b);y1=Math.max(...ipc.map(r=>r.sp),so[Math.floor(so.length*.95)]||0)*1.15+.05}
    const X=v=>m.l+(v-x0)/(x1-x0)*(W-m.l-m.r),Y=v=>m.t+(y1-v)/(y1-y0)*(H-m.t-m.b);
    const tk=(a,b,n)=>{const s=(b-a)/n,p=Math.pow(10,Math.floor(Math.log10(s))),q=s/p,st2=(q<1.5?1:q<3?2:q<7?5:10)*p,o=[];for(let v=Math.ceil(a/st2)*st2;v<=b+1e-9;v+=st2)o.push(+v.toFixed(6));return o};
    let g='';tk(y0,y1,5).forEach(v=>g+=`<line x1="${m.l}" x2="${W-m.r}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)"/><text x="${m.l-8}" y="${Y(v)+4}" text-anchor="end">${CD.nf(v,2)}%</text>`);
    tk(x0,x1,6).forEach(v=>g+=`<text x="${X(v)}" y="${H-12}" text-anchor="middle">${CD.nf(v,0)}a</text>`);
    if(f){let d='';for(let i=0;i<=60;i++){const x=Math.max(.3,x0+(x1-x0)*i/60),y=f.a+f.b*Math.log(x);d+=(i?'L':'M')+X(x).toFixed(1)+','+Y(y).toFixed(1)}g+=`<clipPath id="gclip"><rect x="${m.l}" y="${m.t}" width="${W-m.l-m.r}" height="${H-m.t-m.b}"/></clipPath><path d="${d}" fill="none" stroke="var(--sky)" stroke-width="2" clip-path="url(#gclip)"/>`}
    pr.filter(p=>p.y<=y1&&p.y>=y0).forEach(p=>g+=`<circle cx="${X(p.x)}" cy="${Y(p.y)}" r="3.2" fill="var(--sage)" opacity=".45"><title>${esc(p.b.c)} · ${esc(p.b.n)} · ${CD.nf(p.y,2)}%</title></circle>`);
    ipc.forEach(r=>{const x=X(r.b.dur/252),y=Y(r.sp);g+=`<a href="debentures.html#${esc(r.c.toLowerCase())}"><circle cx="${x}" cy="${y}" r="6" fill="#F9C113" stroke="#1F2F44" stroke-width="1.5"><title>${esc(r.c)} · ${CD.nf(r.sp,2)}% · duration ${CD.nf(r.b.dur/252,2)} anos</title></circle><text x="${x+9}" y="${y-8}" style="fill:var(--ink);font-weight:600">${esc(r.c)}</text></a>`});
    put('g-cur',`<svg class="gsv" viewBox="0 0 ${W} ${H}" role="img" aria-label="Spread sobre NTN-B por duration">${g}<text x="${m.l}" y="${H-1}">duration (anos)</text></svg><p class="note">Ouro: séries do emissor. Cinza: outras séries de ${esc(st)}. Linha: curva de pares do setor (spread = a + b × ln(duration)). <a class="glk" href="debentures.html#matriz">Abrir o Spread × duration</a></p>`)}
  /* detentores */
  CD.json('dados/holders.json').then(H=>{if(!alive())return;if(!H){put('g-hol','<p class="gmut">Não foi possível carregar a carteira dos fundos.</p>');return}
    const cn=o.cnpj?String(o.cnpj).replace(/\D/g,'').padStart(14,'0'):'';const ix=new Set();H.C.forEach((c,i)=>{if(P.has(c)||(cn&&c==='CNPJ:'+cn))ix.add(i)});
    const Q=H.P.filter(p=>ix.has(p[0]));if(!Q.length){put('g-hol','<p class="gmut">Nenhum fundo declarou posição nas debêntures deste emissor na carteira mais recente sem sigilo.</p>');return}
    const M=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'],mes=x=>M[+String(x).slice(4)-1]+'/'+String(x).slice(2,4);
    const v=Q.reduce((s,p)=>s+p[2],0),a=Q.reduce((s,p)=>s+p[3],0),gs={},fs={};
    Q.forEach(p=>{const g=p[1]<0?'Diversos':H.G[H.F[p[1]][1]];gs[g]=(gs[g]||0)+p[2];if(p[1]>=0){const f=fs[p[1]]||(fs[p[1]]={v:0,a:0});f.v+=p[2];f.a+=p[3]}});
    const tg=Object.entries(gs).sort((x,y)=>y[1]-x[1]).slice(0,8),mxg=tg[0]?tg[0][1]:1;
    const tf=Object.entries(fs).sort((x,y)=>y[1].v-x[1].v).slice(0,8);
    const est=rows.reduce((s,r)=>s+(r.estm!=null?r.estm:(r.est||0)),0);
    put('g-hol',`<div class="gk2"><div><b>${Gr(v*1e6)}</b><span>Em fundos em ${mes(H.ref)}</span></div><div><b class="${v-a>0?'dn':v-a<0?'up':''}">${v-a>=0?'+':'−'}${Gr(Math.abs(v-a)*1e6).replace('R$ ','R$ ')}</b><span>Variação sobre ${mes(H.ant)}</span></div><div><b>${est&&v*1e6/est<=1.5?Gp(v*1e6/est*100):'–'}</b><span>% do estoque a mercado</span></div><div><b>${Object.keys(fs).length}</b><span>Fundos</span></div></div>
    <div class="gcols"><div><h3 style="margin-top:10px">Por gestor</h3><div class="gb">${tg.map(([g,x])=>`<div><span title="${esc(g)}">${esc(g)}</span><span><i style="width:${Math.max(1,x/mxg*100)}%"></i></span><b>${Gr(x*1e6)} · ${CD.nf(x/v*100,2)}%</b></div>`).join('')}</div></div>
    <div><h3 style="margin-top:10px">Maiores fundos</h3><div class="scroll"><table class="gt" style="min-width:0"><tr><th>Fundo</th><th class="n">Posição</th><th class="n">Variação</th></tr>${tf.map(([i,x])=>`<tr><td class="w" title="${esc(H.F[i][0])}">${esc(H.F[i][0].slice(0,60))}<br><small class="gmut">${esc(H.G[H.F[i][1]])}</small></td><td class="n">${Gr(x.v*1e6)}</td><td class="n ${x.v-x.a>0?'dn':x.v-x.a<0?'up':''}">${x.v-x.a>=0?'+':'−'}${Gr(Math.abs(x.v-x.a)*1e6)}</td></tr>`).join('')}</table></div></div></div>
    <p class="note"><a class="glk" href="detentores.html#q=${encodeURIComponent(o.n)}">Abrir em Detentores</a></p>`)});
  /* ofertas */
  CD.radar().then(R=>{if(!alive())return;if(!R){put('g-ofe','<p class="gmut">Não foi possível carregar o Radar de Ofertas.</p>');return}
    const L=CD.ofertasDe(o,R);if(!L.length){put('g-ofe','<p class="gmut">Nenhuma oferta pública deste emissor no Radar (ofertas desde 2023, Resolução CVM 160).</p>');return}
    put('g-ofe',`<div class="scroll"><table class="gt"><tr><th>Pedido</th><th>Ativo</th><th>Status</th><th class="n">Volume</th><th>Taxa da 1ª série</th><th>Vencimento</th><th>Coordenador líder</th></tr>${L.slice(0,10).map(x=>`<tr><td>${CD.dmy(x.req)}</td><td>${esc(x.tipo)}</td><td>${esc(x.st)}</td><td class="n">${x.vol?Gr(x.vol):'–'}</td><td>${esc(x.tx||'–')}</td><td>${esc(CD.dmy(x.ve)||'–')}</td><td class="w">${esc((x.ld||'').slice(0,48))}</td></tr>`).join('')}</table></div>${L.length>10?`<p class="note">Mais ${L.length-10} ofertas no Radar.</p>`:''}<p class="note"><a class="glk" href="ofertas.html">Abrir Ofertas</a></p>`)});
  /* notícias */
  CD.json('dados/morning.json').then(M=>{if(!alive())return;const N=CD.noticiasDe(o,M).slice(0,8);
    put('g-not',N.length?`<ul class="gn">${N.map(n=>`<li>${n.l?`<a href="${esc(n.l)}" target="_blank" rel="noopener">${esc(n.r)}</a>`:esc(n.r)}<small>${CD.dmy(n.d)} · ${esc(n.f||'')}${n.tipo?' · '+esc(n.tipo):''}</small></li>`).join('')}</ul><p class="note"><a class="glk" href="morning.html">Abrir o Morning</a></p>`:'<p class="gmut">Nenhuma notícia sobre o emissor no Morning recente.</p>')});
  /* fatos */
  if(c&&c.cd)fatos().then(j=>{if(!alive())return;const L=((j&&j.f)||{})[c.cd]||[];put('g-fat',L.length?`<ul class="gn">${L.slice(0,3).map(x=>`<li><b>${esc(x[1])}</b><small>${fdt(x[0])}</small>${esc(String(x[2]||'').slice(0,260))}${String(x[2]||'').length>260?'…':''}</li>`).join('')}</ul><p><button class="gbtn" data-go="fat">Todos os fatos relevantes</button></p>`:'<p class="gmut">Nenhum fato relevante desde janeiro de 2026.</p>')});
}
/* emissor sem demonstrações na CVM (SPE, fechada): só a parte de mercado */
async function renderEm(cn){cur=null;const j=await CD.indice();const e=j&&j.E.find(x=>x[4]===cn);
  const o=e?{n:e[1],rs:e[2],cd:null,cnpj:cn,st:e[3]}:{n:'CNPJ '+cn,rs:'',cd:null,cnpj:cn};const tok={};cur=tok;
  const f=cn.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/,'$1.$2.$3/$4-$5');
  $('#vco').innerHTML=`<div class="hero"><a href="#" class="back">← Todas as companhias</a><h1 style="margin-top:8px">${esc(o.n)}</h1><p class="mut">${esc(o.st||'')}${o.st?' · ':''}CNPJ ${esc(f)} · sem demonstrações financeiras na CVM (não é companhia aberta ou não entrega DFP/ITR)</p><div class="ctl" style="margin:12px 0 0">${CD.fav.button(o)}</div></div>`+geralShell(null);
  geralFill(null,o,()=>cur===tok)}
