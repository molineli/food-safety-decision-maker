# 食品安全规则库构建路线 rules_construct.md

> 适用项目：面向消费者的食品安全场景化判断与解释系统
> 核心目标：把分散的食品安全知识转化为可维护、可审核、可测试、可追溯的场景化决策规则库。

---

## 1. 规则库的定位

本规则库不是食品安全百科，也不是标准全文库，而是用于支持系统进行“场景化判断”的结构化规则集合。

用户输入通常是：

```text
昨晚的炒饭放在桌上，现在还能吃吗？
鸡肉冷藏三天还能不能吃？
酸奶过期一天还能喝吗？
这个食品标签里有山梨酸钾安全吗？
```

系统需要输出：

```text
风险等级
是否建议食用
触发了哪些规则
为什么这样判断
应该怎么处理
缺少哪些信息
参考依据或知识来源
```

因此规则库的基本形式应是：

```text
场景条件 → 风险等级 → 判断结论 → 原因代码 → 建议操作 → 证据来源
```

核心原则：

```text
规则引擎负责确定性判断
AI 辅助抽取、归一化、解释和生成候选规则
人工审核负责关键结论把关
测试用例负责防止规则回归
```

禁止让 AI 直接决定“安全 / 不安全”。

---

## 2. 规则库构建总流程

推荐采用半自动流水线，而不是纯手工录入。

```text
权威资料收集
  ↓
资料分层与场景归类
  ↓
AI 辅助抽取候选规则
  ↓
字段归一化与 schema 校验
  ↓
人工审核
  ↓
生成测试用例
  ↓
规则入库
  ↓
线上用户问题反向补充
```

开发者需要把重点放在：

```text
规则框架设计
场景分类设计
风险等级设计
审核机制设计
测试机制设计
```

不要把主要精力耗在逐条手写大量规则上。

---

## 3. 规则类型划分

### 3.1 硬规则

硬规则是最适合程序判断的规则。

特征：条件明确、结论明确、风险较高或依据较稳定。

示例：

```text
熟食在室温下长时间放置 → 不建议食用
包装胀袋、漏液、明显霉变 → 不建议食用
召回产品匹配 → 不应食用
剩菜重新加热不足 → 需充分加热
高风险人群食用高风险食品 → 更保守处理
```

硬规则优先进入 MVP。

### 3.2 半硬规则

半硬规则需要多个条件共同判断。

示例：

```text
酸奶过期一天还能不能喝？
```

需要判断：

```text
是否冷藏
是否开封
包装是否胀袋
是否异味
食用者是否为儿童、老人、孕妇或免疫力低下者
标签是保质期还是最佳赏味期
```

这类规则适合做成条件矩阵或决策树。

### 3.3 解释性知识

解释性知识不直接决定风险等级，而是用于 AI 生成解释。

示例：

```text
为什么米饭隔夜有风险
为什么胀袋罐头要丢弃
为什么食品添加剂不是“有就危险”
为什么孕妇、儿童、老人需要更保守
```

解释性知识应放入 Markdown / JSON 知识库，通过 RAG 检索后用于生成用户可理解的解释。

---

## 4. 场景分类体系

MVP 阶段建议先覆盖 8 类场景。

```text
1. leftover_food           剩饭剩菜
2. cold_storage            冷藏冷冻
3. thawing_refreezing      解冻复冻
4. expiration              过期/临期食品
5. package_abnormality     包装异常
6. sensory_abnormality     食物感官异常
7. label_reading           食品标签识读
8. special_population      特殊人群食用建议
```

每个场景都要定义结构化变量。

以 `leftover_food` 为例：

```json
{
  "scenario": "leftover_food",
  "variables": [
    "food_name",
    "food_category",
    "food_state",
    "storage_condition",
    "duration_hours",
    "ambient_temperature_celsius",
    "was_reheated",
    "sensory_abnormality",
    "target_population"
  ]
}
```

---

## 5. 食品风险分类

不要按每一种具体食品逐个写规则，应先建立食品风险大类。

