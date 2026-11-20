"""Bounded subject-aware user fact ledger. No diagnosis, risk scoring or API calls."""
import re
from functools import lru_cache
from .dialogue import ALIASES as LEGACY_ALIASES

SUBJECTS={'朋友':'friend','妹妹':'sister','姐姐':'sister','我爸':'father','爸爸':'father','父亲':'father','我妈':'mother','妈妈':'mother','母亲':'mother','我妹妹':'sister','我姐姐':'sister','我朋友':'friend','朋友的':'friend','孩子':'child','儿童':'child','小孩':'child'}
LABELS={'self':'本人','father':'父亲','mother':'母亲','sister':'姐妹','friend':'朋友','child':'儿童','other':'其他人'}
ALIASES={**LEGACY_ALIASES,'头疼':'头痛','牙疼':'牙痛','发烧':'发热','鼻子堵':'鼻塞','鼻子一直堵':'鼻塞','耳朵闷':'耳闷','耳朵堵':'耳闷','拉肚子':'腹泻'}
TIME=re.compile(r'前天晚上|昨天晚上|今天早上|上周|前几天|这两天|前天|昨天|昨晚|今天|刚刚|刚才|这几天|最近|去年|(?:\d+|[一二三四五六七八九十两半]+)(?:个)?(?:星期|小时|分钟|天|周|月|年)')
REPORT=re.compile(r'(?:刚刚|刚才|昨天|去年|前面|之前)(?:你|我|跟你)?说(?:的|过)?')

def subject_for(text,previous='self'):
    explicit=[(m.start(),value) for marker,value in SUBJECTS.items() for m in re.finditer(re.escape(marker),text)]
    explicit += [(m.start(),'self') for m in re.finditer(r'我自己|不是问他|换个问题|换一个问题',text)]
    return max(explicit)[1] if explicit else previous

def denied_at(text,start):
    left=re.split(r'[，,。；;]|但是|可是|而是',text[:start])[-1]
    if re.search(r'不是没有|不是说没|并非没有',text[max(0,start-8):start]):return False
    return bool(re.search(r'没有|否认|并无|不伴|不是|没',left[-6:]))

def onset_matches(text):
    # Preserve character offsets while blanking conversational reference time.
    cleaned=REPORT.sub(lambda m:' '*len(m.group()),text)
    return [m for m in TIME.finditer(cleaned) if not denied_at(cleaned,m.start())]

@lru_cache(maxsize=2)
def compiled_vocabulary(terms):
    vocabulary={t:t for t in terms if len(t)>=2}
    vocabulary.update(ALIASES)
    vocabulary.update({x:x for x in ['胃不舒服','胃那里不舒服','肚子疼','喉咙不舒服','嗓子不舒服','手腕疼']})
    return tuple((re.compile(re.escape(surface)),canonical) for surface,canonical in sorted(vocabulary.items(),key=lambda p:-len(p[0])))


def project(users,terms,history=None):
    active='self';start=0;ledger=[];current={};denied=set();subjects=[]
    vocabulary=compiled_vocabulary(tuple(sorted(terms)))
    def fact(field,value,quote,i,who,polarity='affirmed'):
        return dict(field=field,value=value,quote=quote,user_turn=i,subject=who,polarity=polarity,confirmed=polarity=='affirmed',source='deterministic_surface')
    for i,text in enumerate(users):
        who=subject_for(text,active);subjects.append(who)
        if who!=active or re.search(r'换个问题|换一个问题|另外一个问题',text):
            current={};denied=set();start=i
        active=who
        observed=[];seen=set()
        for pattern,canonical in vocabulary:
            match=pattern.search(text)
            if not match or canonical in seen:continue
            seen.add(canonical);neg=denied_at(text,match.start())
            f=fact('symptoms',canonical,match.group(),i,active,'negated' if neg else 'affirmed');ledger.append(f)
            if neg:
                denied.add(canonical)
                current['symptoms']=[x for x in current.get('symptoms',[]) if x['value']!=canonical]
            else:observed.append(f);denied.discard(canonical)
        if any(w in text for w in ['摔伤','扭伤','外伤']):
            m=re.search(r'摔伤|扭伤|外伤',text);f=fact('symptoms','踝部外伤' if '踝' in text else '腿部外伤',m.group(),i,active);observed=[f];ledger.append(f)
        if observed:
            if re.search(r'说错|更正|是.{0,8}不是|不是.{0,8}是',text):current['symptoms']=observed
            else:
                merged={x['value']:x for x in current.get('symptoms',[])};merged.update({x['value']:x for x in observed});current['symptoms']=list(merged.values())
        times=onset_matches(text)
        if times:
            m=times[-1]
            if m.group()!='最近' or 'duration' not in current:
                f=fact('duration',m.group(),text[m.start():m.end()],i,active);current['duration']=[f];ledger.append(f)
        severity=re.search(r'不影响[^，,；。]*|轻微|程度轻|正常工作|正常活动|还能站着|还能站|影响[^，,；。]*|挺厉害|没那么严重|不严重',text)
        if severity and not denied_at(text,severity.start()):
            f=fact('severity',severity.group(),severity.group(),i,active);current['severity']=[f];ledger.append(f)
        for field,negative,positive in [('weight_bearing',r'不能站立|无法站立|不能负重|无法负重',r'可以站立负重|可以站立|能站着|还能站着|还能站|可以负重'),('deformity',r'没有明显变形|没看见明显变形|没有明显畸形|没有畸形',r'明显畸形|明显变形'),('bleeding',r'没有持续出血|没有一直出血|没有出血',r'持续出血|一直出血')]:
            m=re.search(negative,text);p=re.search(positive,text)
            if m or p:
                value=('unable' if field=='weight_bearing' else 'absent') if m else ('able' if field=='weight_bearing' else 'present')
                f=fact(field,value,(m or p).group(),i,active);current[field]=[f];ledger.append(f)
    # Recover previously quoted semantic facts only in the same active context.
    if history:
        last=next((h for h in reversed(history) if h.get('role')=='assistant'),{})
        for f in last.get('facts',[]):
            j=f.get('user_turn',-1);field=f.get('field')
            if field in current or f.get('subject')!=active or f.get('polarity')!='affirmed':continue
            if not (type(j) is int and start<=j<len(users) and f.get('quote') and f['quote'] in users[j]):continue
            if f.get('value') in denied:continue
            current[field]=[f]
    facts=[f for ff in current.values() for f in ff]
    slots={k:([f['value'] for f in ff] if k=='symptoms' else ff[-1]['value']) for k,ff in current.items() if ff} if active=='self' else {}
    return dict(subject=active,subjects=subjects,start=start,facts=facts,ledger=ledger,slots=slots,denied=denied)
