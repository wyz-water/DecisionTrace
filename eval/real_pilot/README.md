# DecisionTrace 第三阶段：真实语料 PoC 操作手册

本模块遵循原 `docs/design/evaluation-protocol.md` 的实验设计，并补充 Part III
评估所需的可执行工作流。它是增量实验工具，**不会修改已有后端、前端、数据库、56 项测试或合成语料实验结果**。
真实语料、标注员的独立判断、DeepSeek 实测、人工审核计时仍须由团队提供；软件不能替团队证明这些实验实际发生。

## 0. 安装、运行自检

将补丁内的 `eval`、`docs` 目录合并到现有项目根目录 `D:\DecisionTrace`。补丁仅新增文件，不替换之前已验收的代码。使用原后端虚拟环境，无需安装新的 Python/npm 依赖。

在 VS Code PowerShell 中：

```powershell
cd D:\DecisionTrace
.\backend\.venv\Scripts\python.exe -m unittest discover -s eval/real_pilot -p test_pilot.py -v
```

预期 `Ran 19 tests`、`OK`。这些测试使用临时合成数据及 mock 模型返回，不是正式 PoC 数据。

## 1. 收集并导入真实讨论记录

准备原课程设计规定的 **20 份实际讨论，每份 5–15 句，中英文混合语料**。
应包含已明确作出的决策，也保留建议、假设、否定、任务、未决讨论等非决策语句。
不要为了适应规则引擎而改写原文，避免选择性地删掉难识别的样本。
获取必要的许可，匿名化姓名、账号、密钥、私人信息及其他敏感内容；匿名化后保留决策者的稳定代号。
若原始语料不满足原方案的规模或语言分布，应在组内和老师确认方案变更，**不要编造补足**。

创建输入目录和来源记录：

```powershell
New-Item -ItemType Directory -Force eval\pilot_workspace\discussions
Copy-Item eval\real_pilot\templates\provenance.json eval\pilot_workspace\provenance.json
code eval\pilot_workspace\provenance.json
```

把 20 份匿名化后的真实讨论分别保存为 UTF-8 `.txt`，如 `D01.txt` 至 `D20.txt`。
在 `provenance.json` 中如实填写：

- `source_description`：数据来源（组会、经授权的项目讨论等）；
- `collection_period`：真实采集日期范围；
- `selection_method`：纳入、排除及抽样方式；
- `anonymization`：如何替换识别信息、保留稳定代号；
- `permission_confirmed` 和 `anonymized`：真实满足条件后才设为 `true`；
- `external_model_processing_approved`：只有获得对外部模型处理的许可才设为 `true`。

运行：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py prepare
```

生成 `eval/pilot_workspace/corpus.json`（固定分句、单位编号及 SHA-256）。
分句以换行或句末标点为依据；英文句号等须位于空格前或行末才切分。
若实际句数因分句规则不适合而报错，可先仅调整换行（一句一行，不改写文本），然后运行：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py prepare --split lines
```

成功导入后不得修改 `corpus.json` 或单位边界；如果必须改变语料/分句，使用新工作区
（`--workspace eval/pilot_workspace/round2` 须放在子命令前）并重新标注。

## 2. 两人独立标注

打开浏览器里的本地工作台：

```powershell
Start-Process .\eval\real_pilot\annotate.html
```

若本地文件打开受浏览器策略限制，可另开终端运行仅服务工作台的本地服务器：

```powershell
.\backend\.venv\Scripts\python.exe -m http.server 8765 --bind 127.0.0.1 --directory eval/real_pilot
```

在浏览器打开 `http://127.0.0.1:8765/annotate.html`。原始讨论仍通过本地文件选择器加载，不需放在该服务器目录。

A、B 两名不同标注员各自使用完全相同的 `corpus.json`，选择对应身份，
输入匿名标注员编号。在独立标注阶段不要交换对方答案或预览抽取结果。
对**每一个固定单位**选择“有明确决策”或“无明确决策”；有决策时填写：

- `title`：决策核心内容。标注规范采用明确去除可分离的“采用/使用/use”等前缀，
  保持内容一致；不要照着引擎输出修改标准答案；