| 食品大类              | 典型食品                 | 风险特征                         |
| --------------------- | ------------------------ | -------------------------------- |
| cooked_staple_food    | 米饭、面条、炒饭、包子   | 熟后室温放置风险较高             |
| cooked_meat           | 熟鸡肉、卤肉、烤鸭       | 易腐，冷藏期限有限               |
| raw_meat              | 生猪肉、生牛肉、生鸡肉   | 需防交叉污染和充分加热           |
| aquatic_product       | 鱼、虾、贝类             | 腐败快，部分人群风险更高         |
| dairy_product         | 牛奶、酸奶、奶茶         | 冷链和开封状态关键               |
| egg_product           | 鸡蛋、蛋糕、蛋黄酱       | 沙门氏菌等风险                   |
| ready_to_eat_food     | 沙拉、凉菜、熟食、外卖   | 室温暴露时间关键                 |
| canned_or_vacuum_food | 罐头、真空包装食品       | 胀袋、漏液、破损为高风险信号     |
| high_sugar_beverage   | 果汁饮料、奶茶、含糖饮料 | 主要涉及营养提示和保存条件       |
| fermented_food        | 酸奶、泡菜、发酵豆制品   | 需结合包装、冷链、异味、霉变判断 |

食品名称应通过映射表归一化为风险大类。

示例：

```json
{
  "炒饭": "cooked_staple_food",
  "米饭": "cooked_staple_food",
  "奶茶": "dairy_product",
  "卤肉": "cooked_meat",
  "即食沙拉": "ready_to_eat_food"
}
```

---

## 6. 权威资料来源管理

### 6.1 中国来源优先

面向中文消费者时，优先使用：

```text
食品安全国家标准数据检索平台
国家卫健委食品安全国家标准栏目
国家市场监督管理总局食品抽检与召回信息
国家食品安全风险评估中心资料
地方疾控/市场监管部门权威科普
```

用途：

```text
标准术语
限量要求
标签要求
食品接触材料要求
餐饮服务卫生规范
抽检和召回信息
权威科普解释
```

### 6.2 国际来源用于补充

可补充：

```text
CDC 家庭食品安全建议
FoodSafety.gov 食品储存、召回、剩菜处理
USDA FSIS 肉禽蛋处理、冷藏冷冻、烹调温度
FDA 召回、标签、食品安全信息
```

国际资料适合转化为消费者场景规则，但进入中文系统前应标注来源、适用范围和本地化状态。

---

## 7. 规则状态流转

所有规则必须带审核状态。

```text
draft       草稿
pending     AI 或脚本生成，待审核
reviewed    人工审核通过
active      正式启用
deprecated  已废弃
```

生产环境只允许加载：

```text
status: active
review_status: reviewed
```

AI 生成的规则默认必须是：

```text
status: pending
review_status: pending
```

---

## 8. 规则数据结构设计

推荐 YAML 格式。

```yaml
id: leftover_room_temp_over_2h
version: 1.0.0
status: active
review_status: reviewed

scenario: leftover_food
priority: 90

conditions:
  all:
    - field: food_state
      operator: equals
      value: cooked
    - field: storage_condition
      operator: equals
      value: room_temperature
    - field: duration_hours
      operator: greater_than
      value: 2

decision:
  risk_level: 3
  risk_label: 不建议食用
  action: discard
  confidence: high

reason:
  reason_code: room_temperature_too_long
  short_reason: 熟食在室温下放置时间过长
  explanation_template: >
    该食品属于熟制易腐食品，长时间处于室温环境中，
    微生物可能快速繁殖，因此不建议继续食用。

evidence:
  - source_id: CDC_FOOD_SAFETY_2H_RULE
    source_type: official_guideline
    title: CDC food safety prevention guidance
    url: https://www.cdc.gov/food-safety/prevention/index.html
    evidence_summary: 易腐食品不应在室温放置超过建议时间。

review:
  reviewer: human
  reviewed_at: 2026-05-06
  notes: MVP 核心规则。

tests:
  - input_text: 昨晚的米饭放桌上到今天早上还能吃吗？
    structured_input:
      food_state: cooked
      storage_condition: room_temperature
      duration_hours: 10
    expected_risk_level: 4
    expected_decision: discard
```

