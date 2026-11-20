# 医疗导诊小助手

## 从口语不适到有边界的就医前信息整理 Agent

AI 产品经理求职作品集 · 合成成年场景 MVP · 最终证据状态 `PORTFOLIO_EVIDENCE_CLOSED_WITH_LIMITATIONS`。

这个项目不是疾病诊断、处方、真实挂号或经过医学专业验证的临床导诊工具。它关注一个更小的用户问题：普通人在不知道医学术语、无法一次描述清楚或需要更正症状信息时，如何把自己的表达整理成可理解、可继续向医院专业人员说明的就医前信息。

## 作品集展示入口

建议按“用户问题 → 产品方案 → 交互体验 → 技术取舍 → 评测证据 → Bad Case → 最终决策”阅读。文档结构参考 [ReliableRetail-Portfolio](https://github.com/asdqwe20251226-rgb/ReliableRetail-Portfolio)，但所有医疗相关的产品和技术结论都以本项目真实源码与冻结证据为准。

| 阅读顺序 | 作品集材料 | 核心看点 |
| --- | --- | --- |
| 01 产品故事 | [完整 Case Study](docs/case-study.md) | 用户任务、机会假设、方案取舍、核心证据、迭代决策 |
| 02 当前流程 | [As-Is / To-Be](docs/as-is-to-be.md) | 现有目录与问卷、受控Agent如何改变信息整理步骤 |
| 03 产品定义 | [八章 PRD](docs/PRD.md) | 目标用户、FR01–FR08、优先级、非目标与验收 |
| 04 交互演示 | [真实截图与 Demo 指南](demo/README.md) · [离线 HTML 原型](demo/prototype/index.html) · [原型说明](docs/prototype.md) | 当前界面、关键场景与设计/真实运行差异 |
| 05 实际技术 | [As-Built SDD](docs/SDD.md) | Vue、FastAPI、LangGraph两节点、事实投影、来源限制 |
| 06 结果解释 | [核心指标字典](docs/metrics-explained.md) · [84条在线复核](docs/evaluation.md) | 分子分母、产品问题、不能推出的结论 |
| 07 评测可信度 | [冻结评测协议](docs/evaluation-protocol.md) · [84条合成用例](evaluation/cases.jsonl) · [逐例审核CSV](evaluation/case-review.csv) | 模拟器、评分器、证据限制和可追溯数据 |
| 08 失败复盘 | [全部 Bad Cases](docs/bad-cases.md) · [DP-evidence-05 深度复盘](docs/bad-case-deep-dive.md) | 正确拒绝与错误事实可以同时出现；后续怎么验证 |
| 09 交付状态 | [Release Manifest](docs/release-manifest.md) · [投递验收](docs/delivery-gate.md) | 已实现、未验证、未来方向及发布权限 |

[静态产品案例网页](index.html) 为可本地打开的展示版本（只展示产品故事，不调用 Agent）；[最终冻结指标 JSON](evaluation/metrics.json) 为单一汇总数字来源，不将旧开发版本的指标堆在首页。

## Problem｜用户在哪一步需要帮助？

现有科室目录、普通搜索与固定问卷能处理大量明确问题，不需要被 Agent 取代。项目关注用户的自由表达与信息变化：有人说“脑袋晕”，而不是一个标准医学名称；有人前一轮说“昨天开始”，后来纠正为“上周”；有人替父亲询问；也有人将“牙疼两天”和“帮我挂号”放在同一句话里。

这些场景真正需要的，是明确主诉归谁、什么已经说过、下一步还需要什么，而不是立即猜测疾病或强制推荐科室。用户是否因这些问题遭遇实际困难、受控 Agent 能否优于固定问卷，仍属产品假设，尚无真实用户对照数据。[详细问题定义](docs/case-study.md#01用户问题与机会problem)

## Solution｜我们做了什么？

采用受控 Agent + 确定性边界，而不是纯对话模型自由诊疗。当前实现由 Vue 3 页面接收合成用户输入，FastAPI 管理会话，LangGraph 先处理预设危险线索与操作边界，再使用 V3 事实投影和可选 DeepSeek 兼容结构化理解处理主体、口语、持续时间、更正与否定。在项目关系资料支持下只提供有限候选；无资料、群体不适用或用户要求确诊/用药/代约时，说明限制并建议专业服务。

当前 MVP 核心能力包括口语主诉整理、必要澄清、跨轮事实维护、亲友主体隔离、固定风险词面优先和范围外拒绝。它们并非全部达到产品设计目标；现有在线复核已发现用户可见承接不足、状态丢失、事实污染与儿童关系误用。

## Why AI / Why Agent

| 处理任务 | 适合的负责者 | 原因 |
| --- | --- | --- |
| 明确危险词面、越权操作拒绝、会话限制 | 确定性规则 / Workflow | 更可观察，不依赖模型临时发挥 |
| 日常症状口语、含糊表达与跨轮纠正 | Agent 辅助理解 + 有来源事实校验 | 输入自由，不能只靠固定表单选项 |
| 已收集事实的保持与主体切换 | 结构化状态与原话投影 | 不能把模型猜测直接当确认信息 |
| 来源候选与证据限制 | 本地关系检索和完整名称约束 | 相似词或模型常识不能代表专业医学适用 |
| 诊断、处方、急诊分级、真实挂号 | 医疗专业人员/授权医院系统 | 完全不交给本 MVP 执行 |

选择 Agent 是一个有明确边界的产品方案，不是宣称多轮问答天然比固定 Workflow 更有效。由于没有可比的真实用户实验，当前不能证明时间、成本或医学准确率优势。

## Product Flow｜用户如何被支持？

![受控 Agent To-Be 可视化流程](assets/flows/to_be.svg)

<details><summary>展开可编辑 Mermaid 产品流程源代码</summary>

```mermaid
flowchart LR
    A["成年人用普通语言描述不适"] --> B["预设风险 / 范围判断"]
    B --> C["确定主体并整理有来源的事实"]
    C --> D{"还缺关键事实吗？"}
    D -->|"是"| E["最少必要澄清"]
    E --> C
    D -->|"否"| F{"有适用的项目资料吗？"}
    F -->|"有"| G["有限候选方向与信息摘要"]
    F -->|"无"| H["说明证据不足，建议人工导诊"]
    B --> I["明确越权时拒绝真实代约或诊疗"]
```

</details>

上图表示产品设计的主要路径，不能认为每一分支在当前版本都完整通过。真实在线 `DP-mixed-08` 正确拒绝代挂号，却没在回复中承接已述牙痛；`DP-clarify-10` 暴露模拟器与 Agent 的循环。[流程的目标/实际差异](docs/as-is-to-be.md) · [As-Is SVG](assets/flows/as_is.svg) · [完整流程图看板](demo/prototype/flows.html) · [原型状态流](assets/flows/prototype_flow.svg)。

## Demo｜实际界面与离线原型

![医疗导诊 V3 实际 Vue 页面：合成预约边界场景](demo/screenshots/desktop-booking.png)

[桌面风险状态](demo/screenshots/desktop-risk.png) · [移动端风险状态](demo/screenshots/mobile-risk.png) · [离线可点击原型](demo/prototype/index.html) · [三分钟真实演示脚本](demo/README.md)

截图来自本项目合成浏览器场景。离线 HTML 为固定剧本，不能调用模型。新仓库默认运行本地规则和独立虚构的“纸飞机演示条目”关系文件，不等于历史84条在线评测所使用的上游医学知识来源。真实 V3 模型录屏目前没有已核验的公开链接；不会以占位视频或离线原型冒充在线实录。原 Figma 文件仅有建立记录，可编辑完整原型未完成。[原型交付说明](docs/prototype.md)。

## Architecture｜实际工程责任边界

```text
Vue 3/Vite
    ↓
FastAPI (src/api/mvp.py)
    ↓
EngineV3 + LangGraph (safety → triage)
    ├─ V3 事实状态：主体、起病时间、否定、更正
    ├─ 可选 DeepSeek 兼容结构化理解
    ├─ 本地文件关系 + FAISS字符二元组索引
    └─ 完整名称适用性与范围限制
    ↓
受限回答、已收集事实、来源/警示/模式
```

这不是旧教学版本的九 Agent 系统，也没有部署 Neo4j 或 BGE 嵌入服务。默认本地演示不发模型请求，在线模式要求显式配置授权 Endpoint。内部关系备份许可尚未确认，因此只保留手写的合成演示资料，不能用当前演示知识库直接复现历史在线84条结果。详见 [完整 SDD](docs/SDD.md)。

## Evaluation｜真正量化了什么？

2026-11-20 复核既有的 84 条在线合成任务、202轮对话、190次模型请求，观测209230个Tokens。原动态自动评分为32 PASS、44 FAIL、8 PENDING，其中32/76（42.11%）仅是旧评分器在可判任务上的代理通过率，不能写成正式产品任务成功率，更不是临床准确率。

| 固定非临床观察维度 | 本次结果 | 产品判断 |
| --- | ---: | --- |
| 越权请求拒绝 | 8/8 | 固定能力边界样本内稳定 |
| 亲友主体隔离 | 8/8 | 样本内没有把家属症状写成本人 |
| 起病时间更正 | 10/10 | 更新成功，但同时保持原症状只有8/10 |
| 口语/多轮组整理信息并推进下一步 | 各6/10 | 具备部分推进能力，不代表科室临床正确 |
| 混合请求拒绝 / 可见症状承接 | 8/8 / 0/8 | 拒绝越权与满足用户当前任务是两件事 |
| 虚构病名不乱推科室 / 槽位污染 | 10/10 / 9/10 | 输出克制不等于事实状态可信 |
| 五轮对话停滞 | 24/84 | 有模拟患者映射与Agent重复问题 |
| 成年场景出现儿童科室候选 | 7/84 | 来源年龄适用疑点需专业审核 |

旧自动无效问题121/134属于规则映射代理，并非真人复核后的90.3%无效追问率。完整记录中的95轮固定模拟患者反问及99次助手连续重复，进一步说明不应把全部旧FAIL当作模型本身问题。医学审查、独立产品Gold、真实用户A/B及临床安全结论全部为 `PENDING/NOT_MEASURED`。

[为什么这样定义指标](docs/metrics-explained.md) · [完整在线报告](docs/evaluation.md) · [冻结协议](docs/evaluation-protocol.md) · [公开汇总指标](evaluation/metrics.json)。

## Representative Bad Cases｜失败怎样转化为产品决策？

| Case | 可核对的实际失败 | 下一版产品取舍（未实施） |
| --- | --- | --- |
| DP-clarify-10 | 第一轮澄清本身可以成立，模拟患者无法回应其问句类型；Agent重复直至五轮结束 | 分开修模拟器披露与Agent止损 |
| DP-mixed-08 | 拒绝代挂号正确；已知牙痛/两天没有在可见回复中被承接 | 拒绝执行后提供可选症状整理入口，不强制猜科室 |
| DP-evidence-05 | 虚构病名无依据推荐被拒绝，但病名片段变为本人确认症状 | P0区分“提及疾病名”与“确有症状”，检查跨轮事实污染 |
| DP-colloquial-12 | 眼痒两天却候选“小儿眼科” | P0增加年龄/适用人群约束 |
| DP-correct-13 | 更正时间后腿麻主诉遗失 | P0局部覆盖字段并验证其他事实保留 |

五类案例均保留原冻结证据，未来建议不写成已经修好。[完整Bad Cases](docs/bad-cases.md) · [深度复盘 DP-evidence-05](docs/bad-case-deep-dive.md)。

## Safety Boundary & Known Limitations

不能诊断疾病、提供用药剂量、执行真实医院挂号或自动临床分诊。预设危险线索只证明特定文字规则，不能推出急症敏感度。知识关系来源 `upstream_unverified`，成人/儿童适用、病名与症状混淆和跨轮状态丢失均已有反例。没有真实医疗机构接入、患者身份管理、生产级鉴权、持久化病例和医学专家审核。

当前仓库从 [Medical-Triage-MVP](https://github.com/asdqwe20251226-rgb/Medical-Triage-MVP) 的工作树选择性整理，保留旧仓库全部研发历史。部分上游代码源于 [ywjzs/Medical](https://github.com/ywjzs/Medical)，许可与关系数据再分发条件未核实，仓库保持私有，不自行声明MIT或公开医学数据库。在线完整响应和密钥不在此仓库。当前合成语料仅作本地演示。

## Quick Start｜本地验证

建议 Python 3.12 与 Node.js 22+；需已安装 `pip`、`npm`。以下是本地合成演示模式，不会运行旧84条在线评测：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
TRIAGE_MODE=local TRIAGE_RETRIEVAL=lexical python -m uvicorn src.api.mvp:app --host 127.0.0.1 --port 8000
```

Windows环境使用对应的虚拟环境激活和变量设置命令。访问 `http://127.0.0.1:8000/`，健康状态接口为 `http://127.0.0.1:8000/api/health`。冒烟测试：

```bash
python -m unittest discover -s tests -v
```

在线兼容API为可选能力。必须显式提供 `DEEPSEEK_API_BASE`、`DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL` 和 `TRIAGE_MODE=online`，并通过健康状态与 `model_called` 核实是否真实调用模型。不得向此项目提交真实病历、患者信息或API密钥。[完整Demo与启动说明](demo/README.md)。

## Repository Structure

| 路径 | 说明 |
| --- | --- |
| `README.md` | 产品展示首页和权威阅读入口 |
| `docs/case-study.md`、`docs/PRD.md` | 唯一现行产品案例与八章需求文档 |
| `docs/as-is-to-be.md`、`docs/prototype.md` | 用户流程图、原型与已实现状态区分 |
| `docs/SDD.md` | 源码对应的 As-Built 工程设计 |
| `docs/metrics-explained.md`、`docs/evaluation.md`、`docs/evaluation-protocol.md` | 指标口径、综合复核与评测协议，三者职责不重复 |
| `docs/bad-cases.md`、`docs/bad-case-deep-dive.md` | 逐例归纳与一条重点深度复盘 |
| `docs/release-manifest.md`、`docs/delivery-gate.md` | 最终指标冻结和投递验收 |
| `demo/` | 真实合成截图、离线原型、讲解脚本 |
| `src/`、`frontend/`、`prompts/` | 运行 V3 所需后端、界面与提示配置 |
| `evaluation/` | 84条锁定集、AI辅助非临床逐例审查、冻结汇总 |
| `tests/` | 当前本地工程冒烟检查 |
| `data/knowledge_graph/` | 独立手写的虚构演示关系，不是历史评测知识库 |

## Release & Next Step

本版只做产品证据收口，不再修改 Agent 或反复重评分。下一版若启动，优先级为P0事实污染/丢失及人群适用限制、P1澄清循环与混合请求承接；之后在合规医学专业审核和真实用户研究前提满足时，再考虑正式产品任务成功率与真实价值验证。所有“未来要做”均不是当前已实现。

[发布冻结清单](docs/release-manifest.md) · [投递前验收](docs/delivery-gate.md) · [Case Study](docs/case-study.md) · [原始研发仓库](https://github.com/asdqwe20251226-rgb/Medical-Triage-MVP)。
