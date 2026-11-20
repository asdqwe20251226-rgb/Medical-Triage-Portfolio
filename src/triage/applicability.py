"""Bounded surface-name applicability, not disease recognition or medical validation.
A named condition must be supported as a whole; a symptom substring is insufficient.
Ordinary symptom descriptions without a disease-like name remain unchanged.
"""
import re

# Only a disease-like surface designation is checked. Symptoms ending in 症状
# and open questions such as 什么病 are deliberately not named conditions.
_DESIGNATION = re.compile(r'[\u4e00-\u9fffA-Za-z0-9·-]{1,40}(?:综合征|障碍|感染|症|病|炎|癌|瘤)(?!状)')
_SCAFFOLD = re.compile(r'会不会是|是不是|可能是|是否|属于|是|由|项目中|知识库中|资料中|没有的|不存在的|未收录的|不熟悉的|所谓的|的|被诊断为|诊断为|确诊为|确诊|患有|患了|得了|疑似|怀疑|关于|查询|咨询|请问|请介绍|介绍|什么是|所谓|叫做|称为|最近|我有|我|孩子有|家人有')
_CONTEXT = re.compile(r'^(?:有|患|因|反复|持续|长期|总是|严重|轻微|轻度|重度)+')
_CLAUSE = re.compile(r'[，,；;。？！?!、\s]|以及|还有|并有|伴有|和|与|或者')

def designated_conditions(query):
    result=[]
    for clause in _CLAUSE.split(query):
        for match in _DESIGNATION.finditer(clause):
            surface=_SCAFFOLD.split(match.group(0))[-1]
            if re.match(r'^(?:没有|否认|并无|不伴|不是)(?!没有)',surface) and not any(w in match.group(0) for w in ['不是没有','并非没有']):continue
            name=_CONTEXT.sub('',surface)
            if len(name)<2 or any(w in name for w in ['什么','哪种','哪些','这种','症状']):continue
            if name not in result:result.append(name)
    return result

def applicability(query,documents):
    names=designated_conditions(query)
    titles={d['title'] for d in documents}
    missing=[name for name in names if name not in titles]
    return dict(applicable=not missing,requested_conditions=names,unsupported_conditions=missing,
                reason='named_condition_not_in_corpus' if missing else None)

def constrain(query,hits,documents):
    check=applicability(query,documents)
    if not check['applicable']:return [],check
    names=set(check['requested_conditions'])
    return ([h for h in hits if h['title'] in names] if names else hits),check
