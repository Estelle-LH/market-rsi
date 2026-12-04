# 从 3.00 到 3.80：可复现实验阶梯

## 1. 目标和事实边界

这是一份可以逐步核对、重放和质疑的实验记录。每一步都回答：父节点是什么、只改了什么、分数是多少、是否保留、什么 work / 不 work，以及重新计算还需要什么。

**不存在一条诚实的、完全自主生成的 `3.00 → 3.80` 单链。** 历史中有两个老师提供的外部根节点：

```text
主分数路径
3.00 → 3.12 → 3.14 → 3.18
                           \
                            [显式导入老师的 3.52 包]
                                       │
                     [3.52→3.70 的逐项归因仍不完整]
                                       │
                        3.70 → 3.72 → 3.74 → 3.78 → 3.80

并行 tree / memory 研究
[显式导入老师的 3.30 包] → 3.32 → 多轮失败/持平 → 停止
```

因此有三种不同的“复现”：

- **证据重放**：核验历史分数、决策、文件哈希和 trajectory；现在即可运行。
- **离线重新计算**：用老师的 3.30/3.52 包和私有 Round 17 scorer 重建预测并打分；不需要模型调用，但需要私有 bundle。
- **新的模型实验**：重新调用模型产生预测；会有 provider variance，必须使用新 run ID、账本和预算，不能冒充历史确定性复现。

这 25 家公司一直是重复使用的 development / Discovery panel。3.80 不是未见公司上的泛化结论；heldout 没有打开。

## 2. 固定实验口径

25 家公司，每家公司 5 个目标，共 125 个目标；每家公司最高 5 分：

```text
mean = total_points / 25
3.00 = 75 / 125 points
3.80 = 95 / 125 points
```

同一面板上的纯模型基线是：gpt-5.4 `2.48`、gpt-5.5 `2.66`、gpt-6.1-sol 历史运行 `2.96`、gpt-6.1-sol fresh baseline `3.00`。`2.96→3.00` 是运行波动，不是算法改进。

## 3. 第一阶段：3.00 到 3.18

多数早期 round 同时包含研究行为、提示、运行与候选变化，并非严格单因素实验。可以复现“哪个候选赢了”，不能强行把涨分归给一个机制。

| Round | 尝试的重点 | 候选分 | 决策 | work / 不 work |
|---:|---|---:|---|---|
| 0 | 固定 gpt-6.1-sol baseline，不做后处理 | **3.00** | 起点 | 75/125；后续都在同一面板比较。 |
| 1 | 第一份完整 25 公司候选；建立冻结、费用和比较记录 | **3.12** | **KEEP** | work：首次超过 baseline；具体因果机制未隔离。 |
| 2 | 第二候选，并保存 actual-R 行为 | 3.08 | REJECT | 低于 3.12；失败反馈保留，代码不 graft。 |
| 3 | 改变执行/Source 条件并记录 scheduling covariate | 2.94 | REJECT | Source 与调度同时变化，不能单因子归因。 |
| 4 | 在保存的 R/H 与 Source 条件下形成完整候选 | **3.14** | **KEEP** | work：超过 3.12；成为 incumbent，但仍非单因素证明。 |
| 5 | 固定 3.14 parent 的第一子候选 | 3.12 | REJECT | 不 work；parent 保持 3.14。 |
| 6 | 同一 parent 的第二子候选 | 3.08 | REJECT | 不 work。 |
| 7 | 同一 parent 的第三子候选 | 3.02 | REJECT | 不 work。 |
| 8 | 补齐失败公司并测试 frontier 候选 | 3.04 | REJECT | 运行完整不等于预测更好。 |
| 9 | H delivery、金融上下文与 continuation 限制 | 2.94 | REJECT | 只保留机制观察，不合入 losing H。 |
| 10 | H activation / abstention / decision 变体 | 3.14 | TIE / REJECT | 与 incumbent 持平；机制触发本身不算学习。 |
| 11 | 第二个 H 机制变体 | 2.92 | REJECT | 本阶段最低；作为边界证据。 |
| 12 | 第三个 H 机制变体 | 2.96 | REJECT | 比 Round 11 高，但仍低于 3.14。 |
| 13 | R acquisition、provenance、period、history gate | 3.06 | REJECT | 暴露 paging/period/hash bottleneck；不采用 losing R。 |
| 14 | 继续 acquisition/frontier 与 provenance gate | 3.10 | REJECT | 仍低于 3.14；保留 trade-off。 |
| 15 | fixed-source diagnosis 与 null activation | 3.08 | REJECT | 诊断有用，预测无提升；工程不记 research gain。 |
| 16 | R0748 extraction/research 候选 | 3.10 | REJECT | 高于直接 parent、低于 3.14 incumbent；只保留负面经验。 |
| 17 | 新完整候选，综合此前公开反馈 | **3.18** | **KEEP** | work：超过 3.14，成为早期 champion。 |

