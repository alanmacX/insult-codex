import json,re
def export(items,path):
 path.parent.mkdir(parents=True,exist_ok=True)
 rows=[]
 for i,(k,v) in enumerate(items):
  v=re.sub(r'(?s)```.*?```|https?://\S+|/Users/\S+|[\w.+-]+@[\w.-]+|[a-zA-Z0-9_-]{28,}|\d{8,}','…',v)
  rows.append([i,k,v])
 path.write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
 path.with_suffix('.ids').write_text(json.dumps([k for k,v in items]))
 print(len(rows),sum(len(row[2]) for row in rows))

def ingest(items,path):
 payload=json.loads(path.read_text(encoding='utf8'))
 manifest=path.with_suffix('.ids')
 if manifest.exists() and json.loads(manifest.read_text())!=[k for k,v in items]:raise ValueError('消息已变化，请重新导出')
 if set(payload)!={str(i) for i in range(len(items))}:raise ValueError('提词结果与消息数不一致')
 result={}
 for i,(k,v) in enumerate(items):
  pairs=payload[str(i)]
  out=[];remaining=v
  for raw,word in sorted(pairs,key=lambda pair:-len(pair[0])):
   if not raw or raw not in v or not isinstance(word,str) or not 1<=len(word)<=32:
    raise ValueError(f'第 {i} 条引文不匹配')
   n=remaining.count(raw)
   if n:
    out.append([raw,word,n])
    remaining=remaining.replace(raw,'\0')
  result[k]=out
 return result
