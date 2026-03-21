# 实验设置与样本量计算（中文版）

## 1) 当前实验设置

### 核心自变量
- **Intentional vs. Unintentional 支持目标**
  - `Intentional`：**Slides 任务**（`C`、`D`）
  - `Unintentional`：**Data-analysis 任务**（`A`、`E`）
- **Interaction scaffolding**
  - `Interactive`（有交互式脚手架）
  - `Regular`（常规/非交互）
- **Topic**
  - Regression（`A`、`C`）
  - Histograms（`D`、`E`）
- **Order**
  - Regression -> Histograms
  - Histograms -> Regression

### 任务集合
- **A**：动物数据分析（线性回归概念 + 编码）
- **C**：线性回归 slides 学习
- **D**：直方图 slides 学习
- **E**：食物数据分析（直方图/变异性概念 + 编码）

### Quiz 配置
- **A/C 共用线性回归 quiz**（`QUIZ_DATA_LINEAR_REGRESSION`，7 个页面：含 1 个 intro + 6 个计分题）
- **D/E 共用直方图 quiz**（`QUIZ_DATA_D`，6 个计分题）

### 8 种 mode（已实现）
来自 `js/utils.js`：
- Mode 1：`C interactive` -> `E regular`
- Mode 2：`C regular` -> `E interactive`
- Mode 3：`A interactive` -> `D regular`
- Mode 4：`A regular` -> `D interactive`
- Mode 5：`E regular` -> `C interactive`
- Mode 6：`E interactive` -> `C regular`
- Mode 7：`D regular` -> `A interactive`
- Mode 8：`D interactive` -> `A regular`

每位参与者（2 个 phase）都满足：
- 一个 Regression + 一个 Histogram
- 一个 Slides + 一个 Data task
- 一个 Interactive + 一个 Regular
- 顺序被平衡（R->H 与 H->R）

## 2) 设计目的与对比要点

### 核心研究问题
比较以下因素对学习结果的影响：
- **Intentionality**（slides vs data task）
- **Scaffolding**（interactive vs regular）

### 建议主分析
- **Intentionality 主效应**：同一被试内（slides phase vs data phase）
- **Scaffolding 主效应**：同一被试内（interactive vs regular）
- **交互效应（Intentionality x Scaffolding）**：利用 8-mode 平衡结构在样本层面估计

## 3) 数据收集（当前实现）

### 身份与会话
- 用户先输入并 Initialize `prolificId`
- `sessionId` 采用稳定形式：`prolific_<ProlificID>`
- 刷新后若 Prolific ID 不变，继续写同一个 session 目录

### 每个 session 的日志文件
- `dialogue_turns.jsonl`（`/api/log/turn`）
- `scratch_events.jsonl`（`/api/log/scratch`）
- `events.jsonl`（`/api/log/event`、`/api/log/study_start`）
- `quiz_submissions.jsonl`（`/api/log/quiz`）

### 已记录事件（eventType）
- `study_start`
- `phase_start`
- `first_llm_response`
- `move_to_quiz`
- `quiz_start`
- `quiz_submit`
- `page_visibility`
- `llm_response_attention`（LLM 回复可见时长）
- `slides_reference_change`（选中/取消 slide 等）
- `material_excerpt_change`（excerpt 的 add/remove/clear）
- `data_task_response`（结构化填空输入）

### 其他关键字段
- 条件字段：`proofId`、`phaseIndex`、`conditionId`、`studyMode`、`interactive`
- 时间代理指标：phase 开始、首条 LLM 响应、进入 quiz、quiz 开始/提交
- quiz 原始答案与得分
- scratch-off 轨迹（行为过程数据）

## 4) 样本量计算（G*Power 思路，严格假设）

### 假设设定
- 双侧检验
- alpha = `0.05`
- power = `0.80`
- 8 个 mode 均衡分配

### 4.1 主效应（Intentionality 或 Scaffolding）
每位参与者都经历两个水平，按**配对 t 检验**近似（phase 分数差）。

（使用 `statsmodels.stats.power.TTestPower` 计算）

| 预期效应大小（Cohen dz） | 所需总样本 N | 按 8 的倍数取整 | 每个 mode 人数 |
|---:|---:|---:|---:|
| 0.20（小） | 199 | 200 | 25 |
| 0.25 | 128 | 128 | 16 |
| 0.30 | 90 | 96 | 12 |
| 0.35 | 67 | 72 | 9 |
| 0.40 | 52 | 56 | 7 |
| 0.50（中） | 34 | 40 | 5 |

