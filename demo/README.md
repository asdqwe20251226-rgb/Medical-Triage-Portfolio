# Demo

| 入口 | 展示内容 |
| --- | --- |
| [桌面预约边界](screenshots/desktop-booking.png)、[桌面风险状态](screenshots/desktop-risk.png)、[移动端](screenshots/mobile-risk.png) | 实际 Vue 浏览器截图。预约边界使用本仓库合成语料，风险截图来自原项目 V3 本地验收 |
| [离线原型](prototype/index.html) | 预设对话演示，涵盖澄清、事实更正与预设警示 |
| [Vue + FastAPI](../README.md#quick-start) | V3 实际工作流，默认用本地规则和合成关系文件 |

下载仓库后在浏览器打开 `demo/prototype/index.html`。GitHub 文件页显示 HTML 源码。原型尚无公共部署，原仓库的 5 秒录屏属于早期验收，V3 录屏入口待补。

运行 Vue 后可以输入合成场景「我鼻塞四天了，你也帮我预约某医院的号吧」，观察实际拒约回复和已整理的事实。另开会话，尝试「昨天开始耳朵闷闷的」再更正为「我记错了，是上周开始的」，查看状态如何变化。合成关系文件仅用于功能演示，候选科室可能与历史截图或在线轨迹不同。

如需在线体验，从 [.env.example](../.env.example) 参考变量名，在启动终端显式设置已授权的 `DEEPSEEK_API_BASE`、`DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL` 和 `TRIAGE_MODE=online`，再运行启动命令，去掉其中的 `TRIAGE_MODE=local`。API 不自动读取 `.env`。用 `/api/health` 的 `mode` 和 `model_status.successful` 确认探测成功。个别轮次可能由规则直接回应，应结合 `model_called` 与 `effective_mode` 阅读。

本地和在线演示都仅使用合成输入。
