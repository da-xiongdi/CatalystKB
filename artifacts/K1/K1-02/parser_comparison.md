# K1-02 本地解析器对照

2026-11-30。K1-01 已由用户验收。用户负责科研内容人工回查。以下实测用于评估定位与工程选型，扫描页、加密或损坏的真实资产、跨页续表正例以及科学数据核验均未纳入本轮分母。

## 输入与回查位置

本轮逐个复核了清单文件、批准记录和实际 Zotero 文件的 SHA-256 与大小，5/5 一致。A01–A05 按 `.catalystkb/k1-02-inputs.json` 中的先后顺序编号，锚点表给出完整 SHA-256。原件留在 Zotero，解析结果和可能包含源文字、文件路径的日志保留在 Git 忽略的 `.catalystkb/k1-02/`。未读取待核许可的 PDF SI，也未跟随源文档里的外部链接。 [共同定位清单](anchors.json) · [K1-01 验收与来源证据](../K1-01/acceptance.md)

| 资产 | 格式及大小 | 物理页及原文定位 | 跨页表核查 | SI 定位 |
|---|---|---|---|---|
| A01 Zou | PDF，12,920,027 B | 14 页。p4 Fig. 1，p11 Table 1 及其方括号脚注 | p9–p10 的 Table 1 引用和 p11 的表体区分，未确认续表 | p13 Appendix；无本轮获准附件 |
| A02 Song SI | DOCX，701,956 B | OOXML 正文元素 1 为标题，3 引用脚注 ID 1，6 为图与 Fig. S1，8 为 Table S1 表题，9 为 7×5 表 | 源包未见显式或上次渲染分页标记。由表节点和行列定位 | A04 的获准附件，按源 DOCX 回查 |
| A03 Kordus | PDF，5,270,450 B | 11 页，印刷页 8677–8687。p3 Table 1，p4 Figure 1；本轮未冻结独立表脚注锚点 | p3 为单页表候选，未确认续表 | p9 Associated Content 下 Supporting Information 及 PDF 链接；仅定位 |
| A04 Song | PDF，2,452,365 B | 14 页。p4 Figure 1、Table 1 及脚注 a，p8 Table 2，p11 Table 3 | p11 表体与 p12 正文引用区分，未确认续表 | p1 声明和链接，p12 正文指代；登记关系解析到 A02 |
| A05 Todaro | PDF，3,028,749 B | 9 页。p1 通讯脚注，p3 Fig. 1 | 未定位编号正文表或续表 | p8 Data Availability 为负向对照 |