### 4.2 交互效应（Intentionality x Scaffolding）
当前是每人 2 phase，并非每人完整 2x2 四个单元。  
严格近似做法：在平衡设计下，将交互对比视为“差值分数的两独立组比较”（两大配对家族，各含 4 个 mode）。

（使用 `statsmodels.stats.power.TTestIndPower`，等样本组）

| 预期交互效应（Cohen d） | 所需总样本 N | 按 8 的倍数取整 | 每个 mode 人数 |
|---:|---:|---:|---:|
| 0.20 | 788 | 792 | 99 |
| 0.25 | 506 | 512 | 64 |
| 0.30 | 352 | 352 | 44 |
| 0.35 | 260 | 264 | 33 |
| 0.40 | 200 | 200 | 25 |
| 0.50 | 128 | 128 | 16 |

## 5) 招募建议（可执行）

如果你主要关注两个**主效应**：
- 推荐基线：`N = 96`（每个 mode `12` 人），可检测约 `dz = 0.30`
- 更保守：`N = 128`（每个 mode `16` 人），可检测约 `dz = 0.25`

如果你把**交互效应**也作为主要检验目标：
- 中等交互（`d = 0.50`）严格下至少：`N = 128`（每个 mode `16`）
- 若预期交互更小（`d = 0.35 ~ 0.40`）：建议 `N = 200 ~ 264`（每个 mode `25 ~ 33`）

## 6) 分析计划备注

- 建议预注册主终点（例如 phase quiz score；若 A/C 与 D/E 题量或量尺差异，先做标准化）。
- 统计模型建议使用 mixed model，并纳入 `phase order`、`topic`、`mode` 等固定效应/协变量。
- mode 分配尽量严格均衡，否则会破坏 counterbalancing 优势。
- 如果论文核心强调交互效应，应以交互效应目标来反推样本量，而不是只按主效应估算。

---

## 7) 最新设计更新（以此为准）

本节覆盖前面的“同一被试同时含 intentional/unintentional”的旧描述。

### 最新 mode 逻辑
- 先按 intentionality 分组：
  - **Intentional 组（只做 slides）**：做 `C` 和 `D`，不做 data task
  - **Unintentional 组（只做 data）**：做 `A` 和 `E`，不做 slides
- 每组内部继续平衡：
  - 任务顺序（`C->D` vs `D->C`，或 `A->E` vs `E->A`）
  - scaffolding 分配（每人一阶段 interactive、一阶段 regular）
- 总数仍为 **8 个 mode**：
  - Mode 1–4：intentional（slides-only）
  - Mode 5–8：unintentional（data-only）

### 新增流程约束
- 每个 task 至少提问 **`MIN_QUESTIONS_PER_TASK = 3`** 才能进入 quiz。
- 两套 quiz 都新增了 **attention check**：
  - 线性回归 quiz：明确要求选择 Option C
  - 直方图 quiz：明确要求选择 False

## 8) 新设计下的样本量（G*Power 思路）

### 主要检验（建议）
- 由于 intentionality 分组后分开实验，核心检验改为：
  - **各组内**：Interactive vs Regular 的学习效果差异（配对设计）

假设：
- 双侧 alpha = 0.05
- power = 0.80
- 配对 t（Cohen dz）

| 预期效应（dz） | 每个 intentionality 组所需 N | 按 4 个 mode 取整 | 组内每个 mode 人数 |
|---:|---:|---:|---:|
| 0.20 | 199 | 200 | 50 |
| 0.25 | 128 | 128 | 32 |
| 0.30 | 90 | 92 | 23 |
| 0.35 | 67 | 68 | 17 |
| 0.40 | 52 | 52 | 13 |
| 0.50 | 34 | 36 | 9 |

若两组都按同一效应目标做等量招募：
- **总样本 N = 2 x 组内 N**
- 例如 dz=0.30：
  - Intentional 组 92
  - Unintentional 组 92
  - **总计 184**，约 **23 人/mode**

### 新设置下的招募建议
- 实操基线（dz=0.30）：
  - 每组 92，总计 **184**
- 更保守（dz=0.25）：
  - 每组 128，总计 **256**（约 32/mode）

