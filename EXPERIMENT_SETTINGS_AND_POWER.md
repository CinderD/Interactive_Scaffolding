# Experiment Settings and Power Plan

## 1) Current Experiment Settings

### Core factors
- **Intentional vs. Unintentional support target**
  - `Intentional` = **Slides task** (`C`, `D`)
  - `Unintentional` = **Data-analysis task** (`A`, `E`)
- **Interaction scaffolding**
  - `Interactive` (LLM scaffolding on)
  - `Regular` (non-interactive baseline)
- **Topic**
  - Regression (`A`, `C`)
  - Histograms (`D`, `E`)
- **Order**
  - Regression -> Histograms
  - Histograms -> Regression

### Task set
- **A**: Data investigation (animals, linear regression concepts + coding)
- **C**: Slides learning (linear regression)
- **D**: Slides learning (histograms)
- **E**: Data investigation (food, histogram/variability concepts + coding)

### Quiz set
- **A/C share the same linear-regression quiz** (`QUIZ_DATA_LINEAR_REGRESSION`, 7 items including one intro page + 6 scored questions)
- **D/E share the same histogram quiz** (`QUIZ_DATA_D`, 6 scored questions)

### 8-mode counterbalancing (implemented)
From `js/utils.js`:
- Mode 1: `C interactive` -> `E regular`
- Mode 2: `C regular` -> `E interactive`
- Mode 3: `A interactive` -> `D regular`
- Mode 4: `A regular` -> `D interactive`
- Mode 5: `E regular` -> `C interactive`
- Mode 6: `E interactive` -> `C regular`
- Mode 7: `D regular` -> `A interactive`
- Mode 8: `D interactive` -> `A regular`

This ensures per participant (2 phases):
- one Regression + one Histogram phase
- one Slides + one Data phase
- one Interactive + one Regular phase
- order counterbalanced

## 2) Design Purpose and Main Comparisons

### Main scientific question
How learning outcomes differ by:
- **Intentional/unintentional** support target (slides vs data task)
- **With/without interaction scaffolding** (interactive vs regular)

### Primary comparisons (recommended analysis framing)
- **Main effect of Intentionality**: within-participant contrast (slides phase vs data phase)
- **Main effect of Scaffolding**: within-participant contrast (interactive phase vs regular phase)
- **Interaction (Intentionality x Scaffolding)**: estimated from balanced mode structure across participants

## 3) Data Collection Coverage (current implementation)

## Identity and session
- `prolificId` stored in browser and attached in logs
- deterministic session id: `prolific_<ProlificID>` after initialize
- session data saved under `logs/sessions/<safe_session_id>/...`

### Stored files per session (server)
- `dialogue_turns.jsonl` (`/api/log/turn`)
- `scratch_events.jsonl` (`/api/log/scratch`)
- `events.jsonl` (`/api/log/event`, `/api/log/study_start`)
- `quiz_submissions.jsonl` (`/api/log/quiz`)

### Event-level telemetry (from frontend logging)
- `study_start`
- `phase_start`
- `first_llm_response`
- `move_to_quiz`
- `quiz_start`
- `quiz_submit` (includes durations)
- `page_visibility`
- `llm_response_attention` (active visible time per bot response)
- `slides_reference_change` (slide click/select/remove behavior)
- `material_excerpt_change` (selection add/remove/clear)
- `data_task_response` (structured fill-in responses)

### Additional details captured
- condition metadata: `proofId`, `phaseIndex`, `conditionId`, `studyMode`, `interactive`
- timing proxies: phase start, first LLM response time, move-to-quiz time, quiz start/submit
- quiz answers and scores
- scratch trajectories for masked content interactions

## 4) Power Analysis (G*Power-style, strict assumptions)

### Statistical targets and assumptions
- two-sided tests
- alpha = `0.05`
- power = `0.80`
- balanced assignment across 8 modes

### 4.1 Main effects (Intentionality or Scaffolding)
Each participant has both levels (within-subject), so model as **paired t-test on phase-level score differences**.

Computed with `statsmodels.stats.power.TTestPower`:

