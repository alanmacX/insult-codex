import os,json,collections,re,datetime,hashlib,argparse,webbrowser
from pathlib import Path
from rollouts import load
from detect import classify
from html import escape

base=Path(__file__).resolve().parent
cli=argparse.ArgumentParser()
cli.add_argument('--home',type=Path,default=os.getenv('CODEX_HOME') or Path.home()/'.codex')
cli.add_argument('--year',type=int,default=datetime.date.today().year)
cli.add_argument('--budget',type=int,default=0,choices=range(101),metavar='0..100')
cli.add_argument('--apply',type=Path)
cli.add_argument('--scnet-send',action='store_true',help='将本年用户正文及候选的上轮回复片段发给 SCNet，可能产生费用')
cli.add_argument('--scnet-results',action='store_true')
cli.add_argument('--export-words',type=Path)
cli.add_argument('--import-words',type=Path)
cli.add_argument('--open',action='store_true')
cli.add_argument('--out',type=Path,default=base/'report.html')
args=cli.parse_args()
root=args.home.expanduser().resolve()
if not root.is_dir():cli.error('未找到 Codex 目录，请指定 --home')
year=args.year
local=base/'.local'/(hashlib.sha256(str(root).encode()).hexdigest()[:12]+'-'+str(year))
local.mkdir(parents=True,exist_ok=True)
records,turns,models,tokens,events=load(root,year,local/'cache.json')
requests={};msgs={};refs={};previous={};answers=[];context={}
D=datetime.datetime.fromtimestamp
for ms,i,t,user,uid,v in sorted(records,key=lambda x:x[0]):
 if not user:
  previous[i]=(t,v)
  if D(ms/1000).year==year:answers.append((i,t,v))
  continue
 if D(ms/1000).year!=year:continue
 ref,reply=previous.get(i,(t,''))
 rank=2 if ref in turns else int(bool(models.get(i)))
 if uid not in refs or refs[uid][0]<rank:
  refs[uid]=(rank,ref)
  requests[uid]=t
  msgs[uid]=(i,v,ms)
  context[uid]=reply
if not msgs:cli.error('没有可读取的用户消息，请检查年份、目录或数据格式')
M=[(D(t/1000),re.split(r'(?m)^#+ My request(?: for Codex)?:',v)[-1].strip(),i) for i,v,t in msgs.values()]

import hashlib
def key(j):return hashlib.sha256(j.encode()).hexdigest()[:24]
C=collections.Counter

def model(i,t):return turns.get(t) or models.get(i)
if args.scnet_send:
 import scnet
 from adjudicate import adjudicate
 folder=local/'ds41'
 items=[(key(u),scnet.clean(v)) for u,(_,v,_) in zip(msgs,M)]
 first=scnet.classify_all(items,folder)
 adjudicate(folder,first,msgs,M,context,key)
 args.scnet_results=True
votes=local/'votes.json'
verified=json.loads(votes.read_text()) if votes.exists() else {}
queue=local/'queue.json'
if args.apply:
 incoming=json.loads(args.apply.read_text(encoding='utf-8'))
 allowed={x['id'] for x in json.loads(queue.read_text())}
 if not isinstance(incoming,dict) or not set(incoming)<=allowed:cli.error('只能复核本批候选 ID')
 for label in incoming.values():
  if label is not None and not (type(label)==list and len(label)==2 and all(type(x)==int for x in label) and label[0] in range(3) and label[1] in range(7)):cli.error('复核格式错误')
 verified.update(incoming)
 votes.write_text(json.dumps(verified))
labels={};pending=[];auto=0
for uid,(_,v,_) in zip(msgs,M):
 k=key(uid)
 found=classify(v) if not args.scnet_results or key(uid) in verified else None
 if k in verified:
  label=verified[k]
  if label is not None:
   if not (isinstance(label,list) and len(label)==2 and label[0] in range(3) and label[1] in range(7)):raise ValueError('无效标签 '+k)
   labels[k]=label
 elif found:
  label,sure,word,excerpt=found
  if sure:labels[k]=label;auto+=1
  else:pending.append(dict(id=k,suggestion=label,text=excerpt,previous=context[uid][-100:]))

queue=local/'queue.json'
if args.budget:
 queue.write_text(json.dumps(pending[:args.budget],ensure_ascii=False),encoding='utf-8')
