# Round 18 实验报告：从 3.52 到 3.80 的开发集发现与边界

## 1. 研究问题

本阶段研究的核心问题不是“能否在同一套题上继续挤出 0.02 分”，而是：

> 一个带有显式记忆、分支搜索、机制审查和失败保留的研究系统，能否在不查看最终未见评估的前提下，持续提出、验证并累积可解释的预测改进？

系统在每层最多提出 16 个 child，按开发集结果与机制差异保留最多 3 个候选，并把成功、失败和停止理由写回研究记忆。所有本报告中的分数都来自重复使用的 25 家公司、125 个目标的 Discovery 面板。最终未见评估没有打开，因此本文只报告 **in-sample / development evidence**，不声称已经证明跨公司泛化。

## 2. 实验设置

### 2.1 数据与评分

- 面板：25 家公司，125 个预测目标。
- 公司级得分范围：0–5；总分除以 25 得到平均分。
- 当前 3.80 对应 95/125 points：89 个 full-award、12 个 half-award、24 个 zero-award。
- `Discovery`：研究过程中反复使用的开发面板。
- `Strict`：同一开发面板上的更保守决策规则，不是独立 heldout。
- 最终 sealed evaluation：未打开、未用于选规则。

### 2.2 两条历史起点不能直接混为一条曲线

本项目包含两条作用不同的实验线：

1. **Advisor330 搜索线（3.30 root）**：用于研究 16-child、top-3 frontier 和记忆驱动的搜索行为。主序列共 14 层、224 个 child。
2. **Advisor352 候选线（3.52 root）**：用于复现并继续改进老师提供的强候选，最终达到 Discovery 3.80。论文的主要预测结果来自这条线。

因此，3.30→3.32 的搜索实验不能与 3.52→3.80 简单拼成一条分数曲线；前者主要回答“搜索系统怎样工作”，后者回答“预测候选提高了多少”。

## 3. 主要结果

### 3.1 分数演化

| 阶段 | Points | Mean | 相对变化 | 解释范围 |
|---|---:|---:|---:|---|
| 老师候选复现起点 | 88.0 | 3.52 | — | Discovery |
| 当前两小时研究段起点 | 92.5 | 3.70 | +4.5 / +0.18 | 早期增益尚未在本 checkpoint 内逐机制归因 |
| 最终 Discovery champion | 95.0 | 3.80 | +2.5 / +0.10 | 四个机制精确归因 |
| 最终 Strict branch | 93.0 | 3.72 | +2.5 / +0.10（相对 Strict 3.62） | 同一面板、更保守规则 |

从老师复现起点到当前 champion，观测增益为 **+7.0 points / +0.28 mean**。其中只有最后的 **3.70→3.80** 已通过逐机制消融完成精确归因；报告不会把更早的 +4.5 points 错写成同一组机制的效果。

### 3.2 最后 +2.5 points 的精确机制归因

| 机制 | 作用 | Prediction 边际分 | Strict 边际分 | 稳健性判断 |
|---|---|---:|---:|---|
| `complete_cash_financing_cost_components` | 补全现金融资成本的组成项 | +0.5 | +0.5 | 公开公式内较强 |
| `same_business_latest_period_cumulative_bridge` | 用同一业务、同一期间的累计恒等式补全 | +0.5 | +0.5 | 精确期间恒等式，较强 |
| `segment_gross_profit_seasonal_ratio` | 分部毛利的季节比例桥接 | +1.0 | +1.0 | 短历史，中等稳健 |
| `latest_increment_cumulative_bridge` | 用最近增量外推累计值 | +0.5 | +0.5 | 最弱；短历史、方向不稳定 |
| **合计** |  | **+2.5** | **+2.5** | 精确加总 |

这四项在 Prediction 和 Strict 两个分支上都贡献同样的 +2.5 points，说明最后一段提升并不是只靠放宽规则得到。但后两种短历史机制仍需在新公司或新时期验证，不能因为开发集加分就视为可泛化规律。

## 4. 补充的 in-sample 实验

### 4.1 16-child 搜索的完整行为

主搜索序列包含 **14 个完整层级、224 个 child evaluation**：

- 只有 1/14 个层级超过自己的 parent；
- 13/14 个层级没有产生新 champion；
- 224 个 child 的分数分布为：107 个 3.32、67 个 3.30、25 个 3.28，其余 25 个低于 3.28；
- Level 2 产生唯一一次推进：3.30→3.32；此后 12 个完整层级没有再超过 3.32。

这个结果否定了一个简单说法：“只要每层开 16 个 child，分数就会自然持续上升。”更准确的解释是：宽搜索提供覆盖，但真正的提升取决于是否提出了正确、可验证的新机制。

### 4.2 Search width 的顺序前缀诊断

我们对两个已冻结的 16-child 序列做了不重排的 prefix 分析：

| 已观察 child 数 | 1 | 2 | 4 | 8 | 16 |
|---|---:|---:|---:|---:|---:|
| 无 prior memory | 3.28 | 3.30 | 3.30 | 3.30 | 3.30 |
| memory-guided redesign | 3.32 | 3.32 | 3.32 | 3.32 | 3.32 |

winning mechanism 在 memory-guided Level 2 的第一个 child 就已出现。因此，这个诊断不能证明 16 比 3 或 8 更好；它只说明 16-child 容量没有妨碍覆盖。真正的 width claim 仍需要固定候选生成器、随机化 child 顺序并重复多次。

### 4.3 No-memory pilot

新增的无 prior-memory pilot 从 3.30 root 重放一个预先冻结的 16-child 层：

- 11 个 child 得 3.30；
- 5 个 child 得 3.28；
- best = 3.30，无提升；
- provider call = 0，成本 = 0，heldout 未打开。

