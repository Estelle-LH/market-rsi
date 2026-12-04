# 从 3.00 到 3.80：自迭代研究系统的开发集实验报告

## 摘要

本实验研究一个面向公司财务预测的自迭代系统：系统从一个固定模型产生的预测出发，读取上一轮结果，提出若干可检验的研究假设，生成候选预测，再由固定评分器决定保留或拒绝。我们关心的不是“能否在同一数据上不断调高分数”，而是三个更具体的问题：树形搜索是否能找到有效预测改动；历史 memory 是否能让下一轮提出更好的候选；哪些预测机制能够以可解释、可复现的方式带来增益。

在固定的 25 公司、125 目标开发面板上，纯 gpt-6.1-sol baseline 为 3.00。早期 17 个候选中只有 3 个被保留，champion 依次达到 3.12、3.14 和 3.18。老师提供的两个独立候选被作为外部实验根导入：3.30 根用于检验 16-child tree 与 memory，产生一个 3.32 的选择性 gate；3.52 根用于预测机制研究，后续形成 3.70 整合 checkpoint，并通过四个单目标机制依次达到 3.72、3.74、3.78 和 3.80。新的干净重跑在零模型调用、零费用条件下复现了所有登记分数。

证据支持的主要结论是：小范围、会计关系明确、具备 abstain 条件的预测修正优于大范围答案替换；16-child 搜索可以发现增益，但成功率很低；memory 的独立因果作用仍未建立；3.80 是重复开发面板上的 Discovery champion，不是未见公司上的泛化结果。

## 1. 研究问题与假设

系统的基本循环是：

```text
冻结 parent
   ↓
读取上一轮反馈与 memory
   ↓
提出 0–16 个机制不同的 child
   ↓
在固定 Discovery 面板评分
   ↓
保留唯一 prediction champion；最多保留 3 个机制 challenger
   ↓
记录 work / 不 work，进入下一层
```

本报告检验三个假设：

**H1：有界树形搜索能够找到优于单一路径搜索的预测改动。** 每层允许最多 16 个 child，并保留少量机制不同的 challenger，以减少一次错误选择造成的路径锁死。

**H2：结构化 memory 能提高后续搜索质量。** memory 不保存“某个答案应该是多少”，而保存机制何时工作、何时失败、下一轮应该检验什么。

**H3：局部、可核对的财务机制比广泛答案替换更可靠。** 有效候选应尽量只改变一个预先声明的预测，并能通过公开披露中的期间恒等式、组件对账或稳定历史关系解释。

## 2. 数据、评分与证据等级

实验面板包含 25 家公司，每家公司 5 个目标，共 125 个目标。每家公司最高 5 分，报告 25 家公司的等权平均：

```text
mean = total points / 25
3.00 = 75 / 125
3.80 = 95 / 125
```

这个面板被反复用于开发，因此所有结果都属于 **Discovery**。额外 heldout 面板保持封存。

本次重跑将证据分为三类：

- **RECOMPUTED**：重新运行冻结代码与原评分器，得到相同分数；
- **REPLAYED**：从冻结预测、比较行和哈希重新聚合历史结果；
- **IMPORTED**：由老师提供的独立根，经过哈希与评分器核验，但不是上一节点自动生成。

这种区分防止把外部候选、运行波动或工程修复误写成自主学习。

## 3. Baseline 与早期 17 轮搜索

同一 25 公司面板上的固定模型结果为：gpt-5.4 2.48、gpt-5.5 2.66、历史 gpt-6.1-sol 2.96、fresh gpt-6.1-sol 3.00。模型升级解释了一部分基线差异，但不能解释后续 3.80。

从 3.00 出发的 17 个候选分数为：

```text
3.12, 3.08, 2.94, 3.14, 3.12, 3.08, 3.02, 3.04,
2.94, 3.14, 2.92, 2.96, 3.06, 3.10, 3.08, 3.10, 3.18
```

只有 Round 1、4、17 被采用：

