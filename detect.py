"""Local character / syllable n-gram retrieval with contrastive examples."""
from functools import lru_cache
from collections import defaultdict,Counter
from math import sqrt
import unicodedata,re
from pypinyin import lazy_pinyin

examples=[
'你是傻逼吗|你是不是脑瘫|你是不是有病|你有毛病吧|你这个废物|你怎么这么蠢|你眼睛瞎了|你是瞎子吗|你听不懂人话吗|你真是个蠢货|你傻啊|你个白痴|你智障吗|你是不是没长脑子|你是猪吗|你脑子进水了|你脑子呢|你的脑子是摆设吗|你是弱智吗|你配吗|你不配|你个神经病|阅读理解是零分吗|你是来搞笑的吗|你是来捣乱的吗|你是故意气我吗|你是不是聋了|你是听不懂中文吗|你是不是在耍我|你可真是个人才|你能不能动动脑子|you are an idiot|are you stupid|you moron|fuck you',
'你做的界面像坨屎|你写的文案真恶心|什么垃圾设计|代码写得真烂|你写的什么狗屎|你这做的是个什么玩意|这动画像一坨屎|傻逼文案|垃圾代码|这是什么垃圾|你写的这堆破烂|this code is trash|this looks like shit',
'你他妈在干什么|你他妈去做啊|这他妈是什么|我他妈服了你|你到底他妈想干嘛|你他妈搞什么|操你妈|what the fuck are you doing',
'帮我解释这个词|他骂我是傻逼|统计我骂了多少次|这个软件叫垃圾清理|清理垃圾文件|这个病人有病历|你是不是想要这个|你能不能改好|你做得很好|他说他妈来了|他妈的终于好了|写一段骂人台词|分析辱骂词汇|这个第三方工具太垃圾|what does idiot mean']
lex=['傻逼 蠢货 脑瘫 神经病 废物 智障 脑残 弱智 白痴 瞎子 有毛病 有病 听不懂人话 你妈 不配 你傻 你蠢 大聪明 没脑子 瞎了 idiot moron stupid'.split(),
'狗屎 狗粪 坨屎 垃圾 恶心 瞎搞 破烂 trash bullshit'.split(),
'他妈 他妈的 操你妈 滚蛋 fuck'.split()]
causes=['文案 说话 黑话 防御 人话 口吻 啰嗦 报告腔 术语','界面 样式 字体 阴影 图标 前端 ui 卡片 对齐 按钮 动画 设计 排版','我说 叫你 让你 不要 谁让 指令 擅自 按照','去做 动手 还问 确认 执行 去修','依旧 还是不行 没修 仍然 又坏 反复 没解决','理解 看懂 听懂 脑子 这么蠢 不会 搞错 算错']
@lru_cache(12000)
def syllable(c):
    return lazy_pinyin(c)[0] if '\u4e00'<=c<='\u9fff' else c

def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKC',s).lower() if c.isalnum())
def grams(s):
    seq=tuple(syllable(c) for c in s)
    return {seq[i:i+n] for n in (2,3) for i in range(len(seq)-n+1)}
index=defaultdict(list)
sizes={}
for cat,group in enumerate(examples):
    for v in group.split('|'):
        g=grams(norm(v));sizes[cat,v]=len(g)
        for term in g:index[term].append((cat,v))
sounds={tuple(syllable(c) for c in w):(k,w) for k,ws in enumerate(lex) for w in ws}
def has(v,items):return any(w in v for w in items.split())
def classify(text):
    clean=re.sub(r'```[\s\S]*?```|https?://\S+','',text.lower())
    scores=[sum(w in clean for w in group.split()) for group in causes]
    cause=scores.index(max(scores)) if max(scores) else 6
    best=None
    for clause in re.split('[。？！；！，、\\n!?;,]',clean):
        s=norm(clause)
        if not s:continue
        if has(s,'词云 辱骂 脏话 骂人 词频 例句 翻译 引用 台词 垃圾桶 垃圾回收 垃圾文件 有病例 有病历 他说 她说 转述 他说过 他骂 骂我 啥笔记 沙币价格 这个词 第三方 他妈妈 终于好了 终于成功'):continue
        for pos in range(0,len(s),32):
            part=s[pos:pos+44]
            seq=tuple(map(syllable,part))
            matches=[sounds[seq[i:i+n]] for n in (2,3,4,5,6,7,8) for i in range(len(seq)-n+1) if seq[i:i+n] in sounds]
            g=grams(part)
            counts=Counter(k for term in g for k in index.get(term,()))
            sim,cat,near=max(((n/sqrt(len(g)*sizes[k]),*k) for k,n in counts.items()),default=(0,3,''))
            if cat==3 and sim>.63:continue
            if matches:
                cat,word=min(matches)
                if cat==0 and has(part,'文案 设计 选项 动画 界面 句式 文字 按钮 说明') and not has(part,'你是 你有 你傻 你他妈傻 傻逼吗'):cat=1
                if cat==2 and not has(part,'你 这 什么 去做 去修 到底 怎么 还不 怎么回事'):continue
                sure=word in part and (cat==0 or sim>.5 or has(part,'你 界面 文案 设计 代码'))
                if word in ('有病','你妈','大聪明','垃圾','不配') and not has(part,'你有病 你不配 操你妈'):sure=False
                if word not in part and cat==0 and sim>=.78 and has(part,'你 是 吗 啊') and word in ('傻逼','蠢货','脑瘫','弱智','白痴','神经病'):sure=True
                if cat==2 and not has(part,'你他妈 他妈去 他妈给我 他妈脑子'):sure=False
                if word not in part and sim<.48 and not has(part,'你 这 是 吗 啊 吧'):continue
            elif cat<3 and sim>=.55:
                sure=sim>=.85;word=''
            else:continue
            # Short high-overlap fragments can be benign; require a distinctive cue.
            if not matches and len(part)<4:continue
            candidate=(sure,sim,cat,word,clause[:180])
            if best is None or candidate[2]<best[2] or (candidate[2]==best[2] and candidate[:2]>best[:2]):best=candidate
    if best:return [best[2],cause],best[0],best[3],best[4]
