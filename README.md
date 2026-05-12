# 理解你自己

`理解你自己` 是一个基于本命盘结构分析的个体潜力与心理疗愈辅助系统。  
项目核心强调两件事：

- 准确排盘：基于出生信息计算星盘结构，再做模块化推理。
- 研究沉淀：融合 8 年星盘研究经验，围绕格局、压力结构、可用杠杆，挖掘个人潜力与修复路径。

它不是“玄学模板问答”，而是先计算、再推理、最后生成可执行建议的流程化引擎。

## 主要功能

- 多模块解读：恋爱、婚姻、工作、事业、财富、学习、家庭、社交、兴趣特长、健康。
- 双版本输出：
  - 专业版：结构化占星分析（DeepSeek）。
  - 通俗版：可读性改写（Kimi，可选）。
- 两种输入模式：
  - 完整模式：出生年月日 + 出生时间 + 出生城市/经纬度（推荐，精度更高）。
  - 快速模式：仅出生年月日 + 选择模块（便捷查询，精度低于完整模式）。
- API Key 安全模式：用户在前端输入自己的 API Key，不依赖作者私钥。

## 安全与隐私

- 仓库不包含真实 API Key。
- `.env` 已去除敏感值，示例配置放在 `.env.example`。
- 前端输入的 API Key 只用于本次请求，不会写入仓库文件。
- 请勿把真实 key 提交到 Git 历史；建议开启 GitHub Secret Scanning。

## 快速开始

### 1) 安装依赖

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2) 环境变量（可选）

```bash
cp .env.example .env
```

你可以留空 `.env` 中的 key，运行时在网页输入用户自己的 key 即可。

### 3) 启动服务

```bash
python main.py
```

浏览器打开：`http://127.0.0.1:8000`

## 使用方法

### 页面使用

1. 填写出生信息（完整模式建议填完整）。
2. 选择解读模块（可多选）。
3. 输入 `DeepSeek API Key`（必填）和 `Kimi API Key`（可选）。
4. 点击：
   - `开始解读`：完整模式。
   - `仅用出生年月日快速查询模块`：快速模式。

### API 使用

#### 1) 完整模式

`POST /api/analyze`

示例：

```json
{
  "birth_date": "1995-08-15",
  "birth_time": "09:30",
  "city": "上海",
  "topics": ["work", "career", "health"],
  "deepseek_api_key": "sk-xxx",
  "kimi_api_key": "sk-yyy"
}
```

#### 2) 仅出生年月日快速模式

`POST /api/analyze-by-birthdate`

示例：

```json
{
  "birth_date": "1995-08-15",
  "topics": ["work", "transformation"],
  "deepseek_api_key": "sk-xxx",
  "kimi_api_key": "sk-yyy",
  "birth_time": "12:00",
  "timezone": "UTC"
}
```

## Docker

```bash
docker compose up --build
```

## 发布到 GitHub（公开仓库）

1. 检查敏感信息（确保 `.env` 不含真实 key）。
2. 创建公开仓库（例如 `understand-yourself`）。
3. 推送代码：

```bash
git init
git add .
git commit -m "Initial public release: 理解你自己"
git branch -M main
git remote add origin <your-github-repo-url>
git push -u origin main
```

## 免责声明

本项目用于自我探索、心理反思和成长辅助，不构成医疗、法律、投资等专业建议。
# understand-yourself
