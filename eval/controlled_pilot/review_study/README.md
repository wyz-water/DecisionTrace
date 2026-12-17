# DecisionTrace 人工审核效率实验（REVIEW01）

## 目的与范围

比较同一组材料的人工阅读录入（manual）和预提取候选后人工审核与补录（review）。
基于已完成 R01 的固定参考数据，按编号选取 D01–D16；19 条参考决策、规则引擎预期生成
10 个候选。正式开始前脚本核实真实的候选数。两种条件都须扫描全部 16 份讨论，
避免把仅审核候选与从全部原文提取的任务混为一谈。

本实验计量**人工处理阶段**：材料预加载，review 候选提前生成，不计入人工计时；
如需端到端耗时，可另外记录预处理和抽取耗时，不能把本实验称作端到端节省。
预设目标：配对总人工处理时间节省 >=50%，同时报告最终决策识别 TP/FP/FN、
P/R/F1，以及候选确认、拒绝、编辑率。不能仅依据时间宣称成功。
复用受控场景及参与过标注的组员可能带来学习效应；两人交叉顺序只能部分缓解。
这是小规模探索性实验，不是独立真实会议或总体效率证明。

## 1. 实验组织者准备（不计时）

保持已冻结的 `eval/controlled_workspace/` 不变，不重新 prepare/freeze。
在后端终端停止当前 uvicorn（Ctrl+C），从 `D:\DecisionTrace\backend` 启动：

```powershell
$env:DECISIONTRACE_EXTRACTION_MODE = "rules"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

前端照常启动 `npm run dev`。**不运行 seed_demo.py，不删除任何已有项目**。
在另一个终端回到项目根目录执行：

```powershell
cd D:\DecisionTrace
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/review_study/review_setup.py prepare --session REVIEW01 --rules-backend-confirmed
```

脚本仅访问 `127.0.0.1:8000`，验证冻结 SHA、19 条参考决策与本地规则候选数，
创建 4 个新项目，各预存 16 份原始讨论；仅 review 两组提前提取，预期各有 10 个
待审核候选。原项目、模型结果、数据集均不改动。若途中报错，保留部分创建记录，
不要覆盖或删除旧数据，排查后可用新的 session 名称。只有打印 Ready 才开始计时。

工作区 `eval/controlled_workspace/review-study/REVIEW01/` 中包含：
- `setup.json`：项目编号、条件、顺序、讨论编号映射。
- `organizer-reference.csv`：组织者评分专用参考答案，不给参与者看。
- `review-observations.csv`：四行空白观测记录，只预填参与者、条件、顺序。

## 2. 人员与任务顺序

建议 P01、P02 为实际两位同学（记录真实身份与匿名编号对应关系，实验报告用匿名码）。
若他们已参与语料标注，记录这一事实。顺序如下：

| 参与者 | 第一次 | 第二次 |
|---|---|---|
| P01 | Study-REVIEW01-P01-manual | Study-REVIEW01-P01-review |
| P02 | Study-REVIEW01-P02-review | Study-REVIEW01-P02-manual |

建议在同一电脑、同一网页语言和浏览器上分别完成，不旁观对方操作；
不读取 organizer-reference.csv、GOLD.json、其他实验项目或评分结果。
同一参与者两次不得复制第一次的答案；记录顺序、休息、熟悉程度、异常与中断。

**共同要求：** 仅记录原文明确形成的决策，建议、条件、普通任务和背景不计。
两组都应检查全部 D01–D16，完整保留决策含义及来源讨论编号，记录明确原因、
明确个人决策者；集体决策留空。没有明确原因而手工表单强制填写时，
填写统一的 `原文未说明 / Not stated in source`，不得推测；审核中可留空。
此标记不算一个事实理由，也不影响本实验的决策级匹配。
手工创建表单支持来源讨论编号；个人决策者可在决策详情编辑。
若网页不便纠正某字段，记录实际限制而非编造。不要提交审批或创建执行任务。

**manual：** 打开对应项目，从第一次查看材料开始计时。在“收集与审核”阅读预存讨论，
不点击抽取/导入新讨论；在“决策”页点“新建决策”，按原文录入并核对。
全部材料读完、决策录入及检查完成后停止计时。

**review：** 打开对应项目，从第一次查看材料或候选开始计时。在“收集与审核”逐条
审核 10 个待审核候选，按需修改后确认或拒绝。再阅读全部 16 份原文，
在“决策”页手动补录未提取的决策，核对最终记录；全部候选已确认/拒绝、
全部材料检查结束后停止计时。补录、修改和导航时间计入。不要额外点击抽取。
若发现误确认后无法删除，记录为实际错误，不能重置实验或删除证据。

两组均使用秒表真实计时，不给定参考答案数，也不以凑齐某数量作为结束条件。
任务结束后记录实际秒数，停止进一步编辑，由组织者立即执行 capture。

## 3. 保存每次真实实验记录

将以下命令中的 `P01`、`manual`、`ACTUAL_SECONDS` 替换为本次实际参与者、
条件与测得秒数（例如输入一个实际测出的数字，不要使用占位词）。

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/review_study/review_setup.py capture --session REVIEW01 --participant P01 --condition manual --seconds ACTUAL_SECONDS
```

四个条件分别执行一次。快照保存最终决策、讨论编号映射、候选状态及真实 gate 计数。
review 条件必须全部 10 个候选完成；manual 条件候选必须为零。快照不会自动算出正确率，
不会修改数据库。`--seconds` 由真实秒表提供。不要重复覆盖快照。

## 4. 组织者评分并汇总

实验全部结束后打开 organizer-reference.csv 与四个 `*-snapshot.json`。
按同一讨论来源和决策语义逐项比对（不以标题文本完全相同为标准），一项参考决策最多
匹配一条输出；重复记录算 FP。存在歧义时保留匹配说明并请未操作该条件的同学复核。
本实验 TP/FP/FN 衡量决策识别，字段完整性另记；不要声称已测语义字段准确率。

- TP：与参考对应的正确决策条数；FP：无对应参考的记录条数（含重复、错误）。
- FN：19 - TP。每行满足 `TP + FN = 19`、`TP + FP = 最终记录数`。
- 从快照填写真实 `elapsed_seconds`；manual 的候选相关字段留空或0。
- review 的 `candidates_reviewed`, `confirmed`, `rejected`, `confirmed_with_original`,
  `edited` 从该快照的 `gate_counts` 填写。编辑率只统计具备原始载荷的已确认候选。
- `notes` 记录补录数（如可核实）、字段问题、异常、学习效应；保留逐条匹配记录，
  不为满足目标而修改原始结果或重新挑选表现较好的参与者。

填写四行后运行：

```powershell
.\backend\.venv\Scripts\python.exe eval/controlled_pilot/human_study.py --review eval/controlled_workspace/review-study/REVIEW01/review-observations.csv --out eval/controlled_workspace/review-study/REVIEW01/results
```

输出 `human-study-report.md` 和 `human-study-results.json`。将其连同四份快照、
填好的 CSV 和逐项匹配记录留作证据。没有完成的条件不能虚构数据。
