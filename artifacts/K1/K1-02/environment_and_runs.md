# K1-02 环境与运行方法

2026-11-30，Windows x64；Intel i5-13600KF，14 核 20 逻辑线程，63.8 GiB RAM；存在 RTX 5060，但本轮显式 CPU。各环境均为独立 uv 项目，`envs/*/uv.lock` 是依赖锁。uv 0.10.12，Python 3.12.13，实际解释器为 `.catalystkb/k1-02/{native,docling,mineru}/Scripts/python.exe`；Python 基础安装由 uv 管理。所有输入和输出保存在 git 忽略的 `.catalystkb/`。资产代号与哈希见 `anchors.json`。

建立环境：分别设置 `UV_CACHE_DIR=D:\work\CatalystKB\.catalystkb\k1-02\cache`、`TEMP` 和 `TMP` 为 `.catalystkb/k1-02/tmp` 的绝对路径；对 `native`、`docling`、`mineru` 分别设置 `UV_PROJECT_ENVIRONMENT` 为对应私有环境绝对路径，执行 `uv sync --locked --project artifacts/K1/K1-02/envs/<name> --python 3.12`。本轮 PyMuPDF 2.2、python-docx 1.2.0、Docling 2.154.0、MinerU 4.2.3。MinerU 初次声明不存在的 `core` extra，uv 警告并按基础包安装；之后删除无效 extra 并重新锁定。

预取仅模型，不带文献：Docling `docling-tools models download layout tableformer --output-dir .catalystkb/k1-02/docling-models`；MinerU `mineru-kit models download --tier basic --small-backend onnx --source huggingface`。Docling layout heron revisions `8f39ad3c0b4c58e9c2d2c84a38465abf757272d8`、ONNX `40bde044036bb181c130ddf6c51792187268748f`，tableformer `docling-project/docling-models` v2.3.0 commit `fc0f2d45e2218ea24bce5045f58a389aed16dc23`。MinerU `opendatalab/MinerU-4_models_onnx` 下载元数据 commit `de70e917d417d8bdee7b985f9431d52b35efcd23`。最终实际本地模型各文件 SHA-256 在 `model_hashes.json`。下载时 MinerU 默认将约 858 MB 写入用户 `.mineru/models`；该副本保留，运行使用复制到 `.catalystkb/k1-02/mineru-home/models` 的副本。

将 `offline_sitecustomize.py` 复制为 `.catalystkb/k1-02/audit/sitecustomize.py`。串行运行 `.catalystkb/k1-02/native/Scripts/python.exe artifacts/K1/K1-02/benchmark.py native`，再以 `docling`、`mineru` 依次替换末参数。每次创建独立运行目录；单项结果记录源哈希、退出状态、超时、采样 RSS、输出 SHA-256 与日志。运行前校验输入计数、固定锚点哈希、清单中两份哈希及字节数；每项超时 1800 秒。运行命令具体参数见 `benchmark.py`。Docling PDF 关闭 OCR，开启表结构，强制 CPU 4 线程，禁远程服务和外部插件，输出原生 JSON；DOCX 使用默认本地管线。MinerU PDF 用 CPU ONNX basic，DOCX 为 flash，原生 ZIP；禁远程调用，逐项全页。原生 PDF 用 PyMuPDF 的页文本与链接，DOCX 用 python-docx 正文块和表格。

子进程设置 `HF_HUB_OFFLINE=1`、`TRANSFORMERS_OFFLINE=1`、`MINERU_MODEL_SOURCE=local`、`CUDA_VISIBLE_DEVICES=''`，并用 Python audit hook 阻止 `socket.connect` 和 DNS 查询；独立测试 `socket.getaddrinfo` 抛出 PermissionError。此为 Python 层控制，不是操作系统级防火墙，不能证明原生扩展的网络完全隔离。采样 RSS 为进程树各进程的同一采样时点常驻内存之和，20 ms 间隔，短峰可能漏采，Windows 共享页可能重复计数；时间为子进程墙钟时间，包含冷启动，不是硬件独占实验。各文件及 ZIP 仅保存本地，不作为科研真值。

