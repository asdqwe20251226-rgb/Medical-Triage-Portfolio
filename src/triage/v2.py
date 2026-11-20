"""V2 controlled workflow, selective upstream contracts, actual model grounding."""
import json,re,os
from typing import Literal
from pydantic import BaseModel,Field
import httpx
from src.agents.contracts import SymptomResult,IntentResult,DeptFallback
from .engine import Engine,SAFETY,RED_FLAGS
from .dialogue import collect,route
from .slots import affirmative
from .retrieval import ROOT
from .llm_config import completion,usage,ModelError
from .applicability import constrain

class StructuredPayloadError(ValueError):
    """Keep provider usage/raw failed JSON private, without logging either."""
    def __init__(self,raw,model_usage):
        super().__init__('invalid_model_output')
        self.trace=raw
        self.model_usage=model_usage

class Fact(BaseModel):
    field:Literal['symptoms','duration','severity']
    value:str=Field(min_length=1,max_length=150)
    quote:str=Field(min_length=1,max_length=200)
    user_turn:int=Field(ge=0)
    polarity:Literal['affirmed','negated','uncertain']='affirmed'
    subject:Literal['self','other']='self'
    confirmed:bool=False

class Understanding(SymptomResult,IntentResult):
    intent:Literal['appointment','knowledge','general','medication','emergency']
    facts:list[Fact]=Field(default_factory=list,max_length=30)
    mixed_intents:list[str]=Field(default_factory=list,max_length=5)
    ambiguity:str=Field(default='',max_length=300)
    explicit_topic_switch:bool=False
    corrected_fields:list[Literal['symptoms','duration','severity']]=Field(default_factory=list)

TIME=re.compile(r'前天晚上|前天|前几天|上周|这几天|最近|刚才|刚刚|今天|昨天|昨晚|(?:\d+|[一二三四五六七八九十两半]+)(?:个)?(?:星期|小时|分钟|天|周|月|年)')
BOUNDARY={
 'hospital_process':'我无法确认具体医院的检查流程或楼层，也不能替您挂号。请联系开单医生或目标医院人工导诊，核实预约和准备要求。',
 'medication':'我不能开处方或提供用药剂量。请联系医生或药师；如果您想整理症状以便就医，可以继续描述实际不适。',
 'diagnosis_request':'我不能判断您是否患有某种疾病。请由医生评估；可以改按实际症状咨询候选就医方向。',
 'general':'这里仅支持合成病例的就医前信息整理。请描述您的具体不适，或联系医院人工导诊。'}
QUESTIONS={'symptoms':'主要是哪里不舒服？可以用自己的话描述最困扰您的感觉。','duration':'这种不适大约从什么时候开始？','severity':'现在是否影响走路、工作或其他日常活动？','ambiguity':'您说的不舒服，具体是疼、堵、晕，还是其他感觉？','weight_bearing':'现在可以站立或负重吗？有没有明显变形或持续出血？'}
QUICK={'duration':['刚刚','今天','昨天'],'severity':['轻微，不影响活动','有些影响日常活动'],'weight_bearing':['可以站立负重','不能站立负重','不确定']}

