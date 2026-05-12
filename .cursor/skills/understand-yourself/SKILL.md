---
name: understand-yourself
description: 基于理解你自己项目进行星盘模块解读与安全发布。Use when user asks for natal chart module analysis, birth-date based querying, API key safe setup, or public GitHub packaging for this project.
disable-model-invocation: true
---

# 理解你自己 Skill

## 目标

在 `理解你自己` 项目里，稳定完成以下任务：

1. 根据出生信息生成模块化解读请求。
2. 在完整模式与仅出生年月日快速模式之间切换。
3. 确保用户自行提供 API Key，避免泄漏私钥。
4. 产出适合公开 GitHub 的安全文件结构和说明文档。

## 标准流程

1. **先做安全检查**
   - 搜索 `api_key`、`sk-`、`token`、`secret`。
   - 确保 `.env` 没有真实 key。
   - 保留 `.env.example` 供用户配置。

2. **确认输入模式**
   - 完整模式：`birth_date + birth_time + city/latlng`。
   - 快速模式：`birth_date + topics`，默认 `birth_time=12:00`、`timezone=UTC`。

3. **构建请求**
   - 完整模式接口：`POST /api/analyze`
   - 快速模式接口：`POST /api/analyze-by-birthdate`
   - `deepseek_api_key` 必填，`kimi_api_key` 可选。

4. **结果输出**
   - 返回 `report`（专业版）和 `report_plain`（通俗版）。
   - 若 Kimi key 缺失或失败，降级使用专业版文本。

5. **发布前收尾**
   - 更新 `README.md` 的使用方式与安全声明。
   - 确认 `.gitignore` 忽略 `.env`。
   - 再次扫描敏感信息后再提交。

## API 请求模板

### 完整模式

```json
{
  "birth_date": "1995-08-15",
  "birth_time": "09:30",
  "city": "上海",
  "topics": ["work", "career"],
  "deepseek_api_key": "sk-xxx",
  "kimi_api_key": "sk-yyy"
}
```

### 快速模式

```json
{
  "birth_date": "1995-08-15",
  "topics": ["work", "transformation"],
  "deepseek_api_key": "sk-xxx",
  "birth_time": "12:00",
  "timezone": "UTC"
}
```
