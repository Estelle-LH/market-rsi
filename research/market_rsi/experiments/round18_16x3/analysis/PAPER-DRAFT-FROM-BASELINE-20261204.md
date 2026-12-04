# 从证据检索到自迭代预测：一个可审计的金融研究智能体

> 工作论文草稿。当前结果全部来自重复使用的 25 家公司、125 个目标开发面板；最终未见评估保持关闭。

## 摘要

大型语言模型可以检索财报、解释公开信息并给出数值预测，但单次调用的预测质量并不稳定。本文研究一个更困难的问题：模型能否像研究者一样，从过去实验的成功与失败中提出新机制、比较候选、保留有效规则，并在不反复查看最终测试集的情况下逐步改善预测。

我们构建了一个可审计的自迭代研究系统。系统将公开证据检索、证据到预测的转换、候选生成、树状搜索、评估和持久化记忆分开。每个搜索层最多提出 16 个 child，完整评估后保留一个 prediction champion，并暂时保留最多两个机制不同的 challenger；被剪枝的分支仍保存失败原因。下一轮读取这些结果，而不是从空白提示重新开始。

实验按三个彼此分开的阶段组织，而不是把所有分数拼成一条连续上升曲线。第一阶段建立 baseline：在同一 25 家公司、125 个目标上，`gpt-5.4`、`gpt-5.5` 和 `gpt-6.1-sol` 分别得到 2.48、2.66 和 2.96/5；后一次 `gpt-6.1-sol` 完整运行得到 3.00。随后 17 个早期候选大多仍在 3.0 附近波动，只有 3.12、3.14 和 3.18 被保留。第二阶段单独研究 tree search 与 memory：以一个外部冻结的 3.30 候选作为共同起点，14 个完整 16-child 层共评估 224 个 child，最好结果为 3.32；no-memory pilot 则未超过 3.30。因为两组候选生成也不同，这只能支持 memory 的待检验假设。第三阶段研究预测机制：另一个外部冻结候选提供 3.52 起点，后续候选达到 3.70；从 3.70 到 3.80 的 2.5/125 points 可以精确归因于四个局部机制。

在冻结 3.80 后，我们再单独检验 RAG。广泛使用新公开证据使得分降至 3.74；选择性 evidence gate 可以避免损失，但没有提高分数。系统从 94 个目标中提取出 707 个可验证公开数字候选，但这些事实通常不能直接回答未来预测。3.80 之后的模型实验花费 $17.31，没有产生新的开发集提升。结果表明：模型能力、搜索能力、检索覆盖和预测机制是不同变量，必须分别比较，不能把所有分数变化都称为系统自我改进。

当前工作提供了完整的开发集 pilot、机制归因和可复现实验轨迹，但尚未建立跨公司泛化结论。下一阶段将预注册 matched memory、retrieval、search-width 和 frontier-retention 消融，并在所有选择完成后仅打开一次最终未见评估。

## 1. 引言

金融预测是一类适合检验研究型智能体的任务。完成一项预测不仅需要语言理解，还需要找到正确公司的正确披露、识别指标和期间、处理累计值与单季值、判断历史规律是否仍适用于未来，并在证据不足时保持原预测。检索系统可能找到真实数字，但真实数字不一定是目标期预测；模型也可能给出合理解释，却在数值上更差。

现有 agent 系统常把成功定义为完成一次工具调用或生成一个答案。本文关注的是更长时间尺度上的研究能力：系统能否根据实验反馈改变下一轮研究策略，并区分以下三类变化：

1. **工程能力变化**：程序更稳定、日志更完整、执行成功率更高；
2. **研究能力变化**：系统更善于提出可检验假设、淘汰失败机制、选择下一轮方向；
3. **预测能力变化**：冻结候选在相同评分协议下获得更高分数。

这一区分非常重要。运行成功不等于预测变准，检索到更多材料不等于产生更好的预测，memory 文件增长也不等于系统学会了可复用能力。

本文的主要贡献是：

- 一个把证据检索、预测机制、搜索和记忆显式分开的自迭代研究架构；
- 一个把命名模型 baseline、tree/memory 研究和 prediction-mechanism 研究分开的实验设计；
- 对最后 3.70→3.80 提升的四机制精确归因；
- 224 个 child 搜索、no-memory pilot 和 RAG 负实验所揭示的机制边界；
- 一套把失败、成本和停止理由纳入论文证据的审计方法。

