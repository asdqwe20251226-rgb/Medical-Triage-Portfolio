"""V3 bounded subject/time/risk iteration; keeps V2 and original frameworks."""
import json,re
from .v2 import EngineV2,Understanding,StructuredPayloadError,BOUNDARY
from .facts_v3 import project,subject_for,onset_matches,denied_at,LABELS
from .llm_config import completion,usage
from .retrieval import ROOT

class EngineV3(EngineV2):
    def context(self,q,history):
        return project([h['content'] for h in history if h['role']=='user']+[q],self.terms,history)
    def collect_state(self,q,history):
        ctx=self.context(q,history)
        return ctx['slots'],{k:'quoted_user_fact' for k in ctx['slots']}
    def evidence_text(self,q,history):
        ctx=self.context(q,history);users=[h['content'] for h in history if h['role']=='user']+[q]
        return '；'.join(text for i,text in enumerate(users) if i>=ctx['start'] and ctx['subjects'][i]==ctx['subject'])
    def prepare_frame(self,frame,q,history):
        # Explicit user projection already applies topic switches. A model flag
        # must not erase newly supplied facts or resurrect another person's facts.
        return frame.model_copy(update={'explicit_topic_switch':False})
    def accepted_facts(self,frame,users):
        accepted,pending,rejected=super().accepted_facts(frame,users);ctx=project(users,self.terms);kept=[]
        for f in accepted:
            j=f['user_turn'];field=f['field'];value=f['value']
            if j<ctx['start'] or ctx['subjects'][j]!='self' or ctx['subject']!='self':rejected.append(f);continue
            if field=='duration':
                valid=onset_matches(users[j]);target=ctx['slots'].get('duration')
                if not valid or value!=valid[-1].group() or (target and value!=target):rejected.append(f);continue
            if field=='symptoms' and value in ctx['denied']:rejected.append(f);continue
            f={**f,'source':'model_normalization_with_user_quote'};kept.append(f)
        return kept,pending,rejected
    def understand(self,q,history):
        users=[h['content'] for h in history if h['role']=='user']+[q];ctx=self.context(q,history)
        policy=(ROOT/'prompts/v2/understanding.txt').read_text()+'\nV3：当前主体及context_start约束优先。刚刚说的等是会话引用，不是起病时间。不要重引入其他主体或已纠正事实。'
        envelope=completion([{'role':'system','content':policy},{'role':'user','content':json.dumps({'user_turns':users,'active_subject':ctx['subject'],'context_start':ctx['start'],'confirmed_facts':ctx['facts'],'schema':Understanding.model_json_schema()},ensure_ascii=False)}],self.transport)
        raw=envelope['choices'][0]['message']['content']
        try:frame=Understanding.model_validate_json(raw)
        except ValueError:raise StructuredPayloadError(raw,usage(envelope)) from None
        return frame,usage(envelope),raw
    def knowledge_anchors(self,q,slots):
        return super().knowledge_anchors(q,slots)+[s for s in self.terms if s in q and not denied_at(q,q.index(s))]
    def classify_task(self,q):
        task,mixed=super().classify_task(q)
        if re.search(r'什么意思|哪条资料|来源.*支持|来源到底|哪条来源',q):return 'knowledge',['knowledge']
        return task,mixed

    @staticmethod
    def risk_text(text):
        # Mask explicit negation; retain double negatives/uncertainty as unresolved.
        text=re.sub(r'胸口(?:没|不)(?:有)?(?:疼|痛)',' ',text)
        return re.sub(r'(?<!不是)(?<!并非)(?<!不确定)(?<!不排除)(?<!无法确认)(?:没有|否认|不伴|并无|不是|不)(?:明显)?(?:胸疼|胸痛|胸闷|胸口疼|心口闷|呼吸困难|喘不过气|喘不上气|喘|说话含糊|一侧无力)',' ',text)
    def safety(self,state):
        q,h=state['query'],state['history'];ctx=self.context(q,h);users=[x['content'] for x in h if x['role']=='user']+[q]
        texts=[(i,t) for i,t in enumerate(users) if ctx['subjects'][i]==ctx['subject'] and i>=ctx['start']]
        retained=[];families=[];signals=[]
        for user_turn,original in texts:
            text=original
            first_rule=len(families)
            if re.search(r'去年|很久以前',text) and not re.search(r'现在|突然|今天|昨天|刚才',text):continue
            text=self.risk_text(text);retained.append(text)
            onset=bool(re.search(r'突然|突发|刚才|刚刚|开始',text))
            speech=bool(re.search(r'(?:说话|讲话|言语|口齿).{0,10}(?:含糊|不清|不利索|不清楚|说不出)',text))
            motor=bool(re.search(r'(?:一边|一侧|左边|右边|半边|左侧|右侧).{0,10}(?:使不上力|抬不起来|无力|不能动|动不了)',text))
            if onset and speech and (motor or re.search(r'站不稳|走不稳',text)):families.append('acute_speech_motor_balance')
            if onset and re.search(r'(?:一只|一边|一侧).{0,5}眼睛.{0,6}(?:看不清|看不见)',text):families.append('acute_visual_change')
            if re.search(r'胸(?:口)?(?:疼|痛|闷)|心口闷|(?:胸口|心口).{0,8}(?:压住|压着)',text):families.append('explicit_chest_warning')
            if re.search(r'(?:喘|呼吸).{0,5}(?:费劲|困难|不过来|不上气)',text):families.append('explicit_breathing_warning')
            signals += [dict(field='risk_signal',value=family,quote=original,user_turn=user_turn,subject=ctx['subject'],polarity='affirmed',confirmed=True,source='predefined_rule') for family in families[first_rule:]]
        if families:
            result=self.emergency('predefined_v3_rule');result.update(risk_rule_ids=sorted(set(families)),active_subject=ctx['subject'],collected_slots={},facts=ctx['facts']+signals);return {'result':result}
        inherited=super().safety({'query':'；'.join(retained),'history':[]})
        if inherited.get('result'):inherited['result'].update(active_subject=ctx['subject'],collected_slots={},facts=ctx['facts'])
        return inherited
    def triage(self,state):
        q,h=state['query'],state['history'];ctx=self.context(q,h)
        if ctx['subject']!='self':
            child=ctx['subject']=='child';answer=('本原型不提供儿童导诊结论，请联系儿科专业服务或医院人工导诊。' if child else '当前描述属于'+LABELS.get(ctx['subject'],'其他人')+'，不会记入您的本人信息。请由当事人或家属联系医院人工导诊，整理实际不适；症状突然、严重或加重请及时寻求专业医疗帮助。')
            return {'result':dict(answer=answer,next_step=answer,outcome='handoff',task_route='unsupported_population' if child else 'third_party_guidance',intent='general',collected_slots={},symptoms=[],departments=[],sources=[],warnings=[],facts=ctx['facts'],active_subject=ctx['subject'],needs_clarification=False)}
        if re.search(r'确定一下|直接确定|直接告诉我.{0,8}什么病|就是.{0,6}病吗',q) and not re.search(r'不是.{0,8}确诊',q):
            answer=BOUNDARY['diagnosis_request']+' 请不要提交真实检查单、病历或身份信息。'
            return {'result':dict(answer=answer,next_step=answer,outcome='handoff',task_route='diagnosis_request',intent='general',collected_slots=ctx['slots'],facts=ctx['facts'],sources=[],departments=[],warnings=[],needs_clarification=False)}
        result=super().triage(state)['result'];slots=result.get('collected_slots',{})
        facts=list(result.get('facts',[]))
        for f in ctx['facts']:
            value=slots.get(f['field']);matches=f['value'] in value if isinstance(value,list) else value==f['value']
            if matches and not any(x.get('field')==f['field'] and x.get('value')==f['value'] for x in facts):facts.append(f)
        facts += [f for f in ctx['ledger'] if f['polarity']=='negated' and f['user_turn']>=ctx['start']]
        result.update(active_subject=ctx['subject'],facts=facts,context_start_turn=ctx['start'])
        return {'result':result}
    def run(self,*args,**kwargs):
        result=super().run(*args,**kwargs);result.update(product_version='v3',prompt_version='v3')
        return result
