"""Agent package; importing pure contracts must not construct an LLM."""
__all__=['AgentState']
def __getattr__(name):
    if name=='AgentState':
        from .state import AgentState
        return AgentState
    raise AttributeError(name)