## 2. 任务与评估协议

### 2.1 预测任务

开发面板包含 25 家公司，每家公司 5 个数值预测目标，共 125 个目标。每个目标根据冻结评分规则获得 0、0.5 或 1 point；公司得分为五个目标之和，最终 mean 是 25 家公司等权平均，范围为 0–5。

这种评分具有明显的阶梯性。一个数值发生小幅变化，可能完全不改变 point；另一个相似变化可能跨过边界，改变 0.5 point。因此，本文同时记录 target change、company-level higher/lower/tied 和总 points，避免把“大量输出变化”误解为“预测提升”。

### 2.2 数据边界

本文区分三种评估状态：

- **Discovery**：反复使用的 25-company 开发面板，用于提出和筛选机制；
- **Strict**：同一开发面板上的更保守选择规则，不是独立测试集；
- **Sealed evaluation**：最终未见评估，只能在研究方案、候选和分析代码全部冻结后打开一次。

本稿所有分数均属于前两类。sealed evaluation 尚未打开，因此当前贡献是 development evidence，而不是最终泛化结论。

## 3. 从 3.00 baseline 开始：为什么需要自迭代

### 3.1 Plain model baseline

2026 年 10 月 8 日完成的标准化历史 batch 覆盖 50 家公司、250 个目标，并在相同 harness、scorer 与 `xhigh` effort 下比较了三个命名模型。为了与后续 evolution 使用的开发面板严格对齐，我们重新取出其中同一组 25 家公司、125 个目标，并保持固定 25-company 分母：

| Model | Snapshot / API model | Points | Mean | Completion |
|---|---|---:|---:|---:|
| `gpt-5.4` | `gpt-5.4-2026-03-05` | 62/125 | **2.48** | 24/25；1 个失败按 0 计入固定分母 |
| `gpt-5.5` | `gpt-5.5-2026-04-23` | 66.5/125 | **2.66** | 25/25 |
| `gpt-6.1-sol` | `gpt-6.1-sol` | 74/125 | **2.96** | 25/25 |

在原始 50-company 全面板上，三个模型分别得到 2.15、2.29 和 2.64。两个口径的排序一致，但论文后续使用 25-company 口径，因为它与 evolution trajectory 的公司集合完全相同。

后来一次新鲜的 `gpt-6.1-sol` 完整 baseline 得到 75/125，即 **3.00/5**。历史 2.96 与新鲜 3.00 之间只有 1/125 point，且模型与算法未发生可归因变化，因此本文把这 +0.04 视为运行/provider 方差。这个模型对比说明两件事：第一，模型选择确实重要，固定面板上从 `gpt-5.4` 到 `gpt-6.1-sol` 相差 0.48 mean points；第二，即使最强 plain model 也只在约 3.0，后续 3.80 不能由换模型单独解释。

在命名模型 baseline 之后，我们还运行了多个 model/policy 候选版本。17 个早期候选的结果如下：

| Round | Candidate | Decision |
|---:|---:|---|
| 1 | 3.12 | adopt |
| 2 | 3.08 | reject |
| 3 | 2.94 | reject |
| 4 | 3.14 | adopt |
| 5–8 | 3.12, 3.08, 3.02, 3.04 | reject |
| 9–12 | 2.94, 3.14, 2.92, 2.96 | reject |
| 13–16 | 3.06, 3.10, 3.08, 3.10 | reject |
| 17 | 3.18 | adopt |

这些候选的均值为 3.06，中位数为 3.08，16/17 不超过 3.14。换句话说，大多数“改进”只是围绕 3.0 波动；有效推进很少，而且不是单调发生。系统需要记住哪些机制已经失败，并把 parent 与新 child 分开，否则很容易把一次较差的候选误当成新的起点。

### 3.2 复现与真实提升的区别

历史 Round 17 champion 得分为 3.18。相同冻结候选在后来一次完整复现中得到 3.24。由于候选、面板和算法没有变化，这个 +0.06 被记录为 provider/run variance，而不是算法改进。

