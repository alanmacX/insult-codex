# Rage Report
中文 Codex 挨骂年报。解压到可写目录。需要 Python 3.9–3.13 和 venv，首次联网安装 pypinyin、zstandard 到项目自己的 .venv。macOS 双击 Start.command，Windows（含 py 启动器）双击 Start.bat；也可以在目录执行：

    python3 run.py --open

默认从 CODEX_HOME 或 ~/.codex 读取本机当年记录。Windows 命令用 py -3 替换 python3。可指定：

    python3 run.py --home "/path/to/.codex" --year 2026 --out my-report.html

输出 report.html 可离线打开，可能包含打码的消息摘录。默认不调用 LLM，无需 API Key。没有消息时会提示检查目录或年份，不会生成虚假统计。

## 如何识别
本地比较分句的拼音二元、三元组与正负例，结合对象词、指代和同音匹配。直接辱骂、骂产出和带粗口的斥责合并统计，每条消息最多计一次。

## 可选复核
让 Codex 按 SKILL.md 复核，或运行 python3 run.py --budget 20。仅导出至多 20 个疑难片段（单条最多 180 字加上一条回复末尾 100 字）到终端打印的 queue.json。只有让助手读取时才消耗其额度。不要公开 .local 目录。
创建 decisions.json，如 {"候选id":[0,5],"另一个id":null}，编号见 SKILL.md，null 表示排除。执行 python3 run.py --apply decisions.json --open。已决定项按消息摘要缓存，同一目录和年份不会重复排队。重新指定预算会刷新队列。

## 覆盖与限制
只读优先使用 thread_history_*.sqlite，按 clientId 或 turn_id + item_id 去重。递归扫描 sessions 与 archived_sessions 的 .jsonl 和 .jsonl.zst。缺失会话回退到日志；同一角色优先 event_msg，否则 response_item。不保证能恢复部分缺失或已删除的轮次。模型优先匹配上一条助手回复的 turn_context，否则用会话标签。Token 仅纳入有模型的 token_usage_record，按响应去重。AA 分数为静态参考。清缓存可删除 .local 下的 cache.json，保留 votes.json。

## SCNet 全量分析（仅显式开启）
设置 SCNET_API_KEY 或使用 macOS 钥匙串 rage-report-scnet。执行 python3 run.py --scnet-send --open 会向 api.scnet.cn 的 DeepSeek-V4.1-Flash-1017-Event 发送当年每条用户正文及候选的上一条助手回复末尾 250 字，产生费用。自动替换部分敏感字段与代码块；非完整脱敏，长于 1600 字截首尾。缓存按消息 ID 存在 .local；--scnet-results 只读缓存。默认 run.py 仍然本地计算。使用者图标参考 Beebom 的 GTA VI 图标重绘，512 px 透明 PNG 随包提供。图标权利归原作者。

## 词云
由当前助手提取，不需要指定供应商。按照 SKILL.md 执行，或先运行 python3 run.py --export-words .local/words.json，把每行 [序号,消息摘要,正文] 交给所选模型，按序号输出 {"0":[["原词","归一词"]],"1":[]}，覆盖 words.json 后运行 python3 run.py --import-words .local/words.json --open。若使用以前的 SCNet 分类，两次命令均加 --scnet-results，不需要再次调用 SCNet。程序按原文校验并计数。导出文件包含私人消息，请保留在 .local。
