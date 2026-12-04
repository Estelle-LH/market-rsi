# 3.00→3.80 复现阶梯：本机完整评分重放补充

这是 `REPRODUCTION-LADDER-3.00-TO-3.80.md` 的本机资产补充。原文件正确指出这些资产不在当前 Git checkout，但进一步检查确认：它们没有丢失，而是保存在 checkout 的同级本地 artifacts 根目录。

## 已重新发现并核验的资产

- 3.70→3.80 final checkpoint：SHA-256 与历史 receipt 完全匹配；
- evolution trajectory、mechanism memory、champion ablation：全部匹配；
- 3.72、3.74、3.78、3.80 四个累积候选：全部存在且哈希匹配；
- strict 3.72 最终候选：存在且哈希匹配；
- 私有 Round 17 scorer bundle 和老师执行 package：均存在；
- advisor352 聚焦测试：当前代码共 79 项，全部通过。

## 2026-12-04 实际评分重放

使用原私有 scorer、零模型调用、零费用，得到：

| Step | Companies | Points | Mean |
|---|---:|---:|---:|
| latest increment | 25 | 93.0 | **3.72** |
| financing components | 25 | 93.5 | **3.74** |
| segment seasonality | 25 | 94.5 | **3.78** |
| exact period identity | 25 | 95.0 | **3.80** |
| strict final | 25 | 93.0 | **3.72** |

运行：

```bash
PYTHONPATH=tools python3.14 tools/earnings_local_score_replay.py \
  --manifest research/market_rsi/experiments/round18_16x3/analysis/reproduction-ladder-local-assets.json \
  --artifact-root /Users/estelle/.codex/worktrees/3c5e/self-evolving-v18-local/artifacts
```

## 更新后的完成状态

- **本机历史证据重放：READY**
- **本机 3.72→3.80 逐步聚合评分重放：READY**
- **本机 strict 3.72 重放：READY**
- **仅靠公共 Git clone 的第三方重放：NOT READY**，因为候选与私有 scorer 不应直接放入公共仓库；需要单独加密 advisor archive。
- **3.52→3.70 的逐机制因果归因：仍不完整**。3.70 checkpoint 能验证，但 +0.18 仍不是逐项 frozen one-factor trajectory。
- **泛化确认：未做**；heldout 仍封存。

所以，准确表述不再是“3.70→3.80 文件丢失”，而是：**本机完整评分链存在并已再次跑通；公共 checkout 尚未携带私有复现包；3.52→3.70 仍有归因缺口。**
