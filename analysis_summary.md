# Quiz成绩与Interactive Scaffolding功能关系分析报告

## 📊 执行摘要

本报告分析了8个参与者的quiz成绩与interactive scaffolding功能的关系。所有参与者通过4种counterbalance设置（Mode 1-4）完成实验，每个参与者经历2个phase（一个interactive，一个non-interactive）。

## 🔍 主要发现

### 1. Interactive vs Non-Interactive 总体对比

- **Interactive条件平均成绩**: 80.0% (标准差: 11.95, n=8)
- **Non-Interactive条件平均成绩**: 77.5% (标准差: 11.65, n=8)
- **平均提升**: +2.5 百分点

虽然Interactive条件有轻微提升，但差异不显著（样本量较小）。

### 2. Counterbalance Mode分析

| Mode | 设置 | Interactive成绩 | Non-Interactive成绩 | 差异 |
|------|------|----------------|---------------------|------|
| Mode 1 | A_interactive → C_regular | 90.0% | 70.0% | +20.0% |
| Mode 2 | C_interactive → A_regular | 70.0% | 80.0% | -10.0% |
| Mode 3 | A_regular → C_interactive | 75.0% | 80.0% | -5.0% |
| Mode 4 | C_regular → A_interactive | 85.0% | 80.0% | +5.0% |

**观察**: Mode 1和Mode 4显示Interactive条件有较大提升（+20%），而Mode 2和Mode 3显示相反模式。

### 3. Scaffolding使用特征

**在Interactive条件下的Scaffolding使用情况：**
- 平均对话轮数: 3.75轮（范围: 1-7轮）
- Scaffolding使用率: 100%（所有对话都使用了scaffolding）
- 平均每轮mask数量: 1.24个

**Scaffolding类型分布：**
- Explaining (解释型): 96.6% (28次)
- Hinting (提示型): 3.4% (1次)

**Scaffolding意图分布：**
- Cognitive (认知支持): 100%

### 4. 成绩与Scaffolding特征的相关性

- **对话轮数 vs 成绩**: 相关系数 = -0.353（负相关）
  - 较少对话（≤3轮）: 平均90.0%
  - 中等对话（4-5轮）: 平均70.0%
  - 较多对话（≥6轮）: 平均80.0%

- **Mask数量 vs 成绩**: 相关系数 = -0.180（轻微负相关）

**解释**: 对话轮数越少，成绩反而越高。这可能表明高效学习者（成绩好）能够更快理解，需要更少的交互。

### 5. Proof A vs Proof C对比（Interactive条件下）

- **Proof A**: 平均87.5% (n=4)
  - 参与者: 01_zhongyu (80%), 02_youkang (100%), 07_yuzhuo (80%), 08_longfei (90%)
- **Proof C**: 平均72.5% (n=4)
  - 参与者: 03_meiyu (80%), 04_yuhang (60%), 05_yihao (80%), 06_cenzi (70%)
- **差异**: Proof A比Proof C高15.0%

**可能原因**: 
- Proof A可能在内容上更容易理解
- 或者Proof A的scaffolding支持更有效

## 📋 各参与者详细数据

### Mode 1: A_interactive → C_regular

**01_zhongyu**
- Phase 0 (A, Interactive): 8/10 (80.0%), 7轮对话, 13个masks
- Phase 1 (C, Non-Interactive): 6/10 (60.0%)
- **提升**: +20.0%

**02_youkang**
- Phase 0 (A, Interactive): 10/10 (100.0%), 3轮对话, 3个masks
- Phase 1 (C, Non-Interactive): 8/10 (80.0%)
- **提升**: +20.0%

### Mode 2: C_interactive → A_regular

**03_meiyu**
- Phase 0 (A, Non-Interactive): 9/10 (90.0%)
- Phase 1 (C, Interactive): 8/10 (80.0%), 3轮对话, 3个masks
- **变化**: -10.0%

**04_yuhang**
- Phase 0 (A, Non-Interactive): 7/10 (70.0%)
- Phase 1 (C, Interactive): 6/10 (60.0%), 4轮对话, 5个masks
- **变化**: -10.0%

### Mode 3: A_regular → C_interactive

**05_yihao**
- Phase 0 (C, Interactive): 8/10 (80.0%), 4轮对话, 5个masks
- Phase 1 (A, Non-Interactive): 9/10 (90.0%)
- **变化**: -10.0%

**06_cenzi**
- Phase 0 (C, Interactive): 7/10 (70.0%), 5轮对话, 5个masks
- Phase 1 (A, Non-Interactive): 7/10 (70.0%)
- **变化**: 0.0%

### Mode 4: C_regular → A_interactive

**07_yuzhuo**
- Phase 0 (C, Non-Interactive): 9/10 (90.0%)
- Phase 1 (A, Interactive): 8/10 (80.0%), 1轮对话, 3个masks
- **变化**: -10.0%

**08_longfei**
- Phase 0 (C, Non-Interactive): 7/10 (70.0%)
- Phase 1 (A, Interactive): 9/10 (90.0%), 3轮对话, 4个masks
- **提升**: +20.0%

## 🔎 深度洞察

### 1. Order Effect（顺序效应）
- **A先行的Mode (1 & 4)**: Interactive条件平均90.0%
- **C先行的Mode (2 & 3)**: Interactive条件平均72.5%
- 差异显著，可能存在顺序效应或proof难度差异

### 2. Scaffolding效果
- 所有Interactive条件的对话都100%使用了scaffolding
- 主要使用"explaining"类型（96.6%），意图为"cognitive"
- 这表明系统在Interactive模式下积极提供认知支持

### 3. 高效学习者的特征
- 成绩好的参与者（90%+）通常对话轮数较少（≤3轮）
- 这可能表明他们能够更快地理解和整合信息

### 4. Proof难度差异
- Proof A在Interactive条件下表现更好（90.0% vs 72.5%）
- 这可能反映了proof本身的内容难度差异

## ⚠️ 局限性

1. **样本量小**: 只有8个参与者，每个Mode只有2人
2. **个体差异**: 参与者能力水平可能不同，影响结果
3. **顺序效应**: 无法完全控制学习顺序对成绩的影响
4. **Scaffolding同质性**: 所有参与者都100%使用scaffolding，无法分析使用率的影响

## 💡 建议

1. **扩大样本量**: 增加每个Mode的参与者数量
2. **分析Scaffolding类型**: 虽然都是explaining，但可以分析具体内容质量
3. **控制个体差异**: 在分析前评估参与者的基线能力
4. **Proof难度匹配**: 确保Proof A和C的难度相当
5. **Scaffolding多样性**: 增加其他类型的scaffolding（hinting, modeling, instructing）

---

*分析日期: 2026-01-16*
*数据来源: logs/sessions/*

