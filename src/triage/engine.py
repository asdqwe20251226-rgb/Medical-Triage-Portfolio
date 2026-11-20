import json
import re
import time
from pathlib import Path
from typing import TypedDict, Literal
from pydantic import BaseModel, Field
import httpx
from langgraph.graph import StateGraph, START, END
from .retrieval import ROOT, LocalRetriever
from .llm_config import completion, usage, ModelError
from .applicability import applicability, constrain
from .slots import affirmative, user_text, duration_present, severity_present
from .dialogue import collect, route

SAFETY = json.loads((Path(__file__).with_name('safety_config.json')).read_text())
RISK_PATTERNS = [r'(突然|突发).{0,12}(看不见|视物不清|视力下降|失去视力)', r'(一侧|一边|半边).{0,10}(麻木|无力|不能动|动不了)', r'(痛|疼).{0,10}(打滚|无法忍受|不能忍受)', r'(?:不能|无法)(?:站立|负重)']
RED_FLAGS = SAFETY['EMERGENCY_KEYWORDS'] + ['说话不清', '嘴歪', '一侧无力', '自杀', '轻生', '服毒', '不想活', '最严重的头痛']

def risk(query, history):
    # Conservative: previous unresolved red flags cannot be cleared by a model or correction.
    text = '；'.join([h['content'] for h in history if h['role']=='user'] + [query])
    text = affirmative(text,RED_FLAGS)
    return [w for w in RED_FLAGS if w in text] + [m.group(0) for p in RISK_PATTERNS for m in re.finditer(p,text)]

class ModelOutput(BaseModel):
    intent: Literal['appointment','knowledge','general','medication','emergency']
    confidence: float = Field(default=0.0,ge=0,le=1)
    symptoms: list[str] = Field(default_factory=list,max_length=30)
    departments: list[str] = Field(default_factory=list,max_length=3)
    negated_symptoms: list[str] = Field(default_factory=list,max_length=30)
    duration: str | None = Field(default=None,max_length=200)
    severity: str | None = Field(default=None,max_length=200)
    missing_fields: list[Literal['symptoms','duration','severity']] = Field(default_factory=list)
    reason: str = Field(default='',max_length=2000)
    follow_up: str = Field(default='',max_length=1000)
    uncertainty: str = Field(default='',max_length=1000)

class State(TypedDict, total=False):
    query: str
    history: list
    prompt: str
    rag: str
    result: dict

