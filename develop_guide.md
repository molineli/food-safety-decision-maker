# develop_guide.md

# 面向消费者的食品安全场景化判断与解释系统开发指南

> 目标：先实现网页端 MVP，再迁移到微信小程序端。核心策略是“后端能力复用，前端入口重写/适配”。

---

## 0. 项目定位

本项目不是“食品检测系统”，而是一个面向普通消费者的**食品安全场景化决策辅助系统**。

用户输入一个日常食品安全场景，例如：

- “昨晚的炒饭放在桌上，现在还能吃吗？”
- “鸡肉冷藏了 3 天还能不能吃？”
- “酸奶过期 1 天还能喝吗？”
- “冰箱停电 6 小时，里面的肉还能吃吗？”
- “这个食品标签里有山梨酸钾安全吗？”

若未提取充分信息：

* 根据缺少的信息进行询问
* 若用户在某个字段处无法回答或无法给出准确的回答，给出AI指导参数填写
* 若仍无法获取有效值，则进行规则的模糊匹配
* 模糊匹配到的规则全部告诉用户，并且说明仅供参考，建议发邮件询问开发者或专业人士

提取充分信息后系统输出：

- 风险等级
- 是否建议食用
- 为什么这样判断
- 应该怎么处理
- 参考依据或知识来源

核心原则：

```text
规则引擎负责确定性判断
AI 负责输入解析、追问、解释生成和表达优化
知识库负责提供依据和解释材料
前端负责收集信息和展示结果
```

严禁让大模型直接决定“安全 / 不安全”。大模型只能在规则引擎结果的约束下生成解释。

---

## 1. 总体技术路线

### 1.1 初始技术栈

```text
前端 Web：Next.js + TypeScript + Tailwind CSS
后端 API：Python FastAPI
规则库：JSON / YAML 决策表
数据库：PostgreSQL
向量检索：PostgreSQL + pgvector，MVP 阶段优先采用
AI 模块：大模型 API，用于输入解析、缺失信息追问、解释生成
知识库：Markdown / JSON 文档，切片后进行向量检索
小程序端：Taro + React + TypeScript，或原生微信小程序
```

### 1.2 架构原则

网页端和微信小程序端必须共用同一套后端服务。

```text
Next.js Web Client
        ↓
统一 API 服务：FastAPI
        ↑
WeChat Mini Program Client
```

不要把食品安全判断逻辑写在前端。

错误方式：

```text
Next.js 页面中写大量 if/else 判断食品是否安全
小程序端再复制一份判断逻辑
```

正确方式：

```text
前端只收集用户输入
后端统一完成场景识别、规则判断、AI 解释和证据检索
不同客户端只展示同一份 API 返回结果
```

---

## 2. 推荐项目目录结构

建议使用 monorepo 组织。

```text
food-safety-decision-system/
  README.md
  develop_guide.md
  .gitignore
  .env.example
  docker-compose.yml

  apps/
    web/                          # Next.js 网页端
      app/
      components/
      features/
      lib/
      public/
      package.json
      tsconfig.json
      tailwind.config.ts

    miniapp/                      # 微信小程序端，后期创建
      src/
      config/
      project.config.json
      package.json
      tsconfig.json

  services/
    api/                          # FastAPI 后端
      app/
        main.py
        core/
        api/
        models/
        schemas/
        services/
        rule_engine/
        ai/
        retrieval/
        db/
        tests/
      pyproject.toml
      alembic.ini

  packages/
    shared-types/                 # 前端共享 TypeScript 类型
      src/
      package.json
      tsconfig.json

    api-client/                   # 前端 API 请求封装
      src/
      package.json
      tsconfig.json

  data/
    rules/                        # JSON/YAML 决策规则
      leftover_food.yaml
      cold_storage.yaml
      expiration.yaml
      thawing_refreezing.yaml
      package_abnormality.yaml

    knowledge/                    # Markdown/JSON 知识库原始文件
      storage/
      leftovers/
      expiration/
      additives/
      allergens/

    seed/                         # 初始导入数据

  db/
    migrations/
    seeds/

  docs/
    api_design.md
    rule_design.md
    prompt_design.md
    miniapp_migration.md
```

MVP 阶段可以先只创建：

```text
apps/web
services/api
data/rules
data/knowledge
packages/shared-types
packages/api-client
```

---

## 3. 分阶段开发总览

| 阶段    | 目标             | 主要产物                                   |
| ------- | ---------------- | ------------------------------------------ |
| Phase 0 | 项目初始化       | Monorepo、Git、环境变量、基础文档          |
| Phase 1 | 规则库原型       | 高频食品安全场景规则 YAML/JSON             |
| Phase 2 | FastAPI 后端     | 场景判断 API、规则引擎、AI 解释接口        |
| Phase 3 | Next.js 网页 MVP | 用户输入页、追问页、结果页、反馈页         |
| Phase 4 | 知识库与 RAG     | Markdown 知识库、切片、embedding、检索接口 |
| Phase 5 | 标签识读扩展     | 图片上传、OCR、配料/营养表结构化分析       |
| Phase 6 | 管理后台         | 规则管理、知识库管理、案例审核             |
| Phase 7 | 微信小程序迁移   | Taro/原生小程序、共用后端 API              |
| Phase 8 | 上线与迭代       | 部署、监控、日志、评估集、专家审核机制     |

---

# Part A：网页端 MVP 实现流程

---

## Phase 0：项目初始化

### 0.1 创建项目仓库

```bash
mkdir food-safety-decision-system
cd food-safety-decision-system
git init
```

创建基础文件：

```text
README.md
develop_guide.md
.gitignore
.env.example
docker-compose.yml
```

`.gitignore` 建议包含：

```gitignore
node_modules/
.next/
dist/
build/
.env
.env.local
.venv/
__pycache__/
.pytest_cache/
.DS_Store
```

### 0.2 建立分支策略

建议采用简单分支模型：

```text
main：稳定可运行版本
dev：日常开发分支
feature/*：单个功能分支
fix/*：修复分支
```