冻结的 3.18 候选 fresh rerun 得到 3.24。候选与面板没变，因此这是运行/provider variance，不登记为算法 `+0.06`。

17 个候选只有 Round 1、4、17 被采用；成功是稀疏的，其余 14 个负结果都应保留。

## 4. 第二阶段：3.30 到 3.32 的并行 tree / memory 研究

这条线从老师给的 `Round17-Coauthor-Harness-3.30.zip` 开始。包内 paired control 从 3.24 改到 3.30；它不是从 3.18 自动长出的下一轮。

每层最多生成 16 个 child，评分后最多保留 3 个不同机制供下一层探索；但 prediction champion 始终只有一个。

| Level | 尝试 | 最好分 | 决策 | 结论 |
|---:|---|---:|---|---|
| 1 | 16 个全局 evidence-correction 变体 | 3.30 | retain | 11 个持平、5 个 3.28；全局 shrinkage 正负抵消。 |
| 2 | direction-disagreement + coverage gate | **3.32** | **advance** | coverage≥0.75 且搜索方向与 family center 相反时使用 0.75 gain。 |
| 3 | agreement scaling / recombination | 3.32 | tie | 没跨过评分边界。 |
| 4 | conjunctive evidence consistency | 3.32 | tie | gate 更复杂，无新增得分。 |
| 5 | 小范围 robust blend | 3.32 | tie | 46 个预测变化但分数不变。 |
| 6 | 大范围 blend | <3.32 | stop | harmful。 |
| 7 | model-family quantile | <3.32 | stop | order statistics 不稳定。 |
| 8 | target-kind calibration | 3.32 | tie | 当前样本不可识别。 |
| 9 | upper-range target-kind | <3.32 | stop | harmful。 |
| 10 | filing quantity gate | <3.32 | stop | 文件数量不是可靠质量指标。 |
| 11 | evidence concentration gate | <3.32 | stop | concentration 不能稳定识别正确 revision。 |
| 12 | form/recency/novelty policy | ≤3.32 | stop | 持平或下降。 |
| 13 | broad forecast-family anchor | <3.32 | stop | 跨 family anchor 太粗。 |
| 14 | sparse family agreement | 3.32 | tie | 无新 gain，冻结分支。 |

无 memory 的 16-child pilot 是 11 个 3.30、5 个 3.28。memory-guided Level 2 得到 3.32，但 candidate generator 也变了，所以目前只能说“suggestive”，不能把 +0.02 因果归给 memory。

## 5. 第三阶段：老师的 3.52 根到 3.80

`Round17-Coauthor-Harness-3.52.zip` 是另一个外部根。它把前一 portfolio 的 86/125 改到 88/125（3.52），只改 Advanced Oxygen Technologies 的 4 个目标。包内有输入、冻结结果、scorer binding 和多层 prior。

后续存在整合 checkpoint `3.70`。**3.52→3.70 尚未逐一冻结成可归因的单因素 step**；必须标成 integration gap，不能说某一个机制产生了 +0.18。

从 3.70 起，四个增量有明确 parent 和变化：

| Level | Parent | 只改什么 | 改动 | 得分 | 决策 | 结论 |
|---:|---:|---|---|---:|---|---|
| 16 | 3.70 | latest-increment cumulative bridge | 1 target，+0.5 point | **3.72** | KEEP | 局部有效；两个 rolling window 只赢一个，暂不全局化。 |
| 17 | 3.72 | complete cash financing cost components | 1 target，+0.5 | **3.74** | KEEP | 组件与历史同口径总额 reconcile 才启用。 |
| 18 | 3.74 | same-segment seasonal gross-profit ratio | 1 target，+1.0 | **3.78** | KEEP | 2/2 rolling wins，但样本少，只保留 local rule。 |
| 19 | 3.78 | exact same-business period identity | 1 target，+0.5 | **3.80** | KEEP | metric/entity/unit/horizon 全匹配才可迁移。 |

3.70 的 92.5/125 增加 2.5 points 后变成 95/125，即 3.80。每次只改一个预先声明的 target，比早期 Round 1–17 更接近 one-change-at-a-time trajectory。

## 6. 3.80 后的负结果