| 节点 | 分数 | 决策 | 解释 |
|---|---:|---|---|
| baseline | 3.00 | 起点 | 固定 gpt-6.1-sol 完整 25 公司运行 |
| Round 1 | 3.12 | KEEP | 首个超过 baseline 的完整候选 |
| Round 4 | 3.14 | KEEP | 超过 3.12，更新 incumbent |
| Round 17 | 3.18 | KEEP | 超过 3.14，成为早期 champion |

其余 14 个候选均被拒绝。它们测试了不同研究行为、H activation/abstention、acquisition/provenance/history gate 和固定 Source 诊断。失败的主要模式是：工具实际被使用但预测没有改善；研究覆盖变多但产生错误替换；候选比直接 parent 稍好、却仍低于全局 incumbent。

早期 round 往往同时改变多个因素，因此这里能复现“哪个候选赢了”，不能把 3.00→3.18 的每个增量归因给一个单独机制。

## 4. 16-child tree 与 memory 实验

老师提供的 3.30 候选作为独立根导入。其固定 paired control 从 3.24 提高到 3.30；这不是 3.18 自动演化出的后继。

干净重跑得到：

| 层 | 候选数 | 最好分数 | 结果 |
|---|---:|---:|---|
| Root | — | 3.30 | IMPORTED / RECOMPUTED |
| Level 1 | 16 | 3.30 | 11 个持平、5 个为 3.28；保留 parent |
| Level 2 | 16 | **3.32** | 一个 child 增加 0.5 point；advance |

Level 2 的有效规则只在两个条件同时满足时应用 0.75 gain：搜索证据指向的变化方向与原模型 family center 相反，并且 evidence coverage 至少为 0.75。这个 gate 只改变 5 个目标，使一家公司增加 0.5 point，其他 24 家不变。

之后对 blend、quantile、target-kind、文件数量、evidence concentration、form/recency/novelty 和 family anchor 的搜索均未超过 3.32。部分规则改变了几十个预测却没有得分变化，部分直接下降。

这支持 H1 的弱版本：有界树搜索确实找到过单一路径未必会提出的改动，但 14 个完整 16-child 层、224 个 child evaluation 只产生一次 parent advance，搜索效率仍低。

无 memory pilot 的 16 个 child 中，11 个为 3.30、5 个为 3.28；memory-guided Level 2 为 3.32。但两次实验的 candidate generator 也不同，因此 H2 仍未得到因果确认。需要在相同 generator、相同随机性和相同宽度下只切换 memory visibility。

## 5. 从 3.52 根到 3.80 的预测机制轨迹

老师的 3.52 包在干净临时目录中从零解压并重新运行，原 Round 17 scorer 得到 88/125，即 3.52；provider calls 为 0。它只改变 Advanced Oxygen Technologies 的 4 个预测。

后续项目形成 3.70 整合 checkpoint。3.52→3.70 的 4.5 points / 0.18 mean 增益有冻结结果，但没有逐项 one-factor checkpoint，因此本报告不为这段变化指定单一机制。

3.70 之后的四步均为单目标、累积 parent-child 改动：

| Step | Parent | 机制 | 实测分数 | 增量 | 研究判断 |
|---|---:|---|---:|---:|---|
| 1 | 3.70 | 从同定义累计披露恢复 latest increment | **3.72** | +0.02 | 局部保留；历史窗口仍少 |
| 2 | 3.72 | 完整枚举现金融资成本组件并对账 | **3.74** | +0.02 | 可迁移程序较强 |
| 3 | 3.74 | 同 segment 季节性 gross-profit ratio | **3.78** | +0.04 | 2/2 rolling wins，但只作 local rule |
| 4 | 3.78 | 同业务、同定义、非重叠期间精确拼接 | **3.80** | +0.02 | 最强机制；严格匹配 metric/entity/unit/horizon |

四步合计增加 2.5 points：92.5/125 → 95/125。每一步只改变一个预先声明的 target，并在看分数前冻结机制与候选，因此是当前最清楚的 evolution trajectory。

## 6. 哪些尝试不 work

达到 3.80 后，系统继续测试剩余 headroom：

