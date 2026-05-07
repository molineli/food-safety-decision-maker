# AGENTS.md

# 食品安全场景化决策系统开发代理指南

本文件用于指导 Codex 或其他代码代理在本仓库中开发。请优先遵守本文件；如果子目录中存在更具体的 `AGENTS.md` 或 `AGENTS.override.md`，以更具体的说明为准。

---

## 1. 项目目标

构建一个面向消费者的食品安全场景化决策辅助系统。

系统应支持：

- 用户输入日常食品安全场景；
- AI 将自然语言解析为结构化变量；
- 规则引擎根据规则库输出风险等级；
- 知识库/RAG 提供解释依据；
- AI 在规则结果约束下生成用户可理解的解释；
- Web 端先实现，后续迁移到微信小程序端。

本项目不是医学诊断系统、实验检测系统或监管裁决系统。

---

## 2. 核心架构原则

必须遵守：

1. **后端统一决策**：食品安全判断逻辑必须位于后端，不能写在 Web 或小程序页面中。
2. **规则引擎决定风险等级**：AI 不得直接决定 `risk_level`、`decision` 或是否安全。
3. **AI 只做辅助**：AI 可用于输入解析、缺失信息追问、解释生成、候选规则抽取，但不能绕过规则引擎。
4. **可追溯**：每次判断必须返回 `triggered_rules` 和 `evidence`。
5. **可测试**：每条正式规则必须有测试用例。
6. **可审核**：AI 生成的候选规则默认 `review_status: pending`，不得直接进入生产规则库。
7. **多端复用后端**：Next.js Web 和微信小程序应调用同一套 API。
8. **安全表达**：禁止输出“绝对安全”“一定没问题”等承诺。

---

## 3. 推荐技术栈

```text
Web 前端：Next.js + TypeScript + Tailwind CSS
小程序端：Taro + React + TypeScript，或原生微信小程序
后端：Python FastAPI
规则库：YAML / JSON
数据库：PostgreSQL
向量检索：PostgreSQL + pgvector
AI 模块：后端统一调用大模型 API
知识库：Markdown / JSON → 切片 → embedding → 检索
```

优先使用 Python/FastAPI 处理规则引擎、AI 调用、RAG、OCR 后处理和数据处理。

---

## 4. 推荐目录结构

如果仓库尚未定型，请尽量采用：

```text
apps/
  web/                  # Next.js 网页端
  miniapp/              # Taro/微信小程序端，后期创建

services/
  api/                  # FastAPI 后端
    app/
      api/
      core/
      schemas/
      services/
      rule_engine/
      ai/
      retrieval/
      db/
      tests/

packages/
  shared-types/         # 前端共享 TypeScript 类型
  api-client/           # Web/小程序 API 请求封装

data/
  rules/                # 已审核正式规则
  rule_candidates/      # AI 生成或导入的候选规则
  taxonomy/             # 食品分类、别名、场景枚举
  evidence/             # 证据来源管理
  knowledge/            # Markdown/JSON 知识库

scripts/
  validate_rules.py
  validate_rule_candidates.py
  promote_rule.py
  generate_rule_tests.py
  import_knowledge.py

docs/
  api_design.md
  rule_design.md
  prompt_design.md
  miniapp_migration.md
```

不要把核心业务逻辑散落在页面组件中。

---

## 5. 规则库开发规范

### 5.1 正式规则要求

正式规则必须满足：

```text
status: active
review_status: reviewed
有唯一 id
有 version
有 scenario
有 priority
有 conditions
有 decision
有 reason_code
有 evidence
有至少 1 条 tests
```

生产规则加载器只允许加载：

```text
status == active
review_status == reviewed
```

### 5.2 候选规则要求

AI 或脚本生成的规则必须放在：

```text
data/rule_candidates/
```

并默认设置：

```yaml
status: pending
review_status: pending
```

不得让 pending 规则影响生产判断。

### 5.3 风险等级

固定使用 0–5：

| level | label                   |
| ----: | ----------------------- |
|     0 | 可以食用                |
|     1 | 建议尽快食用            |
|     2 | 谨慎食用 / 需要补充信息 |
|     3 | 立即丢弃 / 不要食用     |
|     4 | 建议就医 / 咨询专业人员 |

### 5.4 冲突处理

多条规则同时命中时：

1. 保留全部 `triggered_rules`；
2. 优先选择 `priority` 更高的规则；
3. `priority` 相同时选择 `risk_level` 更高的规则；
4. 最终输出采用更保守结果。

---

## 6. API 设计规范

核心接口：

```text
POST /decision/evaluate
POST /feedback
GET  /health
POST /label/analyze       # 后期扩展
GET  /knowledge/search    # 后期扩展或内部使用
```

`/decision/evaluate` 必须支持两种输入：

1. `raw_input`：自然语言输入，需要 AI 解析；
2. `structured_input`：结构化输入，用于测试和表单提交。

返回结构必须包含：

```text
decision_id
scenario_type
risk_level
risk_label
decision
confidence
main_reason
triggered_rules
missing_fields
follow_up_questions
explanation
suggestions
evidence
disclaimer
```

如果关键字段缺失，应返回追问问题，而不是强行下结论。

