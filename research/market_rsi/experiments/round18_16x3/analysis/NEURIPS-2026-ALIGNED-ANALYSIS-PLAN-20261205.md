# NeurIPS 2026 对齐版分析与实验计划

## 摘要

本项目研究一个可审计的自迭代预测系统：研究者模型每层提出 16 个候选机制，执行层只读取截止日期以前的公开材料，在评分前冻结全部预测，选择层只保留严格优于父节点的候选，并把聚合经验交给下一层。最新一次完整运行从 3.00 出发，经过六层、96 个 children 后达到 3.04；其中两个机制分别贡献 0.02，随后两层共 32 个新候选均无提升。

按照 NeurIPS 的审稿标准，这一结果已经证明系统可以端到端运行并形成可复现的局部停止点，但仍属于 pilot。当前证据不足以支持 memory 因果有效、16-child 优于窄搜索、top-3 有价值、跨公司泛化或全局最优等主张。主会级论文需要把“完整闭环”升级为“多次独立运行、强基线、关键组件消融、独立数据切片和统计不确定性”组成的实验矩阵。

## 1. 采用什么 NeurIPS 标准

截至 2026 年 12 月，NeurIPS 2026 已发布 Call for Papers，但最新正式 proceedings 是 NeurIPS 2025。因此本计划同时使用：

1. NeurIPS 2026 CFP 确定投稿范围；
2. NeurIPS 2025 reviewer form 的四个核心维度：Quality、Clarity、Significance、Originality；
3. NeurIPS Paper Checklist 对复现、实验设置、统计显著性、计算资源、伦理、资产许可和 LLM 使用披露的要求；
4. NeurIPS 2025 已接收论文的实际实验强度作为经验参照。

官方来源：

- NeurIPS 2026 Call for Papers: <https://neurips.cc/Conferences/2026/CallForPapers>
- NeurIPS 2025 Reviewer Guidelines: <https://neurips.cc/Conferences/2025/ReviewerGuidelines>
- NeurIPS Paper Checklist: <https://neurips.cc/public/guides/PaperChecklist>

## 2. 最新相关论文给出的实验尺度

### 2.1 Self-Challenging Agents：独立重复与组件消融

该工作将 self-improvement 与 zero-shot、PAE 等基线比较，主结果使用四次独立运行；其过滤机制消融保持其余设置不变，并为每个方法生成 800 个任务和 12,000 条轨迹。它还公开主要 prompts，并分析成功与失败轨迹的作用。

对本项目的含义是：一条 3.00 → 3.04 轨迹可以展示 feasibility，但不能单独证明闭环方法优于 baseline。我们需要在相同模型、工具、预算和数据起点下重复运行，并且一次只移除一个组件。

论文：<https://proceedings.neurips.cc/paper_files/paper/2025/file/a5a305fac88fb4ae40969cfec5eef48d-Paper-Conference.pdf>

### 2.2 MAFS：跨数据集结果与模块级消融

MAFS 在 11 个 forecasting benchmarks 上报告结果，并分别移除 communication、aggregation 和 specialization，验证每个模块的贡献。

对本项目的含义是：不能只报告一个 25-company 面板。至少需要多个彼此隔离的 development slices，并分别消融 memory、检索、搜索宽度和保留策略。

论文：<https://proceedings.neurips.cc/paper_files/paper/2025/file/f34f0630c33be15b8c89426bb8056798-Paper-Conference.pdf>

### 2.3 TS-RAG：检索必须单独证明

TS-RAG 在七个公开数据集上测试，并消融融合模块、retrieval 数量、encoder 和距离度量。论文没有把“接入检索”本身当成收益，而是比较 without-RAG 与不同检索设计。

对本项目的含义是：公开 filing retrieval 是执行层获得证据的方式；长期 memory 是跨层研究策略。二者必须分开。需要比较 no retrieval、固定检索和当前 adaptive retrieval，而不能把 RAG 与 memory 合成一个模糊贡献。

论文：<https://proceedings.neurips.cc/paper_files/paper/2025/file/eed25c037bc08afcbefab6f7a6b700e0-Paper-Conference.pdf>

### 2.4 UI-Genie：self-improvement 需要可靠 outcome verification

UI-Genie 将 outcome verification 与迭代扩展可解任务作为核心，经过三代 data-model self-improvement，并在多个 benchmark 上验证。

