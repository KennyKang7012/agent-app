# 智能體 Agent × 技能包 Skills 系統架構與實作計畫

## 概述

建構一個 **模組化智能體（Agent）系統**，能夠動態載入、發現、執行**技能包（Skill Packs）**，並將結果回傳給使用者。核心理念是 **LLM 負責思考與規劃，技能包負責確定性執行**。

- **語言**：Python 3.12+
- **套件管理**：`uv`（虛擬環境 + 依賴管理）
- **Web 框架**：FastAPI + SSE
- **前端**：純 HTML / CSS / JS

## 核心架構圖

```mermaid
graph TB
    User["👤 使用者"]
    
    subgraph AgentCore["🧠 Agent Core"]
        Router["Router / Triage<br/>意圖分類"]
        LLM["LLM Brain<br/>推理 & 規劃"]
        Registry["Skill Registry<br/>技能註冊中心"]
        Loader["Skill Loader<br/>漸進式載入器"]
        Executor["Skill Executor<br/>技能執行器"]
        ResultHandler["Result Handler<br/>結果處理器"]
    end
    
    subgraph Skills["📦 技能包 (Skill Packs)"]
        SkillA["Skill A<br/>SKILL.md + handler.py"]
        SkillB["Skill B<br/>SKILL.md + handler.py"]
        SkillC["Skill C<br/>SKILL.md + handler.py"]
    end
    
    User -->|"請求"| Router
    Router -->|"意圖"| LLM
    LLM -->|"查詢技能"| Registry
    Registry -->|"匹配技能"| Loader
    Loader -->|"載入定義"| Executor
    Executor -->|"調用"| Skills
    Skills -->|"原始結果"| ResultHandler
    ResultHandler -->|"格式化結果 (SSE)"| User
    LLM <-->|"規劃/反饋循環"| Executor
```

---

## User Review Required

> [!IMPORTANT]
> **LLM 提供者**：預設使用 **OpenAI API**（GPT-4o）作為 Agent 的推理引擎。如果你想使用 Gemini、Claude、或本地模型（Ollama），請告知。

> [!WARNING]
> **API Key 需求**：執行本系統需要一個 LLM API Key（如 OpenAI API Key）。請確認你有可用的 API Key。

## Open Questions

> [!IMPORTANT]
> 1. **部署環境**：你希望這個系統作為 **本地開發工具** 還是 **可部署的 Web 服務**？
> 2. **技能包來源**：技能包是否需要支援 **遠端載入**（從 PyPI / GitHub 安裝），還是僅需 **本地目錄** 掃描？
> 3. **權限控制**：是否需要對技能包的能力做沙箱限制（例如某些技能不能存取檔案系統）？

---

## Proposed Changes

### 1. 專案初始化（`uv` 管理）

#### [NEW] pyproject.toml
使用 `uv` 初始化 Python 專案，管理虛擬環境與所有依賴：

```toml
[project]
name = "agent-app"
version = "0.1.0"
description = "智能體 Agent × 技能包 Skills 系統"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115",
    "uvicorn[standard]>=0.34",
    "openai>=1.82",
    "pydantic>=2.11",
    "python-frontmatter>=1.1",     # 解析 SKILL.md YAML frontmatter
    "sse-starlette>=2.3",          # FastAPI SSE 支援
    "python-dotenv>=1.1",
]

[project.scripts]
agent = "agent_app.main:main"

[tool.uv]
dev-dependencies = [
    "pytest>=8.0",
    "httpx>=0.28",                 # 測試用 HTTP client
]
```

#### [NEW] .env.example

```
OPENAI_API_KEY=sk-your-key-here
SKILLS_DIR=./skills
PORT=3000
```

#### [NEW] .python-version

```
3.12
```

---

### 2. Agent 核心模組 (`src/agent_app/core/`)

#### [NEW] [agent.py](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/src/agent_app/core/agent.py)
Agent 主類別，串連所有元件：

