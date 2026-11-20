"""DeepSeek-only compatible client; credentials go directly from their binding to HTTP.
Reference: ReliableRetail-Agent b2f1935, benchmarks/tau2/run_task0.py and
run_deepseek_customer_support.py. No environment copying or credential persistence.
"""
import os
import time
from urllib.parse import urlsplit
import httpx

DEFAULT_MODEL = 'deepseek-flash'

class ModelError(ValueError):
    def __init__(self,code): self.code=code;super().__init__(code)

def configuration():
    base=os.getenv('DEEPSEEK_API_BASE','').rstrip('/')
    if not base:
        return dict(ready=False,profile='deepseek',model=None,reason='missing_api_configuration',missing_env=['DEEPSEEK_API_BASE'])
    requested=os.getenv('DEEPSEEK_MODEL',DEFAULT_MODEL)
    model=requested.removeprefix('custom_openai/')
    if not model.startswith('deepseek-') or '/' in model:
        return dict(ready=False,profile='deepseek',model=None,reason='non_deepseek_model_rejected',missing_env=[])
    parsed=urlsplit(base)
    if parsed.scheme not in ('https','http') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        return dict(ready=False,profile='deepseek',model=model,reason='invalid_api_base',missing_env=[])
    if parsed.scheme=='http' and parsed.hostname not in ('localhost','127.0.0.1'):
        return dict(ready=False,profile='deepseek',model=model,reason='unsupported_api_url',missing_env=[])
    # Reuse an existing binding, without copying it to another variable/file.
    binding='DEEPSEEK_API_KEY' if 'DEEPSEEK_API_KEY' in os.environ else None
    if binding is None:
        for prefix in ['MODEL','OPENAI']:
            name=os.getenv('MODEL_NAME' if prefix=='MODEL' else 'OPENAI_MODEL','')
            endpoint=os.getenv('MODEL_BASE_URL' if prefix=='MODEL' else 'OPENAI_BASE_URL','').rstrip('/')
            if name.removeprefix('custom_openai/')==model and endpoint==base and prefix+'_API_KEY' in os.environ:
                binding=prefix+'_API_KEY';break
    return dict(ready=binding is not None,profile='deepseek',model=model,requested_model=requested,
                base_url=base,key_binding=binding,missing_env=[] if binding else ['DEEPSEEK_API_KEY'],
                reason=None if binding else 'missing_api_configuration')

def completion(messages,transport=None):
    config=configuration()
    if not config['ready']:raise ModelError(config['reason'])
    # Read the bound secret only here, to send the authorized request. No logs/copies.
    key=os.environ[config['key_binding']]
    if not key:raise ModelError('empty_api_configuration')
    request=dict(model=config['model'],temperature=0,max_tokens=1200,messages=messages,
                 thinking={'type':'disabled'},stream=False)
    try:
        with httpx.Client(timeout=float(os.getenv('MODEL_TIMEOUT_SECONDS','60')),transport=transport) as client:
            response=client.post(config['base_url']+'/chat/completions',headers={'Authorization':'Bearer '+key},json=request)
            response.raise_for_status();data=response.json()
            if not isinstance(data,dict):raise ModelError('invalid_response_envelope')
            return data
    except httpx.TimeoutException:raise ModelError('api_timeout') from None
    except httpx.HTTPStatusError as exc:raise ModelError('http_'+str(exc.response.status_code)) from None
    except httpx.HTTPError:raise ModelError('api_connection_error') from None
    except (TypeError,ValueError) as exc:
        if isinstance(exc,ModelError):raise
        raise ModelError('invalid_response_json') from None

def probe(transport=None):
    config=configuration()
    result=dict(configuration=config,real_api_attempted=False,successful=False,reason=config.get('reason'),duration_ms=None,usage=None,response_model=None)
    if not config['ready']:return result
    start=time.perf_counter();result['real_api_attempted']=transport is None
    try:
        data=completion([{'role':'user','content':'仅返回JSON对象：{"ok":true}。'}],transport)
        content=data['choices'][0]['message']['content']
        if not isinstance(content,str) or not content.strip():raise ModelError('empty_model_content')
        result.update(successful=True,reason=None,usage=usage(data),response_model=data.get('model'))
    except (ModelError,KeyError,IndexError,TypeError) as exc:
        result['reason']=exc.code if isinstance(exc,ModelError) else 'invalid_response_envelope'
    result['duration_ms']=round((time.perf_counter()-start)*1000,2)
    return result

def usage(data):
    value=data.get('usage') or {}
    return {k:v for k,v in value.items() if k in ['prompt_tokens','completion_tokens','total_tokens'] and type(v)==int} or None