elif args.apply and queue.exists():queue.unlink()
if not args.scnet_results:print('本地自动计入',auto,'疑难',len(pending),'本次复核',min(len(pending),args.budget),'队列',queue)
audit={}
if args.scnet_results:
 folder=local/'ds41'
 def read(name):
  d={};a=C()
  f=folder/(name+'.jsonl')
  if f.exists():
   for row in f.read_text().splitlines():
    part=json.loads(row)
    d.update(part['results'])
    a.update({k:part['usage'].get(k,0) for k in ('prompt_tokens','completion_tokens','total_tokens')})
  audit[name]=dict(a,records=len(d))
  return d
 first=read('verified')
 second=read('evidence')
 audit['remaining']=len({k for k,v in first.items() if v}-set(second))
 if not set(first)<=set(map(key,msgs)):cli.error('消息库已变更，无法复现这批记录')
 for phase in ['first','full','context']:
  if (folder/(phase+'.jsonl')).exists():read(phase)
 if not first:cli.error('没有 SCNet 结果')
 labels={k:v for k,v in {**first,**second}.items() if v is not None}
 pending=[]
vocab={};families={}
items=[(key(u),v) for u,(_,v,i) in zip(msgs,M) if key(u) in labels]
if args.export_words:
 from wordpack import export
 export(items,args.export_words)
 raise SystemExit
if args.import_words:
 from wordpack import ingest
 vocab=ingest(items,args.import_words)
elif args.scnet_results:
 from vocabulary import extract,merge
 items=[(key(u),v) for u,(_,v,_) in zip(msgs,M) if key(u) in labels]
 vocab,audit['vocabulary']=extract(items,folder,args.scnet_send)
 families=merge(vocab,folder,args.scnet_send)
review={k:c for k,(_,c) in labels.items()}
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
 if d.year!=year or (args.scnet_results and key(j) not in first):continue
 rank,ref=refs[j]
 coverage[str(rank)]+=1
 r=rows[model(i,ref)] if rank else missing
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
  word=families.get(raw,canonical)
  if word:cloud[word]+=count
out=C()
for i,n in last.items():
 seq=[w for d,w,j in M[n+1:] if j==i and d.year==year][:6]
 status='未见后续' if not seq else '证据不足'
 for w in seq:
  if re.search('不做了|放弃了|不弄了|算了不用',w):status='明确放弃'
  elif re.search('算了先用|算了这样',w):status='换了方案'
  elif re.search('解决了[。！!]*$|^好了$|可以了|这下完全对了|修好了|搞定了',w) and not re.search('没|是否|吗|[?？]',w):status='疑似解决'
  elif re.search('还是不行|依旧不行|完全不对|不行我很不满意',w):status='仍有问题'
 out[status]+=1
for i,t,v in answers:
 v=re.sub(r'```[\s\S]*?```','',v)
 if not re.search('[一-龥]',v):continue
 if not model(i,t):continue
 r=rows[model(i,t)]
 r['answers']+=1
 r['defense']+=bool(re.search('如果你愿意|我不会擅自|需要你确认|需要说明的是|不能保证|值得注意的是',v))
 r['jargon']+=bool(re.search('闭环|抓手|赋能|拉齐|颗粒度|心智模型|最小可行|可落地|打通链路',v))
unanswered=0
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
for t,n,ms in events.values():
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
data=dict(expensive=expensive,streak=longest,again=nextHits,followups=followups,audit=audit,year=year,uncertain=len(pending),auto=auto,unanswered=unanswered,hitcoverage=hitcoverage,coverage=coverage,missing=missing,rows=rows,causes=causes,cloud=cloud.most_common(),out=out,days=days.most_common(),uses=missing["uses"]+sum(r['uses'] for r in rows.values()),hits=sum(causes))
print(data['out'],data['uses'],data['hits'],data['days'][:1])
data['rows']={escape(m):r for m,r in rows.items()}
bundle='const D='+json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')
page=(base/'index.html').read_text().replace('2026',str(year))
for f,body in [('data.js',bundle),('report.js',(base/'report.js').read_text())]:
 page=page.replace('<script src="'+f+'"></script>','<script>'+body+'</script>')
import base64
for icon in ['Professional','Hardened','Violent','Psycho','Irredeemable']:
 f=base/'icons'/(icon+'.png')
 url='https://static.beebom.com/wp-content/uploads/2026/10/'+icon+'-Criminal-Profile-Icon.jpg'
 page=page.replace('ICON_'+icon,'data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode() if f.exists() else url)
args.out.write_text(page,encoding='utf-8')
print(args.out.resolve())
if args.open:webbrowser.open(args.out.resolve().as_uri())