```python
class Agent:
    """智能體核心 — ReAct 迴圈（Think → Act → Observe → Repeat）"""
    
    def __init__(self, registry: SkillRegistry, llm: LLMClient):
        self.registry = registry
        self.loader = SkillLoader(registry)
        self.executor = SkillExecutor(self.loader)
        self.llm = llm
    
    async def process_message(self, user_message: str) -> AsyncGenerator[AgentEvent, None]:
        """接收使用者訊息 → 推理 → 選擇技能 → 執行 → 串流回傳結果"""
        ...
```

#### [NEW] [llm_client.py](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/src/agent_app/core/llm_client.py)
LLM 客戶端封裝：
- 封裝 OpenAI Chat Completions API
- 支援 Function Calling / Tool Use
- 串流回應（streaming）
- 將技能定義轉換為 OpenAI `tools` 格式

#### [NEW] [skill_registry.py](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/src/agent_app/core/skill_registry.py)
技能註冊中心 — **三階段漸進式載入的第一階段**：

```python
class SkillRegistry:
    """掃描 skills/ 目錄，僅讀取 SKILL.md 的 YAML frontmatter（name + description）"""
    
    def __init__(self):
        self._skills: dict[str, SkillMetadata] = {}
    
    async def discover(self, skills_dir: Path) -> None:
        """Stage 1: 掃描目錄，輕量索引所有技能"""
        ...
    
    def list_all(self) -> list[SkillMetadata]:
        """回傳所有已註冊技能的元資料"""
        ...
    
    def to_openai_tools(self) -> list[dict]:
        """將技能元資料轉換為 OpenAI function calling 格式"""
        ...
```

#### [NEW] [skill_loader.py](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/src/agent_app/core/skill_loader.py)
技能載入器（漸進式載入 Stage 2 & 3）：

```python
class SkillLoader:
    """按需載入完整技能定義與 handler"""
    
    async def load_full(self, skill_name: str) -> LoadedSkill:
        """Stage 2: 載入完整 SKILL.md 指令 + handler 模組"""
        ...
    
    async def load_resource(self, skill_name: str, path: str) -> str:
        """Stage 3: 按需載入 references/ 中的補充資源"""
        ...
```

#### [NEW] [skill_executor.py](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/src/agent_app/core/skill_executor.py)
技能執行器：
- 接收 LLM 的 tool call → 用 Pydantic 驗證參數 → 動態載入並執行 handler
- 錯誤處理：將錯誤回饋給 LLM 做重試決策

```python
class SkillExecutor:
    async def execute(self, skill_name: str, args: dict) -> SkillResult:
        """驗證參數 → 載入 handler → 執行 → 回傳結果"""
        ...
```

---

### 3. 型別定義 (`src/agent_app/models/`)

#### [NEW] [schemas.py](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/src/agent_app/models/schemas.py)

```python
from pydantic import BaseModel
from typing import Literal

class SkillMetadata(BaseModel):
    """技能元資料（Stage 1 輕量載入）"""
    name: str
    description: str
    version: str = "1.0.0"
    author: str | None = None
    tags: list[str] = []
    parameters: dict        # JSON Schema 定義輸入參數
    output: dict | None = None

class LoadedSkill(SkillMetadata):
    """完整載入的技能（Stage 2）"""
    instructions: str       # SKILL.md 的 Markdown 內容
    handler_path: Path      # scripts/handler.py 的路徑

class SkillResult(BaseModel):
    """技能執行結果"""
    success: bool
    data: dict | None = None
    error: str | None = None
    execution_time_ms: float | None = None
    skill_name: str

class AgentEvent(BaseModel):
    """Agent 事件串流（SSE 傳輸單位）"""
    type: Literal["thinking", "skill_call", "skill_result", "response", "error"]
    content: str | None = None
    skill_name: str | None = None
    args: dict | None = None
    result: SkillResult | None = None
```

---

### 4. 技能包規範 (`skills/`)

每個技能包是一個獨立目錄：

```
skills/
├── weather-lookup/
│   ├── SKILL.md              # 必須：技能定義（YAML frontmatter + 指令）
│   └── scripts/
│       └── handler.py        # 必須：技能執行入口
│
├── text-summarizer/
│   ├── SKILL.md
│   └── scripts/
│       └── handler.py
│
└── calculator/
    ├── SKILL.md
    └── scripts/
        └── handler.py
```

