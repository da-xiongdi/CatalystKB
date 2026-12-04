# K1-03 Document IR 运行与核验

2026-11-30 · 工程交付范围是 Zotero 已登记的四份正文 PDF 和一份 DOCX SI。Zotero 10.0.8 Local API 返回 200，构建从现有登记读取，逐项复核当前批准修订和字节哈希。流程沿用 K1-02 的 Docling 主结构与原生旁证，DOCX 补充可从原件回查的 OOXML 节点。产物为本地 `Document IR 0.2` 和定位版本 `k1-source-1`。 [资产准入](../K1-01/acceptance.md) · [解析器选型](../K1-02/acceptance.md) · [实施计划](../../../docs/plans/K1_implementation_plan.md)

## 正常入口与重放

在仓库根目录执行。默认 `document build` 复用已有两套 K1-02 运行，指定运行 ID 可选用同一批次的新解析结果。两套运行均核对已登记资产哈希、解析成功状态、输出路径、大小和 SHA-256。每次构建生成新的私有运行目录，逐资产原子提交并更新批次清单，失败资产返回隔离状态，CLI 整体退出非零。中断后可检查旧运行的清单，用原命令建立新运行。

```powershell
uv run --locked --offline catalystkb literature check
uv run --locked --offline catalystkb document build
uv run --locked --offline catalystkb document build --native-run 20261130T151037-37852 --docling-run 20261130T151048-24788
uv run --locked --offline catalystkb document replay 1dd9de541fbc41a58e83c7c257e6802d 0782f674a8924f9ab965f64e58c5c085
uv run --locked --offline pytest -q
```

| 运行 | K1-02 原生 / Docling | Document IR 运行 ID | 私有 `batch.json` SHA-256 |
|---|---|---|---|
| 默认重放 | `20261130T110901-30436` / `20261130T110903-31512` | `1dd9de541fbc41a58e83c7c257e6802d` | `c0bf41d75878e0d7c0906dd8d93dc6d45ff49f7c4ef408f53ca7409bf096bc88` |
| 新跑，M1 送审版本 | `20261130T151037-37852` / `20261130T151048-24788` | `0782f674a8924f9ab965f64e58c5c085` | `1b9065a9edba8e1802163276884ac3964efc59e19cd20bf03d655850ec1508f5` |

原生和 Docling 通过 K1-02 的 `benchmark.py` 各实跑 5 项，全部退出 0。IR 构建与重放各 5/5，3/5 字节一致。A01 和 A03 仅图表坐标微差，最大分别为 0.00002288 pt 和 0.00006098 pt；在 0.01 pt 容差内，引用、稳定 ID、文本、块序和其余非坐标字段一致。0.01 pt 用于同解析管线的浮点重放，不作为图框科学准确性的判据。所有 IR JSON、图像和详细日志位于 Git 忽略的 `.catalystkb`。 [复跑工具及环境](../K1-02/environment_and_runs.md)

## 全批次核验

| 资产 | PDF 页 / 可回查块 | 表格 | 图像回查 | 冻结探针 |
|---|---:|---|---:|---:|
| A01 | 14 / 229 | 1 | 13 | 4/4 |
| A02 | OOXML / 13 | 1 | 1 | 4/4 |
| A03 | 11 / 252 | 1 | 17 | 4/4 |
| A04 | 14 / 642 | 3 | 14 | 7/7 |
| A05 | 9 / 170 | 0 | 8 | 3/3 |
| 合计 | 48 / 1306 | 6 | 53 | 22/22 |