这一案例建立了本文的归因原则：只有当可识别机制发生变化、候选事先冻结、评估完整且分数相对实际 parent 提高时，才记录 prediction discovery improvement。

### 3.3 为什么后文会出现两个外部候选

早期主线在 3.18 后没有自然连续地产生 3.30 或 3.52。后文使用的两个更强候选来自老师独立提供的可复现代码包。本文把它们称为**外部冻结起点**：先在本地完整复现其分数，再从该固定 parent 开始新的受控实验。它们的作用类似两套不同的实验材料，而不是本文系统自主搜索出来的中间节点。

两个外部起点服务于不同问题，不能首尾相接：

- **3.30 起点**只用于研究 tree search 和 memory。问题是：在同一 parent 上，16-child 搜索能否发现有效机制，历史失败信息是否改变搜索效率？
- **3.52 起点**用于研究具体 prediction mechanisms。问题是：局部、可解释的财务规则能否在强 parent 上继续增加正确 target？

因此，本文不主张存在一条 `3.18→3.30→3.52→3.80` 的自主进化曲线。真正可以归因的比较必须写成“某个固定 parent，加上一个明确改变，得到一个完整结果”。

## 4. 方法：一个可审计的自迭代研究系统

### 4.1 系统分工

系统包含五个逻辑层：

1. **证据检索层（RAG）**：从公开 SEC/搜索材料中返回带来源和时间边界的 evidence spans；
2. **预测层**：将证据转换为目标期预测，或选择保留 parent；
3. **研究层**：根据上一轮结果提出机制假设和候选；
4. **搜索层**：每层最多生成 16 个 child，完成后选择 champion 与有限 challengers；
5. **记忆层**：保存已验证机制、失败边界、成本和下一轮使用条件。

这些层分开是为了归因。若一个 child 同时更换检索、预测公式、模型和选择门槛，即使分数提高，也无法知道原因。

### 4.2 16-to-3 tree search

每个搜索层最多包含 16 个预先声明的 child。所有 child 完成后：

- 最高分且满足完整性要求的候选可以成为 champion；
- 最多两个机制不同的 challenger 暂时保留；
- challenger 不是第二、第三个永久模型，而是下一层的临时探索父节点；
- 如果后续没有独特信息价值，旁枝会被剪掉；
- 被剪掉的分支仍保存 terminal lesson，防止重复失败。

因此，树的目标不是无限增长，而是“短期发散、证据驱动地聚拢”。

### 4.3 Memory 如何影响下一轮

Memory 不保存隐藏答案，而是保存可复用的研究结论，例如：

- 全局缩放在低覆盖目标上有害；
- 新公开证据不能直接替换 ensemble parent；
- 历史值即使可验证，也可能不是未来预测；
- 两个 walk-forward 窗口获胜仍可能遭遇 regime break。

研究层读取这些结论后改变下一轮候选设计。Memory 的价值应通过 matched ablation 衡量，而不能通过“记忆文件越来越长”衡量。

### 4.4 RAG 在演化中的位置

RAG 是可演化模块之一，但不是系统记忆本身。一次 RAG 分支可以改变 query、ranking、evidence gate 或 evidence-to-forecast bridge；每次只改变一个可识别部件。检索结果必须带有实体、指标、期间、单位、来源和 as-of cutoff，未通过验证时自动保留 parent。

本文把 RAG 分为三个指标：检索覆盖、证据正确性和预测价值。前两项通过并不意味着第三项通过。

## 5. 实验结果

### 5.1 三个阶段回答三个不同问题

| 实验阶段 | 固定起点 | 实验动作 | 观察结果 | 能回答的问题 |
|---|---:|---|---:|---|
| A. Baseline 与早期演化 | plain `gpt-6.1-sol` 3.00 | 17 个 model/policy 候选 | 保留 3.12、3.14、3.18 | plain model 之上是否存在早期可重复改进 |
| B. Tree 与 memory pilot | 外部冻结候选 3.30 | 14 层 × 16 child；另做 no-memory pilot | memory-guided best 3.32；no-memory best 3.30 | 搜索宽度和历史信息是否值得正式消融 |
| C. Prediction mechanism discovery | 外部冻结候选 3.52 | 逐步加入局部、可检查的财务机制 | 中间 parent 3.70；最终 3.80 | 哪些具体机制真正改变 target points |

