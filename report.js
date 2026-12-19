const $=id=>document.getElementById(id),html=(id,s)=>$(id).innerHTML=s
const sum=a=>a.reduce((n,v)=>n+v,0),pct=(n,d)=>d?(100*n/d).toFixed(1)+'%':'—'
const table=(head,rows)=>'<table><thead><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
const bars=entries=>entries.map(([k,n])=>'<div class="line">'+k+'<b>'+n+'</b></div><div class="rail"><i style="width:'+100*n/Math.max(1,...entries.map(a=>a[1]))+'%"></i></div>').join('')
html('total',D.hits)
const score=Math.round(1000*D.hits/D.uses),level=[5,15,30,50].filter(x=>score>=x).length
const pics=['ICON_Professional','ICON_Hardened','ICON_Violent','ICON_Psycho','ICON_Irredeemable']
const faces=['冷静型','克制型','急躁型','火爆型','粗暴型'],limits=['0–4','5–14','15–29','30–49','50+']
const pic=i=>'<img alt="'+faces[i]+'" src="'+pics[i]+'">'
html('hero',pic(level)+'<div><b>'+faces[level]+'使用者'+'</b><br>'+score+'‰</div>')
html('icons',faces.map((s,i)=>'<div class="'+(level===i?'current':'')+'">'+pic(i)+s+'<b>'+limits[i]+'‰</b></div>').join(''))
const daily=Object.fromEntries(D.days),max=D.days[0]?.[1]||1
let ticks=''
for(let m=1;m<=12;m++){
 for(let d=1;d<=new Date(D.year,m,0).getDate();d++){
 const k=String(m).padStart(2,'0')+'/'+String(d).padStart(2,'0'),v=daily[k]||0
 ticks+='<i title="'+k+' · '+v+' 次" class="'+(v?'hit':'')+'" style="height:'+v/max*100+'%"></i>'
 }}
