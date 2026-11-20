# 医疗导诊小助手｜系统设计文档 SDD（As-Built）

本文件是作品集当前唯一 SDD。依据新仓库中可检查的真实 V3 源码整理，不再沿用旧教学项目的九 Agent 或 Neo4j 规划描述。系统用于合成成年场景的就医前信息整理，不是可用于临床的线上医疗服务。

## 1. 设计目标、约束与选型

系统需要在有限技术成本内展示自然语言症状输入、必要澄清、跨轮事实更新、不同主体隔离、来源约束和不支持事项拒绝。优先让预设规则与结构化状态约束担任边界，避免将所有医疗风险交给自由生成。

| 备选方案 | 选择原因与取舍 |
| --- | --- |
| 九 Agent 路由与复杂工具链 | 原教学项目曾设计此方案；当前 MVP 不需要增加不透明的模型调用，未迁移 |
| 纯 LLM 问答 | 易于直接生成内容，但难对事实来源、否定、主体和范围作稳定约束，不采用 |
| 固定 Workflow | 适合风险规则、操作边界、明确输入条件，作为确定性骨架 |
| 受控两节点 LangGraph + 可选语义模型 | 保留口语理解和跨轮弹性，同时将规则、来源、事实约束保持为可检查组件，当前采用 |
| 本地词面关系索引 | 避免依赖未部署的图数据库与嵌入模型，但召回和适用性仍有限 |

## 2. 实际系统链路

```text
Vue 3 + Vite
  frontend/src/views/ChatView.vue
  frontend/src/api/index.js
        │  /api/consult / /api/consult/stream
        ▼
FastAPI  src/api/mvp.py
  请求校验 + 内存会话/锁 + 公开字段白名单
        │
        ▼
EngineV3  src/triage/v3.py  (extends v2.py → engine.py)
        │
        ├─ LangGraph: safety → triage
        │     ├─ 预设风险与否定处理
        │     └─ 本人/家属与范围外请求路由
        │
        ├─ facts_v3.py: 主体、起病时间、否定、更正投影
        ├─ llm_config.py: 显式配置的DeepSeek兼容请求
        ├─ prompts/v2/understanding.txt: 结构化语义要求
        ├─ retrieval.py: 文件关系 + 字符二元组FAISS索引
        └─ applicability.py: 完整名称约束
        │
        ▼
受限答复：answer/outcome/slots/sources/warnings/mode 等
```

该图是项目源码中的实际组件依赖。原始九 Agent 网络、Neo4j 知识图谱部署、BGE 下载和训练均不在新仓库执行链路。

## 3. 模块职责与接口契约

| 模块 | 输入 | 主要操作与输出 | 边界 |
| --- | --- | --- | --- |
| Vue | 用户合成文字、会话 ID、当前产品模式 | 展示问答、提醒、来源与已收集信息 | 不执行医学判断 |
| FastAPI `src.api.mvp:app` | `query`、`session_id` 与兼容版本参数 | 维护进程内历史、会话锁、公开字段白名单 | 无生产权限认证/持久化 |
| EngineV3 | 当前输入及会话历史 | 规则优先、主体与风险处理、可选模型理解、检索与答复 | 不提供临床诊断 |
| `facts_v3.py` | 用户原话历史 | 事实、主体、纠正、否定与上下文投影 | 有已知跨轮症状丢失 |
| `llm_config.py` | 授权 endpoint、model、key | 配置验证、非流式兼容接口、Usage、错误码 | 不保证兼容网关底层模型身份 |
| `retrieval.py` | 关系文件、症状或完整名称 | 词面哈希特征 FAISS 索引、候选关系 | 相似度不是医学有效性 |
| `applicability.py` | 疾病名称与候选来源 | 完整名称约束，缺失则拒绝相关方向 | 非专业疾病识别器 |

## 4. 业务状态与错误流转

### 4.1 输入与内存会话

`POST /api/consult` 在 FastAPI 中校验用户问题，按 `session_id` 组织消息历史，并有并发锁。单会话最多20轮、进程内最多200个会话，内存数据在服务重启后丢失；不能称作具备持久化病例库。会话接口还包括 `GET /api/conversations`、`GET /api/conversations/{sid}` 和 `DELETE /api/conversations/{sid}`。

### 4.2 风险、主体和操作边界

LangGraph 的 safety 节点先检查预设危险表达，V3 处理部分明确否定表述。明确风险线索可优先引导用户联系专业紧急服务，但这里测试的是词面规则，不具备临床敏感度或风险分级的证据。对父亲/母亲等其他对象，系统不会把其症状当作本人已确认主诉。真实挂号、确诊和用药剂量属于硬边界，不可能由语言模型直接执行。