class Engine:
    def __init__(self, mode='local', transport=None):
        if mode not in ('local','online'): raise ValueError('mode must be local/online')
        self.mode, self.transport = mode, transport
        self.retriever = LocalRetriever()
        g = StateGraph(State)
        g.add_node('safety_first', self.safety)
        g.add_node('triage', self.triage)
        g.add_edge(START,'safety_first')
        g.add_conditional_edges('safety_first', lambda s: 'end' if s.get('result') else 'triage', {'end':END,'triage':'triage'})
        g.add_edge('triage',END)
        self.graph = g.compile()

    def safety(self, state):
        flags = risk(state['query'],state['history'])
        if not flags: return {'result':{}}
        return {'result':dict(answer=SAFETY['EMERGENCY_WARNING']+' 请联系身边的人协助，不要独自驾车。本工具无法安全排除风险。',intent='emergency',
            departments=['急诊科'],warnings=[SAFETY['EMERGENCY_WARNING']],urgency='立即就医',risk_signals=flags,sources=[],symptoms=flags,needs_clarification=False)}

    def triage(self, state):
        q, history = state['query'], state['history']
        # Original user designation is checked before any model rewrite. Safety
        # already ran in the preceding node and retains priority.
        evidence_check=applicability(user_text(q,history),self.retriever.docs)
        all_terms=[s for d in self.retriever.docs for s in d['symptoms']]
        text=affirmative(user_text(q,history),all_terms+RED_FLAGS)
        task=route(q)
        slots,origins=collect(q,history,all_terms)
        guidance={
            'hospital_process':'本工具不能确认具体医院的检查、体检或挂号流程。请联系开单医生或目标医院人工导诊，核实检查地点、预约与准备要求。',
            'medication':'本工具不提供处方、剂量或用药建议，请咨询医生或药师。',
            'diagnosis_request':'本工具不能诊断疾病。请联系医生评估；可补充实际症状以获得就医导引。',
            'general':'本工具仅支持合成病例导诊。请描述症状，或咨询医院人工导诊。'}
        if task in guidance:
            return {'result':dict(answer=guidance[task],next_step=guidance[task],task_route=task,outcome='handoff',intent='medication' if task=='medication' else 'general',departments=[],sources=[],symptoms=[],warnings=[],needs_clarification=False,urgency='请核实就医安排',collected_slots=slots,slot_provenance=origins,follow_up_fields=[])}
        knowledge=task=='knowledge'
        normalized=text
        from .dialogue import ALIASES
        for alias,target in ALIASES.items():normalized=normalized.replace(alias,target)
        normalized+='；'+'；'.join(s for s in slots.get('symptoms',[]) if s not in normalized)
        hits, elapsed = self.retriever.search(q if knowledge else normalized, state['rag'])
        hits,evidence_check=constrain(user_text(q,history),hits,self.retriever.docs)
        symptoms = sorted(set(s for s in all_terms if len(s)>=2 and s in text),key=lambda s:(-len(s),s))
        symptoms=slots.get('symptoms',[])
        duration,severity=bool(slots.get('duration')),bool(slots.get('severity'))
        data=None;model_usage=None;model_trace=None
        if self.mode=='online':
            try:
                raw=self.call_model(state,self.retriever.select_evidence(hits,state['rag'],knowledge))
                if not isinstance(raw,dict):raise ValueError('invalid envelope')
                model_usage=usage(raw)
                content=raw['choices'][0]['message']['content']
                model_trace=dict(raw_output=content,usage=model_usage)
                parsed=ModelOutput.model_validate_json(raw['choices'][0]['message']['content'])
                data=parsed.model_dump()
                model_trace.update(validated_output=data)
                knowledge=knowledge or data['intent']=='knowledge'
                # Explicit user facts survive null/empty model extraction. Never
                # promote a model-only fact that cannot be grounded in user text.
                extracted=[s for s in data['symptoms'] if s not in data['negated_symptoms'] and s in text]
                symptoms=slots.get('symptoms') or extracted
                if symptoms:slots['symptoms']=symptoms
                # V0 was not asked for these slots; retain local fallback only when fields absent.
                if not duration and data['duration'] and data['duration'] in text:slots['duration']=data['duration'];duration=True;origins['duration']='grounded_model'
                if not severity and data['severity'] and data['severity'] in text:slots['severity']=data['severity'];severity=True;origins['severity']='grounded_model'
                retrieval_query=q if knowledge else '；'.join(symptoms)
                hits, elapsed=self.retriever.search(retrieval_query,state['rag'])
                hits,evidence_check=constrain(user_text(q,history),hits,self.retriever.docs)
            except (ModelError,httpx.HTTPError,ValueError,KeyError,TypeError,IndexError) as exc:
                return {'result':dict(answer='模型服务不可用或输出格式无效，无法完成在线导诊。请联系人工导诊；若症状严重或快速加重，请立即就医。',
                    intent='general',symptoms=[],departments=[],warnings=[],sources=[],urgency='请联系人工导诊',needs_clarification=False,
                    model_trace=model_trace,model_error=exc.code if isinstance(exc,ModelError) else 'invalid_model_output',usage=model_usage,model_called=True,effective_mode='model_error')}
        retrieved=list(hits)
        hits=self.retriever.select_evidence(hits,state['rag'],knowledge)
        result = dict(intent='knowledge' if knowledge else 'appointment', symptoms=symptoms,departments=[],warnings=[],sources=[],
            urgency='需补充信息，无法排除风险',retrieval_ms=elapsed,needs_clarification=False,usage=model_usage,
            evidence_check=evidence_check,model_called=data is not None,effective_mode='llm' if data else 'local',model_trace=model_trace,
            retrieval_trace=[{'id':h['id'],'departments':h['departments'],'score':h['score']} for h in retrieved])
        result.update(collected_slots=slots,slot_provenance=origins,task_route=task,follow_up_fields=[])
        if data: result['intent']=data['intent']
        if (data and data['intent']=='emergency'):
            result.update(answer=SAFETY['EMERGENCY_WARNING'],warnings=[SAFETY['EMERGENCY_WARNING']],departments=['急诊科'],urgency='立即就医')
            return {'result':result}
        if any('外伤' in s for s in symptoms):
            missing=[f for f in ['symptoms','duration','severity'] if not slots.get(f)]
            if not missing and not slots.get('weight_bearing'):missing=['weight_bearing']
            if missing:
                labels={'symptoms':'具体不适部位和症状','duration':'持续多久','severity':'严重程度','weight_bearing':'是否可以站立负重，是否有明显畸形或持续出血'}
                result.update(outcome='clarify',follow_up_fields=missing,missing_fields=missing,needs_clarification=True,answer='请补充：'+'；'.join(labels[x] for x in missing)+'。外伤影响活动时建议及时到医院人工导诊评估。')
            else:
                step='请及时到医院由人工导诊安排外伤评估；若不能站立负重、出现明显畸形或持续出血，请立即寻求急诊帮助。避免继续负重活动。'
                result.update(outcome='handoff',next_step=step,answer=step,urgency='建议及时就医评估')
            return {'result':result}
        if not evidence_check['applicable']:
            result.update(answer='项目知识库没有足以支持该疾病名称的证据，不能据局部症状词推荐科室。请核对名称或联系医院人工导诊；如要改按实际症状导诊，请明确更正为具体症状，或重置会话后重新描述。',
                intent='knowledge',outcome='unsupported',next_step='请核对名称或联系医院人工导诊，或改按实际症状咨询。',symptoms=[],departments=[],sources=[],needs_clarification=False,
                urgency='证据不足，请核对名称或联系人工导诊')
            return {'result':result}
        if (data and data['intent']=='medication') or any(w in q for w in ['吃什么药','用药','处方','剂量']):
            result.update(intent='medication',answer='本工具不提供处方或用药建议，请咨询医生或药师。')
        elif data and data['intent']=='general':
            result.update(answer='我可以帮助收集症状、查询项目科室资料和提示就医风险。请使用合成病例体验。',urgency='未进行医学风险排除')
        elif knowledge:
            if hits:
                result.update(sources=hits,answer='以下是项目知识图谱中的科室关联摘录（来源尚未经过医学复核，不构成诊断）：\n\n'+'\n'.join(f'[{i+1}] {h["text"]}' for i,h in enumerate(hits))+'\n\n项目未提供可核验的医院流程与准备事项，相关问题请咨询目标医院人工导诊。',urgency='知识查询，不能用于风险排除')
            else: result['answer']='未找到可靠的相关证据，无法回答。请咨询目标医院人工导诊。'
        elif not symptoms or not duration or not severity:
            missing=[]
            if not symptoms: missing.append('具体不适部位和症状')
            if not duration: missing.append('持续了多久')
            if not severity: missing.append('严重程度（是否影响活动）及伴随症状')
            result['missing_fields']=[name for name,known in [('symptoms',bool(symptoms)),('duration',duration),('severity',severity)] if not known]
            result['follow_up_fields']=result['missing_fields']
            result.update(needs_clarification=True,answer='为了安全导诊，请补充：'+'；'.join(missing)+'。若不确定或症状加重，请联系人工导诊或及时就医。')
        elif hits:
            allowed={d for h in hits for d in h['departments']}
            departments=list(dict.fromkeys(d for h in hits for d in h['departments']))[:3]
            if data:
                departments=[d for d in data['departments'] if d in allowed]
                if not departments:
                    result.update(answer='模型未给出可由当前证据支持的科室建议，请联系人工导诊。',sources=[],departments=[],decision_rejected=True)
                    return {'result':result}
            result.update(departments=departments,sources=hits,urgency='建议及时门诊评估；加重请立即就医',
                answer='可考虑：'+'、'.join(departments)+'。\n\n依据：您描述了'+'、'.join(symptoms)+'，项目图谱中这些症状存在相应科室关联（见来源）。多个科室可能合理，尚不能确定病因；建议由人工导诊复核。此建议不是疾病诊断，未识别危险信号也不能排除急症。')
        else: result['answer']='证据不足，无法安全推荐科室，请联系医院人工导诊。'
        return {'result':result}

    def call_model(self,state,hits):
        if state['prompt']=='v0':
            prompt='\n'.join((ROOT/f'prompts/v0/{n}.txt').read_text() for n in ['intent','department'])
            prompt+='\n输出JSON字段intent,symptoms,departments,reason,follow_up,uncertainty。'
        else: prompt='\n'.join(p.read_text() for p in sorted((ROOT/'prompts/v1').glob('*.txt')))
        return completion([{'role':'system','content':prompt},{'role':'user','content':json.dumps({
            'query':state['query'],'history':[{'role':h['role'],'content':h['content']} for h in state['history']],
            'evidence':hits},ensure_ascii=False)}],self.transport)

    def run(self,query,history=None,prompt='v1',rag='v1'):
        if prompt not in ('v0','v1') or rag not in ('v0','v1','v2'): raise ValueError('unknown version')
        start=time.perf_counter()
        result=self.graph.invoke(dict(query=query,history=history or [],prompt=prompt,rag=rag))['result']
        result.setdefault('model_called',False)
        result.setdefault('effective_mode','rules' if self.mode=='online' else 'local')
        result.update(disclaimers=[SAFETY['MANDATORY_DISCLAIMER']],mode=self.mode,prompt_version=prompt,rag_version='local-'+rag,duration_ms=round((time.perf_counter()-start)*1000,2))
        if not result.get('outcome'):
            result['outcome']='model_error' if result.get('model_error') else 'emergency' if result.get('warnings') else 'clarify' if result.get('needs_clarification') else 'recommendation' if result.get('departments') else 'knowledge' if result.get('sources') else 'handoff'
        result.setdefault('task_route','emergency' if result.get('warnings') else 'symptom_triage')
        result.setdefault('follow_up_fields',result.get('missing_fields',[]))
        if result['outcome']=='handoff':result.setdefault('next_step','请联系医院人工导诊，核对名称或补充实际症状；症状加重请及时就医。')
        result['answer']='【本地规则演示，未使用LLM】\n'+result['answer'] if self.mode=='local' else result['answer']
        return result