html('timeline',ticks)
html('months',Array.from({length:12},(_,i)=>'<span>'+(i+1)+'月</span>').join(''))
html('peak',D.hits?D.days.length+' 天骂过 Codex，'+D.days[0][0].split('/').map(Number).join(' 月 ')+' 日最多，骂了 '+max+' 次。':'全年 0 次')
const names=['语言问题','前端审美与交互','不听指令、擅自改动','只说不做、反复确认','反复修不好','理解或技术错误','原因不详','编造或虚报完成','权限、工具与环境','耗时太长']
html('why',bars(D.causes.map((v,i)=>[names[i],v]).filter(x=>x[1]).sort((a,b)=>b[1]-a[1])))
let masked=true
function cloud(){
html('words',D.cloud.slice(0,22).map(([w,n])=>'<span style="font-size:'+Math.min(64,15+4.3*Math.sqrt(n))+'px">'+(masked?w[0]+'*'.repeat(w.length-1):w)+'<sup>'+n+'</sup></span>').join('')||'')
$('mask').setAttribute('aria-pressed',String(!masked))
$('mask').setAttribute('aria-label',masked?'显示原词':'隐藏原词')}
$('mask').onclick=()=>{masked=!masked;cloud()};cloud()
const all=Object.entries(D.rows).sort(([a],[b])=>a.localeCompare(b,'en',{numeric:true}))
const hits=sum(all.map(([,r])=>r.hits||0)),uses=sum(all.map(([,r])=>r.uses||0))
const list=all.filter(([,r])=>r.uses).sort((a,b)=>(b[1].hits||0)-(a[1].hits||0))
if(hits && list.length){
 const [name,r]=list[0]
 html('lead',name+' 收到 <span style="color:var(--purple)">'+pct(r.uses,uses)+'</span> 的消息，挨了 <span style="color:var(--heat)">'+pct(r.hits,hits)+'</span> 的骂。')
}
const percent=x=>x.toFixed(2)+'%'
function rank(title,rows,metric,format=x=>x.toLocaleString(),tone='var(--heat)',diff=false){
 const sorted=rows.map(([m,r])=>[m,r,metric(r,m)]).filter(x=>Number.isFinite(x[2])).sort((a,b)=>b[2]-a[2])
 if(!sorted.length)return ''
 const max=Math.max(.001,...sorted.map(x=>Math.abs(x[2])))
 let place=0
 const lines=sorted.map(([m,r,x],i)=>{
  if(!i||x!==sorted[i-1][2])place=i+1
  const width=(diff?50:100)*Math.abs(x)/max
  return '<div class="rank"><small>'+place+'</small><span>'+m+'</span><b>'+format(x,r,m)+'</b><i class="'+(x<0?'negative':'')+'" style="left:'+(diff?(x<0?50-width:50):0)+'%;width:'+width+'%"></i></div>'
 })
 return '<article style="--tone:'+tone+'"><h3>'+title+'</h3>'+lines.slice(0,5).join('')+(lines.length>5?'<details><summary>其余 '+(lines.length-5)+' 个模型</summary>'+lines.slice(5).join('')+'</details>':'')+'</article>'
}
const purple='var(--purple)'
html('compare',rank('挨骂次数',list,r=>r.hits||0)+rank('消息数',list,r=>r.uses,undefined,purple)+rank('挨骂率',list,r=>100*(r.hits||0)/r.uses,(x,r)=>'<small>'+(r.hits||0)+' / '+r.uses+'</small>　'+percent(x))+rank('挨骂占比 − 消息占比',list,r=>100*((r.hits||0)/hits-r.uses/uses),x=>(x>0?'+':'')+x.toFixed(2)+' 个百分点',undefined,true)+rank('Token 用量',all,r=>r.tokens||null,undefined,purple)+rank('每亿 Token 挨骂次数（用量 ≥ 1 亿）',list.filter(([,r])=>r.tokens>=1e8),r=>(r.hits||0)*1e8/r.tokens,x=>x.toFixed(2)))
const archives={
'gpt-5.3-codex':[54,'https://www.ajg.com/gallagherre/-/media/files/gallagherre/news-and-insights/2026/may/global-insurtech-report-2026-q1-ai-digital-risks.pdf#page=48'],
'gpt-5.5':[60,'https://cs224r.stanford.edu/slides/10_cs224r_rl_for_llms_reasoning_2026.pdf#page=34'],
'gpt-5.6-sol':[59,'https://artificialanalysis.ai/articles/gpt-5-6-has-landed']}
const aa={'5.2-codex':29,'5.6-terra':32,'5.6-luna':24,'6-astra':57,'6-sol':44,'6-luna':24,'6.1-sol':55,'6.1-terra':47,'6.2-astra':62,'6.2-sol':54,'6.3-astra':61}
const lang=(name,key)=>rank(name,all,r=>100*(r[key]||0)/r.answers,(x,r)=>'<small>'+(r[key]||0)+' / '+r.answers.toLocaleString()+'</small>　'+percent(x),purple)
const points=(x,r,m)=>'<a href="'+(archives[m]?.[1]||'https://artificialanalysis.ai/models/'+encodeURIComponent(m.replaceAll('.','-')))+'">'+x+' · '+(m==='gpt-5.6-sol'||(!archives[m]&&m!=='gpt-5.2-codex')?'max':'xhigh')+'</a>'
html('bench',lang('防御措辞占中文回复的比例','defense')+lang('黑话占中文回复的比例','jargon')+rank('AA 跑分',all,(r,m)=>aa[m.slice(4)],points)+rank('AA 旧版跑分',all,(r,m)=>archives[m]?.[0],points))
if(D.streak)html('streak','同一会话里，你最多连骂了 <b>'+D.streak+'</b> 条。'+(D.followups?'骂完还继续聊的 '+D.followups+' 次里，有 '+D.again+' 次下一条还在骂。':''))
const outcomes={'疑似解决':'看起来修好了','仍有问题':'还没修好','换了方案':'换了方案','明确放弃':'明确放弃','未见后续':'没再回复','证据不足':'没说结果'}
html('ends',bars(Object.entries(outcomes).map(([k,label])=>[label,D.out[k]||0]).filter(x=>x[1]).sort((a,b)=>b[1]-a[1])))
if(!D.hits)document.querySelectorAll('section.grid').forEach(section=>section.hidden=true)
if(!D.cloud.length)$('words').closest('article').hidden=true
if(!list.length)$('compare').closest('section').hidden=true
if(!all.length)$('bench').closest('section').hidden=true

$('persona').textContent='你是'+faces[level]+'使用者'
if(D.expensive){
 const e=D.expensive
 $('price').hidden=false
 if(e.quote)$('quote').textContent='「'+e.quote+'」'
 html('spent',e.day+'，'+e.model+' 在这一轮用了 <b>'+e.tokens.toLocaleString()+' Token</b>。')
}