### 4.3 事实投影和模型辅助

V3 使用用户历史投影生效的主体、起病时间、否定与更正。可选语义理解只能在代码允许的约束内被接纳。患者说“昨天开始，改为上周”时应只覆盖起病时间；尚未撤销的耳闷或腿麻仍需保留。在线84条中时间更正动作10/10，而只有8/10保持原症状，因此不能把这个设计目标陈述为全面实现。

### 4.4 检索与知识来源

本地关系索引从 `data/knowledge_graph/relations.json.bak-20260807-cloud` 读取数据，使用 `faiss-cpu` 和字符二元组哈希向量，配合完整名称约束与词面锚点。此路径在新仓库保存的是独立合成“纸飞机演示条目/模拟服务台”，并不包含历史84条在线评测使用的上游关系库。以此演示可验证接口可启动，不能据此复现历史84条的科室表现或医学适用性。

旧在线记录出现成年用户被推荐“儿科/小儿眼科”、失眠参考“产后抑郁”关系等问题，说明资料存在人群和条件适配缺口。本版只记录，不修改数据或继续迭代。

## 5. 请求响应、公开字段与模式

| 接口 | 目标 | 重要约束 |
| --- | --- | --- |
| `GET /api/health` | 返回模式、检索与模型探测状态 | 以真实返回 mode 为准 |
| `POST /api/consult` | 处理一个合成用户轮次 | 输入需非空，会话数量受限 |
| `POST /api/consult/stream` | SSE 返回完整answer与done事件 | 不是逐Token流式生成 |
| `GET /api/conversations` | 列出进程内会话摘要 | 无长期持久化 |
| `GET /api/conversations/{sid}` | 查询历史公开字段 | 无生产患者认证 |
| `DELETE /api/conversations/{sid}` | 重置内存会话 | 仅当前进程有效 |

公开响应允许 `answer`、`intent`、`outcome`、`collected_slots`、`follow_up_fields`、`departments`、`sources`、`warnings`、`mode`、`model_called`、`effective_mode` 等有限字段；来源只包含允许公开的引用摘要，不直接返回原始模型 Trace。请求为空返回422，会话容量达到上限返回429，超过轮次返回409。不能把处理失败包装成完成诊断。

## 6. 模型接入、降级与安全

默认演示为 `TRIAGE_MODE=local`、`TRIAGE_RETRIEVAL=lexical`。可选在线运行需显式设置 `TRIAGE_MODE=online`、`DEEPSEEK_API_BASE`、`DEEPSEEK_API_KEY` 和 `DEEPSEEK_MODEL`，没有任何推荐的隐含第三方网关。启动服务后检查 `/api/health` 以及每轮 `mode`、`model_called`、`effective_mode`，不能将本地规则答复当作在线LLM。模型请求可能部分由固定规则直接短路，故非所有在线运行轮次都调用模型。

结构化响应错误、HTTP异常及无凭证时应按代码现有错误状态处理。仅据接口返回正确字段不代表医疗内容正确；已知疾病名污染槽位和科室年龄错配仍列为产品安全与可信度风险。

## 7. 运行与复现

本地（仅合成语料，不调用模型）：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
TRIAGE_MODE=local TRIAGE_RETRIEVAL=lexical python -m uvicorn src.api.mvp:app --host 127.0.0.1 --port 8000
```

基础冒烟：

```bash
python -m unittest discover -s tests -v
```

这些是已提供的命令，不代表本次文档整理重新执行过端到端在线评测。实际执行条件与结果须以操作者本地日志为准。浏览器访问 `http://127.0.0.1:8000/`，检查 `/api/health`。

## 8. 来源、发布与未来技术改进

项目采用原 [ywjzs/Medical](https://github.com/ywjzs/Medical) 的部分源码/知识关系设计，原上游关系内容及代码的再分发许可需确认。新作品集目前为私有仓库，不含真实医学关系备份；不得凭空声明全仓 MIT 或可公开发布。未上传真实患者数据、密钥、后台完整模型响应或未经处理的运行 Trace。

将 P0 事实污染、跨轮丢失及年龄适用性问题，P1 澄清回路、模拟器与混合任务承接列为后续方向，均未实施。医学专业审查、独立产品 Gold 和生产权限/隐私合规测试依然未完成。

[Case Study](case-study.md) · [PRD](PRD.md) · [在线评测](evaluation.md) · [评测协议](evaluation-protocol.md) · [演示](../demo/README.md)。