- 48/48 个 PDF 物理页的文本与锁定原生解析逐字一致。1293 个 Docling 块均有框定位。正文与版面附属块保留解析器顺序及角色。探针的 `located` 指存在主结构、原生页文本或源节点可回查入口。
- 五个 PDF 表共 263 个显式单元格含定位。267/277 个网格地址被显式单元格或其跨度覆盖。保留原单元格文本、行列跨度、表头标记和表题关联。A04 第 11 页固定 15×9 探针对应 Docling 18×9，IR 标注 `table_shape_differs_from_probe`，表头、数据行分界及数值归属等待抽检。
- 52/52 个 PDF 图框用批准原 PDF 裁剪为 PNG。35/35 个 Docling 图表题保留解析器关联；图框可包含非科研版面元素。真实图的子图边界仍无显式结构。A02 的 1 个原嵌入 PNG 可读取，图题用相邻 OOXML 段落回查。
- 10 个 Docling 脚注块可定位，其中 4 个有解析器表格归属。PDF 保留脚注原生文本旁证。A04 的 p4 脚注探针将分行标记与同一行的结构化脚注核对。A02 有 1 处显式脚注引用及目标节点；225/225 个不同 OOXML 定位可回查，9 段和 35 个单元格文本与 K1-02 原生输出一致。2 处字体符号和 3 处 Word 字段节点保留未决诊断。
- 918 个原生链接全部保留，895 个有有效区域，A03 有 23 个零面积矩形。两个 SI 链接探针可回查，A03 独立 PDF SI 为 `link_only`。A04 与 A02 通过登记中的同一来源版本闭合，A04 的原生外链单独记录。
- 本批真实跨页续表确认正例为 0。合成回归覆盖同一解析器表的多页定位、相邻但独立的表、合并跨行单元格、缺页和歧义单元格。PDF OCR、扫描页及旋转图像的坐标模式仍待其他批次验证。

全批次脚本退出 0，详细结果在 `.catalystkb/k1-03/verification-0782f674.log`，SHA-256 `da76076e4ab623f0b1b15b61a164a58c00cade2b3f0c77ca3023982ec1f1d7ea`。生成图像按资产和图序置于 `.catalystkb/k1-03-images/0782f674a8924f9ab965f64e58c5c085`。单次复验使用新的本地图片目录。

```powershell
$run = '0782f674a8924f9ab965f64e58c5c085'
$images = ".catalystkb/k1-03-images/check-$([guid]::NewGuid())"
New-Item -ItemType Directory -Force $images | Out-Null
uv run --locked --offline python artifacts/K1/K1-03/verify_ir_batch.py $run --images $images
```

## 运行环境与质量范围

实际项目解释器 `D:/work/CatalystKB/.venv/Scripts/python.exe`；解析解释器分别为 `D:/work/CatalystKB/.catalystkb/k1-02/native/Scripts/python.exe` 和 `D:/work/CatalystKB/.catalystkb/k1-02/docling/Scripts/python.exe`。uv 0.10.12，CPython 3.12.13，Docling 2.154.0，PyMuPDF 2.2，python-docx 1.2.0。项目及两套解析器的离线锁核对通过，33 个本地模型文件复算一致。项目、原生和 Docling 锁 SHA-256 分别为 `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2`、`e79f23391db8809a8f6352f72574dec6e644031d988edf3208eeb3d681cebc69`、`ac56651165fd548e1edf52eea4bd26702140dbec571f4184b82e7fe1a63e8201`。历史解析输出指纹由历史记录核对，清单内的 `reference_*` 字段记录构建时用于核对的本地解析脚本、锁与模型清单。

项目回归 60 项通过。CLI 实测验证了 A04 p4 表格和 A02 关联、A04 单元格定位、A03 p9 链接以及 A05 p3 图像读取。独立审核另行核对损坏、隔离、旧运行留存与恢复。 [独立工程审核](independent_review.md)

工程核验按本轮本地授权执行。M1 补充阅读随后按用户批准的限定载荷在 Codex 中执行。A04 表 3 的原图归因、Luna 阅读样本、科学语义限制及单项用户抽检见 M1 综合材料。 [M1 综合验收材料](../M1_acceptance.md) · [模型选型及授权](../../../docs/decision_log.md#论文阅读与提取模型选型)