开发节奏：

```bash
git checkout -b dev
git checkout -b feature/rule-engine-mvp
```

每完成一个小功能就提交一次：

```bash
git add .
git commit -m "feat: add initial rule engine schema"
```

### 0.3 环境变量设计

`.env.example`：

```env
# API
API_ENV=development
API_HOST=0.0.0.0
API_PORT=8000

# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/food_safety

# AI Provider
AI_PROVIDER=openai
AI_API_KEY=replace_me
AI_MODEL=replace_me
EMBEDDING_MODEL=replace_me

# Web
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

注意：

- 大模型 API Key 只允许存在后端环境变量中。
- 不允许出现在 Next.js 前端代码或小程序端代码中。
- `NEXT_PUBLIC_*` 变量会暴露给浏览器，只能放公开配置。

---

## Phase 1：定义核心业务模型

### 1.1 明确 MVP 场景范围

第一版只做 5 类高频场景：

```text
1. 剩饭剩菜 leftover_food
2. 冷藏冷冻 cold_storage
3. 保质期/过期 expiration
4. 解冻复冻 thawing_refreezing
5. 包装异常/感官异常 package_abnormality
```

不要一开始覆盖所有食品安全问题。

### 1.2 定义风险等级

建议固定 6 个等级。

| risk_level | risk_label            | 含义                                   |
| ---------- | --------------------- | -------------------------------------- |
| 0          | 可以食用              | 已知条件下风险较低                     |
| 1          | 建议尽快食用          | 当前风险较低，但不宜继续存放           |
| 2          | 谨慎食用              | 信息不足或存在轻度风险                 |
| 3          | 不建议食用            | 已触发明确风险规则                     |
| 4          | 立即丢弃/不要食用     | 高风险，如胀袋、霉变、长时间室温放置   |
| 5          | 建议就医/咨询专业人员 | 已食用且出现严重症状，或特殊人群高风险 |

### 1.3 定义结构化输入模型

后端统一使用以下结构：

```json
{
  "raw_input": "昨晚8点做的炒饭，放在桌上，到今天早上还能吃吗？",
  "scenario_type": "leftover_food",
  "food_name": "炒饭",
  "food_category": "cooked_staple_food",
  "food_state": "cooked",
  "storage_condition": "room_temperature",
  "duration_hours": 10,
  "temperature_celsius": null,
  "package_status": null,
  "sensory_abnormality": [],
  "risk_group": "general_adult",
  "is_opened": true,
  "has_been_reheated": false,
  "extra_context": {}
}
```

### 1.4 定义输出模型

统一返回：

```json
{
  "decision_id": "dec_20260506_0001",
  "scenario_type": "leftover_food",
  "risk_level": 4,
  "risk_label": "立即丢弃/不要食用",
  "decision": "discard",
  "confidence": "medium",
  "main_reason": "熟食在室温下放置时间过长",
  "triggered_rules": [
    {
      "rule_id": "LEFTOVER_ROOM_TEMP_002",
      "reason_code": "ROOM_TEMP_TOO_LONG",
      "message": "熟食室温放置超过建议时间"
    }
  ],
  "missing_fields": [],
  "explanation": "该食品属于熟制易腐食品，长时间处于室温环境中可能导致微生物快速繁殖。",
  "suggestions": [
    "不建议继续食用",
    "不要通过简单加热来补救",
    "以后应尽快冷藏保存"
  ],
  "evidence": [
    {
      "evidence_id": "FOOD_STORAGE_BASIC_001",
      "title": "熟食室温放置风险说明",
      "source_type": "knowledge_base"
    }
  ],
  "disclaimer": "本结果基于用户提供的信息进行风险判断，不能替代实验检测、医疗诊断或监管结论。"
}
```

---

## Phase 2：规则库设计与实现

### 2.1 规则文件格式

优先使用 YAML。可读性更好，便于专家审核。

示例：`data/rules/leftover_food.yaml`

```yaml
scenario: leftover_food
version: 0.1.0
updated_at: 2026-05-06
rules:
  - id: LEFTOVER_ROOM_TEMP_001
    name: 熟食室温短时间放置
    priority: 10
    enabled: true
    conditions:
      all:
        - field: food_state
          op: eq
          value: cooked
        - field: storage_condition
          op: eq
          value: room_temperature
        - field: duration_hours
          op: lte
          value: 2
    result:
      risk_level: 1
      decision: eat_soon
      reason_code: ROOM_TEMP_WITHIN_LIMIT
      main_reason: 熟食室温放置时间较短
      suggestions:
        - 建议尽快食用
        - 如已经冷却较久，不建议继续室温存放
      evidence_ids:
        - FOOD_STORAGE_BASIC_001

  - id: LEFTOVER_ROOM_TEMP_002
    name: 熟食室温长时间放置
    priority: 100
    enabled: true
    conditions:
      all:
        - field: food_state
          op: eq
          value: cooked
        - field: storage_condition
          op: eq
          value: room_temperature
        - field: duration_hours
          op: gt
          value: 2
    result:
      risk_level: 4
      decision: discard
      reason_code: ROOM_TEMP_TOO_LONG
      main_reason: 熟食在室温下放置时间过长
      suggestions:
        - 不建议继续食用
        - 不建议通过简单加热补救
        - 以后应尽快冷藏保存
      evidence_ids:
        - FOOD_STORAGE_BASIC_001
