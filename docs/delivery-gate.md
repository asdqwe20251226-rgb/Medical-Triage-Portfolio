# 医疗导诊｜AI产品经理作品集最终交付验收

对应 ReliableRetail 的 `portfolio_delivery_gate.md`。本清单判断“面试官是否能验证一个完整AI产品决策过程”，不能把工程可启动理解成产品价值已证明。状态截至2026-11-20。

## 当前已经具备

- [x] 用户问题与范围：面向普通成年人的口语不适和就医前信息整理，排除确诊、处方和真实挂号
- [x] 唯一当前 [Case Study](case-study.md)：问题、机会假设、As-Is/To-Be、方案取舍、证据、迭代决策
- [x] 唯一现行 [八章PRD](PRD.md)：FR、用户故事、非目标、验收、来源和评测限制
- [x] [As-Is / To-Be](as-is-to-be.md)：Mermaid 用户任务与风险分支
- [x] [As-Built SDD](SDD.md)：真实Vue/FastAPI/EngineV3与文件关系的责任边界
- [x] [静态产品案例网页](../index.html)（不调用 Agent）、[原型说明](prototype.md)、实际桌面/移动端截图及离线HTML原型
- [x] 完整在线答复支持的 [84条评测](evaluation.md)、[指标解释](metrics-explained.md)、[评测协议](evaluation-protocol.md)
- [x] [逐例84条脱敏CSV](../evaluation/case-review.csv) 与 [冻结指标JSON](../evaluation/metrics.json)
- [x] [代表性 Bad Cases](bad-cases.md) 和一个 [深度复盘](bad-case-deep-dive.md)
- [x] [发布冻结清单](release-manifest.md) 和现行 `README.md`
- [x] 全部历史研发分支仍保留在原 `Medical-Triage-MVP`，当前作品集不继承原历史

## 投递前需由项目所有者完成

- [ ] 核验真实V3功能录屏是否存在且已脱敏，公开一个可直接观看、可访问的链接；没有时README只展示真实截图与可运行说明
- [ ] 打开无痕窗口，实际验证作品集GitHub、静态网页（若发布）、原型、截图、Figma（若使用）及视频链接权限
- [ ] 在目标本地环境执行 `python -m unittest discover -s tests -v`、前端构建与 `/api/health` 冒烟检查，并保留输出；不得补造测试通过记录
- [ ] 决定仓库是否公开。当前上游源码和医学关系来源的再分发授权未全面确认，优先保留Private并给面试官受控访问，不在无授权时公开
- [ ] 准备30秒产品定位、2分钟Why Agent与替代方案、3分钟指标/Bad Case说明
- [ ] 对外展示时核对“当前合成演示数据”和“历史在线84条评测来源”的区别

## 可选但不作为这次交付阻塞

- [ ] 若后续确实需要可编辑设计稿，另行完成Figma交互连线。当前记录仅确认旧Figma空文件，不写成已完成
- [ ] 若计划真实试点，先取得合规数据与医学专业监督，再做独立双人产品Gold、真实用户观察和固定问卷对照
- [ ] 若要求 PDF，可从 Case Study导出，不必为了仓库整洁额外生产多套版本

## 发布通过标准

一个没有参与开发的面试官应在一分钟内，从README理解：用户的哪个非临床任务需要改进、为什么选择受控Agent、当前只支持到哪一步、最重要的在线观察是什么及它不证明什么。五分钟内可以打开真实截图/原型、完整PRD/SDD、评测协议、指标字典、一个真实Bad Case和未来决策。

必须看不到多个相互冲突的现行 PRD、SDD、性能数字；旧32/76不应被美化成正式医学成功率，新的能力建议不能冒充已修复。在线录像不可被静态HTML替代。当前 `main` 应为唯一展示入口。

## 仍未验证

真实用户市场需求、相对传统Workflow的任务效率增量、临床医学准确性、专业急诊风险敏感度、真实医院接入与ROI等均未完成。保持 `NOT_MEASURED/PENDING` 是负责的产品交付结论，不是缺少努力。

[返回 Case Study](case-study.md) · [Demo 指南](../demo/README.md) · [发布清单](release-manifest.md)。
