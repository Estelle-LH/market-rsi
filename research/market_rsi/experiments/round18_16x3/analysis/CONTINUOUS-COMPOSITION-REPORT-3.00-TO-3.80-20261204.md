# 从 3.00 连续组合到 3.80：桥接实验报告

## 结论

本实验回答一个此前没有被直接检验的问题：已经登记的早期 3.18 候选、advisor330 证据修正规则、advisor352 局部机制和 3.80 冻结候选，能否在同一个预测父节点上连续组合，而不依赖外部根节点替换？

答案分为两部分：

1. 已冻结机制能够从历史 3.18 候选连续组合到 **3.46**；
2. 从 3.46 到原 3.80 checkpoint 仍需整体替换 **105/125** 个预测，因此这段不能称为自主 evolution 或机制归因。

```text
历史 Discovery（证据重放）
3.00 → 3.12 → 3.14 → 3.18

同一 3.18 父节点上的离线重新计算
3.18 → 3.24  selective evidence gate
     → 3.32  advisor installment mechanism
     → 3.38  eight-target integration block（实际改变5个目标）
     → 3.40  latest-increment bridge
     → 3.40  financing-components mechanism（无得分变化）
     → 3.44  segment seasonal ratio
     → 3.46  exact-period identity

仅用于测量剩余缺口
3.46 → 3.80  wholesale checkpoint import，替换105/125个预测
```

## 实验设计

固定同一 25 公司、125 目标开发面板和同一 Round 17 scorer。所有预测转换都在临时目录执行；只保存聚合分数和候选哈希。没有模型/API 调用，没有新增费用，没有打开 heldout。

实验包含四类操作：

- **REPLAYED**：重放 3.00→3.12→3.14→3.18 的历史 KEEP 决策；
- **RECOMPUTED TRANSFER**：把冻结的 advisor 规则应用到准确的 3.18 parent；
- **RECOMPUTED COMPOSITION**：按既有顺序组合冻结的局部机制；
- **IMPORTED TERMINAL CONTROL**：把剩余预测替换成原 3.80 checkpoint，仅测量未解释缺口。

## 结果

| 步骤 | Parent | Candidate | 实际变化 | 判断 |
|---|---:|---:|---:|---|
| advisor root rule 直接用于 3.00 | 3.00 | 3.00 | 20 targets | 不迁移；25家公司全部持平 |
| advisor root rule 用于 3.18 | 3.18 | 3.22 | 20 targets | 部分迁移；3升、1降、21平 |
| selective coverage/direction gate | 3.18 | **3.24** | 20 targets | 16-child 中12个3.24、4个3.22 |
| advisor installment mechanism | 3.24 | **3.32** | 4 targets | 一家公司改善，其余持平 |
| 3.52→3.70 integration block transfer | 3.32 | **3.38** | 5 effective targets | 三家公司改善；仍是 batch attribution |
| latest-increment bridge | 3.38 | **3.40** | 1 target | +0.5 point |
| financing-components mechanism | 3.40 | 3.40 | 1 target | score-neutral，不计 gain |
| segment seasonal ratio | 3.40 | **3.44** | 1 target | +1.0 point |
| exact-period identity | 3.44 | **3.46** | 1 target | +0.5 point |
| frozen 3.80 checkpoint import | 3.46 | 3.80 | 105 targets | 仅为缺口测量，不是研究提升 |

## 对研究假设的影响

### 1. advisor330 的收益依赖父节点

同一规则在 3.00 上改变 20 个预测但得分完全不变；在 3.18 上提高到 3.22；选择性 gate 则提高到 3.24。规则并非普适的固定加分器，它与 parent forecast 和 evidence geometry 存在明显交互。

### 2. 局部财务机制可以组合，但收益不完全可迁移

advisor installment mechanism、latest-increment、seasonal ratio 和 exact-period identity 在新的连续 parent 上仍保留正收益。financing-components 在原 3.72→3.74 路径上有效，但在新的 3.40 parent 上持平，说明局部机制也受 parent 状态影响。

### 3. 原 3.80 不是当前连续机制的自然终点

连续组合后仍有 105 个预测与 3.80 checkpoint 不同。把它们整体替换后当然可以复现 3.80，但这等同于导入另一套预测 portfolio。当前最强的可辩护表述是：**机制级连续组合从 3.18 推进到 3.46；3.46→3.80 仍是未解释的 portfolio gap。**

## 复现

运行：

```bash
PYTHONPATH=tools python3.14 tools/earnings_300_to_330_bridge.py \
  --baseline-source /path/to/TRAIN25-BASELINE-COMPLETE.json \
  --round17-source /path/to/TRAIN25-CLEAN-ROUND17-FINAL-COMPARISON.json \
  --advisor-package /path/to/Round17-Coauthor-Harness-3.30 \
  --bundle /path/to/round17-advisor-private-reproduction-v3.1 \
  --mechanism-chain /path/to/round18-advisor352-candidate-chain.json \
  --artifact-root /path/to/local-artifacts \
  --advisor352-published /path/to/Round17-Coauthor-Harness-3.52/published.json \
  --output /tmp/earnings-300-all-way.json
```

本实验是重复使用开发面板的 Discovery/composition analysis，不是未见公司确认，也不能用于声明 3.46 或 3.80 的泛化能力。