对本项目的含义是：freeze-before-score、完整 lineage、失败保留和显式 stopping rule 是可能形成原创贡献的部分；但 verification 的可靠性必须通过独立检查和错误分析证明。

论文：<https://proceedings.neurips.cc/paper_files/paper/2025/hash/dd1577afd396928ed64216f3f1fd5556-Abstract-Conference.html>

## 3. 我们的论文应该提出什么主张

不建议把论文主张写成“LLM 把 financial forecasting 从 3.00 提升到 3.80”。这会把多个外部起点、历史面板复用和局部 mechanism tuning 混在一起，也很容易被质疑为 reward hacking。

建议的核心主张是：

> We study auditable closed-loop improvement for evidence-grounded forecasting agents. The framework separates score-blind proposal, cutoff-valid retrieval, pre-score candidate freezing, strict parent-relative selection, branch memory, and an evidence-based stopping rule. This separation makes autonomous improvement trajectories reproducible and exposes when apparent progress comes from harness repair, adaptive panel reuse, or genuine predictor changes.

中文含义：本文研究怎样让预测 agent 在可审计约束下持续提出、验证、组合并停止，而不是只追求一个最高分。预测提升是一个结果；真正的方法贡献是把自主改进拆成可以单独验证的环节。

当前 pilot 可以支持以下次级主张：

1. 六层 16-child 闭环可以完整运行并保存全部 lineage；
2. 严格父节点比较能够拒绝无收益与有害候选；
3. 两个小范围 seasonal accounting bundles 能在同一父节点上组合；
4. 连续两层无提升可以作为当前 recipe 的可复现停止证据。

## 4. 按审稿维度评估当前状态

| 维度 | 当前状态 | 审稿风险 | 达到主会标准需要什么 |
| --- | --- | --- | --- |
| Quality | 闭环、冻结、费用、失败和 lineage 均可核验 | 只有一条主轨迹；3.04 增益很小 | 多次独立轨迹、matched controls、paired uncertainty |
| Clarity | harness、research policy、predictor 已分层 | 历史 3.56/3.80 容易与当前轨迹混淆 | 主文只保留一个清晰实验问题，其余放 appendix |
| Significance | 自主研究 agent 的审计和停止问题重要 | 当前只展示一个私有金融面板 | 至少两个新 development slices，加一次最终 heldout |
| Originality | freeze-before-score、branch memory、stop evidence 的组合有潜力 | 单项组件可能已有相近工作 | 明确与 PAE/SCA、RAG forecasting、multi-agent forecasting 的差异 |

当前更接近“技术上完整、评估有限”的 borderline paper，而不是 accept-ready paper。最大缺口是 evaluation，不是继续在同一面板把 3.04 调到 3.06。

## 5. NeurIPS 风格的实验矩阵

### RQ1：完整闭环是否优于静态或非闭环 baseline？

固定模型、工具、总预算和数据切片，比较：

1. Plain forecast baseline；
2. Static retrieval：一次检索后直接预测；
3. Propose-and-select：无跨层 memory；
4. Full closed loop：proposal、retrieval、freeze、selection、memory、stopping 全部启用。

主要指标应同时包含最终 score、相对父节点增益、运行成功率、费用、人工干预次数和有害候选率。

### RQ2：memory 是否带来因果收益？

使用相同父节点、模型 snapshot、工具、候选数量和预算，进行 matched memory / no-memory 对照。每个条件至少四次独立运行，以对齐近期 agent self-improvement 论文的基本重复尺度。主结果报告均值、标准差和逐公司 paired bootstrap 置信区间。

### RQ3：16-child 和 top-3 是否值得？

在相同总调用预算下比较 width 3、8、16；分别比较 top-1 与 top-3。不能让 width 16 因为花费更多而天然占优。需要报告 best score、发现首个 improvement 的成本、候选多样性和最终 frontier 利用率。

### RQ4：RAG 在哪里贡献？

把 retrieval 与 memory 分开比较：

1. No retrieval；
2. 固定 SEC evidence bundle；
3. Adaptive cutoff-valid retrieval；
4. Adaptive retrieval + cross-level memory。

检验 retrieval 是否提高可执行率和准确率，以及 memory 是否只改变研究顺序，还是提高最终预测。

### RQ5：机制是否迁移到未用于搜索的数据？

