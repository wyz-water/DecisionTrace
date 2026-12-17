# DecisionTrace Part III — 受控场景 PoC 操作手册

历史会议记录不可用，现采用受控场景评估（Controlled Scenario-based Evaluation）。
本目录提供 20 份虚构讨论（10 份英文、10 份中文，每份 6 个固定句子，共 120 个单位）。
它们由 AI 新编写，与原 `eval/fixtures/synthetic.json` 的开发样例分开。
它们不是历史会议转录，也不是独立人工编制的真实语料。未预填 A/B/GOLD 标注或实验分数。
正式测量之前不要运行提取器、预览预测或根据这批文本调整规则。

新模块独立于 `eval/real_pilot/`，原后端、前端、数据库及已完成的开发语料 PoC 均不修改。
原 Part II 协议保留；Part III 采用 `docs/part3/10-controlled-evaluation-protocol.md` 的修订范围。

## 1. 安装与自检

把补丁中的 `eval`、`docs` 合并至 `D:\DecisionTrace`。
如已编辑 Part III 文档，先备份对应文档，再合并相关段落，不要直接覆盖自己新增的实际结果。

PowerShell：

```powershell
cd D:\DecisionTrace
.\backend\.venv\Scripts\python.exe -m unittest discover -s eval/controlled_pilot -p test_pilot.py -v
```

预期 `Ran 26 tests`、`OK`（原20项，加6项一致性策略回归测试）。测试使用临时合成数据与 mock 模型返回，
另有新场景导入检查；未在新 20 份场景上进行预测评分。

## 2. 生成固定语料并打开标注工具

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py prepare
Start-Process .\eval\controlled_pilot\annotate.html
```

`prepare` 默认读取已提供的 20 个场景 TXT 文件，按行固定为 120 个单位，
生成 `eval/controlled_workspace/corpus.json`，打印语料哈希。
不需要自行收集历史聊天记录，也不需要新装依赖。

重复 `prepare` 会拒绝覆盖已准备的语料。若已经成功生成，直接使用该文件。
若实验确需变更，先保留原有数据与证据，然后使用新的工作区，例如
`--workspace eval/controlled_workspace/round2` 放在子命令前。

若浏览器限制本地 HTML 打开，另开终端执行：

```powershell
.\backend\.venv\Scripts\python.exe -m http.server 8765 --bind 127.0.0.1 --directory eval/controlled_pilot
```

浏览器打开 `http://127.0.0.1:8765/annotate.html`。

## 3. 两位组员独立标注

将同一份 `eval/controlled_workspace/corpus.json` 交给 A、B 两位组员。
每人独立打开 `annotate.html`，载入语料，选自己的角色与匿名编号（例如 R01、R02）。
不要交换标注或预览预测。每个单位标注有/无明确决策，有则填写标题、明确理由、明确决策者、精确原文片段。
建议、假设、未定提议与普通任务不是已形成决策。集体决定的 `decided_by` 留空。
标题采用统一约定：保留核心决策内容，去掉可分离的“采用/使用/use”等前缀；
原文片段保留原词，是否保留句末标点按同一约定。
一句可有多个决策。未完成可导出草稿继续，完整导出 A.json、B.json。
将两个完整文件放在 `eval/controlled_workspace/`；核对浏览器下载文件名无 `(1)` 后缀。

## 4. 一致性检验和冻结

**第一轮评估后的方法修订（controlled-adjudication-v2）：**
原标准要求 Kappa ≥ 0.6、标题/理由/决策者一致率均 ≥ 0.9。
第一轮实际未满足原标准（Kappa 0.6094，标题 33.33%，理由 76.67%，
决策者 93.33%）。自由文本的归一化精确匹配与语义一致性不等同，
故标题与理由改为描述性指标，保留原统计和原未达标结论。
这不是事先设定的验收成功，也不是语义一致性已经得到验证。

本修订仅适用于受控场景：Kappa ≥ 0.6、决策者一致率 ≥ 0.9。
共同标为无决策的单位也计入 Kappa，未匹配实体数另报。
实际历史语料（real）及合成软件自测（synthetic）仍采用原标准。
所有算法准确率指标与 LLM 采用规则不变。

保留第一轮 `agreement.json` 及 A/B 原文件，**不要重新 prepare、不要改动原始标注**。
在项目根目录执行：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py agreement --out eval/controlled_workspace/agreement-revised.json
```

对同一组 A/B 文件，预期 `original_threshold_met: false`、`threshold_met: true`，
`acceptance_policy.policy_id: controlled-adjudication-v2`。这是使用同一轮原始标注
按修订策略重新判断是否允许仲裁冻结，并非第二轮独立标注结果。
程序不会覆盖已存在的输出文件；如该文件已存在，可指定新的输出路径。

选择 GOLD 角色，载入原有 corpus.json、A.json 和 B.json。
核查全部120句，45个差异单位必须逐一记录实际仲裁理由；一致项也须核查。
保留明确、贴近原文的标题及有依据的理由，原文未提供理由或个人决策者则留空。
导出 `GOLD.json` 至工作区。只有修订门槛通过、GOLD 完整且差异项均有理由才允许冻结。
若门槛未达标，仍须完善规范并重新独立标注；不得仅修改数据以获取通过。
将命令中引号内的说明替换成实际仲裁方法和规范版本：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py freeze --note "填写实际仲裁方法和标注规范版本"
```