| Expected effect size (Cohen dz) | Required N | Rounded to multiple of 8 | Per mode (8 modes) |
|---:|---:|---:|---:|
| 0.20 (small) | 199 | 200 | 25 |
| 0.25 | 128 | 128 | 16 |
| 0.30 | 90 | 96 | 12 |
| 0.35 | 67 | 72 | 9 |
| 0.40 | 52 | 56 | 7 |
| 0.50 (medium) | 34 | 40 | 5 |

### 4.2 Interaction (Intentionality x Scaffolding)
With your 2-phase-per-participant setup, interaction is not fully within each participant (each person sees 2/4 cells).  
Practical strict approximation: compute interaction via **between-group test on difference-scores** across the two counterbalanced pairing families (equivalent to two independent groups, each covering 4 modes).

Computed with `statsmodels.stats.power.TTestIndPower` (equal group sizes):

| Expected interaction effect (Cohen d on contrast score) | Total N | Rounded to multiple of 8 | Per mode |
|---:|---:|---:|---:|
| 0.20 | 788 | 792 | 99 |
| 0.25 | 506 | 512 | 64 |
| 0.30 | 352 | 352 | 44 |
| 0.35 | 260 | 264 | 33 |
| 0.40 | 200 | 200 | 25 |
| 0.50 | 128 | 128 | 16 |

## 5) Recommended Recruitment Targets

If your practical goal is mainly the two **main effects**:
- **Recommended baseline**: `N = 96` total (`12 per mode`) for ~`dz = 0.30`
- More conservative: `N = 128` total (`16 per mode`) for ~`dz = 0.25`

If you require a well-powered **interaction test** too:
- **Strict minimum for medium interaction (`d=0.50`)**: `N = 128` (`16 per mode`)
- For smaller interaction (`d=0.35~0.40`): `N = 200~264` (`25~33 per mode`)

## 6) Notes for Analysis Plan

- Pre-register primary endpoint (e.g., phase quiz score, normalized if A/C and D/E scales differ).
- Include `phase order`, `topic`, and `mode` as covariates/fixed effects in a mixed model.
- Keep equal mode allocation to preserve counterbalancing validity.
- Because the interaction is the hardest effect to detect in this design, recruit based on the interaction target if that is your primary hypothesis.

---

## 7) Updated Design (Latest)

This section supersedes the earlier mixed intentional/unintentional-within-participant setup.

### Updated mode logic
- Top-level split by intentionality:
  - **Intentional group (slides only):** participants do `C` and `D` (no data tasks)
  - **Unintentional group (data only):** participants do `A` and `E` (no slides tasks)
- In each group, modes counterbalance:
  - task order (`C->D` vs `D->C`, or `A->E` vs `E->A`)
  - scaffolding assignment (one interactive + one regular per participant)
- Total remains **8 modes**:
  - Modes 1–4: intentional (slides-only)
  - Modes 5–8: unintentional (data-only)

### Updated gate rules
- Participants must ask at least **`MIN_QUESTIONS_PER_TASK = 3`** in each task before entering quiz.
- Quiz now includes one **attention-check item** for both quiz families:
  - Linear regression quiz: explicit “select option C”
  - Histogram quiz: explicit “select False”

## 8) Updated Power Calculation for New Design

### Primary planned comparison
- Since groups are separated by intentionality, the core confirmatory test is:
  - **Interactive vs Regular within each intentionality group** (paired contrast, within participant)

Assumptions:
- two-sided alpha = 0.05
- power = 0.80
- paired t-test (Cohen dz)

| Expected effect (dz) | Required N per intentionality group | Rounded to /4 (modes in each group) | Per mode (within group) |
|---:|---:|---:|---:|
| 0.20 | 199 | 200 | 50 |
| 0.25 | 128 | 128 | 32 |
| 0.30 | 90 | 92 | 23 |
| 0.35 | 67 | 68 | 17 |
| 0.40 | 52 | 52 | 13 |
| 0.50 | 34 | 36 | 9 |

If both groups are equally powered at the same target effect:
- **Total N across all 8 modes = 2 x N_per_group**
- Example for dz=0.30:
  - per group: 92
  - total: 184
  - per mode: ~23

### Recommended recruitment (new setup)
- Practical baseline: **dz=0.30** target
  - Intentional group: 92
  - Unintentional group: 92
  - **Total: 184** (about **23/mode**)
- Conservative target (dz=0.25):
  - 128 + 128 = **256 total** (**32/mode**)