- `rationale`：原文明确表达的理由，没有就留空；
- `decided_by`：明确命名的决策者；团队集体决定留空；
- `span`：该固定单位的精确原文子串（保留原词；若去掉句末标点，两位标注员使用同一约定）。

一句可以标多个决策。未完成可下载草稿，恢复时先载入同一语料、选择同一角色，再载入草稿。
完整导出为 `A.json`、`B.json`，复制到 `eval/pilot_workspace/`。
浏览器可能为重复下载增加 `(1)` 后缀，请核对并改为正确文件名。

## 3. 标注一致性与 GOLD 冻结

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py agreement
```

输出 `agreement.json`，包含全部单位上的 Cohen's kappa（包括双方共同标为 0 的单位）、
双方均标注并对齐的实体字段一致率、未对齐实体数与分歧单位。
按照原协议：kappa ≥ 0.6，每个字段简单一致率 ≥ 0.9。未达标应完善规范并重新独立标注，
保存旧轮证据，不能先查看模型结果或为了达标而随意改标签。
为保留多轮记录，重新计算时指定新输出文件，例如 `agreement --out eval/pilot_workspace/agreement-round2.json`，
并将旧的 A/B 导出另存，不覆盖历史记录。

通过后在工作台选 GOLD，加载 corpus、A.json、B.json。对每个单位仲裁：
一致项可以采用 A 或 B，有分歧的项必须说明理由。导出 `GOLD.json`，放入工作区。

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py freeze --note "填写本次实际仲裁方法和标注规范版本"
```

产生 `frozen.json`、`freeze-lock.json` 和三份标注快照。冻结后不得编辑，
后续评分必须使用相同哈希。字段一致率仅针对匹配实体，未匹配数另报；
全为 0 或全为 1 导致 kappa 无定义时不能冻结。

## 4. 执行规则与 DeepSeek 对照

在冻结前不要跑本次真实数据的模型预测。实验负责人确认有外部模型处理许可，
并已预先同意成本上限（本模块采用原协议举例的 **每份讨论最多一次模型请求**，
不自动重试；这是请求次数预算，不等于货币费用）。无许可不要发送数据。

在当前 PowerShell 会话中安全输入已有 DeepSeek API Key，避免把真实密钥写入文件：

```powershell
$secure = Read-Host "DeepSeek API Key" -AsSecureString
$env:DEEPSEEK_API_KEY = [System.Net.NetworkCredential]::new("", $secure).Password
```

开始正式对照（`R01` 为本次运行编号）：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py run --run-id R01 --allow-external
```

使用现有产品的 `deepseek-chat`、提示词、temperature=0、输出来源校验；
记录实际返回模型、请求数、成功/失败、用量（API 有返回时）、耗时及过滤数量。
严格实验不将规则回退伪装成成功的 LLM 结果；失败请求作为空预测计入漏检，
并阻止 LLM 采用判定。真实 API 失败时保留结果，排查后用新 run-id 重跑，不能覆盖。
如果暂时没有 API Key 或许可，可先进行规则独立验证：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py run --run-id RULES01 --rules-only
```

此时报告明确标记 **NOT_COMPARED**，不能声称已完成 LLM 对照。
结束后可清理当前终端中的密钥：`Remove-Item Env:DEEPSEEK_API_KEY`。

## 5. 盲测评分、解盲与报告

由实验负责人生成评分员的独立工作区：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py handoff --run-id R01
```

`eval/pilot_workspace/blind-handoff/R01/` 只包含评分所需语料、冻结元数据和
`pipeline-X/Y` 预测结果；没有算法映射、耗时和 token 信息。
仅授权的评分员可以收到这份目录。另一个组员在自己同版本项目中使用该目录执行：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py --workspace eval/pilot_workspace/blind-handoff/R01 score --run-id R01 --scorer R03
```

根据输出的 TP/FP/FN、标题/理由/决策者的 P/R、错误分类写出盲态解释，随后封存：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py --workspace eval/pilot_workspace/blind-handoff/R01 interpret --run-id R01 --note "填写评分员在未解盲时观察到的实际差异及解释"
```

将该工作区的 `runs/R01/blind-scores.json` 与 `runs/R01/blind-interpretation.json` 交回负责人，
复制到原 `eval/pilot_workspace/runs/R01/`。负责人执行：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/pilot.py reveal --run-id R01
```