---

## 9. 条件表达式设计

MVP 阶段支持以下操作符即可：

```text
equals            等于
not_equals        不等于
greater_than      大于
greater_or_equal  大于等于
less_than         小于
less_or_equal     小于等于
in                属于列表
not_in            不属于列表
contains          包含
exists            字段存在
missing           字段缺失
```

支持两种逻辑组合：

```yaml
conditions:
  all:
    - field: food_state
      operator: equals
      value: cooked
    - field: duration_hours
      operator: greater_than
      value: 2
```

```yaml
conditions:
  any:
    - field: package_status
      operator: equals
      value: bulging
    - field: sensory_abnormality
      operator: contains
      value: mold
```

后期可支持嵌套：

```yaml
conditions:
  all:
    - field: food_state
      operator: equals
      value: cooked
    - any:
        - field: storage_condition
          operator: equals
          value: room_temperature
        - field: storage_condition
          operator: equals
          value: unknown
```

---

## 10. 风险等级设计

建议固定 6 级。

| risk_level | risk_label              | 系统含义                               |
| ---------: | ----------------------- | -------------------------------------- |
|          0 | 可以食用                | 已知条件下风险较低                     |
|          1 | 建议尽快食用            | 当前风险较低，但不宜继续存放           |
|          2 | 谨慎食用 / 需要补充信息 | 信息不足或存在轻度风险                 |
|          3 | 立即丢弃 / 不要食用     | 高风险，如胀袋、霉变、长时间室温放置   |
|          4 | 建议就医 / 咨询专业人员 | 已食用且出现严重症状，或特殊人群高风险 |

风险等级只允许由规则引擎决定，不允许由 AI 解释模块修改。

---

## 11. 优先级设计

当多条规则同时命中时，按以下逻辑处理：

```text
1. 优先选择 priority 更高的规则
2. 如果 priority 相同，选择 risk_level 更高的规则
3. 保留所有 triggered_rules
4. 最终结论采用更保守结果
```

推荐优先级顺序：

```text
召回匹配 / 胀袋 / 霉变 / 严重异味
  > 高风险人群
  > 时间-温度规则
  > 冷藏冷冻期限规则
  > 普通低风险提示
```

示例：

```text
普通储存规则：risk_level = 2
孕妇高风险规则：risk_level = 4
最终输出：risk_level = 4
```

---

## 12. MVP 规则建设计划

第一阶段不要追求海量覆盖。先做 30 条核心规则。

| 类别     | 建议数量 | 说明                            |
| -------- | -------: | ------------------------------- |
| 红线规则 |        8 | 胀袋、霉变、漏液、召回等        |
| 剩饭剩菜 |        6 | 室温、冷藏、复热                |
| 冷藏冷冻 |        6 | 生肉、熟肉、乳制品、水产品      |
| 解冻复冻 |        4 | 室温解冻、冷藏解冻、复冻        |
| 过期食品 |        3 | 未开封、已开封、高风险食品      |
| 特殊人群 |        3 | 孕妇、婴幼儿、老人/免疫力低下者 |

完成 30 条核心规则后再进入第二阶段：AI 批量抽取 100 条候选规则。

---

## 13. AI 辅助规则抽取流程

### 13.1 输入资料

输入可以是：

```text
权威指南网页文本
标准条款摘要
科普材料
冷藏冷冻表格
召回说明
```

不要把不明来源、自媒体内容直接用于生成正式规则。

### 13.2 AI 抽取 Prompt 模板

```text
你是食品安全规则库构建助手。

请从以下资料中抽取可以用于消费者场景判断的候选规则。

要求：
1. 只抽取原文明确支持的规则，不要扩展推理。
2. 每条规则必须包含 scenario、conditions、decision、reason、evidence。
3. 如果资料只是解释性知识，不要转成硬规则，应标记为 knowledge_only。
4. 输出 YAML。
5. 所有规则 status 必须为 pending。
6. 所有规则 review_status 必须为 pending。
7. 如果条件不完整，写入 missing_condition_notes。
8. 不允许生成没有证据来源的规则。

资料如下：
[粘贴资料]
```

