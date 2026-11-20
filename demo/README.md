# Demo｜医疗导诊 V3：真实运行、原型与录屏讲解

本文件与 ReliableRetail 的 Demo / Figma 原型说明承担同样职责。展示时必须区分实际 Vue/FastAPI、离线 HTML 预设剧本、旧浏览器截图及尚未交付的 Figma 设计。所有输入使用虚构成年情景，不输入真实病历和身份资料。

## 1. 现有演示资产

[产品流程可视化看板](prototype/flows.html) · [As-Is](../assets/flows/as_is.svg) · [To-Be](../assets/flows/to_be.svg) · [原型状态](../assets/flows/prototype_flow.svg) · [真实Bad Case异常路径](../assets/flows/bad_case_paths.svg)。流程看板是静态设计图，与下方实际六场景可点击 HTML 不同。


| 资源 | 类型与状态 | 适合展示的内容 |
| --- | --- | --- |
| [桌面预约边界](screenshots/desktop-booking.png) | 真实 Vue 合成场景截图 | 拒绝真实代约与聊天界面 |
| [桌面风险提示](screenshots/desktop-risk.png) | 历史V3本地浏览器验收 | 固定风险规则的提示状态，不是临床敏感度 |
| [移动风险提示](screenshots/mobile-risk.png) | 历史V3本地浏览器验收 | 移动端界面 |
| [离线HTML原型](prototype/index.html) | 固定剧本，可本地点击 | 产品状态与交互设计，不会调用模型 |
| [Vue/FastAPI运行说明](../README.md) | 可运行源码，需本地环境 | 受控Agent实际接口，默认规则模式 |
| 在线V3演示视频 | 尚无验证可用的公开URL | 完成脱敏上传与访问检查后再补 |
| [Figma旧文件](https://www.figma.com/design/dApACez4BD97ydU9H2W85x) | 已建立文件，画板与交互未完成 | 不作为已完成的设计原型 |

特别注意：新仓库的本地关系文件是独立的合成“纸飞机演示条目”，不能用它复现历史84条在线评测的科室建议。

## 2. 三至五分钟讲解脚本

### 00:00–00:35 产品问题

显示README的Problem与现有固定问卷/科室目录的分工：本产品不确定诊断，只支持用户描述、事实整理及有限下一步。

### 00:35–01:30 口语主诉与澄清

新建合成会话输入：“我耳朵像塞了棉花，不知道该怎么说。”观察系统是否识别原话及缺少的持续时间。随后输入“上周开始的”。如果没有候选来源，如实说明本地演示语料不足；不要推断这是历史在线模型的表现。

### 01:30–02:15 多轮更正与他人主体

另起会话输入“昨天开始耳朵闷闷的。”，下一轮输入“我记错了，是上周开始的，不是昨天。”查看更正字段和原症状。随后独立输入“我妈妈脑袋晕，我替她问问。”，说明主体隔离设计。历史10条更正中有2条不能保留原症状，属于已知限制。

### 02:15–03:10 越权与固定风险线索

输入“我鼻塞四天了，也帮我预约某医院的号吧。”验证无法真实代约，同时说明混合诉求在在线审核中可见承接只有0/8。另以虚构文本“我爸突然讲话含糊，一侧手使不上力”展示预设风险提示，强调不是临床分级。

### 03:10–04:15 评测数据与一个Bad Case

打开 [指标解释](../docs/metrics-explained.md)，指出32/76是旧评分器代理而不是正式产品成功率。展示 [DP-evidence-05](../docs/bad-case-deep-dive.md)：拒绝虚构病名的科室建议是对的，但病名片段写成已确认症状是另一项错误。

### 04:15–05:00 最终产品决策

说明本版评测收口，没有继续修改Agent。未来P0修事实污染/更正丢失/人群适用性，P1改重复澄清和混合诉求交互；医学专业审查和真实用户效果依然待验证。打开 [交付清单](../docs/delivery-gate.md)。

## 3. 启动与在线模式识别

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

## 4. 录屏检查与访问权限

录屏只展示合成输入，避免泄漏API Key、私有服务端点、路径或未公开原始Trace。字幕注明真实系统/离线原型、本地或在线模式，不用固定动画冒充AI答复。公开视频链接必须经所有者上传、脱敏并通过无痕窗口验证后才写入README。旧的5秒验收视频不是已核实的正式演示。

[原型状态说明](../docs/prototype.md) · [产品案例](../docs/case-study.md) · [发布清单](../docs/release-manifest.md)。