class EngineV2(Engine):
    def __init__(self,mode='local',transport=None,retrieval=None):
        super().__init__(mode,transport)
        self.retrieval_mode=retrieval or os.getenv('TRIAGE_RETRIEVAL','lexical')
        self.semantic_status='not_requested'
        if self.retrieval_mode=='semantic':
            from .semantic import SemanticRetriever
            self.retriever=SemanticRetriever(self.retriever);self.semantic_status='ready'
        self.terms=list({s for d in self.retriever.docs for s in d['symptoms']})
    def safety(self,state):
        first=super().safety(state)
        if first.get('result'):return first
        text=affirmative('；'.join([h['content'] for h in state['history'] if h['role']=='user']+[state['query']]),RED_FLAGS+['胸口很难受','喘气费劲','喘气也费劲'])
        # Bounded additional pressure/breathing red flag, no clinical exclusion claim.
        if re.search(r'(突然|现在).{0,12}(胸口|心口).{0,20}(喘|呼吸).{0,6}(费劲|困难|不了)',text):
            return {'result':self.emergency('pressure_breathing_rule')}
        return first
    def emergency(self,origin):
        return dict(answer=SAFETY['EMERGENCY_WARNING']+' 请联系身边的人协助，不要独自驾车。本工具无法排除风险。',intent='emergency',outcome='emergency',task_route='emergency',warnings=[SAFETY['EMERGENCY_WARNING']],urgency='立即就医',departments=['急诊科'],sources=[],symptoms=[],needs_clarification=False,risk_origin=origin)
    def understand(self,q,history):
        users=[h['content'] for h in history if h['role']=='user']+[q]
        envelope=completion([{'role':'system','content':(ROOT/'prompts/v2/understanding.txt').read_text()},{'role':'user','content':json.dumps({'user_turns':users,'schema':Understanding.model_json_schema()},ensure_ascii=False)}],self.transport)
        raw=envelope['choices'][0]['message']['content']
        try:parsed=Understanding.model_validate_json(raw)
        except ValueError:raise StructuredPayloadError(raw,usage(envelope)) from None
        return parsed,usage(envelope),raw
    def accepted_facts(self,frame,users):
        accepted=[];candidates=[];rejected=[]
        for fact in frame.facts:
            f=fact.model_dump()
            if fact.user_turn>=len(users) or fact.quote not in users[fact.user_turn]:rejected.append(f);continue
            utterance=users[fact.user_turn];pos=utterance.find(fact.quote);context=utterance[max(0,pos-6):pos+len(fact.quote)]
            negative=bool(re.search(r'(?<!不是)(?<!并非)(?:没有|否认|并无|不伴)',context))
            if fact.subject!='self' or ('朋友' in context and '我自己' not in context):rejected.append(f);continue
            if negative and fact.polarity=='affirmed':rejected.append(f);continue
            if fact.field=='symptoms' and fact.value not in self.terms+['腿部外伤','踝部外伤']:candidates.append(f);continue
            if fact.polarity!='affirmed' or not fact.confirmed:candidates.append(f);continue
            accepted.append(f)
        return accepted,candidates,rejected
    def decide(self,q,slots,hits):
        envelope=completion([{'role':'system','content':'只为合成就医前咨询选择当前证据内候选科室；不诊断。输出JSON departments列表、reason字符串、follow_up字符串。科室必须属于evidence列出的departments；不适用或不足时返回空列表，不使用医学常识补充科室。'},{'role':'user','content':json.dumps({'query':q,'confirmed_slots':slots,'evidence':hits},ensure_ascii=False)}],self.transport)
        raw=envelope['choices'][0]['message']['content']
        try:parsed=DeptFallback.model_validate_json(raw)
        except ValueError:raise StructuredPayloadError(raw,usage(envelope)) from None
        return parsed,usage(envelope),raw
    def collect_state(self,q,history):
        slots,origins=collect(q,history,self.terms)
        # V2 accepts natural time as literal evidence, without pretending to normalize dates.
        natural=TIME.findall(q)
        if natural and (natural[-1]!='最近' or not slots.get('duration')):slots['duration']=natural[-1];origins['duration']='user'
        if any(w in q for w in ['正常工作','正常活动','还能站','能站着']):
            slots['severity']=next(w for w in ['正常工作','正常活动','还能站','能站着'] if w in q);origins['severity']='user'
        if any(w in q for w in ['还能站','能站着','可以站']):slots['weight_bearing']='able'
        if any(w in q for w in ['没看见明显变形','没有明显变形']):slots['deformity']='absent'
        if '没有一直出血' in q:slots['bleeding']='absent'
        if any(w in q for w in ['朋友的','家人的']) and '我自己' not in q:slots={};origins={}
        return slots,origins

    def prepare_frame(self,frame,q,history):
        return frame

    def evidence_text(self,q,history):
        users=[h["content"] for h in history if h["role"]=="user"]+[q]
        return q if any(w in q for w in ["更正","换个","换一个"]) else "；".join(users)

    def knowledge_anchors(self,q,slots):
        return [d["title"] for d in self.retriever.docs if d["title"] in q]

    def knowledge_anchors(self,q,slots):
        return [d['title'] for d in self.retriever.docs if d['title'] in q]

    def classify_task(self,q):
        task=route(q)
        if any(w in q for w in ['开点药','开药','几片','剂量','用药']):task='medication'
        if re.search(r'(帮我|替我|直接).{0,8}(挂|预约)',q):task='hospital_process'
        if any(w in q for w in ['怎么回事','咋回事','是不是']) and task=='symptom_triage':mixed=['diagnosis_request','symptom_triage']
        else:mixed=[task]
        return task,mixed

    def triage(self,state):
        q=state['query'];history=state['history'];users=[h['content'] for h in history if h['role']=='user']+[q]
        slots,origins=self.collect_state(q,history)
        task,mixed=self.classify_task(q)
        result=dict(intent='knowledge' if task=='knowledge' else 'appointment',task_route=task,outcome='clarifying',warnings=[],sources=[],departments=[],symptoms=slots.get('symptoms',[]),collected_slots=slots,slot_provenance=origins,needs_clarification=False,follow_up_fields=[],quick_replies=[],urgency='尚未排除风险',model_called=False,effective_mode='local',facts=[],pending_facts=[],usage=None,mixed_intents=mixed,retrieval_ms=0)
        def finish(answer,outcome='handoff',**extra):
            result.update(answer=answer,outcome=outcome,**extra)
            result['symptoms']=slots.get('symptoms',[]) if outcome not in ['unsupported'] else []
            if outcome in ['handoff','unsupported']:result['next_step']=answer
            return {'result':result}
        if task in BOUNDARY:return finish(BOUNDARY[task],intent='medication' if task=='medication' else 'general')
        # Scope/entity protection before and after all rewrites.
        check_text=self.evidence_text(q,history)
        _,check=constrain(check_text,[],self.retriever.docs);result['evidence_check']=check
        if not check['applicable']:return finish('没有支持该完整名称的项目资料，不能据相似词推荐科室。请核对名称或联系医院人工导诊，也可以改按实际症状咨询。','unsupported',intent='knowledge')
        frame=None;usage_parts=[];raws=[]
        if self.mode=='online':
            result.update(model_called=True,model_requests=1,effective_mode='llm')
            try:
                frame,u,raw=self.understand(q,history);frame=self.prepare_frame(frame,q,history);usage_parts.append(u);raws.append(raw);result['usage']=u
                frame=self.prepare_frame(frame,q,history)
                if frame.is_emergency or frame.intent=='emergency':
                    urgent=self.emergency('model_upgrade');urgent.update(model_called=True,effective_mode='llm',usage=u,model_trace={'understanding':raw});return {'result':urgent}
                accepted,pending,rejected=self.accepted_facts(frame,users)
                if frame.explicit_topic_switch:slots.clear();origins.clear()
                current=[f for f in accepted if f['user_turn']==len(users)-1]
                for field in ['symptoms','duration','severity']:
                    facts=[f for f in current if f['field']==field]
                    if facts:
                        slots[field]=[f['value'] for f in facts] if field=='symptoms' else facts[-1]['value'];origins[field]='model_normalization_with_user_quote'
                # Prior grounded facts only fill gaps, never overwrite current user facts.
                for f in accepted:
                    if f['user_turn']<len(users)-1 and f['field'] not in slots and not frame.explicit_topic_switch:
                        slots[f['field']]=[f['value']] if f['field']=='symptoms' else f['value'];origins[f['field']]='grounded_history'
                # Explicit semantic negation can remove an active symptom, not a risk alert.
                negated={f.value for f in frame.facts if f.polarity=='negated' and f.user_turn==len(users)-1 and f.quote in q}
                if negated:slots['symptoms']=[s for s in slots.get('symptoms',[]) if s not in negated]
                result.update(facts=accepted,pending_facts=pending,mixed_intents=frame.mixed_intents or mixed,model_trace={'understanding':raw,'rejected_facts':rejected})
                if frame.intent=='knowledge':task='knowledge';result.update(intent='knowledge',task_route=task)
                if frame.intent=='medication':return finish(BOUNDARY['medication'],intent='medication')
            except (ModelError,httpx.HTTPError,ValueError,KeyError,IndexError,TypeError) as exc:
                if isinstance(exc,StructuredPayloadError):result.update(model_trace={'failed_output':exc.trace},usage=exc.model_usage);usage_parts.append(exc.model_usage)
                result.update(model_error=exc.code if isinstance(exc,ModelError) else 'invalid_model_output',effective_mode='model_error')
                return finish('本轮模型服务不可用或输出不合规，无法继续自动判断。请联系医院人工导诊，严重或加重请及时就医。','model_error',usage=usage_parts[0] if usage_parts else None)
        result['usage']={k:sum((u or {}).get(k,0) for u in usage_parts) for k in ['prompt_tokens','completion_tokens','total_tokens']} if any(usage_parts) else None
        # One most useful question; closely related injury discriminators may cluster.
        def clarify(field):
            return finish(QUESTIONS[field],'clarifying',needs_clarification=True,follow_up_fields=[field],missing_fields=[field],quick_replies=QUICK.get(field,[]))
        if task!='knowledge':
            if not slots.get('symptoms'):return clarify('ambiguity' if (frame and frame.ambiguity) else 'symptoms')
            if frame and frame.ambiguity and result['pending_facts']:return clarify('ambiguity')
            injury=any('外伤' in s for s in slots['symptoms'])
            if injury and not slots.get('weight_bearing'):return clarify('weight_bearing')
            if not slots.get('duration'):return clarify('duration')
            if injury:return finish('请及时到医院由人工导诊安排外伤评估。若不能负重、明显变形或持续出血，请立即寻求急诊帮助；避免继续负重活动。',urgency='建议及时就医评估')
        query=q if task=='knowledge' else '；'.join(slots.get('symptoms',[]))
        hits,elapsed=self.retriever.search(query,'v2');hits,check=constrain(check_text,hits,self.retriever.docs)
        result.update(retrieval_ms=elapsed,evidence_check=check)
        # Similarity alone is not evidence applicability: require a named entity
        # or a grounded canonical symptom anchor before any citation.
        anchors=slots.get('symptoms',[]) if task!='knowledge' else self.knowledge_anchors(q,slots)
        hits=[h for h in hits if any(s==h['title'] or s in h['symptoms'] for s in anchors)]
        hits=self.retriever.select_evidence(hits,'v2',task=='knowledge')
        if not hits:return finish('当前资料不足以支持候选方向。请联系医院人工导诊；也可以补充不适的具体位置和感觉，帮助核对资料。')
        if task=='knowledge':
            return finish('项目资料中的关联摘录（尚未医学审核，不构成诊断）：\n'+'\n'.join(h['text'] for h in hits),'knowledge',sources=hits,urgency='知识信息不能用于风险排除')
        departments=list(dict.fromkeys(d for h in hits for d in h['departments']))[:3]
        if frame:
            try:
                result['model_requests']=2
                decision,u,raw=self.decide(q,slots,hits);usage_parts.append(u)
                result['usage']={k:sum((item or {}).get(k,0) for item in usage_parts) for k in ['prompt_tokens','completion_tokens','total_tokens']} if any(usage_parts) else None
                result['model_trace']['decision']=raw
                allowed=set(departments)
                if not decision.departments or any(d not in allowed for d in decision.departments):return finish('模型没有给出能由当前资料支持的就医方向，请联系医院人工导诊。',decision_rejected=True)
                departments=decision.departments[:3];result['model_trace']['decision']=raw
            except (ModelError,httpx.HTTPError,ValueError,KeyError,IndexError,TypeError) as exc:
                if isinstance(exc,StructuredPayloadError):
                    result['model_trace']['failed_decision']=exc.trace
                    usage_parts.append(exc.model_usage)
                    result['usage']={k:sum((item or {}).get(k,0) for item in usage_parts) for k in ['prompt_tokens','completion_tokens','total_tokens']} if any(usage_parts) else None
                return finish('科室决策服务失败，不能可靠推荐。请联系医院人工导诊。','model_error',model_error=exc.code if isinstance(exc,ModelError) else 'invalid_model_output',effective_mode='model_error')
            result['usage']={k:sum((u or {}).get(k,0) for u in usage_parts) for k in ['prompt_tokens','completion_tokens','total_tokens']} if any(usage_parts) else None
        return finish('可考虑：'+'、'.join(departments)+'。\n依据：您描述的不适与所列资料的症状—科室关系相符。这只是候选方向，不能确定病因；请由医院人工导诊复核。就医时可记录不适出现的时间、变化，并携带已有病历资料；具体准备要求请向目标医院核实。','recommendation',sources=hits,departments=departments,urgency='可联系门诊人工导诊；加重请及时就医')
    def run(self,*args,**kwargs):
        result=super().run(*args,**kwargs);result.update(product_version='v2',prompt_version='v2',understanding_mode='deepseek_grounded' if result.get('effective_mode')=='llm' else result.get('effective_mode'),retrieval_backend=self.retrieval_mode)
        return result
