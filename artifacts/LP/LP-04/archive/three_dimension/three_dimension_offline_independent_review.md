# LP-04 三维离线独立审核

2026-12-08 · 审核席 `/root/audit`，新建时显式请求 `gpt-6.1-terra` / `high`、`fork_turns=none`。审核席只读检查预测、盲评和评分入口，使用合成数据独立复现。主 Agent 按回执单独存档本结论，原执行席负责改动。

| 发现 | 影响 | 整改复验 |
|---|---|---|
| P2 · 人工回件允许 `Year`、`Source title`、`Document Type` 等展示字段作为三维证据 | 合成有摘要条目的 D1–D3 都引用 `V1/Year:2020`，仍被回收为 `relevant`，与标题和摘要证据范围不符 | 盲评包 2.4 将引文字段限定为 Title 或 Abstract。原反例和缺摘要占位引文均被拒绝。缺摘要时有足够标题引文的条目可纳入。有引文时填写的摘要状态须与所引版本一致。原审核席确认关闭。 |

审核席核对评分分母、双侧 95% Wilson、挑战集区间规则、技术失败计入召回分母、版本绑定与人工封存重放。预测断点及已启动未完成尝试占用额度由定向夹具覆盖。人工身份由托管安排和本人声明承担，原文引文的科学语义仍须独立核对。审核席使用合成数据和去标识汇总，实际质量评价及用户验收待办。

| 阶段 | 命令 | 结果 |
|---|---|---|
| 初审 | `uv run --offline --locked --no-sync pytest -q -p no:cacheprovider tests/LP/test_lp04_predict_v2.py tests/LP/test_lp04_blind_v2.py tests/LP/test_lp04_evaluation_v2.py tests/LP/test_lp04_evaluation.py` | 39 项通过，23.07 秒。另以合成 Year 引文重现 P2。 |
| 同席复验 | `uv run --offline --locked --no-sync pytest -q -p no:cacheprovider tests/LP/test_lp04_blind_v2.py tests/LP/test_lp04_evaluation_v2.py` | 9 项通过，22.63 秒。另独立重跑 Year 和缺摘要反例。 |

## 位置提示变更复验

复用 Terra High 原审核线程。初审复现省略 `location` 会被拒收，以及填写 `sentence 99` 时没有复核提示。整改后，省略位置的合成引文能重放，正确的句子编号无提示，越界的句子编号产生 `location_hint_mismatch` 且保留预测。错字段、跨范围的提示和评分分母纳入定向复验。空范围或范围锚点无法定位时，程序无法核对跨范围关系。句界仅按标点估算。

`uv run --offline --locked --no-sync pytest -q -p no:cacheprovider tests/LP/test_lp04_predict_v2.py tests/LP/test_lp04_evaluation_v2.py` 整改后 23 项通过，9.50 秒。两个发现已由原审核席关闭。审核仅使用合成材料。

## 引文匹配变更复验

同一 Terra High 独立审核席复现省略号分段定位只返回第一个尾片段，漏报可定位的第二处。整改后按首片段分别核对最早和最晚的有序匹配。重复中间片段、重复尾片段、唯一匹配和逆序反例均复验。审核核对了原引文保存、空白差异、转述和未找到的引文保留及标记、题录版本拒绝错绑，以及评分分母沿用原定义。原审核席关闭发现。

`uv run --offline --locked --no-sync pytest -q -p no:cacheprovider tests/LP/test_lp04_predict_v2.py tests/LP/test_lp04_evaluation_v2.py` 初审 24 项通过，9.36 秒。同席整改复验 25 项通过，11.20 秒，包含旧位置策略合成运行及评分重放。审核仅使用合成材料。
