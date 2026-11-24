# 医疗导诊小助手

从日常症状描述到有依据的科室推荐

面向出现身体不适但不知道挂哪个科室的成年用户，通过症状理解、必要澄清和知识检索提供有依据的候选科室推荐；信息不足或超出范围时引导人工导诊。

[产品案例网页（HTML）](index.html) · [Case Study](docs/case-study.md) · [交互原型](demo/prototype/index.html) · [运行与 Demo](demo/README.md)

## 产品主线

描述不适 → 识别主体与诉求 → 整理症状及时间 → 必要澄清或更正 → 核对适用资料 → 候选科室、推荐依据与下一步

![智能导诊目标流程](assets/flows/to_be.svg)

## 产品在线评测

| 口语组推进到下一步 | 多轮组推进到下一步 | 时间更正且保留症状 | 五轮停滞 |
| ---: | ---: | ---: | ---: |
| 6/10 | 6/10 | 8/10 | 24/84 |

84 条合成任务，202 轮对话。当前主要问题是事实污染、跨轮信息丢失、资料人群适用性及重复澄清。旧自动评分可判通过率为32/76（42.11%）；现有评测未标注可接受科室集合，尚无经专业审核的科室推荐准确率或正式导诊任务完成率。详见[评测报告](docs/evaluation.md)。

已知问题及改进方案见[方案取舍与改进路线](docs/iteration-roadmap.md)。

## 产品文档

| 材料 | 内容 |
| --- | --- |
| [Case Study](docs/case-study.md) | 用户问题、方案选择、评测及迭代决策 |
| [需求与竞品研究](docs/discovery.md) · [As-Is / To-Be](docs/as-is-to-be.md) | 现有服务、场景排序与目标流程 |
| [PRD](docs/PRD.md) · [交互设计](docs/prototype.md) | FR、Prompt Spec、Eval Spec、需求追溯 |
| [技术设计 SDD](docs/SDD.md) | 事实投影、模型理解、检索与状态 |
| [指标字典](docs/metrics-explained.md) · [评测协议](docs/evaluation-protocol.md) · [Bad Case](docs/bad-case-deep-dive.md) | 指标定义、评测方法及失败归因 |
| [方案取舍与改进路线](docs/iteration-roadmap.md) | 方案取舍、失败原因与验收 |
| [Demo](demo/README.md) · [评测报告](docs/evaluation.md) | 实际界面、运行方式及评测结果 |

## 项目职责

产品定位与范围收敛、需求设计、受控 Agent 选型、动态任务评测、事实及对话缺陷分析、迭代优先级。工程基于 [ywjzs/Medical](https://github.com/ywjzs/Medical) 部分教学源码二次开发，采用 Vue、FastAPI、LangGraph、DeepSeek 兼容接口和本地关系检索。

本产品为成年合成场景 MVP；诊断、处方、临床诊疗决策及真实预约由专业服务承担。原型及本地运行说明见[Demo](demo/README.md)。
