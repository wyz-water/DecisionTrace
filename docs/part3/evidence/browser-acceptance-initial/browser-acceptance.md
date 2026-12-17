# Controlled browser acceptance record

Tested version / commit: `4e2e7c64b3af565b19e1ff204977045b3af411fd` (the working tree already contained extensive local changes when tested)

Date and tester code: 2026-12-17, Codex automated browser acceptance; started 2026-12-17T11:02:37 (Asia/Shanghai)

Browser / locale: Chrome/159.0.8154.58 via DevTools, 1440×1100 viewport; zh-CN and English (en)

Dedicated project: **Part III Acceptance Test** (id 8), description: `End-to-end workflow validation`. No existing pilot/demo data was reset or reused.

All rows below are actual observations from the live frontend at http://localhost:5173 and backend at http://127.0.0.1:8000. Screenshot paths are relative to this record.

| ID | Action | Expected result | Actual / status / evidence |
|---|---|---|---|
| L01 | Import C02.txt, extract candidates, review/confirm; reject an incorrect candidate if present | Only confirmed candidate becomes a decision; source is available | PASS — 页面实际上传 C02.txt，自动抽取 1 条决策候选；标题、理由、决策者 Rina、原文及来源讨论均正确。没有错误的额外候选，因此无需拒绝。确认后恰好生成 1 条正式决策，来源候选/讨论指针正确。 Evidence: `01-candidate-review-zh.png`, `02-candidate-confirmed-zh.png`, `03-confirmed-decision-record-zh.png` |
| L02 | Re-extract the same discussion | No duplicate of an existing candidate | PASS — 再次点击 C02 的“抽取候选”，页面提示“没有新候选——讨论 #71 的该候选已存在”；候选总数仍为 1，正式决策仍为 1。 Evidence: `04-repeat-extraction-no-duplicate-zh.png` |
| L03 | Create chain, attempt draft verdict, submit first node, append revision, resubmit | Draft verdict cannot be saved; appended revision and prior node are both submitted | PASS — 新建链初为草稿。尚未提交时调用导师判定接口被拒（HTTP 400: Submit the chain before giving a verdict），节点无判定。先提交第 1 个节点后，再追加第 2 个模拟修订版本并由 Leo 提交；再次提交后同一链包含 2 个版本、状态 PENDING，提交时间已更新。 Evidence: `05-chain-two-submitted-nodes-zh.png` |
| L04 | Approve the earlier submitted node with the specified supervisor note | Chosen point approved; other submitted point rejected; note saved; chain approved | PASS — 在导师看板找到本项目的待审链；给第一个节点填写批注“Individual accounts provide better accountability and traceability.”并点击认可。较早节点 17 为 APPROVED，第二个已提交节点 18 自动为 REJECTED，两节点均记录 verdict_at，批注保存到被认可节点，整链为 APPROVED。 Evidence: `06-teacher-review-first-node-with-note-zh.png`, `07-chain-approved-and-locked-zh.png` |
| L05 | Attempt to edit chosen and historical nodes of settled chain; attempt append | UI disallows/server rejects changes; no change persists | PASS — 学生端获批链隐藏追加表单并显示锁定提示。尝试修改被认可节点返回 HTTP 400，修改被拒绝的历史节点返回 HTTP 400，追加新节点返回 HTTP 400；重新读取链仍仅有原 2 个节点，标题和值均未改变。 Evidence: `07-chain-approved-and-locked-zh.png` |
| G01 | Create tasks A, B, C on approved decision | Tasks attach to approved point, not rejected node | PASS — 在“划分任务承诺”创建 A/Rina/Design account data model、B/Leo/Implement login functionality、C/Sam/Test account authentication。已认可节点 17 的执行看板含全部 3 个 OPEN 任务；被否定节点 18 的看板为 0 个任务，证明任务归属正确。 Evidence: `08-three-tasks-created-zh.png` |
| G02 | Add A → B and B → C blocking dependencies | Topological order A,B,C; A READY, B waits for Rina, C waits for Leo | PASS — 页面添加 A→B、B→C；API 返回 2 条 BLOCKS 边且无环，拓扑位置 A=0/B=1/C=2。任务页显示 A“无阻塞”(READY)、B“等待 Rina”(WAITING)、C“等待 Leo”(WAITING)。显示说明：SVG 节点内显示的是生命周期状态 OPEN（Rina `#11 · OPEN`、Leo `#12 · OPEN`、Sam `#13 · OPEN`），不是参考示意图中的 READY/WAITING 文案；计算结果本身正确并显示在任务列表。 Evidence: `09-initial-topological-graph-zh.png`, `10-initial-task-readiness-zh.png` |
| G03 | Attempt C → A cycle, duplicate A → B, and self-edge A → A | Invalid edges rejected; no cycle saved | PASS — 拓扑图页面尝试 C→A 时提示“Dependency would create a cycle”；API 重复 A→B 返回 HTTP 409（Dependency already exists），自环 A→A 返回 HTTP 409（Dependency would create a cycle）。原图仍只有 A→B、B→C，has_cycles=false。 Evidence: `11-cycle-dependency-rejected-zh.png` |
| G04 | Complete task A | A DONE; B READY; C remains WAITING | PASS — 任务页将 A/Design account data model 更新为 COMPLETED。API 计算 A.state=DONE；B.state=READY 且 waiting_on=[]；C.state=WAITING 且 waiting_on=['Leo']。任务页同步显示 A 已完成、B 无阻塞、C 等待 Leo；拓扑图节点更新为 ['Rina #11 · COMPLETED', 'Leo #12 · OPEN', 'Sam #13 · OPEN']，仍保持 A→B→C 两条边。 Evidence: `12-task-readiness-after-A-completed-zh.png`, `13-graph-after-A-completed-zh.png` |
| G05 | Delete B → C | C becomes READY according to remaining dependencies | PASS — 在拓扑图页面点击 B→C 对应的“移除”。执行图 API 仅保留 A→B；状态为 A=DONE、B=READY、C=READY 且 C.waiting_on=[]。SVG 连线由 2 条变 1 条，任务页 B、C 均显示“无阻塞”。 Evidence: `14-graph-after-removing-B-to-C-zh.png`, `15-task-readiness-after-removing-B-to-C-zh.png` |
| G06 | Open teacher progress for approved decision, inspect read-only board; switch to another project and back | Approved board synchronized; teacher read-only; records project-scoped and persist | PASS — 导师端“进行中的决策”选择本项目的获批节点后，看板同步显示 Rina/Leo/Sam 三任务、A 已完成、B/C 无阻塞以及仅保留的 A→B 连线；看板无“变更状态/添加任务/添加依赖/移除”等编辑控件。切到既有项目“DecisionTrace Development”后看不到本验收项目的决策链或任务；切回后 3 个任务及完成状态完整保留。 Evidence: `16-teacher-progress-synchronized-readonly-zh.png`, `17-other-project-records-isolated-zh.png`, `18-returned-project-data-intact-zh.png` |
| U01 | Switch English/Chinese; refresh and revisit workflow | Both locales and selected data render correctly | FAIL — 语言切换和刷新后的数据持久化正常，但界面文案未全部正确渲染：中文候选卡片仍原样显示 ['candidates.field.title', 'candidates.field.rationale', 'candidates.field.decidedBy']，状态标签显示原始值 CONFIRMED；英文候选卡片也显示 ['candidates.field.title', 'candidates.field.rationale', 'candidates.field.decidedBy']。此外，文件导入后的提示为“intake.importedCreated.other”，中文模式下循环依赖错误显示英文“Dependency would create a cycle”。 Evidence: `19-localization-zh-reviewed-candidate.png`, `20-localization-en-reviewed-candidate.png`, `21-after-refresh-zh-data-persisted.png`, `01-candidate-review-zh.png`, `11-cycle-dependency-rejected-zh.png` |