| 尝试 | 分数 | 结论 |
|---|---:|---|
| 广泛替换 43 个目标的 fresh filing answers | 3.74 | harmful；新证据不应直接覆盖 champion |
| selective multi-filing gate | 3.80 | 安全但无增益 |
| prompt-only amount consistency | 3.74 | harmful；语言一致性不等于数值证明 |
| machine-verified amount proof | 3.80 | 125/125 abstain；过于保守 |
| 707 个 deterministic proposals | 3.80 | selector 全部保留 parent |
| family consensus gate | 3.78 | harmful |
| walk-forward extrapolator | 3.78 | 历史 wins 未抵御结构变化 |

这些负结果支持 H3：当前有效增益来自小范围、可审计的会计与期间关系；宽泛替换和粗粒度经验规则更容易伤害已有正确预测。

## 7. 干净重跑结果

统一重跑脚本在隔离临时目录中执行，结果为：

| 检查 | 结果 |
|---|---|
| baseline 与 17 个早期 round 哈希/聚合 | PASS |
| 3.30 fixed control | 3.24 → 3.30 |
| 3.30 Level 1 | best 3.30 |
| 3.30 Level 2 | best 3.32 |
| 3.52 ZIP 从零重建 | 3.52 |
| 3.70 frozen start | 3.70 |
| 四步 cumulative chain | 3.72 → 3.74 → 3.78 → 3.80 |
| strict final | 3.72 |
| provider calls / cost | 0 / $0 |
| heldout | 未打开 |

运行命令：

```bash
PYTHONPATH=tools python3.14 tools/earnings_clean_trajectory_replay.py \
  --plan research/market_rsi/experiments/round18_16x3/analysis/clean-trajectory-replay-plan.json \
  --repo-root . \
  --legacy-archive /path/to/edgar-population-20261016 \
  --artifact-root /path/to/self-evolving-v18-local/artifacts \
  --advisor352-zip /path/to/Round17-Coauthor-Harness-3.52.zip \
  --output clean-trajectory-replay.json
```

成功标准是输出 `replay_ok: true`。脚本不会调用模型，不会打开 heldout，只输出聚合分数和哈希核验。

一次直接在原 3.30 package 目录中的手工调用曾出现“重新生成预测与 frozen candidate 不一致”；同一 package 在统一脚本创建的隔离临时目录中重跑通过。这说明复现必须使用干净输出目录，不能复用可能残留中间文件的 package 工作目录。

## 8. 假设结论

**H1：部分支持。** 16-child tree 找到一个 3.30→3.32 的有效 gate，但大量 child 持平或失败。树宽度提供探索机会，尚未证明成本效率。

**H2：尚未确认。** memory-guided run 高于 no-memory pilot，但 candidate generation 不一致。下一步必须做 matched ablation。

**H3：在开发面板上得到支持。** 四个单目标、可核对机制带来 3.70→3.80；广泛替换和粗粒度规则普遍持平或下降。这个结论仍需未见公司的单次确认。

## 9. 限制与下一步

第一，25 公司面板被重复用于探索，3.80 可能包含开发集适配，不能当作泛化分数。第二，3.52→3.70 缺少逐步单因素归因。第三，外部 3.30/3.52 根必须保留 IMPORTED 标签。第四，公共 Git 仓库不包含私有 scorer；第三方完整复现需要独立加密 archive。

下一阶段不应继续在同一面板寻找 3.82。更有信息量的实验是：固定同一个 candidate generator 和 16-child 预算，随机重复若干 matched trials，只改变 memory 可见性；同时比较 width 1、3、16 和 top-k retention。所有决策阈值应在结果前注册。机制与搜索策略冻结后，只打开一次真正未见的 evaluation，以区分可泛化能力和 reward hacking。

## 10. 最终结论

项目已经从“很多分散的分数和工程记录”转化成一条可以重跑的研究轨迹。3.00→3.18 说明早期迭代成功稀疏；3.30→3.32 说明树搜索能找到小增益但效率有限；3.70→3.80 提供了四个最清晰的机制级增量。当前最可信的研究发现不是“系统已经普遍自我改进”，而是：**当搜索被限制为小范围、证据约束、可审计的财务机制时，闭环能够在固定开发面板上产生可复现的预测提升；memory 与未见公司泛化仍待严格实验。**