| 尝试 | 结果 | 判断 |
|---|---:|---|
| broad fresh filing replacement，改 43 targets | 3.74 | harmful；新证据不能整体覆盖 champion。 |
| selective multi-filing gate | 3.80 | 安全但无增益。 |
| prompt-only amount consistency | 3.74 | harmful；语言一致性不是 proof。 |
| machine-verified amount proof | 3.80 | 125/125 保留 parent；闭环通但 proposal 过于保守。 |
| deterministic builder，707 proposals | 3.80 | selector 全选 parent；数量不等于质量。 |
| public forecast bridge，10/125 candidates | 3.80 | 最好持平。 |
| family consensus gate | 3.78 | harmful。 |
| walk-forward extrapolators | 3.78 | harmful。 |

共同规律是：小范围、可核对的会计/期间关系和明确 abstain 条件有效；大范围 answer replacement、粗粒度 family rule、prompt-only 一致性失败。

## 7. 当前机器的一键证据核验

在仓库根目录运行：

```bash
PYTHONPATH=tools python3.14 tools/earnings_reproduction_ladder.py verify \
  --manifest research/market_rsi/experiments/round18_16x3/analysis/reproduction-ladder-3.00-to-3.80.json \
  --legacy-archive /Users/estelle/.codex/worktrees/3c5e/self-evolving-v18-local/artifacts/edgar-population-20261016 \
  --external-package "/Users/estelle/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files/s864951415_829a/msg/file/2026-12/Round17-Coauthor-Harness-3.30.zip" \
  --external-package "/Users/estelle/Library/Containers/com.tencent.xinWeChat/Data/Documents/xwechat_files/s864951415_829a/msg/file/2026-12/Round17-Coauthor-Harness-3.52.zip"
```

它核验 checked-in audit/evidence/trajectory、Round 1–17 的 17 份原比较文件及两份老师 ZIP 的 SHA-256。

再运行：

```bash
PYTHONPATH=tools python3.14 -m unittest \
  tests.test_earnings_reproduction_ladder \
  tests.test_earnings_progress_log \
  tests.test_earnings_evolution_trajectory \
  tests.test_earnings_advisor330_discovery \
  tests.test_earnings_advisor330_level2 \
  tests.test_earnings_advisor352_transfer_gate
```

## 8. 重新计算两个外部根

### 8.1 3.30

解压 3.30 ZIP，准备私有 `round17-advisor-private-reproduction-20261128-v3.1` bundle：

```bash
BUNDLE="/path/to/round17-advisor-private-reproduction-20261128-v3.1"
python3 replay_and_score.py --bundle "$BUNDLE"
python3 coauthor.py apply --baseline evidence-predictions.json --output control.json
python3 coauthor.py score-ab --bundle "$BUNDLE" \
  --baseline evidence-predictions.json --candidate control.json
```

预期 paired control 3.24，revision 后 3.30。再用本仓库 `earnings_advisor330_discovery.py` 和 `earnings_advisor330_level2.py` 重放 16-child Level 1/2，预期最好 3.30 / 3.32。

### 8.2 3.52

解压 3.52 ZIP，准备私有 Round 17 v3.1 bundle：

```bash
python3 -B run.py --bundle "/path/to/round17-v3.1" --out predictions.json
```

预期 receipt：start `86/125`、final `88/125`、mean `3.52`、provider calls `0`。

### 8.3 3.70→3.80 的缺口

仓库保留四步机制工具、测试、trajectory 和最终 checkpoint 哈希。但第三方从零生成每个预测，还需要把 3.70 frozen parent、四步 target-local 输入和私有 scorer 以同一套相对路径打包。当前证据足够验证历史记录未被改，**还不足以只 clone 公共仓库就全量重算 3.70→3.80**。

## 9. 完成标准与当前状态

完整复现包必须满足：

1. 17 个早期比较文件哈希、分数和决策全部匹配；
2. 3.30/3.52 原包哈希匹配，并可用私有 bundle 得到登记分数；
3. 3.70 parent 和四个 one-target delta 有相对路径、哈希、输入、输出和 scorer receipt；
4. 3.52→3.70 要补齐逐步记录，或永久标为不可归因的 integration gap；
5. 失败 child 全部保留，不事后手改预测；
6. heldout 继续封存；3.80 只称 development-panel champion。

**当前状态：历史证据重放已具备；Round 1–17 和两份老师包在本机齐全；3.70→3.80 的第三方全量重算包仍需补齐相对路径资产；3.52→3.70 的逐步因果归因仍缺失。**