```

### 2.2 条件表达式支持范围

MVP 阶段支持以下操作符即可：

```text
eq       等于
neq      不等于
gt       大于
gte      大于等于
lt       小于
lte      小于等于
in       属于列表
not_in   不属于列表
contains 包含
exists   字段存在
missing  字段缺失
```

### 2.3 规则冲突处理

如果多条规则同时命中：

1. 优先选择 `priority` 更高的规则。
2. 如果优先级相同，选择 `risk_level` 更高的规则。
3. 保留所有命中规则，用于解释。
4. 最终风险等级采用最保守结论。

示例：

```text
命中规则 A：risk_level = 2
命中规则 B：risk_level = 4
最终输出：risk_level = 4
```

### 2.4 缺失信息处理

如果关键字段缺失，不要强行判断。

例如用户输入：

```text
鸡肉还能吃吗？
```

应返回：

```json
{
  "risk_level": 2,
  "risk_label": "需要补充信息",
  "missing_fields": [
    "food_state",
    "storage_condition",
    "duration_hours",
    "sensory_abnormality"
  ],
  "follow_up_questions": [
    "这是生鸡肉还是熟鸡肉？",
    "它是冷藏、冷冻还是放在室温下？",
    "大约存放了多久？",
    "有没有异味、变色或包装破损？"
  ]
}
```

### 2.5 规则引擎实现步骤

在 `services/api/app/rule_engine/` 下创建：

```text
rule_engine/
  __init__.py
  loader.py          # 加载 YAML/JSON 规则
  evaluator.py       # 判断条件是否命中
  resolver.py        # 规则冲突处理
  schemas.py         # 规则结构 Pydantic 模型
  tests/
```

基本流程：

```text
加载规则文件
↓
校验规则结构
↓
根据 scenario_type 筛选候选规则
↓
逐条判断 conditions
↓
收集命中规则
↓
按 priority 和 risk_level 计算最终结果
↓
返回规则判断结果
```

### 2.6 验收标准

完成后应能通过以下测试：

```text
输入：熟米饭 + 室温 + 10 小时
输出：不建议食用 / 丢弃

输入：熟米饭 + 冷藏 + 1 天
输出：建议充分加热后尽快食用

输入：罐头 + 胀袋
输出：立即丢弃

输入：鸡肉还能吃吗
输出：要求补充关键信息
```

---

## Phase 3：FastAPI 后端实现

### 3.1 后端目录结构

```text
services/api/app/
  main.py
  core/
    config.py
    logging.py
    errors.py
  api/
    routes/
      health.py
      decision.py
      knowledge.py
      feedback.py
      label.py
  schemas/
    decision.py
    knowledge.py
    feedback.py
  services/
    decision_service.py
    feedback_service.py
  rule_engine/
  ai/
  retrieval/
  db/
```

### 3.2 基础 API

先实现健康检查：

```text
GET /health
```

返回：

```json
{
  "status": "ok",
  "service": "food-safety-api"
}
```

### 3.3 决策 API

核心接口：

```text
POST /decision/evaluate
```

请求体：

```json
{
  "input_type": "text",
  "raw_input": "昨晚的炒饭放桌上，现在还能吃吗？",
  "structured_input": null,
  "client": "web"
}
```

处理流程：

```text
接收 raw_input
↓
AI 解析为 structured_input
↓
检查关键字段是否缺失
↓
如果缺失，返回追问问题
↓
如果信息足够，调用规则引擎
↓
根据 reason_code 检索知识库
↓
AI 生成解释
↓
保存决策记录
↓
返回结果
```

### 3.4 AI 输入解析接口

内部函数，不直接暴露给前端：

```text
parse_user_input(raw_input: str) -> StructuredFoodSafetyScenario
```

解析目标：

```json
{
  "scenario_type": "leftover_food",
  "food_name": "炒饭",
  "food_state": "cooked",
  "storage_condition": "room_temperature",
  "duration_hours": 10,
  "risk_group": "unknown",
  "uncertain_fields": ["exact_temperature"]
}
```

### 3.5 AI 解释生成接口

内部函数：

```text
generate_explanation(decision_result, evidence_chunks, user_input) -> ExplanationText
```

约束：

```text
1. 不允许改变规则引擎给出的 risk_level 和 decision。
2. 不允许生成“绝对安全”等承诺。
3. 必须解释触发规则的核心原因。
4. 必须输出可执行建议。
5. 对儿童、孕妇、老人、免疫力低下人群采用更保守表达。
6. 如果信息不足，优先追问，不强行下结论。
```

### 3.6 反馈 API

```text
POST /feedback
```

用于收集：

```json
{
  "decision_id": "dec_xxx",
  "is_helpful": true,
  "user_comment": "解释很清楚",
  "reported_issue": null
}
```

反馈用于后续优化：

- 规则错误
- 解释不清楚
- 用户不接受
- 场景分类错误
- 缺失新场景

### 3.7 验收标准

后端完成后，应能做到：

```text
1. /health 正常返回
2. /decision/evaluate 可处理文本输入
3. 信息不足时返回 follow_up_questions
4. 信息充分时返回风险等级和解释
5. 每次判断保存 decision_record
6. 所有 API 均有清晰的请求/响应模型
7. API 文档可在 /docs 中查看
```

---

## Phase 4：PostgreSQL 数据库设计

### 4.1 MVP 数据表

建议先建以下表：

```text
users
anonymous_sessions
decision_records
feedback_records
knowledge_sources
knowledge_chunks
rule_versions
```

### 4.2 decision_records 表

字段建议：

```sql
CREATE TABLE decision_records (
  id UUID PRIMARY KEY,
  session_id TEXT,
  user_id UUID NULL,
  client TEXT NOT NULL,
  raw_input TEXT NOT NULL,
  structured_input JSONB NOT NULL,
  scenario_type TEXT,
  risk_level INT NOT NULL,
  risk_label TEXT NOT NULL,
  decision TEXT NOT NULL,
  triggered_rules JSONB NOT NULL,
  explanation TEXT,
  suggestions JSONB,
  evidence JSONB,
  created_at TIMESTAMP DEFAULT NOW()
);
```

### 4.3 feedback_records 表

```sql
CREATE TABLE feedback_records (
  id UUID PRIMARY KEY,
  decision_id UUID REFERENCES decision_records(id),
  is_helpful BOOLEAN,
  user_comment TEXT,
  reported_issue TEXT,
  created_at TIMESTAMP DEFAULT NOW()
);
```

### 4.4 knowledge_chunks 表

```sql
CREATE TABLE knowledge_chunks (
  id UUID PRIMARY KEY,
  source_id UUID,
  title TEXT NOT NULL,
  content TEXT NOT NULL,
  tags JSONB,
  scenario_types JSONB,
  evidence_level TEXT,
  embedding VECTOR,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);
