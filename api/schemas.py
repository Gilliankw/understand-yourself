"""Request / response schemas."""
from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field


class BirthDataRequest(BaseModel):
    birth_date: str = Field(..., description="生日 YYYY-MM-DD")
    birth_time: str = Field(..., description="出生时间 HH:MM")
    city: Optional[str] = Field(None, description="出生城市名称（优先）")
    latitude: Optional[float] = Field(None, description="纬度（手动输入时使用）")
    longitude: Optional[float] = Field(None, description="经度（手动输入时使用）")
    timezone: Optional[str] = Field(None, description="时区字符串（可选，配合经纬度）")


class TopicContext(BaseModel):
    """额外的用户情境，用于精准化分析。"""
    # 婚姻
    marriage_status: Optional[Literal["未婚", "已婚", "恋爱中", "离异"]] = None
    # 工作意图（用户选择当前最关心的工作问题）
    work_intention: Optional[Literal[
        "想找到合适的工作",
        "希望职场晋升发展",
        "工作与生活难以平衡",
        "考虑转行或换赛道",
        "其他工作问题",
    ]] = None


class TopicAnalysisRequest(BaseModel):
    birth_date: str
    birth_time: str
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = None
    topics: list[str] = Field(..., description="用户选择的领域 key 列表")
    gender: Optional[Literal["男", "女"]] = Field(None, description="性别（可选，影响话语风格）")
    context: Optional[TopicContext] = Field(None, description="用户当前情境补充")
    deepseek_api_key: Optional[str] = Field(
        None,
        description="用户自带的 DeepSeek API Key（优先于服务端环境变量）",
    )
    kimi_api_key: Optional[str] = Field(
        None,
        description="用户自带的 Kimi API Key（可选，用于通俗化改写）",
    )


class BirthDateModuleQueryRequest(BaseModel):
    birth_date: str = Field(..., description="生日 YYYY-MM-DD")
    topics: list[str] = Field(..., description="要查询的模块 key 列表")
    deepseek_api_key: str = Field(..., description="用户 DeepSeek API Key")
    kimi_api_key: Optional[str] = Field(None, description="用户 Kimi API Key（可选）")
    birth_time: str = Field("12:00", description="默认中午12:00，可选覆盖")
    timezone: str = Field("UTC", description="默认 UTC，可选覆盖")


class ChartResponse(BaseModel):
    status: str
    chart_summary: dict


class AnalysisResponse(BaseModel):
    status: str
    report: str            # 专业版（DeepSeek 原文）
    report_plain: str      # 通俗版（Kimi 润色）
    topics: list[str]