### 13.3 AI 输出后的处理

AI 输出不能直接入正式库。

处理流程：

```text
AI 输出 YAML
  ↓
validate_candidates 脚本检查字段完整性
  ↓
人工审核证据与结论
  ↓
补充测试用例
  ↓
review_status 改为 reviewed
  ↓
promote_rule 脚本移动到 data/rules
```

---

## 14. 字段归一化

### 14.1 食品名称归一化

```json
{
  "炒米饭": "cooked_staple_food",
  "炒饭": "cooked_staple_food",
  "剩米饭": "cooked_staple_food",
  "奶茶": "dairy_product",
  "酸奶": "dairy_product",
  "卤味": "cooked_meat"
}
```

### 14.2 保存条件归一化

```json
{
  "常温": "room_temperature",
  "室温": "room_temperature",
  "放桌上": "room_temperature",
  "厨房台面": "room_temperature",
  "冰箱": "refrigerated",
  "冷藏": "refrigerated",
  "冷冻": "frozen"
}
```

### 14.3 人群归一化

```json
{
  "孕妇": "pregnant",
  "小孩": "child",
  "婴儿": "infant",
  "老人": "elderly",
  "免疫力低": "immunocompromised",
  "普通成年人": "general_adult"
}
```

归一化词典可以放在：

```text
data/taxonomy/food_aliases.json
data/taxonomy/storage_aliases.json
data/taxonomy/population_aliases.json
```

---

## 15. 候选规则校验

为 AI 生成的候选规则编写校验脚本。

目录：

```text
scripts/validate_rule_candidates.py
```

校验内容：

```text
1. id 是否唯一
2. scenario 是否属于允许枚举
3. risk_level 是否在 0-5 范围内
4. conditions 是否存在
5. decision 是否存在
6. evidence 是否存在
7. review_status 是否为 pending 或 reviewed
8. active 规则是否已经 reviewed
9. source_id 是否能在证据库中找到
10. tests 是否至少包含 1 条
```

不满足条件的规则不得进入 `data/rules`。

---

## 16. 测试用例机制

每条正式规则至少配 1 条测试，核心规则至少配 3 条测试。

测试用例字段：

```yaml
tests:
  - case_id: CASE_LEFTOVER_001
    input_text: 昨晚8点的米饭放在桌上，今天早上还能吃吗？
    structured_input:
      scenario_type: leftover_food
      food_category: cooked_staple_food
      food_state: cooked
      storage_condition: room_temperature
      duration_hours: 10
    expected:
      risk_level: 4
      decision: discard
      triggered_rule_ids:
        - leftover_room_temp_over_2h
```

测试目标：

```text
规则能命中
风险等级正确
主规则选择正确
高风险规则不会被低风险规则覆盖
缺失信息时返回追问
```

---

## 17. 用户问题反向补规则

系统上线后，记录以下信息：

```text
用户原始问题
AI 抽取的结构化字段
scenario_type
是否命中规则
命中的规则 id
是否触发追问
最终风险等级
用户是否点击有帮助
用户反馈文本
```

每周聚类未命中问题。

优先补充：

```text
高频问题
高风险问题
用户反馈差的问题
AI 抽取成功但规则未命中的问题
需要反复追问的问题
```

示例：

```text
奶茶放一夜还能喝吗？
奶油蛋糕没放冰箱还能吃吗？
卤味常温放了几个小时还能吃吗？
真空包装火腿胀袋还能吃吗？
```

聚类结果转化为：

```text
乳饮料室温保存规则缺失
奶油糕点室温保存规则缺失
熟制肉类常温保存规则可复用
真空包装异常规则已有
```

---

## 18. 管理后台设计

MVP 阶段可以先不用复杂后台，使用表格 + YAML 即可。

后期可建设：

```text
/admin/rules
  候选规则列表
  规则详情
  证据来源查看
  条件编辑器
  风险等级设置
  审核通过/驳回
  测试用例生成
  规则版本发布
```

