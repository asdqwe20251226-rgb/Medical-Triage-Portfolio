"""Original upstream Pydantic contracts, extracted without runtime side effects."""

from pydantic import BaseModel, Field

class DeptFallback(BaseModel):
    """LLM 兜底导诊结果"""
    departments: list[str] = Field(description="推荐的最合适就诊科室 1-3 个；若信息确实不足则返回空列表")
    reason: str = Field(default="", description="推荐理由（简短）")
    follow_up: str = Field(default="", description="若信息不足，需要向用户追问的具体内容")


class SymptomResult(BaseModel):
    """Symptom detection result"""
    symptoms: list[str] = Field(description="本轮应抽取的症状列表（遵循'以本轮为主、历史仅承接'原则）")
    severity: str = Field(description="Severity level: low/medium/high/emergency")
    is_emergency: bool = Field(description="Whether this is an emergency situation")


class IntentResult(BaseModel):
    """Intent classification result"""
    intent: str = Field(description="Intent type: appointment/medication/knowledge/emergency/general")
    confidence: float = Field(description="Confidence score: 0-1")