输出 `revealed-results.json` 与 `extraction-report.md`。采用判定：标题和决策者
四项 P/R 指标中至少一项提高、其他项不下降、LLM 四项均 ≥80%、无运行失败且每份 ≤1 次请求。
这是对原方案采用条件的明确化；仍需人工审核隐私、费用与实际可用性。
双盲不由软件强制保证，输出风格也可能让评分员猜到算法；务必由分离的人员管理映射。
评分沿用现有 `score_type` 的启发式对齐与字段归一化比较，不能将字段准确率解释为语义蕴含能力。

## 6. 人工审核效率和会议纪要对照

实际实验与统计表模板分开，不预填任何模拟参与者数据。

### 6.1 人工审核效率

1. 选择同一组 10 个待审核候选，使用相同原文和参考答案。参与者分别进行
   manual（手工记录）与 review（DecisionTrace 审核），两种条件尽可能交替顺序；
   每轮计时包含纠错时间。采用匿名参与者编号。
2. 每人/每组材料两行：`condition` 为 `manual` 或 `review`，`order` 为 1 或 2；
   `elapsed_seconds` 为真实秒数，`tp/fp/fn` 由统一参考答案计算。
   审核条件必须处理完 10 个候选；记录确认/拒绝数及可比较原始载荷数、修改数。
3. 在独立实验项目中完成审核后，若后端运行在 8000 端口，可用只读工具获取计数：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/gate_counts.py --project-id 123 --discussion-id 456
```

用实际实验项目/讨论 ID 替换 123/456（从 API `/docs` 或项目、讨论列表确认）。
该脚本仅请求现有 localhost 候选 API，不保存原始候选文本，不修改数据库。
若一个实验跨多个讨论，可省略 `--discussion-id`，但须保证所选项目只包含该次实验。
停止其他编辑后再统计；否则候选队列可能变化。原始 payload 缺失的历史确认记录
不计入编辑率分母。

### 6.2 会议纪要基线

另选不在冻结语料集中的一场真实 10 分钟讨论。两个小组使用同一原始讨论，
分别执行传统纪要+手工录入（`minutes`）与 DecisionTrace（`decisiontrace`）；
计时口径一致。对照统一人工参考答案，统计 TP/FP/FN。
如实填写 `fresh_discussion_confirmed=yes`，每个 trial 两行，组别编号不同。

### 6.3 生成实际实验报告

```powershell
Copy-Item eval\real_pilot\templates\review-observations.csv eval\pilot_workspace\review-observations.csv
Copy-Item eval\real_pilot\templates\minutes-observations.csv eval\pilot_workspace\minutes-observations.csv
```

在完成真实计时后编辑两个 CSV，再运行：

```powershell
.\backend\.venv\Scripts\python.exe eval/real_pilot/human_study.py --review eval/pilot_workspace/review-observations.csv --minutes eval/pilot_workspace/minutes-observations.csv
```

若只完成一个实验，只传对应参数。空表、缺失配对、错误计数或非法耗时会被拒绝。
输出 `eval/pilot_workspace/human-results/human-study-report.md` 与 JSON。
报告包括配对节时率、50% 目标判断、输出质量、审核/拒绝/编辑率，
以及会议纪要完整且不更慢的检验。重复实验请用 `--out` 指定新目录。

## 7. 提交与隐私

团队审核实际生成的报告后，将批准公开的匿名化汇总指标、结论和实验限制写入
`docs/part3/04-poc-evaluation.md`，同步更新 Summary、Roadmap、Reflection 与 Contributions。
本补丁额外提供 `docs/part3/04-poc-evaluation-addendum.md`，记录实验工具完善内容及证据边界；
原报告不被覆盖。正式真实数据和实验报告尚不存在，不可将测试 fixture/mock 数值提交成真实实验结论。

默认 `eval/pilot_workspace/` 已配置局部 `.gitignore`，原始语料、标注、预测、解盲映射、个人计时与临时数据不应公开提交。
可由团队决定将安全汇总报告另存至正式文档，引用所用语料哈希和实际运行编号。
历史原始合成 PoC 保留在 `eval/runs/`，不被本模块更改。
