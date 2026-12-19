import os,json,collections,re,datetime,hashlib,argparse
from pathlib import Path
from rollouts import load




cli=argparse.ArgumentParser()
cli.add_argument('--home',type=Path,default=os.getenv('CODEX_HOME') or Path.home()/'.codex')
cli.add_argument('--year',type=int,default=datetime.date.today().year)
cli.add_argument('--work',type=Path,required=True)
args=cli.parse_args()
local=args.work
if (local/'snapshot.json').exists():cli.error('使用新目录，或复用已有审核稿')
local.mkdir(parents=True,exist_ok=True,mode=0o700)
year=args.year
root=args.home.expanduser().resolve()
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

def key(j):return hashlib.sha256(j.encode()).hexdigest()[:24]
C=collections.Counter

def model(i,t):return turns.get(t) or models.get(i)

def redact(v):
 return re.sub(r'(?i)https?://\S+|/(?:Users|home)/\S+|[\w.+-]+@[\w.-]+|(?:bearer |password[=: ]+|api[_-]?key[=: ]+)\S+|[a-z0-9_+-]{32,}|\d{8,}','…',v)
data=[];after={};contexts={}
for u,(d,v,i) in reversed(list(zip(msgs,M))):
 rank,ref=refs[u]
 k=key(u)
 v=redact(v)
 follow=after.setdefault(i,[])
 contexts[k]=dict(id=k,text=v,previous=redact(context[u])[-1000:],next=follow[:6])
 follow.insert(0,v[:300])
 data.append(dict(id=k,when=d.isoformat(),thread=i,text=v,rank=rank,model=model(i,ref),request=requests[u],ms=msgs[u][2]))
data.reverse()
def save(name,obj):
 (local/name).write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
save('context.json',contexts)
batch=[];size=0;num=0
for r in data:
 x=contexts[r['id']]
 row=dict(id=x['id'],text=x['text'],previous=x['previous'][-180:],next=x['next'][:1])
 n=len(json.dumps(row,ensure_ascii=False))
 if batch and (len(batch)>=40 or size+n>14000):
  save(f'batch-{num:04}.json',batch);batch=[];size=0;num+=1
 batch.append(row);size+=n
if batch:save(f'batch-{num:04}.json',batch)
language=collections.defaultdict(C)
for i,t,v in answers:
 v=re.sub(r'```[\s\S]*?```','',v)
 if not re.search('[一-龥]',v):continue
 if not model(i,t):continue
 r=language[model(i,t)]
 r['answers']+=1
 r['defense']+=bool(re.search('如果你愿意|我不会擅自|需要你确认|需要说明的是|不能保证|值得注意的是',v))
 r['jargon']+=bool(re.search('闭环|抓手|赋能|拉齐|颗粒度|心智模型|最小可行|可落地|打通链路',v))

save('snapshot.json',dict(year=year,data=data,tokens=tokens,language=language,events=list(events.values()),turns=turns))
print(len(data),'条消息',num+1,'批')
