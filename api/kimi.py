"""Kimi (Moonshot) API async client for plain-language polishing."""
from __future__ import annotations

import asyncio
import logging

import httpx

from config import KIMI_API_KEY

logger = logging.getLogger(__name__)

KIMI_BASE_URL = "https://api.moonshot.cn/v1"
KIMI_MODEL = "moonshot-v1-8k"
MAX_RETRIES = 3
RETRY_DELAY = 2.0

KIMI_SYSTEM_PROMPT = """你是一位文字改写师，专门把占星专业报告改写成通俗易懂、逻辑清晰的议论文式解读。

【改写结构要求】
每个领域板块必须按以下三段式重新组织（保留原有标题不变，内容按此结构改写）：

**论点**（开头 1-2 句）
直接点出这个领域"问题是什么"——用日常语言说清楚：你在这方面遇到的核心困难或特征是什么。

**论据**（主体段落）
解释"为什么会这样"——从星盘逻辑出发，说明是什么样的思维惯性、行为模式或性格倾向造成了这个问题。不要用专业术语，改用日常表达，比如不说"土星合相宫主星"，改说"你骨子里有一种对失败的恐惧，让你在做选择时总是先想后路而不是先想方向"。

**结论解读**（1-2 句收尾）
综合论点和论据，给出一个有温度的结论性判断，帮用户看清自己在这个领域的真实处境。

**建议与行动路径**（保持原文内容，只做语言通俗化）
这一块不改结构和内容，只把语言变得更口语化、更好读。

【通用改写原则】
1. 去掉所有专业术语（宫主星、硬相位、合相、三分相、落陷等），改用日常语言描述其含义。
2. 保留所有核心观点，不删除、不扭曲、不夸大任何内容。
3. 语言自然流畅，像朋友在认真跟你分析，不罗嗦，不堆砌形容词。
4. 保留原报告的标题和板块结构（## 和 ### 标题原样保留），只改正文内容。
5. 如果原文有 <details> 折叠块，直接删去——通俗版不需要技术细节。
6. 用词必须常见、生活化，避免罕见表达或小众行业术语。比如“园艺治疗”改成“养花种草这类让人放松的活动”，“叙事疗愈”改成“写日记或聊天梳理情绪”。
7. 不要发明陌生标签词，不要使用学术腔、培训腔或咨询行业黑话。
8. 在输出前做一轮“可读性自检”：逐段检查是否存在普通用户不常说的词，若有就替换成更常见说法。
9. 直接输出改写结果，不要加任何前缀说明（如"好的，以下是……"）。"""


async def call_kimi(professional_report: str, api_key: str | None = None) -> str:
    """Call Kimi API to rewrite the report in plain language. Returns polished text."""
    effective_api_key = (api_key or "").strip() or KIMI_API_KEY
    if not effective_api_key:
        logger.warning("KIMI_API_KEY 未配置，跳过通俗化改写，直接返回原文")
        return professional_report

    url = f"{KIMI_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {effective_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": KIMI_MODEL,
        "messages": [
            {"role": "system", "content": KIMI_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "请将以下占星解读报告改写为通俗版本。"
                    "改写完成后，请自行检查并替换所有罕见词、小众词、行业黑话，"
                    "确保普通人一看就懂。\n\n"
                    f"{professional_report}"
                ),
            },
        ],
        "max_tokens": 4000,
        "temperature": 0.5,
    }

    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                return data["choices"][0]["message"]["content"]
        except (httpx.HTTPStatusError, httpx.TimeoutException, KeyError) as e:
            last_error = e
            logger.warning(f"Kimi attempt {attempt}/{MAX_RETRIES} failed: {e}")
            if attempt < MAX_RETRIES:
                await asyncio.sleep(RETRY_DELAY * attempt)

    logger.error(f"Kimi API 调用失败（{MAX_RETRIES} 次重试后）: {last_error}，返回原文")
    return professional_report