阶段 A 是历史主线；阶段 B 和 C 是两个并行研究分支。外部起点的分数只说明实验从哪里开始，不能算作系统自身的 improvement。阶段 C 中 3.52→3.70 汇集了先前若干候选变化，当前证据没有把每一项贡献完全隔离，因此本文不对这一段作精确机制归因；精确归因只从冻结的 3.70 parent 开始。当前最强的开发集候选是阶段 C 的 3.80；更保守的 Strict branch 为 3.72，但仍使用同一开发面板，不是 heldout。

### 5.2 最后的 +2.5 points 来自什么

3.70→3.80 的 +2.5 points 可由四个局部机制精确加总：

| Mechanism | Prediction | Strict | 证据强度 |
|---|---:|---:|---|
| 完整现金融资成本组成项 | +0.5 | +0.5 | 公开公式内较强 |
| 同业务、同期间累计恒等式 | +0.5 | +0.5 | 精确期间恒等式 |
| 分部毛利季节比例 | +1.0 | +1.0 | 短历史，中等 |
| 最近增量累计桥接 | +0.5 | +0.5 | 短历史，最弱 |

前两项更接近可迁移的结构规则；后两项依赖少量时间点，需要在新公司或新时期验证。

### 5.3 Search 并不会自动改善

阶段 B 的主搜索包含 14 个完整层级、224 个 child。只有 1/14 层超过自己的 parent；Level 2 从 3.30 提高到 3.32，此后 12 个完整层级没有再超过 3.32。224 个 child 中，107 个得 3.32、67 个得 3.30、25 个得 3.28，其余更低。

这说明 16-child 是容量上限，不是每轮必须填满的配额，也不是自动提高分数的机制。有效提升取决于是否提出了新的、可验证的预测机制。

### 5.4 Memory pilot

无 prior-memory pilot 的 16 个 child 中，11 个得 3.30、5 个得 3.28，best 为 3.30。历史 memory-guided redesign 的 best 为 3.32，而且 winning mechanism 在第一个 child 已出现。

该比较支持“历史失败信息帮助重新设计搜索”的假设，但不支持 memory-only 因果结论，因为 memory-guided 条件同时改变了候选机制。正式实验需要固定 researcher、候选生成器、顺序和预算，只切换 memory visibility。

### 5.5 RAG 实验

| RAG / evidence experiment | Score | 结论 |
|---|---:|---|
| 广泛新公开证据替换 | 3.74 | 43 个 target 改动；3 家公司下降，0 上升 |
| 选择性 evidence gate | 3.80 | 避免损失，但没有加分 |
| Prompt-only amount consistency | 3.74 | 语言约束没有阻止错误替换 |
| Machine-verified proof | 3.80 | 125/125 abstain；安全但过度保守 |
| 707 bounded public candidates | 3.80 | 检索成功，未来预测价值不足 |
| Guidance/seasonal/growth bridge | 3.74–3.80 | growth tie，其余更差 |
| Historical walk-forward | 3.76–3.78 | 历史胜出未抵御结构变化 |

RAG 的主要发现不是“检索没有用”，而是检索层与预测层必须分开评估。正确的公开数字通常描述当前或历史状态；将它变成未来预测需要额外的机制和稳定性假设。

### 5.6 3.80 之后为什么停止

当前 3.80 对应 89 个 full-award、12 个 half-award、24 个 zero-award。所有 36 个仍有 score headroom 的 target 都已有明确 disposition。3.80 之后的模型实验花费 $17.3130025，没有产生新的 Discovery advance。

继续在同一面板上根据 reward 调整这些 target，会逐渐从机制研究变成 reward tuning。因此 3.80 被冻结为 pilot checkpoint。

## 6. 消融计划

当前结果提示 memory、RAG、search width 和 top-3 frontier 可能有作用，但尚未被完全隔离。论文下一阶段采用以下 matched matrix：

| Factor | Control | Treatment | 必须固定的变量 |
|---|---|---|---|
| Memory | no prior trajectory | frozen prior trajectory | researcher、candidate generator、seed、budget |
| RAG | no/fixed evidence | improved retrieval/ranking | predictor、prompt、selection gate |
| Width | 3 or 8 child | 16 child | candidate pool、random order、total budget |
| Frontier | top-1 only | top-3 diverse | total evaluations、memory policy |

