"""DeepSeek API async client with retry logic."""
from __future__ import annotations

import asyncio
import logging

import httpx

from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_DELAY = 2.0


async def call_deepseek(
    system_prompt: str,
    user_prompt: str,
    api_key: str | None = None,
    max_tokens: int = 4000,
) -> str:
    """Call DeepSeek chat API. Returns assistant reply text."""
    effective_api_key = (api_key or "").strip() or DEEPSEEK_API_KEY
    if not effective_api_key:
        raise ValueError("DEEPSEEK_API_KEY 未配置")

    url = f"{DEEPSEEK_BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {effective_api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.7,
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
            logger.warning(f"DeepSeek attempt {attempt}/{MAX_RETRIES} failed: {e}")
            if attempt < MAX_RETRIES:
                await asyncio.sleep(RETRY_DELAY * attempt)

    raise ValueError(f"DeepSeek API 调用失败（{MAX_RETRIES} 次重试后）: {last_error}")
