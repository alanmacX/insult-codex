# Codex 挨骂年鉴

这是给 Codex 的 Skill 和离线报告模板。把整个目录放在 ~/.codex/skills/insult-codex 下，开启新对话：

> 用 $insult-codex 复盘今年我骂 Codex 的记录。重点看哪些模型最不听指令，哪些话是我说重了。

主助手主持复盘，默认由 GPT-6.1 Terra 逐批审阅。可以要求看争议样本、改口径、重新归类。用户不需要执行脚本或配置第三方 API。历史审阅使用当前助手的模型额度。系统无 Terra 时由主助手复核。

报告可离线打开，点「导出长图」下载 PNG。图片保留词云打码状态，展开所有排名。分享前检查对话摘录。

- SKILL.md：交互与审阅流程
- references/review.md：判定和交接协议
- assets/：HTML、交互、图标和 MIT 许可的 html2canvas 1.4.1
- scripts/：只读整理本机日志、校验复核记录及渲染。不会自动判定辱骂。需要 Python 3.9+、zstandard。

使用者图标参考 [GTA VI 图标](https://beebom.com/gta-6-criminal-profile-explained/)重绘。模型分数为静态快照。