```

如果暂时不接入 pgvector，可以先省略 `embedding` 字段，只做关键词检索。

### 4.5 验收标准

```text
1. 本地 PostgreSQL 可通过 docker-compose 启动
2. Alembic 可执行迁移
3. 后端可写入 decision_records
4. 后端可写入 feedback_records
5. 知识库导入脚本可写入 knowledge_sources 和 knowledge_chunks
```

---

## Phase 5：Next.js 网页端 MVP

### 5.1 页面规划

MVP 页面：

```text
/                         首页
/decision                 场景判断入口
/decision/result/[id]     判断结果页
/label                    食品标签识读入口，后期扩展
/knowledge                食品安全知识页
/feedback                 反馈页
```

可后期增加：

```text
/admin/rules              规则管理
/admin/knowledge          知识库管理
/admin/cases              决策案例审核
```

### 5.2 首页功能

首页只做 3 件事：

```text
1. 说明系统能解决什么问题
2. 展示几个高频场景入口
3. 引导用户进入“开始判断”
```

首页模块建议：

```text
Hero：一句话说明系统价值
Scenario Cards：剩饭剩菜、冷藏冷冻、过期食品、标签识读
Start Button：开始判断
Safety Disclaimer：风险提示
```

### 5.3 场景判断页

路径：

```text
/decision
```

核心组件：

```text
ScenarioInputBox          自然语言输入框
QuickScenarioButtons      高频场景快捷按钮
GuidedForm                引导式补充表单
SubmitButton              提交判断
```

交互流程：

```text
用户输入自然语言
↓
点击“开始判断”
↓
请求 POST /decision/evaluate
↓
如果返回 missing_fields，则展示追问表单
↓
用户补充信息
↓
再次提交 structured_input
↓
展示结果页
```

### 5.4 结果页

路径：

```text
/decision/result/[id]
```

模块：

```text
RiskBadge                 风险等级徽章
DecisionSummaryCard       结论卡片
ReasonCard                原因解释
SuggestionList            建议操作
TriggeredRulesPanel       触发规则，可折叠
EvidencePanel             参考依据，可折叠
DisclaimerCard            免责声明
FeedbackWidget            有用/无用反馈
```

视觉建议：

```text
risk_level 0-1：绿色系
risk_level 2：黄色系
risk_level 3：橙色系
risk_level 4-5：红色系
```

注意：颜色只是辅助，必须同时用文字说明风险等级。

### 5.5 API Client 封装

在 `packages/api-client` 中封装：

```ts
export async function evaluateDecision(payload: EvaluateDecisionRequest): Promise<DecisionResult> {
  const res = await fetch(`${API_BASE_URL}/decision/evaluate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify(payload)
  });

  if (!res.ok) {
    throw new Error("Failed to evaluate decision");
  }

  return res.json();
}
```

Next.js 页面不直接拼接复杂请求。

### 5.6 共享类型

在 `packages/shared-types/src/decision.ts`：

```ts
export type ScenarioType =
  | "leftover_food"
  | "cold_storage"
  | "expiration"
  | "thawing_refreezing"
  | "package_abnormality"
  | "label_reading"
  | "unknown";

export type RiskLevel = 0 | 1 | 2 | 3 | 4 | 5;

export interface TriggeredRule {
  ruleId: string;
  reasonCode: string;
  message: string;
}

export interface EvidenceItem {
  evidenceId: string;
  title: string;
  sourceType: string;
}

export interface DecisionResult {
  decisionId: string;
  scenarioType: ScenarioType;
  riskLevel: RiskLevel;
  riskLabel: string;
  decision: string;
  confidence: "low" | "medium" | "high";
  mainReason: string;
  triggeredRules: TriggeredRule[];
  missingFields: string[];
  followUpQuestions?: string[];
  explanation: string;
  suggestions: string[];
  evidence: EvidenceItem[];
  disclaimer: string;
}
```

### 5.7 Web MVP 验收标准

```text
1. 用户可在网页输入食品安全场景
2. 系统可返回追问或判断结果
3. 结果页能清楚展示风险等级、原因、建议
4. 用户可以提交反馈
5. 页面在移动端浏览器中可正常使用
6. 前端没有任何大模型 API Key
7. 前端没有核心食品安全判断逻辑
```

---

# Part B：知识库与 AI 模块实现

---

## Phase 6：知识库建设

### 6.1 知识库文件格式

建议每个知识条目一个 Markdown 文件。

示例：`data/knowledge/leftovers/room_temperature_storage.md`

```markdown
---
id: FOOD_STORAGE_BASIC_001
title: 熟食室温放置风险说明
scenario_types:
  - leftover_food
  - cold_storage
tags:
  - 熟食
  - 室温
  - 剩饭剩菜
evidence_level: authoritative_guideline
updated_at: 2026-05-06
---

熟制食品在室温下长时间放置可能增加微生物繁殖风险。
对于米饭、炒饭、肉类、蛋类、奶制品等易腐食品，长时间处于室温环境时，不建议继续食用。

解释时应提醒用户：

- 不要仅凭气味判断是否安全；
- 简单加热不一定能消除所有风险；
- 以后应尽快冷却、分装并冷藏。
```

### 6.2 知识库导入流程

```text
读取 Markdown 文件
↓
解析 frontmatter
↓
按段落切片
↓
生成 embedding
↓
写入 knowledge_sources 和 knowledge_chunks
```

### 6.3 检索策略

MVP 阶段可以先使用混合检索：

```text
规则触发 reason_code
+ scenario_type
+ food_category
+ 用户原始输入关键词
```

检索结果最多传给 AI 3-5 条，不要一次传入大量文本。

### 6.4 知识库使用边界

知识库用于解释，不用于直接推翻规则结论。

正确：

```text
规则引擎：不建议食用
知识库：提供为什么不建议食用的解释材料
AI：生成更通俗、更易接受的解释
```

错误：

```text
知识库检索到某段文字
AI 根据该文字直接判断安全/不安全
```

---

## Phase 7：AI Prompt 设计

### 7.1 输入解析 Prompt

目标：把自然语言转成结构化变量。

Prompt 要求：

```text
你是食品安全场景解析器。
你的任务是从用户输入中提取结构化信息，而不是判断是否安全。
如果信息不明确，字段填 null，并写入 uncertain_fields。
不要编造用户没有提供的信息。
输出必须是 JSON。
```

输出格式：

```json
{
  "scenario_type": "leftover_food",
  "food_name": "炒饭",
  "food_category": "cooked_staple_food",
  "food_state": "cooked",
  "storage_condition": "room_temperature",
  "duration_hours": 10,
  "temperature_celsius": null,
  "package_status": null,
  "sensory_abnormality": [],
  "risk_group": "unknown",
  "uncertain_fields": ["temperature_celsius"]
}
```

### 7.2 解释生成 Prompt

Prompt 要求：

```text
你是食品安全风险解释助手。
规则引擎已经给出了最终判断，你不能改变判断结果。
你只能根据以下输入生成解释：
1. 用户原始问题
2. 结构化场景信息
3. 规则引擎结果
4. 命中的规则
5. 检索到的知识库材料

要求：
- 用普通用户能理解的话解释
- 先给明确结论
- 再解释原因
- 再给操作建议
- 不要使用过度恐吓语言
- 不要承诺“绝对安全”
- 信息不足时要明确说明不确定性
```

### 7.3 输出风格

建议固定成：

```text
结论：不建议食用。

原因：……

建议：……

提醒：本判断基于你提供的信息，不能替代实验检测或医生建议。
```

### 7.4 AI 模块验收标准

```text
1. AI 能稳定抽取 food_name、storage_condition、duration_hours 等字段
2. AI 不会把未知信息随意补全
3. AI 不会改变规则引擎的风险等级
4. AI 输出语气清楚、克制、可执行
5. 高风险场景不会生成“可以试试看”等模糊建议
```

---

# Part C：食品标签识读扩展

---

## Phase 8：标签识读入口

该功能可在 Web MVP 稳定后加入。

### 8.1 功能范围

第一版只做：

```text
1. 上传食品标签图片
2. OCR 提取文字
3. 识别配料表
4. 识别营养成分表
5. 识别过敏原提示
6. 输出通俗解释
```

暂时不做：

```text
1. 商品真伪判断
2. 医疗化饮食建议
3. 自动判断是否适合所有疾病人群
4. 复杂配方合规审查
```

### 8.2 标签识读流程

```text
用户上传图片
↓
图片预处理
↓
OCR 识别文字
↓
AI/规则解析字段
↓
识别配料、添加剂、过敏原、营养成分
↓
规则判断：高糖/高盐/高脂/过敏原风险等
↓
AI 生成解释
↓
展示结果
```

### 8.3 API 设计

```text
POST /label/analyze
```

请求：

```text
multipart/form-data
file: image
client: web | miniapp
```

响应：

```json
{
  "label_analysis_id": "lab_xxx",
  "ocr_text": "...",
  "ingredients": ["水", "白砂糖", "柠檬酸", "山梨酸钾"],
  "nutrition": {
    "energy": "180kJ/100mL",
    "protein": "0g",
    "fat": "0g",
    "carbohydrate": "10g",
    "sodium": "20mg"
  },
  "allergens": [],
  "additives": [
    {
      "name": "山梨酸钾",
      "function": "防腐剂",
      "explanation": "在允许范围内使用时属于常见食品添加剂。"
    }
  ],
  "warnings": [
    "含糖量较高，建议控制饮用量"
  ],
  "summary": "该饮料主要特点是含糖量较高，未识别到明确过敏原提示。"
}
```

### 8.4 小程序迁移价值

标签识读非常适合小程序，因为小程序可以直接调用：

```text
相机拍照
图片选择
图片上传
微信登录
历史记录
收藏
```

因此网页端先做上传入口，后续小程序端做拍照入口。

---

# Part D：微信小程序迁移流程

---

## Phase 9：迁移前检查

在开始小程序前，网页端和后端至少应满足：

```text
1. /decision/evaluate 已稳定
2. 决策 API 返回结构固定
3. 标签分析 API 初步稳定，若计划迁移标签功能
4. 后端已部署到 HTTPS 域名
5. API Key 均在后端，前端不暴露敏感信息
6. 已有移动端适配的网页设计稿
7. 已有风险等级、结果卡片、追问表单的组件规范
```

### 9.1 哪些可以复用

| 内容             | 复用方式                     |
| ---------------- | ---------------------------- |
| 后端 API         | 直接复用                     |
| 数据库           | 直接复用                     |
| 规则库           | 直接复用                     |
| AI Prompt        | 直接复用                     |
| 知识库/RAG       | 直接复用                     |
| TypeScript 类型  | 部分复用                     |
| API Client 思路  | 可重写适配 Taro/request      |
| 页面 UI 设计     | 复用视觉规范，代码不完全复用 |
| Next.js 页面代码 | 基本不直接复用               |

### 9.2 哪些必须重写或适配

```text
1. 页面路由
2. 页面布局
3. 上传图片组件
4. 网络请求封装
5. 本地缓存
6. 登录流程
7. 分享能力
8. 小程序端样式单位和组件
9. hover 交互，需要改成点击/触摸交互
```

---

## Phase 10：选择小程序技术路线

### 10.1 推荐路线：Taro + React + TypeScript

适合原因：

```text
1. 与 Next.js 同属 React 思维
2. 可以复用部分 TypeScript 类型
3. 有利于 Web 与小程序长期并行维护
4. 适合后续多端扩展
```

### 10.2 备选路线：原生微信小程序

适合情况：

```text
1. 只打算做微信小程序，不考虑多端
2. 希望减少跨端框架复杂度
3. 希望最大程度贴合微信生态
```

### 10.3 不建议路线

不建议尝试：

```text
把 Next.js 页面直接转换成微信小程序
```

原因：

```text
Next.js 运行在 Web/Node 环境
微信小程序有自己的组件、路由、生命周期和网络限制
复杂 DOM、hover、window/document 等 Web 能力不能直接迁移
```

---

## Phase 11：小程序项目创建

### 11.1 创建目录

```bash
mkdir -p apps/miniapp
```

### 11.2 初始化 Taro 项目

在 `apps/miniapp` 中初始化，技术栈选择：

```text
React
TypeScript
Sass 或 Less，视团队习惯选择
```

### 11.3 小程序页面规划

```text
pages/index/index                 首页
pages/decision/index              场景判断输入页
pages/decision/result/index       判断结果页
pages/label/index                 标签拍照/上传页
pages/history/index               历史记录页
pages/profile/index               我的页面
```

### 11.4 小程序核心组件

```text
RiskBadge                         风险等级标签
DecisionCard                      判断结果卡片
ReasonPanel                       原因解释
SuggestionList                    建议列表
FollowUpForm                      追问表单
ScenarioQuickButtons              快捷场景按钮
ImageUploadPanel                  图片上传
FeedbackButtons                   反馈按钮
```

组件命名可与 Web 端保持一致，但实现需要适配小程序组件体系。

---

## Phase 12：小程序 API 封装

### 12.1 请求封装

不要在页面中直接到处写请求。

建立：

```text
apps/miniapp/src/services/api.ts
```

封装：

```ts
export async function request<T>(options: {
  url: string;
  method?: "GET" | "POST" | "PUT" | "DELETE";
  data?: unknown;
}): Promise<T> {
  // 使用 Taro.request 或微信原生 wx.request
  // 统一处理 baseUrl、错误、loading、token
}
```

### 12.2 决策接口

```ts
export async function evaluateDecision(payload: EvaluateDecisionRequest): Promise<DecisionResult> {
  return request<DecisionResult>({
    url: "/decision/evaluate",
    method: "POST",
    data: {
      ...payload,
      client: "miniapp"
    }
  });
}
```

### 12.3 图片上传接口

```ts
export async function analyzeLabelImage(filePath: string): Promise<LabelAnalysisResult> {
  // 使用 Taro.uploadFile 或 wx.uploadFile
}
```

### 12.4 小程序请求注意事项

发布前必须确认：

```text
1. 后端 API 使用 HTTPS
2. 域名已配置到小程序后台合法 request 域名
3. 图片上传域名已配置到 uploadFile 合法域名
4. 不使用本地 localhost 作为正式接口
5. 错误提示对用户友好
```

---

## Phase 13：小程序页面迁移顺序

### 13.1 第一步：迁移首页

目标：让用户知道这个小程序能做什么。

内容：

```text
食品安全快速判断
食品标签拍照识读
常见问题科普
历史记录
```

验收：

```text
1. 首页可正常进入判断页
2. UI 在常见手机尺寸下正常
3. 不依赖 hover
```

### 13.2 第二步：迁移场景判断输入页

Web 端原本的文本框和快捷按钮，在小程序端改为：

```text
大文本输入框
语音输入入口，后期可选
快捷场景按钮
引导式表单
```

验收：

```text
1. 可输入自然语言
2. 可点击快捷场景
3. 可提交到后端
4. 缺失信息时能展示追问
```

### 13.3 第三步：迁移结果页

结果页尽量卡片化，避免长篇文字堆叠。

推荐顺序：

```text
风险等级
一句话结论
主要原因
建议操作
详细解释
参考依据
反馈按钮
```

验收：

```text
1. 低风险、高风险颜色和文案区分明显
2. 用户一屏内能看到结论和建议
3. 长解释可以折叠
4. 可提交反馈
```

### 13.4 第四步：迁移标签识读

小程序端标签识读应优先使用拍照交互。

流程：

```text
点击拍照/上传
↓
选择图片
↓
上传后端
↓
等待分析
↓
展示配料、营养成分、过敏原、添加剂解释
```

验收：

```text
1. 可拍照上传
2. 上传失败有提示
3. 分析结果可阅读
4. 图片和 OCR 结果可关联保存
```

### 13.5 第五步：历史记录与我的页面

小程序比网页更适合做个人记录。

功能：

```text
历史判断记录
收藏常见问题
标签分析记录
用户反馈记录
隐私说明
```

注意：

```text
如果使用微信登录，需要后端建立 user_id 与 openid 的映射。
```

---

# Part E：测试与质量控制

---

## Phase 14：测试体系

### 14.1 规则测试

为每条规则建立测试用例。

示例：

```json
{
  "case_id": "CASE_LEFTOVER_001",
  "input": {
    "food_state": "cooked",
    "storage_condition": "room_temperature",
    "duration_hours": 10
  },
  "expected": {
    "risk_level": 4,
    "decision": "discard"
  }
}
```

每次修改规则后自动运行规则测试。

### 14.2 API 测试

覆盖：

```text
/health
/decision/evaluate
/feedback
/knowledge/search
/label/analyze
```

测试内容：

```text
1. 正常输入
2. 信息不足输入
3. 异常输入
4. 高风险输入
5. 空输入
6. 超长输入
```

### 14.3 AI 输出测试

重点不是“文字是否优美”，而是：

```text
1. 是否改变了规则结论
2. 是否编造用户没有提供的信息
3. 是否过度承诺安全
4. 是否给出可执行建议
5. 是否对高风险人群保守处理
```

### 14.4 前端测试

Web 端：

```text
1. 首页加载正常
2. 输入页可提交
3. 追问表单可填写
4. 结果页渲染正常
5. 移动端布局正常
6. API 错误时有提示
```

小程序端：

```text
1. 真机预览正常
2. 网络请求正常
3. 图片上传正常
4. 页面跳转正常
5. 弱网有 loading 和失败提示
6. Android/iOS 表现一致
```

### 14.5 人工评估集

建立至少 100 条高频场景案例。

分类：

```text
剩饭剩菜 25 条
冷藏冷冻 20 条
过期食品 20 条
解冻复冻 15 条
包装异常 10 条
标签识读 10 条
```

每条案例包含：

```text
用户原始问题
结构化输入
预期风险等级
预期建议
可接受解释要点
专家审核状态
```

---

# Part F：部署与上线

---

## Phase 15：开发环境部署

### 15.1 本地开发服务

```text
PostgreSQL：docker-compose
FastAPI：本地 Python 环境
Next.js：npm run dev
Taro 小程序：Taro dev:weapp
```

### 15.2 docker-compose 示例

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: food_safety
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

---

## Phase 16：生产环境部署

### 16.1 推荐部署结构

```text
Web 前端：Vercel / 自建服务器 / 云托管
API 后端：云服务器 / 容器服务
数据库：云 PostgreSQL
对象存储：标签图片上传
向量检索：PostgreSQL + pgvector
日志监控：后端日志 + API 调用统计
```

### 16.2 小程序上线要求

上线前检查：

```text
1. API 域名 HTTPS 可访问
2. 小程序后台配置 request 合法域名
3. 小程序后台配置 uploadFile 合法域名
4. 隐私政策页面已准备
5. 用户上传图片用途说明清楚
6. 食品安全免责声明清楚
7. 不宣传为医学诊断、实验检测或监管结论
```

### 16.3 日志记录

建议记录：

```text
请求时间
客户端类型 web/miniapp
场景类型
风险等级
命中规则
是否调用 AI
AI token 消耗
是否出错
用户反馈
```

不要记录不必要的敏感个人信息。

---

# Part G：开发任务拆解清单

---

## Milestone 1：后端规则判断跑通

任务：

```text
1. 创建 FastAPI 项目
2. 创建 /health 接口
3. 定义 StructuredFoodSafetyScenario 模型
4. 定义 DecisionResult 模型
5. 创建 leftover_food.yaml
6. 实现规则加载器
7. 实现条件判断器
8. 实现规则冲突处理
9. 实现 /decision/evaluate，先不用 AI，只接收 structured_input
10. 编写 10 个规则测试用例
```

验收：

```text
输入结构化 JSON 后，后端能稳定返回风险等级和建议。
```

---

## Milestone 2：AI 输入解析接入

任务：

```text
1. 创建 AI provider 抽象层
2. 编写输入解析 prompt
3. 接入大模型 API
4. raw_input 转 structured_input
5. 对解析结果做 schema 校验
6. 字段缺失时生成 follow_up_questions
7. 加入解析失败兜底逻辑
```

验收：

```text
用户输入“昨晚的炒饭放桌上，现在还能吃吗”，系统能识别为 leftover_food + cooked + room_temperature + duration_hours 约 8-12。
```

---

## Milestone 3：AI 解释生成接入

任务：

```text
1. 编写解释生成 prompt
2. 将规则结果传给 AI
3. 限制 AI 不得改变 risk_level
4. 输出 explanation、suggestions、disclaimer
5. 对高风险场景做安全表达测试
```

验收：

```text
同一条规则判断结果，多次生成的解释应语义稳定，不出现相反建议。
```

---

## Milestone 4：Web MVP 页面完成

任务：

```text
1. 初始化 Next.js 项目
2. 配置 Tailwind CSS
3. 创建首页
4. 创建 /decision 输入页
5. 创建追问表单
6. 创建结果页
7. 创建反馈组件
8. 封装 api-client
9. 做移动端适配
```

验收：

```text
用户能通过网页完成一次完整判断流程。
```

---

## Milestone 5：数据库接入

任务：

```text
1. 配置 PostgreSQL
2. 配置 Alembic 迁移
3. 创建 decision_records 表
4. 创建 feedback_records 表
5. 决策结果入库
6. 反馈结果入库
7. 结果页可通过 decision_id 查询历史判断
```

验收：

```text
刷新结果页后仍能读取判断结果。
```

---

## Milestone 6：知识库/RAG 接入

任务：

```text
1. 创建 Markdown 知识库格式
2. 编写导入脚本
3. 实现知识切片
4. 接入 embedding
5. 写入 pgvector
6. 实现 /knowledge/search
7. 在解释生成时加入检索材料
```

验收：

```text
解释内容能引用与触发规则对应的知识库材料。
```

---

## Milestone 7：标签识读 MVP

任务：

```text
1. Web 端添加标签上传入口
2. 后端实现 /label/analyze
3. 接入 OCR
4. 解析配料表
5. 解析营养成分表
6. 识别常见过敏原
7. 识别常见添加剂并解释功能
8. 展示标签分析结果
```

验收：

```text
上传一张清晰食品标签图后，能返回 OCR 文本、配料、营养成分和基础解释。
```

---

## Milestone 8：小程序端迁移

任务：

```text
1. 初始化 Taro + React + TypeScript 项目
2. 配置小程序 appid 和开发工具
3. 封装 request
4. 迁移首页
5. 迁移场景判断页
6. 迁移结果页
7. 迁移反馈功能
8. 添加图片拍照/上传
9. 接入 /label/analyze
10. 配置合法域名
11. 真机测试
```

验收：

```text
用户能在微信小程序中完成场景判断和标签图片上传分析。
```

---

# Part H：Codex 开发提示词模板

---

## 1. 后端规则引擎任务提示词

```text
请在 services/api 中实现食品安全规则引擎 MVP。

要求：
1. 使用 FastAPI + Pydantic。
2. 从 data/rules/*.yaml 加载规则。
3. 支持 all 条件组合。
4. 支持 eq、neq、gt、gte、lt、lte、in、not_in、exists、missing 操作符。
5. 根据 scenario_type 筛选规则。
6. 多条规则命中时，优先选择 priority 高的规则；若相同，选择 risk_level 更高的规则。
7. 保留所有 triggered_rules。
8. 实现 POST /decision/evaluate。
9. 先支持 structured_input，不接入 AI。
10. 添加 pytest 测试，覆盖熟食室温超过 2 小时、罐头胀袋、信息不足等场景。

不要把食品安全判断逻辑写死在接口函数中，必须从规则文件读取。
```

## 2. Web MVP 任务提示词

```text
请在 apps/web 中实现食品安全场景判断 MVP 页面。

要求：
1. 使用 Next.js + TypeScript + Tailwind CSS。
2. 创建首页 /，展示项目介绍和“开始判断”按钮。
3. 创建 /decision 页面，包含自然语言输入框和快捷场景按钮。
4. 调用后端 POST /decision/evaluate。
5. 如果返回 missing_fields 或 follow_up_questions，则展示追问表单。
6. 如果返回完整 DecisionResult，则跳转或展示结果页。
7. 结果页展示 risk_label、main_reason、explanation、suggestions、triggered_rules 和 evidence。
8. 添加反馈按钮“有帮助/没帮助”。
9. 所有 API 请求通过 packages/api-client 封装。
10. 前端不得包含大模型 API Key，也不得实现核心食品安全判断逻辑。
```

## 3. AI 输入解析任务提示词

```text
请为 services/api 添加 AI 输入解析模块。

目标：
将用户自然语言食品安全问题解析为 StructuredFoodSafetyScenario。

要求：
1. 新建 app/ai/provider.py，封装大模型调用。
2. 新建 app/ai/prompts/parse_scenario.py，编写输入解析 prompt。
3. 输出必须是 JSON，并用 Pydantic 校验。
4. 不确定字段填 null，不允许编造。
5. 解析失败时返回 scenario_type=unknown，并要求用户补充信息。
6. 将解析模块接入 /decision/evaluate。
7. 保留 structured_input 直接提交的能力，方便测试。
```

## 4. 小程序迁移任务提示词

```text
请在 apps/miniapp 中创建 Taro + React + TypeScript 微信小程序端。

要求：
1. 页面包括首页、场景判断页、结果页、标签上传页、历史记录页。
2. 封装统一 request 方法，调用同一套 FastAPI 后端。
3. 复用 packages/shared-types 中的 DecisionResult 类型。
4. 场景判断页支持自然语言输入和快捷场景按钮。
5. 结果页以卡片形式展示 risk_label、main_reason、explanation 和 suggestions。
6. 标签上传页支持拍照或选择图片，并调用 /label/analyze。
7. 不要在小程序端写食品安全判断逻辑。
8. 不要在小程序端暴露大模型 API Key。
9. 所有 hover 交互改为点击或触摸交互。
```

---

# Part I：关键风险与规避策略

---

## 1. AI 幻觉风险

风险：

```text
AI 自行判断食品安全，生成没有依据的建议。
```

规避：

```text
1. 规则引擎决定 risk_level。
2. AI 只能解释规则结果。
3. Prompt 中明确禁止改变结论。
4. 后端对 AI 输出做校验。
5. 高风险规则输出不允许被 AI 降级。
```

## 2. 用户输入不完整

风险：

```text
用户只说“这个还能吃吗”，系统无法判断。
```

规避：

```text
1. 必填字段缺失时返回追问。
2. 信息不足时风险等级不低于 2。
3. 对高风险食品采用保守策略。
```

## 3. 规则不可维护

风险：

```text
规则散落在代码中，后期难以审核和更新。
```

规避：

```text
1. 规则文件化。
2. 每条规则有 id、版本、依据、更新时间。
3. 建立规则测试集。
4. 后期做管理后台。
```

## 4. Web 到小程序迁移成本失控

风险：

```text
把 Next.js 当作可直接转换的小程序代码，后期发现大量不兼容。
```

规避：

```text
1. 从第一天开始把业务逻辑后端化。
2. 前端组件保持展示型，不包含判断逻辑。
3. UI 设计采用移动优先。
4. 小程序端按新客户端实现，而不是强行转换网页。
```

## 5. 合规与责任风险

风险：

```text
用户把系统输出当成医学诊断或官方监管结论。
```

规避：

```text
1. 所有结果页添加免责声明。
2. 高风险症状提示就医。
3. 不使用“绝对安全”等表述。
4. 明确系统基于用户提供信息进行风险辅助判断。
```

---

# Part J：最终推荐执行顺序

```text
1. 初始化 monorepo
2. 完成 FastAPI /health
3. 定义业务类型和 API 数据结构
4. 完成 5 类 MVP 场景规则库
5. 完成规则引擎
6. 完成 /decision/evaluate 的结构化输入版本
7. 完成 Next.js 输入页和结果页
8. 接入 AI 输入解析
9. 接入 AI 解释生成
10. 接入 PostgreSQL，保存判断记录和反馈
11. 建立 Markdown 知识库和 RAG
12. 增加食品标签上传分析功能
13. 做规则管理/知识库管理后台
14. 部署 Web + API + 数据库
15. 初始化 Taro 小程序
16. 迁移首页、判断页、结果页
17. 迁移标签拍照上传
18. 接入微信登录和历史记录
19. 配置 HTTPS 合法域名
20. 真机测试与小程序上线
```

---

## 附录：开发约束摘要

必须遵守：

```text
1. 食品安全判断逻辑必须在后端。
2. AI 不得直接决定安全等级。
3. 前端不得暴露大模型 API Key。
4. 规则必须文件化或数据库化，不能散落在页面代码中。
5. 所有判断结果必须可追溯到 triggered_rules。
6. 信息不足时必须追问或保守提示。
7. Web 和小程序必须共用同一套 API。
8. 小程序端不是直接转换 Next.js，而是复用后端能力后重新实现客户端。
9. 每次规则变更必须跑测试集。
10. 高风险食品安全场景必须输出清晰、克制、可执行的建议。
```
