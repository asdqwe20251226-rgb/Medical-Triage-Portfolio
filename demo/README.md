# 医疗导诊小助手｜产品演示与本地运行

实际系统采用 Vue / FastAPI；交互原型用于呈现设计方案，不调用模型。所有演示均使用合成案例。

## 1. 产品体验

| 资源 | 内容 |
| --- | --- |
| [可点击交互原型](prototype/index.html) | 口语澄清、时间更正、主体隔离、风险提示及能力边界 |
| [产品流程图](prototype/flows.html) | As-Is、To-Be、交互流程及异常分支 |
| [桌面预约咨询截图](screenshots/desktop-booking.png) | 实际界面与预约能力边界 |
| [桌面风险提示截图](screenshots/desktop-risk.png) | 实际界面的预设风险提示 |
| [移动端风险提示截图](screenshots/mobile-risk.png) | 响应式交互界面 |

## 2. 本地运行

本地规则和合成关系模式：
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
TRIAGE_MODE=local TRIAGE_RETRIEVAL=lexical python -m uvicorn src.api.mvp:app --host 127.0.0.1 --port 8000
```

如使用获授权的在线服务，需在启动环境中显式配置 `DEEPSEEK_API_BASE`、`DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL` 及 `TRIAGE_MODE=online`。项目不会自动读取 .env 文件。通过 `/api/health`、`mode` 和 `model_called` 核实真实运行状态。触发固定规则的轮次未必调用模型。

访问 http://127.0.0.1:8000/。本地知识关系为独立合成语料，与在线评测所用知识库不同；本地运行不构成历史在线结果的复现。请勿输入真实患者信息。

[交互设计](../docs/prototype.md) · [产品案例](../docs/case-study.md) · [评测报告](../docs/evaluation.md)