在不继续搜索的情况下冻结 seasonal revenue carry 与 seasonal margin shift，把它们直接应用到一个新的 development slice。只有这个 transfer test 成功，才能把它们描述成可泛化机制，而不是当前面板的局部修正。

### RQ6：最终方法是否泛化？

在所有方法、阈值、停止规则和 ablations 冻结以后，只打开一次真正 heldout。该结果只用于最终 confirmation，不再反馈进搜索。

## 6. 统计与报告规范

当前的 3.00 → 3.04 是 75 → 76 / 125，总增益只有一个 company point。NeurIPS checklist 明确要求主 claim 配套 error bars、confidence intervals 或适当的 significance information，并说明误差来源与计算方式。

本项目应采用：

1. 以 company 为 cluster 的 paired bootstrap，保持每家公司五个 targets 在同一 resample 中；
2. 报告 95% bootstrap confidence interval；
3. 对多次 agent runs 报告 mean ± standard deviation；
4. 对每项主比较报告 exact paired company deltas；
5. 对 96-child adaptive search 明确披露 selection multiplicity，不把 winner score 当成无偏估计；
6. 预先指定 primary metric，其他指标标为 secondary 或 diagnostic。

如果样本量不足以给出稳定显著性，论文应把结论写成 feasibility 和 controlled case study，而不是普遍性能优越。

## 7. 主文建议结构（九页以内）

1. **Introduction**：问题、为什么现有 agent improvement 难以审计、三项贡献；
2. **Related Work**：self-improving agents、agent evaluation、RAG forecasting、multi-agent forecasting；
3. **Method**：六阶段闭环与信息边界；
4. **Experimental Protocol**：panels、cutoff、baselines、预算、primary metric、heldout policy；
5. **Main Results**：跨 slices 与重复运行结果；
6. **Ablations**：memory、RAG、width、retention、stopping；
7. **Trajectory Analysis**：96-child 稀疏搜索、两个机制、负结果与费用；
8. **Limitations and Broader Impact**：adaptive reuse、金融高风险、隐私和不应直接交易；
9. **Conclusion**。

完整 prompts、Source hashes、失败回放、每个 child、计算资源和复现命令进入 appendix / supplementary，不占用主文叙事。

## 8. NeurIPS checklist 尚缺的内容

- 主要实验的独立重复和 error bars；
- 数据划分、cutoff 和超参数选择方式；
- CPU/GPU、内存、wall time、API model snapshot、调用量和项目总费用；
- 匿名化的代码、相对路径、环境与精确运行命令；
- 数据与公开 filings 的许可/使用条款说明；
- 核心方法中 LLM 使用的明确声明；
- 金融预测误用、错误自动化与隐私风险；
- 所有 baselines 和 ablations 的完整结果；
- 最终一次 heldout confirmation。

## 9. 当前论文安全表述

现在可以写：

> In a context-isolated pilot on a reused 25-company development panel, the framework completed six 16-child levels, preserved all 96 candidates, and improved its frozen parent from 3.00 to 3.04 through two composable mechanism bundles. Two subsequent levels found no additional gain. This demonstrates closed-loop feasibility and auditable local improvement, but not causal memory benefit or out-of-sample generalization.

现在不应写：

- “The method reaches the global optimum.”
- “Memory improves forecasting accuracy.”
- “Sixteen children are better than three.”
- “Top-3 retention improves exploration.”
- “The method generalizes to unseen companies.”
- “The system autonomously rediscovered 3.80.”

## 10. 下一步验收顺序

1. 冻结当前 3.04 pilot 和现有 heldout；
2. 建两个新的 development slices，不使用最终 heldout；
3. 固定主 baseline、primary metric 和 paired bootstrap；
4. 先跑 mechanism transfer，判断两个 seasonal bundles 是否具有可迁移性；
5. 再跑 matched memory、RAG、width 和 top-k ablations；
6. 至少完成四次独立运行并报告成本与失败；
7. 所有分析决策冻结后，进行一次最终 heldout evaluation；
8. 按 NeurIPS style、paper checklist 和匿名化 supplementary 打包投稿材料。

这一顺序优先补足审稿人最可能拒绝当前版本的原因：有限 evaluation、缺少因果 ablation 和缺少不确定性，而不是继续在同一 Discovery 面板上做增量调分。