---

## 7. AI 模块规范

### 7.1 输入解析

AI 输入解析只能做：

```text
自然语言 → 结构化场景变量
```

要求：

- 不确定字段填 `null`；
- 不得编造用户未提供的信息；
- 输出必须通过 schema 校验；
- 解析失败时返回 `scenario_type: unknown` 并触发追问。

### 7.2 解释生成

AI 解释生成必须基于：

```text
用户原始问题
结构化输入
规则引擎结果
命中的规则
知识库材料
```

禁止：

- 修改 `risk_level`；
- 修改 `decision`；
- 给出与规则相反的建议；
- 承诺绝对安全；
- 输出医学诊断或监管结论。

---

## 8. 前端开发规范

### 8.1 Next.js Web

Web 端职责：

```text
收集用户输入
展示追问表单
展示判断结果
提交反馈
展示知识内容
后期提供规则/知识库管理后台
```

禁止：

```text
在页面组件里写食品安全判断逻辑
在前端暴露大模型 API Key
在前端硬编码正式规则
```

API 请求应通过 `packages/api-client` 封装。

### 8.2 微信小程序端

小程序端后期应复用同一套后端 API。

需要重写或适配：

```text
页面路由
图片上传
本地缓存
微信登录
网络请求封装
触摸交互
```

不要尝试把 Next.js 页面直接转换为小程序页面。

---

## 9. 数据库规范

优先使用 PostgreSQL。

MVP 表建议：

```text
decision_records
feedback_records
knowledge_sources
knowledge_chunks
rule_versions
anonymous_sessions
users              # 后期需要登录时添加
```

`decision_records` 至少记录：

```text
client
raw_input
structured_input
scenario_type
risk_level
risk_label
decision
triggered_rules
explanation
suggestions
evidence
created_at
```

不要记录不必要的个人敏感信息。

---

## 10. 测试要求

修改后应尽量运行相关测试。

推荐命令：

```bash
# 后端
cd services/api
pytest

# Web
cd apps/web
npm run lint
npm run build

# 规则校验
python scripts/validate_rules.py
python scripts/validate_rule_candidates.py
```

如果命令不存在，不要擅自伪造结果。应说明命令不存在或未运行。

必须测试的场景：

```text
熟食室温超过 2 小时
罐头/真空包装胀袋
信息不足需要追问
高风险人群覆盖普通规则
多条规则冲突时采用更保守结果
AI 不改变规则引擎风险等级
```

---

## 11. 安全与合规约束

必须：

- API Key 仅保存在后端 `.env`，不得提交到仓库；
- 不在前端、小程序端暴露大模型密钥；
- 用户上传图片需说明用途；
- 食品安全输出必须带免责声明；
- 高风险症状场景提示就医或咨询专业人员；
- 召回匹配必须严格匹配品牌、批号、日期等信息，不能只靠名称相似。

禁止：

- 声称系统能替代实验检测；
- 声称系统能替代医生诊断；
- 声称系统代表监管部门结论；
- 在没有依据时输出确定性安全结论。

---

## 12. 代码风格

通用要求：

- 保持函数小而清晰；
- 业务逻辑放在 service / rule_engine 层；
- API 层只负责请求校验和响应；
- 类型定义集中维护；
- 新增公共函数要有简短注释；
- 不添加无必要的重型依赖；
- 不做与当前任务无关的大范围重构。

Python：

- 使用 Pydantic 定义 schema；
- 使用类型注解；
- 错误处理要明确；
- 规则校验失败要给出可读错误信息。

TypeScript：

- 使用明确类型；
- 避免 `any`；
- API 类型优先复用 `packages/shared-types`；
- 组件只处理展示和交互，不处理食品安全判断。

---

## 13. Git 与任务执行

开发时建议：

```text
main：稳定可运行版本
dev：日常开发分支
feature/*：单个功能分支
fix/*：修复分支
```

每次改动应尽量小而完整。

提交信息示例：

```text
feat: add initial rule schema
feat: implement decision evaluator
fix: prevent pending rules from loading
chore: add rule validation script
```

---

## 14. 优先开发顺序

按以下顺序推进：

```text
1. 建立规则 schema
2. 写 5–10 条示例规则
3. 实现规则加载器
4. 实现规则引擎
5. 实现 /decision/evaluate 的 structured_input 版本
6. 添加规则测试
7. 接入 AI 输入解析
8. 接入 AI 解释生成
9. 建立 Next.js 输入页和结果页
10. 接入 PostgreSQL 保存判断记录
11. 建立知识库/RAG
12. 扩展标签识读
13. 迁移微信小程序端
```

不要先做复杂管理后台，也不要一开始追求海量规则覆盖。

---

## 15. 代理执行任务时的默认行为

当用户要求开发功能时：

1. 先检查现有目录结构和已有实现；
2. 尽量复用现有类型、schema 和工具函数；
3. 不要重复创建平行实现；
4. 不要把规则写死在接口或页面中；
5. 修改规则相关逻辑时同步更新测试；
6. 若发现安全风险，优先修复或明确指出；
7. 完成后说明改了哪些文件、如何测试、是否有未完成事项。
