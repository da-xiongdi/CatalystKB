# K3 正常入口的原文反查

2026-12-02 · `k3-claim-coverage-1`／Codex `0.3-codex-pilot` · 待验收

将论断级覆盖检查接入既有 K3 `verify → correct → reverify`。独立核验从冻结原文清点每条可独立判断的论断，记录唯一原文字面、片段、可用表列、覆盖状态、候选索引及未决原因。程序校验分母、唯一定位、一对一匹配、支持结论与片段汇总。同一段中已提取的论断不会掩盖另一条漏提。重复短引文允许通过唯一原文区间判别。 [共享入口](../../../src/catalystkb/prototype_responses.py) · [执行步骤](../../../docs/plans/K2_K3_offline_plan.md#k3-原文反查漏提)

纠错输入给出漏项的原文坐标。复验输入给出已清点区间及修订候选，上轮判定留在原记录中。复验逐项核对原清单，也可增列新找到的论断。上轮已登记但本轮漏审的区间作为未核验项，传递给下一轮纠错和复验。初始核验和复验均由核验席位判断原文含义，确定性校验的覆盖边界是已经列出的清单。

Codex 支持 `--run` 生成独立目录下的新版任务，既有 `0.2` 任务按冻结字节重放。Responses 新预留记录覆盖策略版本，旧回执按原版本重放。K2 及候选源结构沿用已有接口。 [Codex 入口](../../../src/catalystkb/prototype_codex.py)

## 本轮实测

| 核查 | 结果 |
|---|---|
| 正常 Codex 本机入口 | 使用获准的 13 个 M2 冻结片段和一份经历史重放验证的提取结果，使用独立运行名 `k3-coverage-wiring-20261202` 完成新版任务生成。新核验任务摘要 `4ecabdd97f671e7325cd11de346d8208bb435e2882ba6970e2d9f6c21b1a9617`，文件 6,948 字节。源片段和候选证据在本地私有目录。 |
| 正常 Responses 入口 | 合成 provider 六步闭环通过。同段两条论断先登记 1 条覆盖、1 条漏提，纠错后新版复验登记 2 条覆盖。旧回执也通过重放。 |
| 合成反例 | 一条候选冒充两条覆盖、按片段总状态遮盖漏提、复验静默丢弃上轮条目、重复短引文以及未决证据缺少原因，均有核验。缺失区间跨两轮抗回归。 |
| 历史 Codex 重放 | `k3 reverify2` 退出 0，修订摘要 `abc78597d2b80aa94bb2e4cb024a2cebcba1f881d1ad07f6c0704dfb0fcabd95`，与既有记录一致。 |
| 请求上限 | 当前历史初始候选的新版核验保守输入估算为 7,369，旧核验意见驱动的新版纠错估算 7,521。大型历史修订的新版核验估算为 9,772，会触发现有 8,000 的上限检查。项目 API 调用为 0。 |
| 项目与独立复验 | 项目测试 85 项，定向离线及兼容测试 9 项，项目锁核验与差异检查均通过。独立审核发现重复短引文误拒，修复后独立复验通过。 |

历史原文范围照既有许可。本轮实际原文动作是本地重放和生成新版核验任务。八项既知论文遗漏与另外的留出正文仍待科学复验。 [历史漏提](k3_gap_review.md) · [独立审核](k3_coverage_independent_review.md)

基线 Git `a621123cda80d1e73be5e27379aeb380ea4d5f16`。项目解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`，Python 3.12.13，uv 0.10.12，`uv.lock` SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。主 Agent 按项目配置 Sol High，独立审核新开 GPT-6.1 Terra High 一次，续派一次。实测席位 Token、缓存命中和费用未提供。

```powershell
uv run --locked --offline pytest tests/offline/test_prototype_codex.py tests/offline/test_prototype_responses.py -q
uv run --locked --offline pytest -q
uv run --locked --offline python -m catalystkb.prototype_codex replay k3 reverify2
uv run --locked --offline python -m catalystkb.prototype_codex stage k3 verify --run k3-coverage-wiring-20261202
uv lock --check --offline
git diff --check
```

## 后续条件、归属和证据修订

`k3-claim-coverage-2` 的候选身份包含原文主体、论断与条件坐标，重复短引文可以显式给出字符起点。原文与候选匹配检查必要条件的引文范围、候选的实引片段及归属。未知归属留在未决。Codex `0.4` 的 `census` 任务只有冻结原文，`seal` 先固定清单和 ID。复验同时核对源锁、候选修订及候选引用，在同一原证据位置识别标点或小幅边界修订，保留规范原文跨度与实际复验引文。A01 预测图条件论断 `A01-P-006` 的真实复验使用标点微调，ID 和初次引文均保留。

本轮项目回归 88 项，独立定向复验 12 项。A01/A03 正常入口的逐条复验、分母和拟放行范围已登记。Responses 的首次核验仍使用同请求先清点再匹配，真实两阶段盲清点实测来自 Codex。 [逐条实测](k3_gap_review.md#正常入口的八项定向复验) · [独立复验](k3_coverage_independent_review.md#k4-03-本轮独立工程复核)