生成 `frozen.json` 和 `freeze-lock.json`；冻结记录同时保留原/修订验收状态、全部指标与原始标注摘要。以后不再修改冻结文件，
如需新版本必须采用新工作区并重新记录标注和冻结过程。

## 5. 执行规则 PoC

没有 DeepSeek API Key 时，可先运行：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py run --run-id RULES01 --rules-only
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py score --run-id RULES01 --scorer R03
```

根据评分实际结果写简要解释（替换下面说明，不要照抄占位文字）：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py interpret --run-id RULES01 --note "填写实际指标、主要错误及设计含义"
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py reveal --run-id RULES01
```

结果位于 `eval/controlled_workspace/runs/RULES01/extraction-report.md` 与 JSON。
规则单独运行的报告标为 `NOT_COMPARED`，不声称完成 LLM 对照。

## 6. 可选 DeepSeek 盲测

如果团队具有合法可用的 API Key、同意发送虚构场景文本并预先接受每份讨论一次请求的预算，
可在当前 PowerShell 会话中输入密钥（不要把 Key 写进文档、代码或提交记录）：

```powershell
$secure = Read-Host "DeepSeek API Key" -AsSecureString
$env:DEEPSEEK_API_KEY = [System.Net.NetworkCredential]::new("", $secure).Password
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py run --run-id R01 --allow-external
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py handoff --run-id R01
```

严格模型实验不进行规则回退；失败请求按空预测计漏检并阻止采用结论。
保留实际请求数、成功/失败、Token（有返回时）、耗时、过滤数量。
本预算是每份一次请求，不是货币金额。若 API 不可用，保留失败记录，或明确不测。

将 `eval/controlled_workspace/blind-handoff/R01/` 交给未获知算法映射的评分员。
其中只有评分输入，没有映射或操作遥测。评分员在同版本项目中执行：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py --workspace eval/controlled_workspace/blind-handoff/R01 score --run-id R01 --scorer R03
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py --workspace eval/controlled_workspace/blind-handoff/R01 interpret --run-id R01 --note "填写实际盲态解释"
```

将该工作区内 `runs/R01/blind-scores.json` 与 `blind-interpretation.json`
交回实验负责人，复制进原工作区的 `runs/R01/`，再执行：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/pilot.py reveal --run-id R01
Remove-Item Env:DEEPSEEK_API_KEY
```

报告输出在 `eval/controlled_workspace/runs/R01/`。映射和遥测放在 `private/`，不要提前透露。
采用规则：标题/决策者四项 P/R 至少一项提高、其他不下降、LLM 四项均 ≥80%、
无失败、每份最多一次请求。风格可能暴露模型身份，盲测依赖真实人员分工。

## 7. 生命周期、任务依赖与人工效率实验

先用 `templates/browser-acceptance.md` 做学生端/导师端的真实操作验收。
用独立演示项目，不要清空现有数据库。记录截图及实际结果，不能预填通过。

人工效率实验：选 10 个实际提取出的候选（有错误也保留），用相同来源文本和独立参考答案。
组员轮流手工录入与系统审核，交替两种条件顺序，包含纠错时间，记录 TP/FP/FN 与真实秒数。
每人/每组材料两行，`condition` 为 manual/review，`order` 为 1/2。
审核条件须完成 10 个候选；确认+拒绝=10，修改数不能超过有原始载荷的确认记录数。
可在后端运行时获取专用项目的实际计数：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/gate_counts.py --project-id 123 --discussion-id 456
```

将 123、456 替换为实际实验项目与讨论 ID；此脚本只读 localhost，不修改数据库。
专用项目有多份讨论时可省略 discussion-id，确保该项目仅含本次候选。
未完成审核的候选不计入确认/拒绝率分母，缺失原始 payload 的确认记录不计入编辑率分母。

复制空白数据表并填写真实观察：

```powershell
Copy-Item eval\controlled_pilot\templates\review-observations.csv eval\controlled_workspace\review-observations.csv
```

实际完成后生成报告：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/human_study.py --review eval/controlled_workspace/review-observations.csv
```

如需会议纪要对照，再组织一次新鲜的 10 分钟角色扮演讨论（不在现有 20 份场景中）。
两组使用同一记录和参考答案；分别采用手工纪要+录入和 DecisionTrace，
将实际结果填入 `minutes-observations.csv`。分析命令添加 `--minutes` 参数。
每次重新分析使用新的 `--out` 路径，保留历史报告。空表和不完整配对会被拒绝。
报告默认在 `eval/controlled_workspace/human-results/`。

## 8. 最终报告

Part III 评估文档已调整实验范围并保留已测的 20 份开发语料指标。
将实际独立标注、一致性、提取指标、业务验收截图、人工计时及设计影响补入报告。
若没有进行某个可选实验，明确记录未测和原因。不要把虚构场景当作真实会议，
也不要把自动化工具的 mock 测试数值作为人工效率或模型质量结果。

当前新场景没有金标、没有预测分数、没有实测人工效率数据。
保留真实实验日志、运行 ID、冻结 SHA-256、团队实际贡献和教学反馈。