#### SKILL.md 範例（weather-lookup）

```yaml
---
name: weather-lookup
description: >
  查詢指定城市的即時天氣資訊。
  當使用者詢問天氣、溫度、降雨機率時使用此技能。
version: "1.0.0"
author: kenny
tags: ["weather", "api", "utility"]
parameters:
  type: object
  properties:
    city:
      type: string
      description: "城市名稱（中文或英文）"
    unit:
      type: string
      enum: ["celsius", "fahrenheit"]
      default: "celsius"
      description: "溫度單位"
  required: ["city"]
output:
  type: object
  properties:
    temperature: { type: number }
    condition: { type: string }
    humidity: { type: number }
---

## Instructions

1. 接收城市名稱參數
2. 呼叫天氣 API 查詢即時天氣
3. 格式化結果並回傳
```

#### handler.py 規範（技能入口）

```python
# 所有技能 handler 必須實作 execute 函式
async def execute(params: dict) -> dict:
    """
    技能執行入口。
    
    Args:
        params: 經過 schema 驗證的輸入參數
    
    Returns:
        dict: 執行結果
    """
    city = params["city"]
    unit = params.get("unit", "celsius")
    
    # 技能邏輯...
    return {
        "temperature": 28,
        "condition": "晴天 ☀️",
        "humidity": 65
    }
```

---

### 5. Web 伺服器 (`src/agent_app/server/`)

#### [NEW] [app.py](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/src/agent_app/server/app.py)
FastAPI 應用程式：

```python
from fastapi import FastAPI
from sse_starlette.sse import EventSourceResponse

app = FastAPI(title="Agent Skills System")

@app.post("/api/chat")
async def chat(request: ChatRequest):
    """接收訊息，以 SSE 串流回傳 AgentEvent"""
    async def event_generator():
        async for event in agent.process_message(request.message):
            yield {"event": event.type, "data": event.model_dump_json()}
    return EventSourceResponse(event_generator())

@app.get("/api/skills")
async def list_skills():
    """列出所有已註冊技能"""
    return agent.registry.list_all()
```

---

### 6. 前端介面 (`public/`)

#### [NEW] [index.html](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/public/index.html)
聊天式互動介面：
- 現代深色主題 + 玻璃擬態（Glassmorphism）設計
- 即時串流顯示 Agent 思考過程
- 視覺化技能呼叫（顯示哪個技能被觸發、輸入參數、執行結果）
- 側邊欄：展示所有已載入技能

#### [NEW] [styles.css](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/public/styles.css)
CSS 設計系統：色彩、字型（Google Fonts: Inter）、漸層、微動畫

#### [NEW] [app.js](file:///Users/kennykang/Desktop/VibeProj/Anti/agent-app/public/app.js)
- EventSource 客戶端：連接 `/api/chat`
- 解析 `AgentEvent` 並即時渲染不同類型事件
- 技能呼叫動畫效果

---

### 7. 內建示範技能包

| 技能名稱 | 用途 | 說明 |
|---|---|---|
| `weather-lookup` | 天氣查詢 | 模擬天氣 API（使用假資料示範流程） |
| `text-summarizer` | 文字摘要 | 呼叫 LLM 進行文本摘要 |
| `calculator` | 數學計算 | 純 Python 計算，不需 API |

---

## 最終目錄結構

```
agent-app/
├── pyproject.toml              # uv 專案定義 & 依賴
├── uv.lock                     # uv 鎖定檔（自動產生）
├── .python-version             # Python 版本
├── .env.example
├── .env                        # 使用者建立（gitignore）
├── .gitignore
│
├── src/
│   └── agent_app/
│       ├── __init__.py
│       ├── main.py             # 應用進入點
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── agent.py        # Agent 主類別（ReAct 迴圈）
│       │   ├── llm_client.py   # LLM API 封裝
│       │   ├── skill_registry.py  # 技能註冊中心
│       │   ├── skill_loader.py    # 漸進式載入器
│       │   └── skill_executor.py  # 技能執行器
│       │
│       ├── models/
│       │   ├── __init__.py
│       │   └── schemas.py      # Pydantic 型別定義
│       │
│       └── server/
│           ├── __init__.py
│           └── app.py          # FastAPI + SSE
│
├── public/
│   ├── index.html              # 聊天介面
│   ├── styles.css              # 設計系統
│   └── app.js                  # 前端邏輯
│
├── skills/                     # 技能包目錄
│   ├── weather-lookup/
│   │   ├── SKILL.md
│   │   └── scripts/
│   │       └── handler.py
│   ├── text-summarizer/
│   │   ├── SKILL.md
│   │   └── scripts/
│   │       └── handler.py
│   └── calculator/
│       ├── SKILL.md
│       └── scripts/
│           └── handler.py
│
└── tests/
    ├── __init__.py
    ├── test_registry.py
    └── test_executor.py
```