复现模型下载时应先设置 `MINERU_HOME=D:\work\CatalystKB\.catalystkb\k1-02\mineru-home`，`HF_HOME` 设置到 D 盘私有缓存，并使用上述模型命令；本轮因为首次未设置 `MINERU_HOME`，预取后将默认模型目录完整复制到该私有目录。实际 benchmark 使用 D 盘路径。可检查模型本地状态：`mineru-kit models show`，须同样设置 `MINERU_HOME`。模型下载依赖在线服务，本地运行使用已获权重；网络端 revision 不可变重建还需按本地文件哈希核对。

PowerShell 环境、下载和运行入口（在仓库根目录）：

```powershell
$taskBase = Join-Path $PWD.Path '.catalystkb\k1-02'
New-Item -ItemType Directory -Force "$taskBase\tmp","$taskBase\audit" | Out-Null
$env:UV_CACHE_DIR = "$taskBase\cache"
$env:TEMP = "$taskBase\tmp"
$env:TMP = $env:TEMP
foreach ($parser in @('native', 'docling', 'mineru')) {
    $env:UV_PROJECT_ENVIRONMENT = "$taskBase\$parser"
    uv sync --locked --project "artifacts/K1/K1-02/envs/$parser" --python 3.12.13
    if ($LASTEXITCODE) { throw "uv sync failed for $parser" }
}
$env:HF_HOME = "$taskBase\hf-docling"
& "$taskBase\docling\Scripts\docling-tools.exe" models download layout tableformer --output-dir "$taskBase\docling-models"
$env:HF_HOME = "$taskBase\hf"
$env:MINERU_HOME = "$taskBase\mineru-home"
& "$taskBase\mineru\Scripts\mineru-kit.exe" models download --tier basic --small-backend onnx --source huggingface
& "$taskBase\native\Scripts\python.exe" artifacts/K1/K1-02/hash_models.py --check
if ($LASTEXITCODE) { throw 'Frozen model verification failed' }
Copy-Item artifacts/K1/K1-02/offline_sitecustomize.py "$taskBase\audit\sitecustomize.py"
foreach ($parser in @('native', 'docling', 'mineru')) {
    & "$taskBase\native\Scripts\python.exe" artifacts/K1/K1-02/benchmark.py $parser
    if ($LASTEXITCODE) { throw "Benchmark failed for $parser" }
}
```

本机已有三个锁定环境及五件登记资产。保留本地权重时可跳过两条下载命令，直接核对模型清单并运行。重建环境可从预置的 uv 缓存加 `--offline` 同步。模型下载命令使用发布工具的默认来源版本，若远端版本变化，以记录的提交还原权重或使用已留存的副本，再通过 `hash_models.py --check`。

三套锁分别执行 `uv lock --check --offline --project artifacts/K1/K1-02/envs/<name>` 均通过；执行脚本 `py_compile` 通过。锁 SHA-256 分别为 native `e79f23391db8809a8f6352f72574dec6e644031d988edf3208eeb3d681cebc69`、Docling `ac56651165fd548e1edf52eea4bd26702140dbec571f4184b82e7fe1a63e8201`、MinerU `61ad71b1a07e770d2e95606137adbb956bfbd46a6ac259a31fb9b2a3e476e97e`。

尝试记录：`records-initial/` 是安装重叠时的 native 初测，不用于性能比较；`runs/20261130T103130-12816/mineru/` DOCX 因误传 PDF 页码失败，退出 1，无输出，修正后预运行成功；`runs/20261130T103339-29648/docling/` 是主动中止的早期批次，不用于比较。正式串行首轮 native `runs/20261130T103552-30868/native/`、Docling `runs/20261130T103554-7776/docling/`、MinerU `runs/20261130T103654-34376/mineru/`；前两者已按登记文件双哈希检查，且由主 Agent 独立核对固定清单，后者运行内另校验 anchors。重放批次逐项增加运行内 anchors 检查，结果见本报告后续记录。失败、初测、成功输出及日志均保留于私有目录。

交付脚本整理后再次通过正常入口。原生 A01/A02 为 `20261130T105152-9832`，Docling A02 为 `20261130T105153-9896`，MinerU A02 为 `20261130T105157-13628`，四项均退出 0。模型清单复算一致。正式计时和重放差异见 [运行结果](run_results.md)。
