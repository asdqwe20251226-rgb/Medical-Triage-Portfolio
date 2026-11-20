"""Bounded explicit negation and slot normalization; no clinical completeness claim."""
import re
from functools import lru_cache

@lru_cache(maxsize=4)
def _negative_pattern(terms):
    return re.compile(r'(?<!不是)(?<!并非)(?<!不确定)(?<!不能说)(?<!无法确认)(?<!不能确认)(?<!说不清)(?<!不排除)(?:没有|否认|不伴|并无|无)(?:明显|持续)?(?:'+'|'.join(re.escape(t) for t in terms)+')')

def affirmative(text,terms):
    terms=tuple(sorted({t for t in terms if len(t)>=2},key=lambda t:(-len(t),t)))
    return _negative_pattern(terms).sub(' ',text) if terms else text

def user_text(query,history):
    turns=[h['content'] for h in history if h['role']=='user']+[query]
    last_correction=0
    for i,t in enumerate(turns):
        if any(w in t for w in ['说错','更正','不是','改成']):last_correction=i
    return re.sub(r'不是[^，,；。]*[，,；。]','', '；'.join(turns[last_correction:]))

def duration_present(text):
    return bool(re.search(r'(\d+|[一二三四五六七八九十两半]+)(个)?(天|周|星期|月|年|小时|分钟)|昨天|今天|刚刚|很久',text))

def severity_present(text):
    return any(w in text for w in ['轻微','不严重','严重','不影响','影响','能忍','不能忍','程度轻'])