**Consolidated result:** 11/12 user-visible checklist items fully passed; U01 failed because visible localization keys/raw values remain in both languages. Functionality and data behavior passed otherwise.

## Screenshot index

- `01-candidate-review-zh.png`
- `02-candidate-confirmed-zh.png`
- `03-confirmed-decision-record-zh.png`
- `04-repeat-extraction-no-duplicate-zh.png`
- `05-chain-two-submitted-nodes-zh.png`
- `06-teacher-review-first-node-with-note-zh.png`
- `07-chain-approved-and-locked-zh.png`
- `08-three-tasks-created-zh.png`
- `09-initial-topological-graph-zh.png`
- `10-initial-task-readiness-zh.png`
- `11-cycle-dependency-rejected-zh.png`
- `12-task-readiness-after-A-completed-zh.png`
- `13-graph-after-A-completed-zh.png`
- `14-graph-after-removing-B-to-C-zh.png`
- `15-task-readiness-after-removing-B-to-C-zh.png`
- `16-teacher-progress-synchronized-readonly-zh.png`
- `17-other-project-records-isolated-zh.png`
- `18-returned-project-data-intact-zh.png`
- `19-localization-zh-reviewed-candidate.png`
- `20-localization-en-reviewed-candidate.png`
- `21-after-refresh-zh-data-persisted.png`

## Notes

- The SVG execution graph renders lifecycle status strings in each node (e.g. OPEN/COMPLETED); computed readiness (READY/WAITING/BLOCKED/DONE) is shown in the task list. See G02/G04.
- U01 is a real UI-language defect, not a test-data failure. No source code was modified during this acceptance run.
- UI/API acceptance does not establish authentication or concurrent-write safety.
