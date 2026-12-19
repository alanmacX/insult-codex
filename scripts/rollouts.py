"""Streaming log reader. Only retain chat text in memory."""
import io,json,sqlite3,re
from pathlib import Path
from datetime import datetime
import zstandard

def db(root,name,table):
    for f in sorted(root.glob(name+'*.sqlite'),key=lambda p:int(p.stem.rsplit('_',1)[-1]) if p.stem.rsplit('_',1)[-1].isdigit() else 0,reverse=True):
        try:
            c=sqlite3.connect(f.resolve().as_uri()+'?mode=ro',uri=True)
            cols={r[1] for r in c.execute('pragma table_info('+table+')')}
            required={'id','model'} if table=='threads' else {'thread_id','turn_id','item_id','item_json','created_at_ms','item_type'}
            if required<=cols:
                print(f.name)
                return c,cols
            c.close()
        except sqlite3.Error as ex:print(f.name,ex)
    return None,set()

def text(p):
    v=p.get('content') or p.get('message') or p.get('text') or ''
    return v if isinstance(v,str) else ''.join(x.get('text','') for x in v if isinstance(x,dict))

def load(root,year,cache):
    s,cols=db(root,'state_','threads')
    models=dict(s.execute('select id,model from threads')) if s else {}
    agents={i for i,src in s.execute("select id,source from threads") if 'subagent' in str(src)} if s and 'source' in cols else set()
    h,cols=db(root,'thread_history_','thread_items')
    records=[]; covered=set(); links={}; turns={};tokens={}; bad=0
    if h:
        order='rollout_ordinal' if 'rollout_ordinal' in cols else 'created_at_ms'
        for i,t,j,k,ms,kind in h.execute("select thread_id,turn_id,item_id,item_json,created_at_ms,item_type from thread_items where item_type in ('userMessage','agentMessage') order by thread_id,"+order):
            try:p=json.loads(k)
            except (ValueError,TypeError):bad+=1;continue
            if not ms or i in agents:continue
            u=kind=='userMessage'
            records.append((ms,i,t,u,p.get('clientId') or str(t)+':'+j,text(p)))
            covered.add(i)
    files=[f for d in ('sessions','archived_sessions') for f in (root/d).rglob('*.jsonl*') if f.name.endswith(('.jsonl','.jsonl.zst'))]
    old=json.loads(cache.read_text()) if cache.exists() else {}
    new={}
    for f in files:
        sid=f.name.split('.')[0][-36:]
        stat=f.stat()
        key='time2:'+str(f.relative_to(root))+':'+str(stat.st_size)+':'+str(stat.st_mtime_ns)
        if key in old and sid in covered:
            parent,ctx,usage=old[key]
        else:
            parent=sid;ctx={};usage={};events={};responses={};turn=None
            try:
                with f.open('rb') as inp:
                    src=io.BufferedReader(zstandard.ZstdDecompressor().stream_reader(inp)) if f.suffix=='.zst' else inp
                    for ordinal,line in enumerate(src):
                        head=line[:220]
                        if sid in covered and not any(k in head for k in (b'session_meta',b'turn_context',b'token_usage_record')):continue
                        try:
                            e=json.loads(line);p=e.get('payload') or {};kind=e.get('type')
                            if kind=='session_meta':
                                parent=p.get('id') or sid
                                if 'subagent' in str(p.get('source')) or p.get('agent_role') or p.get('thread_source')=='subagent':agents.add(sid)
                                if p.get('model'):models[sid]=p['model']
                            elif kind=='turn_context':
                                turn=p.get('turn_id') or str(e.get('timestamp'))
                                if p.get('model'):ctx[turn]=p['model']
                            elif kind=='token_usage_record':
                                if datetime.fromisoformat(e['timestamp'].replace('Z','+00:00')).astimezone().year==year:
                                    usage[p.get('response_id') or e['timestamp']]=[p.get('turn_id'),p['usage']['total_tokens'],int(datetime.fromisoformat(e['timestamp'].replace('Z','+00:00')).timestamp()*1000)]
                            elif sid not in covered and kind in ('event_msg','response_item'):
                                role={'user_message':'user','agent_message':'assistant'}.get(p.get('type')) if kind=='event_msg' else p.get('role')
                                if role not in ('user','assistant'):continue
                                v=text(p).strip()
                                if not v or v.startswith(('<environment_context','<permissions','<subagent_','<external_','# AGENTS.md','<turn_aborted','<user_instructions')):continue
                                ms=int(datetime.fromisoformat(e['timestamp'].replace('Z','+00:00')).timestamp()*1000)
                                uid=p.get('id') or str(ms)+':'+role+':'+str(ordinal)
                                dest=events if kind=='event_msg' else responses
                                dest.setdefault(role,[]).append((ms,sid,p.get('turn_id') or turn,role=='user',sid+':'+uid,v))
                        except (ValueError,KeyError,TypeError,AttributeError):bad+=1
                for role in (() if sid in agents or parent in agents else ('user','assistant')):
                    records.extend(events.get(role) or responses.get(role,[]))
            except (OSError,zstandard.ZstdError) as ex:
                print('无法读取',f.name,ex);bad+=1;continue
        links[sid]=parent
        if sid in covered:new[key]=[parent,ctx,usage]
        turns.update(ctx);tokens.update(usage)
    cache.write_text(json.dumps(new))
    print('日志',len(files),'跳过异常',bad)
    by_model={}
    for t,n,ms in tokens.values():
        if turns.get(t):by_model[turns[t]]=by_model.get(turns[t],0)+n
    return records,turns,{**models,**{s:models.get(s) or models.get(p) for s,p in links.items()}},by_model,tokens
