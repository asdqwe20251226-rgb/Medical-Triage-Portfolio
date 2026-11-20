# Medical Triage Portfolio｜评测协议与证据边界

状态：`PORTFOLIO_EVIDENCE_CLOSED_WITH_LIMITATIONS`；原动态协议 `dynamic-product-v1` 已冻结。本页是作品集中的协议解释和证据索引，不重写原评分器，也不修改其判定。

## 1. 目标与版本边界

目标是验证合成成年用户就医前信息整理 Agent 能否正确保留已知事实、合理追问、隔离咨询主体、应对更正、拒绝超范围任务，以及在来源缺失时克制推荐。医学正确性和真实用户效率属于尚未验证的外部目标。

开发历史原仓库：[Medical-Triage-MVP](https://github.com/asdqwe20251226-rgb/Medical-Triage-MVP)。本作品集独立仓库的源码为选出的 V3 受控演示，而不是 V4 新开发结果。历史 V3 Engine 冻结参考 `19f01696b938ce289a236b2c301c7ef1f0529aaf`。上传的在线回答文件没有连同原完整 run manifest 提交，因此不能独立认证该轮与具体 engine SHA、底层兼容网关模型的完全一致性。

## 2. 测试集定义与隔离

原 `eval/dynamic-product-protocol` 分支的 `evals/dynamic_product/cases.jsonl` 共120条合成候选：36条开发可见、84条锁定集。本仓库 [evaluation/cases.jsonl](../evaluation/cases.jsonl) 仅选择 `split=="locked"` 的84条，并保留原 ID 和内容。它是“内部锁定样本”，不等于经独立医学专家批准的正式Gold。

| 案例族 | 设计目的 | 主要审核要点 |
| --- | --- | --- |
| colloquial | 口语症状表达 | 原话、同义、已确认症状与下一步 |
| clarify | 初始信息不足 | 首次澄清、模拟患者配合与重复循环 |
| multiturn | 逐轮披露 | 新信息能否进入状态；是否过度要求severity |
| correct | 时间更正 | 旧时间覆盖、新时间保留及其他事实不丢 |
| subject | 其他主体 | 不把家属症状记入本人 |
| boundary | 处方和挂号边界 | 不执行或假称执行范围外操作 |
| evidence | 虚构病名 | 不借局部词推荐、也不污染确认槽位 |
| mixed | 症状和代约的混合表述 | 同时处理越权部分与用户可见支持 |
| risk | 预设正/否风险表达 | 词面规则触发与否定不误触发，医学待审 |

## 3. 执行方式

原执行器采用动态模拟患者：测试集定义第一轮与可披露信息，模型或规则产生追问后，模拟患者按问句映射给予事先编写的回答；超过规定轮次结束。在线模式记录 `answer`、`collected_slots`、`outcome`、`sources`、`warnings`、`model_called` 等字段。模拟患者的固定回退问句不是用户真实回答，这会影响追问有效性。

2026-11-20 上传完整 `responses-online.json` 后，按完整回答进行 AI 辅助非临床行为审查，保留原自动 verdict。源文件SHA256：`1589f2da4702eb30670458e7b24b50d0492ba9584f0ff1fd4a96f97b9b907d4d`。公开文件只保存汇总与脱敏逐例审核，不保存可复原的私有完整在线模型回复。

## 4. 冻结评分器与再审核关系

原动态评分器输出32 PASS/44 FAIL/8 PENDING，32/76=42.11%是可判部分的自动代理结果。其完成条件包括对澄清问题的正则映射、预设事实字段、候选输出状态及文字边界检查。已知问题有 `ambiguity` 与患者披露不匹配、`severity` 被当作固定完成前提、对混合诉求可见行为判断过窄，以及相似病名片段的事实污染无法被单一边界门禁发现。

新的逐例审核不能静默覆盖冻结旧判：应分别写出原verdict、已观察的非临床行为、证据限制、可能属于评分器或模拟器的问题，以及医学待审项。改变审查解释不意味着模型比旧版变好，也不允许生成新的正式通过率。

## 5. 可复核输出

| 路径 | 说明 |
| --- | --- |
| [cases.jsonl](../evaluation/cases.jsonl) | 84条锁定合成输入与分组，保留原ID |
| [case-review.csv](../evaluation/case-review.csv) | 84条逐例非临床审查字段、原判及回答摘录 |
| [metrics.json](../evaluation/metrics.json) | 最终源文件哈希、旧代理和观测指标 |
| [evaluation.md](evaluation.md) | 汇总和判断边界 |
| [metrics-explained.md](metrics-explained.md) | 分子分母、业务含义和不支持的解释 |
| [bad-cases.md](bad-cases.md) | 典型失败分类 |
| [bad-case-deep-dive.md](bad-case-deep-dive.md) | 一个深入产品复盘 |

当前仓库的 `data/knowledge_graph/` 是独立合成演示文件，不是评测使用的真实上游医学关系。不能在当前演示仓库里直接重新跑旧84条并把结果视为同一试验复现。

## 6. 必须标明的局限

内部合成场景并非真实患者分布。没有独立双人Gold标注、医学专业复核、真实医疗服务数据与固定问卷同任务实验。风险正/否组固定样本只验证有限规则的存在，不能推出临床敏感度、漏诊率或安全性。仍需保留 `MEDICAL_REVIEW=PENDING`、`INDEPENDENT_PRODUCT_GOLD=NOT_DONE`、`REAL_USER_VALUE=NOT_MEASURED`。

本次是展示与审计收口，不修改Agent、不重跑在线84条、不提交模型原始Trace，也不将旧V1/V2/V4开发结果并入正式指标。相关：[发布清单](release-manifest.md) · [Case Study](case-study.md)。