主要指标不仅包括最终 score，还包括达到第一个有效机制所需的 child 数、模型成本、重复失败率、候选多样性和被接受机制的跨切分稳定性。

## 7. 讨论

### 7.1 有效的 evolution 是稀疏的

横跨三个实验阶段，多数 child 没有提高各自 parent 的分数。系统的价值不应由“每轮都变好”衡量，而应由以下能力衡量：少数有效机制能否被识别并保留，失败是否减少下一轮无效搜索，以及冻结候选是否在自己的受控比较中稳定更强。

### 7.2 机制解释比单一分数更重要

同一开发集可以被反复优化，因此 3.80 本身不足以成为论文贡献。更重要的证据是：最后 +2.5 points 可以精确归给四个机制；大量 RAG 和 walk-forward 负结果有预先声明的规则；未见评估仍保持关闭。

### 7.3 当前最大的科学缺口

当前最大的缺口不是 harness 能否运行，而是 matched causal evidence 与 out-of-sample evidence。Memory、RAG、16-child 和 top-3 都需要单独消融；四个有效机制需要跨公司或跨时间验证；最终 sealed evaluation 只能在所有选择结束后打开一次。

## 8. 局限性

- 所有主要分数来自一个重复使用的开发面板；
- Strict branch 与 Discovery 使用相同公司，不是独立测试集；
- 命名模型表来自一次历史 matched batch，模型 snapshot 日期不同，且没有 repeated seeds；它是 baseline 比较，不是 foundation model 的因果排名；
- `gpt-5.4` 在 25-company 子集有一个失败运行，本文将其按 0 保留在固定分母，而不使用只看完成样本的均值；
- 3.18→3.24 是运行方差，不能加入算法增益；
- 两个短历史机制可能依赖特定公司和时期；
- 当前 no-memory pilot 与 memory-guided run 的候选生成不同；
- 评分以 0/0.5/1 为阶梯，可能隐藏小幅数值变化；
- 3.80 之后的大量负结果可能已使研究者对该开发面板形成隐性知识。

## 9. 下一步与最终评估协议

1. 冻结当前 paper claim、3.80 champion、分析代码和全部 baseline；
2. 完成 matched memory、RAG、width 和 frontier 消融；
3. 对四个有效机制做 leave-company-out 或时间切分复现；
4. 运行一次不读取结果的 end-to-end dry run；
5. 预注册成功指标、统计方法和失败处理；
6. 最后只打开一次 sealed evaluation；
7. 无论结果是否提高，都保留完整成本、决策和机制轨迹。

## 10. 当前结论

开发集证据支持三个层次不同的结论。第一，plain model 的能力影响 baseline，但三个命名模型中最强者仍只在约 3.0。第二，在 3.30 外部冻结起点上的大量 tree search 很少产生有效推进，memory 的独立作用仍需 matched ablation。第三，在 3.52 外部冻结起点上，少数可解释的财务机制最终形成了 3.80 候选，其中最后 3.70→3.80 可以逐项归因。由此得到的核心发现不是“一条系统从 3.00 自动成长到 3.80”，而是：可审计的研究系统能够区分模型升级、外部起点、运行方差和自身机制改进，并保存少数有效发现与大量负结果。最终泛化结论仍需要 matched ablation 和一次未见评估。

## 证据索引

- Baseline audit：[`baseline-trajectory-audit.json`](baseline-trajectory-audit.json)
- Named-model baseline audit：[`named-model-baseline-audit.json`](named-model-baseline-audit.json)
- Round 18 in-sample audit：[`in-sample-paper-audit.json`](in-sample-paper-audit.json)
- 完整实验报告：[`PAPER-EXPERIMENT-REPORT-20261204.md`](PAPER-EXPERIMENT-REPORT-20261204.md)
- No-memory pilot：[`NO-MEMORY-ABLATION-PILOT-20261204.md`](NO-MEMORY-ABLATION-PILOT-20261204.md)
- Target mechanism map：[`target-mechanism-map.md`](target-mechanism-map.md)
- Evolution trajectory：[`../logs/EVOLUTION-TRAJECTORY.md`](../logs/EVOLUTION-TRAJECTORY.md)