---

## `uv` 操作指令

```bash
# 初始化專案（已有 pyproject.toml 時）
uv sync

# 新增依賴
uv add fastapi uvicorn openai pydantic python-frontmatter sse-starlette python-dotenv

# 新增開發依賴
uv add --dev pytest httpx

# 執行應用
uv run python -m agent_app.main

# 執行測試
uv run pytest

# 查看已安裝套件
uv pip list
```

---

## 資料流（End-to-End）

```mermaid
sequenceDiagram
    participant U as 👤 使用者
    participant FE as 🖥️ 前端 (EventSource)
    participant API as 🌐 FastAPI
    participant A as 🧠 Agent
    participant R as 📋 Registry
    participant L as 📦 Loader
    participant E as ⚡ Executor
    participant SK as 🔧 Skill Handler

    U->>FE: 輸入訊息
    FE->>API: POST /api/chat
    API->>A: process_message()
    
    A->>A: yield AgentEvent(type="thinking")
    A-->>API: SSE: thinking
    API-->>FE: SSE: thinking
    FE-->>U: 💭 顯示思考中...
    
    A->>R: 查詢匹配技能
    R-->>A: SkillMetadata[]
    
    A->>A: LLM 決定呼叫 tool
    A->>A: yield AgentEvent(type="skill_call")
    A-->>API: SSE: skill_call
    API-->>FE: SSE: skill_call
    FE-->>U: ⚡ 顯示技能觸發動畫
    
    A->>E: execute("weather-lookup", {city: "台北"})
    E->>L: load_full("weather-lookup")
    L-->>E: LoadedSkill (含 handler)
    E->>E: Pydantic 驗證參數
    E->>SK: handler.execute({city: "台北"})
    SK-->>E: {"temperature": 28, "condition": "晴天"}
    E-->>A: SkillResult(success=True, data=...)
    
    A->>A: yield AgentEvent(type="skill_result")
    A-->>API: SSE: skill_result
    API-->>FE: SSE: skill_result
    FE-->>U: ✅ 顯示技能執行結果
    
    A->>A: LLM 產生最終自然語言回應
    A->>A: yield AgentEvent(type="response")
    A-->>API: SSE: response
    API-->>FE: SSE: response
    FE-->>U: 💬 顯示最終回答
```

---

## Verification Plan

### Automated Tests

```bash
# 1. 初始化專案
uv sync

# 2. 啟動伺服器
uv run python -m agent_app.main

# 3. 執行單元測試
uv run pytest tests/ -v

# 4. 測試 API 端點
curl http://localhost:3000/api/skills
curl -X POST http://localhost:3000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "台北今天天氣如何？"}'
```

### 端到端測試案例
| 輸入訊息 | 預期觸發技能 | 預期行為 |
|---|---|---|
| 「台北今天天氣如何？」 | `weather-lookup` | 回傳天氣資訊 |
| 「計算 123 × 456」 | `calculator` | 回傳 56088 |
| 「摘要以下文字：...」 | `text-summarizer` | 回傳摘要 |
| 「你好」 | 無（直接回應） | Agent 直接對話 |

### Manual Verification
- 開啟瀏覽器 `http://localhost:3000`，透過聊天介面互動測試
- 驗證 SSE 串流：思考中 → 技能觸發 → 結果 → 最終回應 的即時顯示
- 驗證技能呼叫的視覺化效果（動畫、參數展示、結果卡片）
