# K1-02 解析器对比验收

2026-11-30 · 按用户本轮委托，主 Agent 审查并验收 K1-02，台账记为 `done`。本次验收覆盖已批准的四份正文 PDF 和一份 DOCX SI 在 Windows x64 CPU 上的本地解析器对比。K1-01 和 M0 已通过，五件资产的源文件大小和 SHA-256 与登记引用及固定清单一致。待核许可的 PDF SI 仅核对正文中的链接位置。 [K1-01 验收](../K1-01/acceptance.md) · [固定定位清单](anchors.json) · [独立审查](independent_review.md)

## 验收证据

| 检查 | 结果 |
|---|---|
| 环境与模型 | 项目锁和三套隔离解析器锁均通过离线检查，33 个本地模型文件的 SHA-256 与清单一致。实际包版本为 PyMuPDF 2.2、python-docx 1.2.0、Docling 2.154.0、MinerU 4.2.3。 |
| 正式批次 | 15/15 项退出 0、无超时，输出路径、大小和 SHA-256 逐项复核。三条路径分别保留全部 48 个 PDF 物理页。DOCX 按 OOXML 正文元素及脚注 ID 回查。 |
| 定位比较 | 17 个 PDF 目标探针分别命中 17/15/16 个，4 个 DOCX 探针分别命中 3/4/3 个，顺序为原生、Docling、MinerU。Docling 关联 4/4 个 PDF 图题和 4/4 个 PDF 表题，漏掉的两处 PDF SI 链接由原生路径定位。逐资产漏读、表形状差异、资源和耗时见比较报告。 |
| 重放 | 本轮新跑原生和 Docling 各五项，全部退出 0，定位 JSON 与正式批次逐字节一致。原生输出 5/5 字节一致，Docling 输出 4/5 一致，A01 仅一个图框坐标变化约 0.000023。此前 Docling 重放的 A03 表框两个坐标也有浮点变化。MinerU 使用首次正式批次的已核验输出。 |
| 失败隔离 | 修正评分器退出码。原先，单个解析失败或超时可以被记录而评分进程仍退出 0。用完整的五件 MinerU 批次作临时对照，分别注入历史 A02 的非零退出码、模拟超时及错误输出哈希。三次评分均退出 1，跳过 A02，并保留其余四项评分；带残留输出的失败和超时同样跳过。历史批次保留。 |
| 项目回归 | `uv run --locked --offline pytest -q` 通过 49 项。 |

[逐资产比较](parser_comparison.md) · [正式运行与重放](run_results.md) · [模型文件清单](model_hashes.json)

## 复核命令与版本

基线 Git `3a8b054`，复核对象为该基线上的本地工作区。uv 0.10.12、CPython 3.12.13。项目解释器为 `D:/work/CatalystKB/.venv/Scripts/python.exe`，三条路径的实际解析解释器为 `D:/work/CatalystKB/.catalystkb/k1-02/{native,docling,mineru}/Scripts/python.exe`。项目 `uv.lock` 的 SHA-256 为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`，评分脚本锁的 SHA-256 为 `4de063432e3c1eeef947c273f55f55a8c768049cb1424bc12ec50c608177fca0`。三套解析器锁与正式环境记录的哈希一致。 [环境与锁](environment_and_runs.md)

```powershell
uv lock --check --offline
foreach ($parser in @('native', 'docling', 'mineru')) {
    uv lock --check --offline --project "artifacts/K1/K1-02/envs/$parser"
    if ($LASTEXITCODE) { throw "Lock check failed for $parser" }
}
uv run --locked --offline pytest -q
& .catalystkb/k1-02/native/Scripts/python.exe artifacts/K1/K1-02/hash_models.py --check
& .catalystkb/k1-02/native/Scripts/python.exe artifacts/K1/K1-02/benchmark.py native
& .catalystkb/k1-02/native/Scripts/python.exe artifacts/K1/K1-02/benchmark.py docling

$env:UV_CACHE_DIR = "$PWD/.catalystkb/k1-02/uv-cache"
uv run --locked --offline --python 3.12.13 --script artifacts/K1/K1-02/check_anchors.py `
    --run native=20261130T110901-30436 `
    --run docling=20261130T110903-31512 `
    --run mineru=20261130T103654-34376
```

正式批次、此前重放和本轮重放的评分分别保存在 `.catalystkb/k1-02/acceptance-formal.json`、`acceptance-replay.json` 与 `acceptance-fresh.json`，SHA-256 均为 `25b439bf97784e0d234e057075d569e7da254387cbe3ca953bb10deeb7e53724`。全部位于 Git 忽略的本地目录。失败注入使用正式批次的临时副本。

## 选型与未决事项

确认 K1-03 以 **Docling 为主结构解析器**，PDF 保留原生物理页、页内文字和 SI 链接作为旁证，DOCX 以 OOXML 正文元素及脚注 ID 保留源定位。Docling 坐标保留原值，定位容差留待 K1-03 评定。MinerU 保留作局部对照。

现有探针覆盖页表图和脚注的工程定位。整体阅读顺序、子图、表头层级、单元格及脚注归属仍待逐例回查。跨页续表正例分母为零，扫描、OCR、加密、损坏和缺字体场景没有实测结论。离线控制证据覆盖应用和 Python 网络调用层。旧批准记录的编码损坏已另有授权补记，科研内容仍由用户人工回查。K1-03 台账仍为 `planned`，M1 待另行验收。 [授权补记](../../../docs/decision_log.md#k1-01-用户验收与-k1-02-本轮范围) · [K1 实施计划](../../../docs/plans/K1_implementation_plan.md)
