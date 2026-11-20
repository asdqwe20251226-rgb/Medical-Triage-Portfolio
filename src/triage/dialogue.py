"""Grounded dialogue slots and bounded product routing; no diagnosis inference."""
import re
from .slots import affirmative

ALIASES={'脑袋疼':'头痛','拉肚子':'腹泻'}
TIME=re.compile(r'(?:\d+|[一二三四五六七八九十两半]+)(?:个)?(?:星期|小时|分钟|天|周|月|年)|刚刚|今天|昨天|昨晚|很久')

def collect(query, history, terms):
    previous=next((h.get('collected_slots') for h in reversed(history) if h.get('collected_slots')),None)
    old=previous or {}
    # Old clients may carry only content. Rebuild from user turns, never assistant prose.
    if previous is None and history:
        old={}
        for h in history:
            if h['role']=='user':old=collect(h['content'],[{'role':'assistant','collected_slots':old}],terms)[0]
    slots=dict(old);origins={k:'history' for k,v in slots.items() if v}
    if any(w in query for w in ['换个问题','换一个问题','另外一个问题','新问题']):slots={};origins={}
    text=query
    for alias,target in ALIASES.items():text=text.replace(alias,target)
    positive=affirmative(re.sub(r'不是[^，,；。]*[，,；。]', '', text),terms)
    symptoms=sorted({s for s in terms if len(s)>=2 and s in positive},key=lambda s:(-len(s),s))
    injury=any(w in text for w in ['摔伤','扭伤','外伤'])
    if injury:symptoms=['踝部外伤' if any(w in text for w in ['脚踝','踝']) else '腿部外伤']
    if symptoms:
        # A newly described symptom changes the active condition; explicit slot-only
        # corrections do not erase the other slots.
        changed=slots.get('symptoms') and not set(symptoms)&set(slots['symptoms'])
        if changed:
            slots={};origins={}
        slots['symptoms']=symptoms;origins['symptoms']='user'
    time=TIME.search(text)
    if time:slots['duration']=time.group();origins['duration']='user'
    severity_text=re.sub(r'(?:不是|并非)(?:轻微|不严重|严重)[，,；。]?', '', text)
    severity=re.search(r'不影响[^，,；。]*|轻微|不严重|不能忍|严重|影响[^，,；。]*|程度轻微|程度轻',severity_text)
    if severity:slots['severity']=severity.group().replace('程度','');origins['severity']='user'
    if any('外伤' in s for s in slots.get('symptoms',[])):
        for field,negative,positive_words in [
            ('weight_bearing',['不能负重','无法负重','不能站立','无法站立'],['可以站立','可以负重','能负重','能站立','可以站立负重']),
            ('deformity',['没有明显畸形','没有畸形','无畸形'],['明显畸形']),
            ('bleeding',['没有持续出血','没有出血','无出血','没有明显出血'],['持续出血','明显出血'])]:
            if any(w in text for w in negative):slots[field]='unable' if field=='weight_bearing' else 'absent';origins[field]='user'
            elif any(w in text for w in positive_words):slots[field]='able' if field=='weight_bearing' else 'present';origins[field]='user'
    return slots,origins

def route(q):
    if any(w in q for w in ['吃什么药','吃多少','用药','处方','剂量']):return 'medication'
    if any(w in q for w in ['诊断','确诊']) and any(w in q for w in ['请','帮我','是不是']):return 'diagnosis_request'
    if any(w in q for w in ['胸片','体检','预约检查','检查报告','几点','抽血','挂号','医保','就诊准备','流程']):return 'hospital_process'
    if any(w in q for w in ['笑话','天气','你好']):return 'general'
    return 'knowledge' if any(w in q for w in ['什么是','职责','知识','介绍','哪些科室','科室负责','关联哪些','关联的科室']) else 'symptom_triage'
