# 医疗导诊小助手

从日常语言到结构化就医前信息

面向不熟悉医学术语的成年用户，帮助整理主诉、补充缺失信息、处理跨轮更正，并在资料支持下提供下一步指引。

[产品案例网页（HTML）](index.html) · [Case Study](docs/case-study.md) · [交互原型](demo/prototype/index.html) · [运行与 Demo](demo/README.md)

## 产品主线

描述不适 → 识别主体与诉求 → 整理症状及时间 → 必要澄清或更正 → 核对适用资料 → 信息摘要与下一步

![就医前信息整理目标流程](assets/flows/to_be.svg)

## V3 最终交付与在线评测

| 口语组推进到下一步 | 多轮组推进到下一步 | 时间更正且保留症状 | 五轮停滞 |
| ---: | ---: | ---: | ---: |
| 6/10 | 6/10 | 8/10 | 24/84 |

84 条合成任务，202 轮对话。当前主要问题是事实污染、跨轮信息丢失、资料人群适用性及重复澄清。旧自动评分可判通过率为32/76（42.11%）；正式产品完成率与医学适当性待独立审核。详见[评测报告](docs/evaluation.md)。

最终版本为 V3；V4 技术探索未采纳。原评测数字与失败案例均保留。[版本选型与迭代复盘](docs/iteration-roadmap.md)。

## 产品文档

| 材料 | 内容 |
| --- | --- |
| [Case Study](docs/case-study.md) | 用户问题、方案选择、评测及迭代决策 |
| [需求与竞品研究](docs/discovery.md) · [As-Is / To-Be](docs/as-is-to-be.md) | 现有服务、场景排序与目标流程 |
| [PRD](docs/PRD.md) · [交互设计](docs/prototype.md) | FR、Prompt Spec、Eval Spec、需求追溯 |
| [技术设计 SDD](docs/SDD.md) | 事实投影、模型理解、检索与状态 |
| [指标字典](docs/metrics-explained.md) · [评测协议](docs/evaluation-protocol.md) · [Bad Case](docs/bad-case-deep-dive.md) | 冻结结果与失败归因 |
| [版本选型与后续路线图](docs/iteration-roadmap.md) | V3/V4 取舍、失败原因与未来验收 |
| [Demo](demo/README.md) · [发布记录](docs/release-manifest.md) | 实际界面、运行方式与版本 |

## 项目职责

产品定位与范围收敛、需求设计、受控 Agent 选型、动态任务评测、事实及对话缺陷分析、迭代优先级。工程基于 [ywjzs/Medical](https://github.com/ywjzs/Medical) 部分教学源码二次开发，采用 Vue、FastAPI、LangGraph、DeepSeek 兼容接口和本地关系检索。

当前为成年合成场景 MVP；诊断、处方、临床分诊及真实预约由专业服务承担。真实录屏与对外访问验收见[交付清单](docs/delivery-gate.md)。
