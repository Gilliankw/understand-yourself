"""FastAPI routes."""
from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException

from api.schemas import (
    TopicAnalysisRequest,
    AnalysisResponse,
    BirthDateModuleQueryRequest,
)
from api.deepseek import call_deepseek
from api.kimi import call_kimi
from astro.geocoding import geocode_city
from astro.calculator import calculate_natal_chart
from astro.reasoning import run_full_analysis
from astro.prompts import generate_multi_topic_prompt
from astro.cities import get_all_city_names

router = APIRouter()
logger = logging.getLogger(__name__)


def _resolve_and_calculate(req: TopicAnalysisRequest):
    """Geocode + chart calculation. Returns NatalChart."""
    if req.city:
        try:
            geo = geocode_city(req.city)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))
        lat = geo["latitude"]
        lng = geo["longitude"]
        tz = geo["timezone"]
    elif req.latitude is not None and req.longitude is not None:
        from timezonefinder import TimezoneFinder
        tf = TimezoneFinder()
        lat = req.latitude
        lng = req.longitude
        tz = req.timezone or tf.timezone_at(lat=lat, lng=lng) or "UTC"
    else:
        raise HTTPException(
            status_code=422,
            detail="请提供出生城市，或直接输入经纬度",
        )

    chart = calculate_natal_chart(
        birth_date=req.birth_date,
        birth_time=req.birth_time,
        latitude=lat,
        longitude=lng,
        timezone_str=tz,
    )
    run_full_analysis(chart)
    return chart


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(req: TopicAnalysisRequest):
    if not req.topics:
        raise HTTPException(status_code=422, detail="请至少选择一个分析领域")

    chart = _resolve_and_calculate(req)

    system_prompt, user_prompt = generate_multi_topic_prompt(
        chart=chart,
        topic_keys=req.topics,
        gender=req.gender,
        context=req.context,
    )

    try:
        # 并行：DeepSeek 生成专业报告，Kimi 在拿到结果后润色
        report = await call_deepseek(
            system_prompt,
            user_prompt,
            api_key=req.deepseek_api_key,
        )
    except ValueError as e:
        raise HTTPException(status_code=502, detail=str(e))

    # 用 Kimi 异步润色通俗版本（失败时降级为原文）
    try:
        report_plain = await call_kimi(report, api_key=req.kimi_api_key)
    except Exception as e:
        logger.warning(f"Kimi 润色失败，降级使用原文: {e}")
        report_plain = report

    return AnalysisResponse(
        status="ok",
        report=report,
        report_plain=report_plain,
        topics=req.topics,
    )


@router.post("/analyze-by-birthdate", response_model=AnalysisResponse)
async def analyze_by_birthdate(req: BirthDateModuleQueryRequest):
    """
    快速查询模式：
    仅输入出生年月日 + 模块，即可获得对应模块内容。
    默认使用 12:00 和 UTC，属于便捷模式，精度低于完整出生信息模式。
    """
    if not req.topics:
        raise HTTPException(status_code=422, detail="请至少选择一个分析领域")

    quick_req = TopicAnalysisRequest(
        birth_date=req.birth_date,
        birth_time=req.birth_time,
        latitude=0.0,
        longitude=0.0,
        timezone=req.timezone,
        topics=req.topics,
        deepseek_api_key=req.deepseek_api_key,
        kimi_api_key=req.kimi_api_key,
    )
    return await analyze(quick_req)


@router.get("/cities")
async def get_cities():
    """返回城市名称列表，供前端自动补全。"""
    return {"cities": get_all_city_names()}