管理后台的核心功能不是“好看”，而是：

```text
可审核
可追溯
可测试
可回滚
```

---

## 19. 推荐目录结构

```text
data/
  rules/
    leftover_food.yaml
    cold_storage.yaml
    thawing_refreezing.yaml
    expiration.yaml
    package_abnormality.yaml
    special_population.yaml

  rule_candidates/
    imported_from_cdc_2026_05.yaml
    imported_from_foodkeeper_2026_05.yaml

  taxonomy/
    food_aliases.json
    food_categories.json
    storage_aliases.json
    population_aliases.json
    scenario_types.json

  evidence/
    sources.yaml

  knowledge/
    leftovers/
    cold_storage/
    expiration/
    additives/
    allergens/

scripts/
  validate_rules.py
  validate_rule_candidates.py
  promote_rule.py
  generate_rule_tests.py
  import_knowledge.py
```

---

## 20. Codex 开发任务模板

### 20.1 建立规则 schema

```text
请在项目中建立食品安全规则库基础结构。

要求：
1. 在 data/rules 下建立 YAML 规则文件。
2. 建立 Python Pydantic RuleSchema。
3. 每条规则包含 id、version、status、review_status、scenario、priority、conditions、decision、reason、evidence、review、tests 字段。
4. 写一个规则加载器，启动时读取所有 YAML。
5. 写字段校验逻辑，如果缺少关键字段则报错。
6. 先放入 5 条示例规则。
7. pending 规则不得被生产环境加载。
```

### 20.2 实现规则引擎

```text
请实现一个轻量食品安全规则引擎。

要求：
1. 输入为结构化场景对象。
2. 支持 all / any 条件组合。
3. 支持 equals、not_equals、greater_than、greater_or_equal、less_than、less_or_equal、in、not_in、contains、exists、missing 操作符。
4. 遍历 active 且 reviewed 的规则。
5. 返回所有命中规则。
6. 根据 priority 和 risk_level 选择主规则。
7. 返回统一 DecisionResult。
8. 编写 pytest 单元测试。
```

### 20.3 建立候选规则导入流程

```text
请实现 AI 候选规则导入流程。

要求：
1. 在 data/rule_candidates 下存放 AI 生成的候选 YAML。
2. 候选规则默认 review_status 为 pending。
3. 编写 validate_rule_candidates.py。
4. 检查字段完整性、风险等级范围、source_id 是否存在。
5. 编写 promote_rule.py，将 reviewed 候选规则移动到 data/rules。
6. 不允许 pending 规则被生产环境加载。
```

### 20.4 建立规则测试机制

```text
请为食品安全规则库建立测试机制。

要求：
1. 每条规则可以带 tests 字段。
2. 测试输入包含 structured_input 和 expected。
3. pytest 自动加载所有规则测试。
4. 如果规则修改导致预期结果变化，测试必须失败。
5. 输出命中的规则 id、最终 risk_level 和主规则 id。
```

---

## 21. 当前最小可行行动清单

按顺序执行：

```text
1. 建立 8 个场景分类
2. 建立 10 个食品风险大类
3. 建立规则 YAML schema
4. 手动写 30 条核心规则
5. 每条规则绑定 evidence
6. 每条规则至少写 1 条测试
7. 实现规则加载器和规则引擎
8. 让 AI 从权威资料中抽取 100 条 pending 候选规则
9. 人工审核高频和高风险候选规则
10. 上线后用用户问题反向补规则
```

---

## 22. 必须遵守的约束

```text
1. AI 生成的规则默认不能直接上线。
2. 每条 active 规则必须有证据来源。
3. 每条 active 规则必须有测试用例。
4. 风险等级只能由规则引擎决定。
5. AI 解释模块不能改变规则结果。
6. 缺少关键信息时应追问，而不是强行下结论。
7. 高风险人群规则应覆盖普通人群规则。
8. 红线规则应覆盖普通储存规则。
9. 规则应版本化，便于回滚和审计。
10. 系统输出必须声明其为风险辅助判断，不能替代实验检测、医疗诊断或监管结论。
```
