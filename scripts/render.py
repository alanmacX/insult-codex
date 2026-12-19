import argparse,collections,datetime,json,re
from html import escape
from pathlib import Path
base=Path(__file__).resolve().parents[1]/'assets'
cli=argparse.ArgumentParser()
cli.add_argument('--work',type=Path,required=True)
cli.add_argument('--out',type=Path,required=True)
args=cli.parse_args()
def read(name):return json.loads((args.work/name).read_text(encoding='utf8'))
snap=read('snapshot.json')
if not (args.work/'review.json').exists():cli.error('请先完成 AI 复核')
reviewed=read('review.json')
decisions=reviewed['decisions']
if not reviewed.get('reviewer') or not reviewed.get('insight'):cli.error('缺少复核者或年报观察')
if set(decisions)!={x['id'] for x in snap['data']}:cli.error('审核结果与消息不一一对应')
C=collections.Counter
msgs={};refs={};requests={};review={};vocab={};M=[]
turns=snap['turns'];tokens=snap['tokens'];year=snap['year']
def key(u):return u
for x in snap['data']:
 k=x['id'];v=x['text'];i=x['thread']
 M.append((datetime.datetime.fromisoformat(x['when']),v,i))
 msgs[k]=(i,v,x['ms']);requests[k]=x['request'];refs[k]=(x['rank'],x['model'])
 item=decisions[k]
 if item is None:continue
 if type(item['cause'])!=int or item['cause'] not in range(10) or not item.get('why') or item.get('end') not in ('疑似解决','仍有问题','换了方案','明确放弃','未见后续','证据不足'):cli.error('复核不完整 '+k)
 review[k]=item['cause'];vocab[k]=[]
 remaining=v
 for raw,word in sorted(item['terms'],key=lambda z:-len(z[0])):
  if not raw or not word or len(word)>32 or raw not in remaining:cli.error('引文不匹配 '+k)
  vocab[k].append((raw,word,remaining.count(raw)))
  remaining=remaining.replace(raw,'\0')
rows=collections.defaultdict(C)
for m,n in tokens.items():rows[m]['tokens']=n
missing=C()
coverage=C()
hitcoverage=C()
causes=[0]*10
cloud=C()
last={}
runs=C()
longest=0
nextHits=0
followups=0
days=C()
for n,(j,(d,v,i)) in enumerate(zip(msgs,M)):

 rank,ref=refs[j]
 coverage[str(rank)]+=1
 r=rows[ref] if rank else missing
 r['uses']+=1
 hit=key(j) in review
 if runs[i]:
  followups+=1
  nextHits+=int(hit)
 runs[i]=runs[i]+1 if hit else 0
 longest=max(longest,runs[i])
 if not hit:continue
 hitcoverage[str(rank)]+=1
 r['hits']+=1
 causes[review[key(j)]]+=1
 days[d.strftime('%m/%d')]+=1
 last[i]=n
 for raw,canonical,count in vocab.get(key(j),[]):
  word=canonical
  if word:cloud[word]+=count

out=C(decisions[list(msgs)[n]]['end'] for n in last.values())
for m,counts in snap['language'].items():rows[m].update(counts)
from bisect import bisect_right
windows=collections.defaultdict(list)
for u,(i,_,ms) in msgs.items():
 if requests[u]:windows[requests[u]].append((ms,u))
for a in windows.values():a.sort()
ends={}
next_ms={}
for u,(i,_,ms) in sorted(msgs.items(),key=lambda x:x[1][2],reverse=True):
 ends[u]=next_ms.get(i,float('inf'))
 next_ms[i]=ms
cost=C()
for t,n,ms in snap['events']:
 if not t or t not in windows:continue
 a=windows[t]
 idx=bisect_right(a,(ms,chr(0x10ffff)))-1
 if idx>=0 and ms<ends[a[idx][1]] and key(a[idx][1]) in review:cost[a[idx][1]]+=n
expensive=None
if cost:
 u,n=cost.most_common(1)[0]
 d,v,i=M[list(msgs).index(u)]
 originals=sorted({raw for raw,_,_ in vocab.get(key(u),[])},key=len,reverse=True)
 terms='|'.join(map(re.escape,originals))
 words_in_quote=list(re.finditer(terms,v)) if terms else []
 if words_in_quote:
  pos=words_in_quote[0].start()
  snippet=re.split('[。！？!?\n]',v[:pos])[-1][-32:]+re.split('[。！？!?\n]',v[pos:])[0][:32]
  if not re.search(r'https?://|[/@]|[0-9]{6}|[a-zA-Z0-9_-]{12}',snippet):
   expensive=dict(day=f'{d.month} 月 {d.day} 日',model=escape(turns.get(requests[u]) or 'Codex'),tokens=n,quote=re.sub(terms,lambda m:m[0][0]+'*'*(len(m[0])-1),snippet))
 if not expensive:expensive=dict(day=f'{d.month} 月 {d.day} 日',model=escape(turns.get(requests[u]) or 'Codex'),tokens=n,quote='')
 print(n,d,len(cost))
data=dict(expensive=expensive,streak=longest,again=nextHits,followups=followups,insight=reviewed["insight"],year=year,hitcoverage=hitcoverage,coverage=coverage,missing=missing,rows=rows,causes=causes,cloud=cloud.most_common(),out=out,days=days.most_common(),uses=missing["uses"]+sum(r['uses'] for r in rows.values()),hits=sum(causes))
print(data['out'],data['uses'],data['hits'],data['days'][:1])
data['rows']={escape(m):r for m,r in rows.items()}
bundle='const D='+json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
page=(base/'index.html').read_text().replace('2026',str(year))
for f,body in [('data.js',bundle),('html2canvas.min.js',(base/'html2canvas.min.js').read_text(encoding='utf8')),('report.js',(base/'report.js').read_text())]:
 page=page.replace('<script src="'+f+'"></script>','<script>'+body+'</script>')
import base64
for icon in ['Professional','Hardened','Violent','Psycho','Irredeemable']:
 f=base/'icons'/(icon+'.png')
 url='https://static.beebom.com/wp-content/uploads/2026/10/'+icon+'-Criminal-Profile-Icon.jpg'
 page=page.replace('ICON_'+icon,'data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode() if f.exists() else url)
args.out.parent.mkdir(parents=True,exist_ok=True)
args.out.write_text(page,encoding='utf-8')
print(args.out.resolve())

