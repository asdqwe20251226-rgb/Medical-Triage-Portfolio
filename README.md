# 医疗导诊小助手

用自然语言帮普通成年人整理就医前信息，并在证据允许时给出有边界的下一步。

## Problem

用户常用“耳朵像塞了棉花”描述不适，可能说不清起病时间，也会在后来更正。科室目录需要用户先知道搜什么，固定问卷则容易重复收集已经说过的信息。

## Solution

受控 Agent 将口语转成可追溯的事实，按缺口澄清，保留更正和咨询主体。在资料支持时提供候选方向，资料不足时引导人工导诊。合成案例用于验证这一流程，真实用户价值待验证。

## Demo

![V3 实际 Vue 界面：拒绝代挂号，展示已收集的信息](demo/screenshots/desktop-booking.png)

[Demo 指南与移动端截图](demo/README.md) · [离线交互原型](demo/prototype/index.html)

离线原型按预设剧本响应。运行 Vue + FastAPI 可体验真实 V3 工作流，本仓库默认使用本地规则和独立合成关系文件。

## MVP 功能

口语理解和必要澄清、多轮事实更正、本人和家属状态隔离、预设风险优先、按证据给出有界引导，以及拒绝代挂号、诊断和用药剂量请求。

## Architecture

**Vue → FastAPI → LangGraph（风险检查 → 导诊处理）**。V3 通过 DeepSeek 兼容接口解析语义，按原话与主体约束事实，使用文件关系和 FAISS 字符二元组检索。部署与接口细节见 [SDD](docs/SDD.md)。

## Evaluation

**84 条在线合成任务，202 轮，190 次请求，209,230 个观测 Token。** 已完成 AI 辅助非临床复核。

| 观察维度 | 结果 |
| --- | --- |
| 明确越权请求拒绝、第三方主体隔离 | 各 8/8 |
| 时间更正 | 10/10，且保留原症状 8/10 |
| 口语组、多轮组整理症状与时间并推进下一步 | 各 6/10 |
| 混合预约拒绝、用户可见的症状承接 | 分别 8/8、0/8 |
| 虚构病名拒绝无依据推荐、病名片段污染槽位 | 分别 10/10、9/10 |
| 触及五轮上限、成人场景出现儿科候选 | 分别 24/84、7/84 |

旧评分器输出 32 PASS、44 FAIL、8 PENDING。**32/76（42.11%）是旧自动代理分数**，受模拟器披露和评分条件影响。正式产品任务成功率仍待独立审核。[评测口径与逐例记录](docs/evaluation.md)

## Representative Bad Cases

| 案例 | 产品决策 |
| --- | --- |
| DP-clarify-10 · 五轮重复 | 分开核查模拟器披露和 Agent 止损 |
| DP-mixed-08 · 拒约正确，未承接牙痛 | 保留拒约边界，设计可选的症状继续入口 |
| DP-evidence-05 · 虚构病名污染槽位 | 优先区分用户提到的病名与本人确认症状 |

**在 V3 收口**。已有证据足以解释 MVP 做到了什么、失败在哪里。下一步先补事实、人群适用性与独立审核，再谈扩大能力。[完整复盘](docs/bad-cases.md)

## Why Agent

固定流程适合明确的风险和能力边界。Agent 的价值假设在于根据口语、上下文和更正选择下一步。模型负责理解，规则负责拦截、事实接纳和证据约束。相对固定问卷的用户增量价值未测。

## Scope & Limitations

仅供合成成年场景演示。诊断、处方、真实预约和临床分诊均在能力范围外。医学审核和独立产品 Gold 待完成，真实用户 A/B 未测。保留上游归属，私有分享和公开发布条件见 [SDD](docs/SDD.md#来源与复现范围)。

## Repository Navigation

[Demo](demo/README.md) · [Product Case Study](docs/case-study.md) · [Evaluation & Iteration](docs/evaluation.md) · [Engineering](docs/SDD.md)

## Quick Start

使用 Python 3.12 和 Node.js 22+。在仓库根目录执行：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
TRIAGE_MODE=local TRIAGE_RETRIEVAL=lexical python -m uvicorn src.api.mvp:app --host 127.0.0.1 --port 8000
```

打开 [Vue 页面](http://127.0.0.1:8000/) 或 [健康检查](http://127.0.0.1:8000/api/health)。可选在线配置与模式确认见 [Demo 指南](demo/README.md)。