历史上的 memory-guided 后续层 best = 3.32。但它不仅看到失败记忆，也把候选重新设计为 conditional gates。因此当前证据是：

> “无记忆搜索未提升，而使用历史失败信息重构搜索后出现 +0.02。”

它**不能**被写成“memory 单独导致 +0.02”。严格消融必须让 researcher、候选生成和顺序完全相同，只改变是否可见 prior trajectory memory。

### 4.4 Top-3 frontier 的作用

14 层共保留了 42 个 top-3 branch slots。它的直接作用是保存机制多样性和失败信息，而不是改变当前 top-1 champion 的分数。现有数据中没有反事实证明 top-3 比只保留 top-1 得分更高。因此论文中应把 top-3 描述为 **search capability / diversity mechanism**，而不是已经验证的 prediction improvement。

## 5. 3.80 之后的机制实验

| 实验 | Discovery 结果 | 成本 | 结论 |
|---|---:|---:|---|
| 广泛替换为新公开证据 | 3.74 | $6.0909425 | 43 个 target 改动，3 家公司下降，0 上升；停止 |
| 选择性多文件新颖度 gate | 3.80 | $0 | 消除了损失，但只产生 2 个 score-effective change；安全证据，不是提升 |
| prompt-only amount consistency | 3.74 | $4.1425825 | 复现同样的三家公司损失；自然语言约束不足 |
| machine-verified amount proof | 3.80 | $3.5275100 | 125/125 保留 parent；安全但过度保守 |
| bounded direct candidate selection | 3.80 | $3.5519675 | 有 668 个 bounded candidates，但 125/125 仍选 parent |
| public guidance / seasonal / growth bridges | 3.74–3.80 | $0 | growth tie；其余下降 |
| family-consensus bridge | 3.78 | $0 | 伤害 1 家公司；共享偏差不是独立证据 |
| historical walk-forward methods | 3.76–3.78 | $0 | 两个历史窗口获胜仍未抵御结构突变 |

3.80 研究阶段之后的总模型成本为 **$17.3130025**，新增 Discovery advance 为 **0**。这不是预测进步，但形成了三个重要负结论：

1. 新公开证据不能直接替换已有 ensemble prediction；
2. verifier 能保证“有依据”，不能保证“对未来更准”；
3. 短期 walk-forward 成功不等于当前 regime 稳定。

这些负结果支持在 3.80 冻结 pilot checkpoint，而不是继续对同一开发面板做邻域调参。

## 6. 当前 evidence geometry

当前 95/125 points 由 89 full、12 half、24 zero 构成。理论剩余 headroom 是 30 points，但所有 36 个非满分 target 都已有明确 disposition。继续在同一面板上只看 reward 修改这些 target，会越来越接近 reward hacking，而不是新科学发现。

因此下一次重新打开某个 target，应至少满足一个预先声明的条件：出现新的公开组成项、新事件、更长且同定义的历史，或一个不使用当前 target reward 的独立验证信号。

## 7. 可以与不可以写进论文的 claim

### 当前证据支持

- 在重复使用的 Discovery 面板上，候选从 3.52 提高到 3.80。
- 最后的 3.70→3.80 可由四个局部机制精确加总解释。
- 记忆驱动的搜索重构与一次 +0.02 advance 同时出现，但 memory-only effect 尚未隔离。
- 16-child 搜索提供覆盖；大量 child 和模型调用本身不保证提升。
- 3.80 之后的系统性负实验产生了可执行的停止规则和机制边界。

### 当前证据不支持

- 3.80 会在未见公司上保持；
- memory 单独提高准确率；
- 16-child 比较窄的搜索更优；
- top-3 retention 提高预测分数；
- 3.80 之后的工程完整性等于研究提升；
- Strict 3.72 是独立 heldout 结果。

## 8. 论文下一阶段建议

1. 冻结 3.80 为 pilot checkpoint，不继续看同一面板追 3.82。
2. 预注册主 claim：memory 是否提高机制发现效率与最终预测质量。
3. 建立 matched memory ablation：固定 researcher、候选生成器、随机种子、顺序和预算，只切换 memory visibility。
4. 建立 matched width ablation：例如 3 / 8 / 16 child，使用同一候选池的随机顺序和重复试验。
5. 单独消融 top-3 retention：top-1 only 与 top-3 frontier，在相同总 evaluation budget 下比较。
6. 对四个已接受机制做 leave-company-out 或时间切分复现，尤其关注两个短历史规则。
7. 完成一次不读取结果的 dry run 后，最后只打开一次真正未见的 evaluation。
8. 每轮同步记录成本、候选数、被接受机制、失败原因和停止决策，形成论文 evidence table。

## 9. 可重复证据

- 机器可读审计：[`in-sample-paper-audit.json`](in-sample-paper-audit.json)
- 可读审计摘要：[`in-sample-paper-audit.md`](in-sample-paper-audit.md)
- no-memory pilot：[`NO-MEMORY-ABLATION-PILOT-20261204.md`](NO-MEMORY-ABLATION-PILOT-20261204.md)
- 完整 target map：[`target-mechanism-map.md`](target-mechanism-map.md)
- review checkpoint：[`REVIEW-CHECKPOINT-20261204.md`](REVIEW-CHECKPOINT-20261204.md)
- 完整 trajectory：[`../logs/EVOLUTION-TRAJECTORY.md`](../logs/EVOLUTION-TRAJECTORY.md)

审计可由 `tools/earnings_insample_paper_audit.py` 从冻结的 aggregate result、消融收据和 append-only event log 重新生成。该过程不读取 sealed evaluation，也不输出私有 target answer。