独立复核发现旧批准清单及导出中的部分中文字段在存盘前已变为字面问号。文件哈希、字节数与本轮授权范围一致。四份正文 PDF 的 CC BY 4.0 核对和 DOCX SI 的 Figshare version 1、文件 ID 41223202 及 MD5 核对见 K1-01 证据。此次依据用户对这五个已登记资产的明确本地使用授权开展，保留旧批准记录及登记修订。 [授权补记](../../../docs/decision_log.md#k1-01-用户验收与-k1-02-本轮范围) · [首批许可证据](../K1-01/registration.md)

## 比较口径

- PDF 分母为四件资产、48 个一基物理页、18 个定位探针，其中 17 个是目标位置，1 个是数据可用性负向对照。DOCX 分母为一件资产和 4 个定位探针。图题、表、脚注和 SI 文本分别计，SI 链接按同页目标 URI 另计。表脚注与通讯脚注标明来源类型。
- 定位草案从源 PDF 文本层、PDF 链接对象、页脚、候选表线和 DOCX OOXML 生成。解释同一页上正文提及和实际结构时，区分文字命中和已关联的结构。脚本用同一定位清单比较归一化短片段、页码、实际链接、表格维度和已有结构关联，输出只含编号和判定。表格尺寸是结构信号，科学数值、表头含义、子图及脚注指向由用户对原件回查。
- 跨页表留有同名引用对照，真实续页保留率分母为 0。表头重复、跨页行列连接和脚注归属均待获准正例核验。A03 的印刷页与物理页差异在回查时显式保留。

## 本机与许可

Windows 10 Pro x64 build 19045，20 个逻辑处理器、63.8 GiB RAM，RTX 5060 8 GiB。Python 3.12.13 与 uv 0.10.12，三套解析器独立环境，模型与运行目录落在 D 盘。主项目 Git 基线为 `3a8b054`，开始时已有 K1-01 工作区变更。模型权重与代码授权分别核对。

| 路径 | 软件许可证 |
|---|---|
| Docling | 2.154.0，MIT。 [项目许可证](https://github.com/docling-project/docling/blob/main/LICENSE) |
| MinerU | 4.2.3，MinerU Open Source License。 [项目许可证](https://github.com/opendatalab/MinerU/blob/master/LICENSE.md) |
| 原生 | PyMuPDF 2.2，AGPL 或商业许可。python-docx 1.2.0，MIT。 [PyMuPDF](https://pymupdf.readthedocs.io/en/latest/about.html) · [python-docx](https://github.com/python-openxml/python-docx/blob/master/LICENSE) |

Docling 采用本地 Heron 布局和 TableFormer，CPU 4 线程，开启表结构，关闭 OCR、远程服务和外部插件。Heron 为 Apache 2.0，TableFormer 发布仓库标示 CDLA-Permissive-2.0 与 Apache 2.0。MinerU PDF 使用 Basic、ONNX CPU，DOCX 使用 Flash 和 DocVortex。ONNX 权重发布卡说明各上游模型保留各自许可，发布清单可追溯模型来源。K1-02 仅在本机运行，后续分发前需按各项条款复核。 [Heron 模型卡](https://huggingface.co/docling-project/docling-layout-heron) · [TableFormer 模型卡](https://huggingface.co/docling-project/docling-models) · [MinerU ONNX 模型卡](https://huggingface.co/opendatalab/MinerU-4_models_onnx) · [MinerU ONNX 来源清单](https://huggingface.co/opendatalab/MinerU-4_models_onnx/blob/main/manifest.json)

联网准备仅获取软件包和模型。运行使用本地权重、离线环境变量和 Python socket 审计钩子。独立审核核查 MinerU 4.2.3 调用在缺省远程选项时进入本地解析分支。钩子覆盖 Python 层列出的连接和解析事件，运行环境没有系统防火墙或全部原生扩展的网络审计证明。全批次使用 CPU 解析，无 GPU 推理指标。

## PDF 实测

三条路径各保留 48/48 个物理页，每页均有文本块或原生文本。按 17 个目标探针计，原生基准命中 17 个，Docling 命中 15 个，MinerU 命中 16 个。该口径包含文字与链接命中。按结构关联计，Docling 的图题为 4/4、表题与表体为 4/4，MinerU 分别为 3/4、3/4。类型化脚注分别为 2/3、3/3。原生基准提供页内文字和 PDF 链接，PDF 没有表或图关联对象。下表的「文字」只表示共同短片段出现在预期页。

| 资产与物理页 | 共同定位 | 原生 | Docling | MinerU Basic |
|---|---|---|---|---|
| A01 p4 | Fig. 1 | 文字 | 图关联 | 图关联 |
| A01 p11 | Table 1 | 文字 | 关联表，10×4 | 文字及同页表，17×4，表题编号未挂接 |
| A01 p11 | 表脚注 [a] | 文字 | 文字 | 类型化脚注 |
| A01 p13 | SI 段落 | 文字 | 文字 | 文字 |
| A03 p3 | Table 1 | 文字 | 关联表，5×3 | 关联表，5×4，列数待核 |
| A03 p4 | Figure 1 | 文字 | 图关联 | 图关联 |
| A03 p9 | SI 声明及链接 | 文字和链接 | 文字；链接缺失 | 文字和链接 |
| A04 p1 | SI 声明及链接 | 文字和链接 | 文字；链接缺失 | 文字和链接 |
| A04 p4 | Figure 1 | 文字 | 图关联 | 图对象有编号；共同短片段未命中 |
| A04 p4 | Table 1 | 文字 | 关联表，4×5 | 关联表，4×5 |
| A04 p4 | 表脚注 a | 文字 | 类型化脚注 | 类型化脚注 |
| A04 p11 | Table 3 | 文字 | 关联表，18×9 | 关联表，19×9 |
| A04 p12 | SI 指代 | 文字 | 文字 | 文字 |
| A05 p1 | 通讯脚注 | 文字 | 类型化脚注 | 类型化脚注 |
| A05 p3 | Fig. 1 | 文字 | 图关联 | 图关联 |
| A05 p8 | 数据可用性负向对照 | 文字 | 文字 | 文字 |

A01 Table 1 的源表线候选为 10×4，A03 Table 1 为 5×3，A04 Table 3 为 15×9。行数、合并单元格和表头层级是人工回查重点，尺寸接近也须核对单元格。Docling 的表对象无多物理页来源，MinerU 中间 JSON 未标出跨页续表，原生基准不输出续表关系。该组结果覆盖当前样本上的页内定位，跨页续表召回仍未知。

## DOCX 实测

以 A02 的四个工程锚点单列。三条路径都保留了 SI 标题和 7×5 表。Table S1 标题在输出中可定位，但三条路径都没有把它挂接到表对象。Docling 输出脚注文本和 `footnote` 类型，其与 OOXML 正文调用点的对应仍需回查。MinerU 把 Fig. S1 关联到图对象。原生基准保留图题文字，MinerU 和原生基准均未命中原生脚注正文。文件页码不用于 DOCX 的结构定位。 [OOXML 锚点](anchors.json)

| A02 定位 | 原生 | Docling | MinerU Flash |
|---|---|---|---|
| 正文元素 1，SI 标题 | 文字 | 文字 | 文字 |
| 正文元素 6，Fig. S1 | 文字 | 文字 | 图对象关联图题 |
| 正文元素 8–9，Table S1 | 文字和 7×5 表 | 文字和 7×5 表 | 文字和 7×5 表 |
| 正文元素 3，脚注 ID 1 | 未命中 | 类型化脚注正文 | 未命中 |

## 耗时与资源

全部 15 项正式运行退出 0，无超时。每资产独立启动进程，计时包含启动、本地模型加载、解析与导出。以下每格为秒 / 峰值进程树 RSS（MiB）/ 输出大小（KiB）。RSS 每约 20 ms 采样，对瞬时峰值为下界，进程间共享驻留页可能重复计数。三路径输出范围和容器格式有差异，大小用于本地磁盘估算。

| 资产 | 原生 | Docling | MinerU |
|---|---:|---:|---:|
| A01 | 0.235 / 60.8 / 118.4 | 14.953 / 2082.2 / 339.4 | 135.109 / 3793.6 / 2999.9 |
| A02 DOCX | 0.156 / 30.1 / 1.3 | 3.500 / 330.8 / 370.3 | 1.843 / 112.4 / 59.2 |
| A03 | 0.234 / 52.8 / 141.0 | 12.515 / 1949.6 / 321.1 | 84.812 / 3807.1 / 1048.0 |
| A04 | 0.188 / 48.7 / 81.7 | 17.750 / 1868.2 / 781.8 | 120.344 / 4301.2 / 2347.3 |
| A05 | 0.250 / 50.2 / 79.3 | 11.375 / 1811.5 / 217.4 | 94.375 / 3417.0 / 1151.2 |

四份 PDF 上，Docling 为 11.375–17.750 秒、约 1.77–2.03 GiB 峰值 RSS，MinerU 为 84.812–135.109 秒、约 3.34–4.20 GiB。预运行中，MinerU DOCX 带 `--pages all` 时返回 1，修正为 Flash 且省略 PDF 分页参数后通过。早期安装与解析并发的计时、粗采样结果及主动中止的预运行均保留在私有目录，正式资源表采用后续串行批次。 [运行与失败记录](environment_and_runs.md)

## 复现

三个环境使用独立 `pyproject.toml` 与 `uv.lock`，根目录 `.python-version` 固定 3.12.13。三个环境的 `uv lock --check --offline` 均退出 0。软件和模型准备、解释器路径、运行命令及权重哈希见环境记录。准备好锁定缓存后，在项目根目录用以下命令复核本轮已有输出。脚本验证输入大小与 SHA-256，并把每个输出绑定到成功的运行记录、路径和 SHA-256。 [原生锁](envs/native/uv.lock) · [Docling 锁](envs/docling/uv.lock) · [MinerU 锁](envs/mineru/uv.lock) · [核查脚本锁](check_anchors.py.lock) · [环境与重跑命令](environment_and_runs.md)

```powershell
$env:UV_CACHE_DIR = "$PWD/.catalystkb/k1-02/uv-cache"
uv sync --locked --offline --script artifacts/K1/K1-02/check_anchors.py --python 3.12.13
uv run --locked --offline --python 3.12.13 --script artifacts/K1/K1-02/check_anchors.py `
  --run native=20261130T103552-30868 `
  --run docling=20261130T103554-7776 `
  --run mineru=20261130T103654-34376
```

锚点复核退出 0，15 份记录均完成比较，结果留在 `.catalystkb/k1-02/anchor-results.json`。项目原有回归 `uv run --locked --offline pytest -q` 为 49 项通过。验收复核修正了评分器退出码，任一已请求的资产与引擎组合无法完成评分时整体退出 1，并保留失败诊断及其余评分。 [独立审核](independent_review.md) · [验收复核](acceptance.md)

原生和 Docling 各重跑 5 项。原生 5/5 输出字节一致，Docling 4/5 字节一致，A03 仅首个表对象的左右边界坐标有浮点变化。用两组输出运行同一锚点核查，结果的 SHA-256 相同。MinerU 只核验了正式批次输出哈希。K1-03 需保留原始坐标并在验证时明确定位容差。 [重放记录](run_results.md) · [模型文件哈希](model_hashes.json)

## K1-03 选型依据

建议用 **Docling 作为 PDF 和 DOCX 的主结构解析器**，在 PDF 入口同时保留 **原生基准的物理页、原始链接和文字旁证**。Docling 的 PDF 图题及表题关联覆盖更完整，比本机 MinerU Basic 用时短且峰值 RSS 低，并且是三条路径中唯一命中 A02 原生脚注正文的路径。原生基准补足 A03 和 A04 的 PDF SI 链接，主文与 SI 的已批准关系继续由登记资产引用提供。DOCX 源位置保留 OOXML 正文元素、原生脚注 ID 和表行列。

MinerU 保留作局部复核候选。A01 它类型化了表脚注，A02 它关联了图题；A01 与 A03 的表拆分、A04 的图题短片段和表尺寸优先回查。进入 K1-03 时，应在冻结 IR 中分别落单页定位和人工确认的跨页片段，保留每段原页、证据框和引擎来源。未确认的续表和脚注归属保留待核。原生链接保留 URI 和来源位置，许可待核的链接目标仍从本轮输入排除。K1-02 本批对比已验收，K1-03 台账为 `planned`。 [验收报告](acceptance.md)
