# K2-01 实验数据候选离线运行

2026-11-30 · A04 PDF 与 A02 DOCX SI 从同一冻结来源修订读入 Document IR 0.2，定位版本 `k1-source-1`。固定模拟 provider 返回 5 项 K2 候选，基线比对通过 5/5。双通道解析索引共 50 个不同证据 ID。来源指纹、进程退出码、耗时及各 attempt 文件 SHA-256 记录在运行 JSON。 [实际运行记录](offline_run.json) · [范围与方法](../../../docs/plans/K2_K3_offline_plan.md)

- A04 表 3 第 1、2 行样品名相同，2、5 MPa 分别绑定各行的性能、取值证据和表头。第 17 行保留原范围及转化率破折号，缺失原因保持未知。表题、方法和归属列保留供复核。表 3 共 17 条来源数据行，本轮只覆盖其中 3 条。
- A04 p4 表征保留标注 a 的对应字段、脚注及单位。A02 首表取一条表征记录，回查到本体 OOXML 节点，与 A04 正文保持资料层级关联。两项表征的可用阶段及样品实例均保持未决，反应记录引用为空。

从仓库根目录执行。CLI 只输出计数和指纹，带文献字面的本机记录写在 `.catalystkb/k2-k3/<attempt_id>.json`。

```powershell
uv run --locked --offline catalystkb prototype-run 0782f674a8924f9ab965f64e58c5c085
$challenge = uv run --locked --offline catalystkb prototype-run 0782f674a8924f9ab965f64e58c5c085 --case challenge | ConvertFrom-Json
# 反例预期退出 2，并返回 attempt_id
uv run --locked --offline catalystkb prototype-run 0782f674a8924f9ab965f64e58c5c085 --previous $challenge.attempt_id
uv run --locked --offline catalystkb prototype-run 1dd9de541fbc41a58e83c7c257e6802d
```

项目解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`，CPython 3.12.13，uv 0.10.12。 `uv lock --check --offline` 退出 0，项目锁 SHA-256 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`。 [核验与复验](../K2-02/experimental_validation.md)
