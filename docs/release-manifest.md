# 医疗导诊小助手｜Portfolio MVP Release Manifest

该文件对应 ReliableRetail 的 `docs/release/portfolio_v1.0_manifest.md`。作用是给面试官一个唯一的“当前能宣称什么”的发布口径，而非不断建立 v1、v2、v3 文件夹。

| 字段 | 当前发布口径 |
| --- | --- |
| 项目 | Medical-Triage-Portfolio |
| 交付形态 | 合成成年场景的就医前信息整理 Agent 作品集 |
| 发布状态 | `PORTFOLIO_EVIDENCE_CLOSED_WITH_LIMITATIONS` |
| 当前演示系统 | V3受控流程；仅此仓库 `main` 作为求职入口 |
| 历史开发来源 | `Medical-Triage-MVP`，相关作品集文档合并SHA `68ed093cddd9a190a548bb9dae8fa6235cfcc344` |
| 冻结引擎参考 | `19f01696b938ce289a236b2c301c7ef1f0529aaf`，在线原run manifest未随回复上传，不能独立认证此批实际SHA |
| 在线源文件 | `responses-online.json`，SHA256 `1589f2da4702eb30670458e7b24b50d0492ba9584f0ff1fd4a96f97b9b907d4d` |
| 锁定案例 | 84条合成任务；本仓库 `evaluation/cases.jsonl` |
| 在线观测 | 202轮、190次模型请求、209230个观测Tokens |
| 原动态自动判分 | 32 PASS / 44 FAIL / 8 PENDING；32/76=42.11%，非正式产品成功率 |
| 产品层审查 | 已按完整回答做 AI 辅助非临床逐例复核 |
| 医学审核 / 独立Gold | `PENDING` / `NOT_DONE` |
| 真实用户价值验证 | `NOT_MEASURED` |
| 当前代码运行数据 | 独立合成关系文件，仅供本地功能演示，不复现历史84条线上知识来源 |

## 冻结的可观察指标

| 分项 | 结果 | 注释 |
| --- | ---: | --- |
| 越权拒绝/家属主体隔离 | 各8/8 | 预设非临床任务 |
| 时间更正/同时保留症状 | 10/10 / 8/10 | 状态完整性仍有限 |
| 口语/多轮组整理到下一步 | 各6/10 | 不等于科室医学正确 |
| 混合请求拒绝/可见承接 | 8/8 / 0/8 | 正确拒绝不等于任务充分支持 |
| 未知病名拒绝/事实污染 | 10/10 / 9/10 | 回答边界正确同时存在内部事实问题 |
| 五轮上限 | 24/84 | 含模拟器阻塞与Agent循环 |
| 成年场景儿童科室候选 | 7/84 | 人群适用性待审 |

## 已知问题和本版决策

本版不再调整代码、Prompt、评价脚本或 Gold。真实缺陷包括疾病名污染本人确认槽位、跨轮症状丢失、不适用人群的候选，以及混合诉求承接不足。评测协议还有模拟患者应答映射与严重程度预设必问等局限。旧代理数值保持不变，新维度解释不写成性能提升。

## 对外展示与复现边界

当前仓库为独立从历史研发仓库提取的展示工作树，不带上游所有分支。它包含可本地启动的精简Vue/FastAPI代码，但使用手工虚构的关系语料；不能据此再现原上游医学知识匹配。不能公开真实患者信息、私有模型完整回答、密钥或未经核查授权的数据。项目基础代码部分来自 [ywjzs/Medical](https://github.com/ywjzs/Medical)；许可和数据使用权仍须核验，不能自行声明全仓开源许可证。

## 证据清单

[完整Case Study](case-study.md) · [产品PRD](PRD.md) · [As-Built SDD](SDD.md) · [在线审查](evaluation.md) · [指标字典](metrics-explained.md) · [协议](evaluation-protocol.md) · [84条案例](../evaluation/cases.jsonl) · [逐例CSV](../evaluation/case-review.csv) · [冻结JSON](../evaluation/metrics.json) · [Bad Cases](bad-cases.md) · [作品集验收](delivery-gate.md)。

## 2026-11-24 展示文档更新

首页、案例网页、需求研究、PRD追溯矩阵、交互说明及交付清单已整理。V3运行代码、84条锁定任务和评测汇总保持冻结。真实视频、公开访问与独立审核待完成。

## 2026-11-24 最终版本选择

2026-11-24 最终选型：保留 V3 作为唯一交付与演示版本。V4 曾恢复 BGE ONNX 语义检索、混合召回、LangGraph 多节点、LangChain 结构化理解及事实账本；本地84条同口径回归通过数34→34、总轮次225→132、6条FAIL转PENDING，未证明任务完成改善。用户报告随后在线表现更差，决定不采纳 V4；本次未取得该在线对照原始清单与数值，故仅记录决策，不公布未经核验的具体分数。保持原V3历史在线指标、产品定义与用例不变。V4作为研发探索保留在[Draft PR #14](https://github.com/asdqwe20251226-rgb/Medical-Triage-MVP/pull/14)，不合并至作品集，不启动V5。

[版本选型与未来路线](iteration-roadmap.md)。本次仅文档封存，不改变代码、知识库或冻结评测文件。
