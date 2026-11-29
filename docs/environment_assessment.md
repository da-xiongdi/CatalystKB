# Python 与解析环境核查

2026-11-29 · Windows x64 工作区只读核查。推荐主项目使用 **CPython 3.12 系列**，K0-01 记录实际补丁号、SQLite 库版本和架构后正式锁定。

| 检查 | 本机观察 |
|---|---|
| `Get-Command codex,uv,python,git` / 版本命令 | Codex CLI `0.171.0-alpha.13.2`，uv `0.10.12`，Git `2.45.1.windows.1`，PATH 的 Python `3.8.8` 来自 Anaconda base。 |
| `uv python list --only-installed` | uv 已安装 Python `3.14.3`，另发现系统 PATH 中 Anaconda 解释器。本次未发现 uv 可用的 3.12。 |
| 项目目录与 Git | 启动前只见 `docs/` 和三个输入。未初始化 Git，也没有项目 `.venv`、Python 配置和锁。 |

### 兼容性判断

| 依赖或解析候选 | 官方元数据及设计影响 |
|---|---|
| 标准库 `sqlite3`、`decimal`、`json`、`argparse` | 作为首期 SQLite、精度、JSON 和 CLI 工具。K0 确认所获解释器的 SQLite 外键与事务能力。 |
| Pydantic 2.14.4 | Requires-Python `>=3.10`，支持 3.12。其原生核心的 Windows wheel 及依赖锁需解析验证。 [Pydantic 发行元数据](https://pypi.org/project/pydantic/2.14.4/) |
| pytest | PyPI 当前声明 `>=3.10` 并列出 Windows/3.12。K0 只锁开发依赖。 [pytest 发行元数据](https://pypi.org/project/pytest/) |
| Docling 2.126.0 | 声明 `>=3.10,<4`，具备本地运行路径，具体 OCR、权重、原生依赖和平台组合在 K1 验证。 [Docling 发行元数据](https://pypi.org/project/docling/2.126.0/) |
| MinerU 4.1.7 | 声明 `>=3.11,<3.15`，许可标记 `LicenseRef-MinerU-Open-Source-License`，解析后端、模型权重许可和离线性需核查。 [MinerU 发行元数据](https://pypi.org/project/mineru/4.1.7/) |

3.12 落在核心候选和两种解析器的元数据区间，较原设优先 3.11 有更长的官方安全支持周期。上表版本用于核对元数据，正式版本选择由目标机锁解析和 smoke test 决定。依赖声明只验证解释器范围，模型权重、驱动、CPU/GPU、Windows x64 wheel、运行性能及许可按具体后端验证。主项目默认不把重量级解析 SDK 纳入依赖，使用固定版本的本地 IR 文件协议。这样主项目的 Python 选择可与各解析器兼容方案解耦。 [Python 版本维护状态](https://devguide.python.org/versions/)

### K0 执行方案

1. 用户授权 K0 后在独立终端使用 uv 管理解释器。用 `uv python install 3.12` 及 `uv python find --managed-python 3.12` 确认可用补丁版。已有 `CONDA_PREFIX` 时用显式 uv 管理解释器并校验解释器路径，避免 `--active`、`--system` 与对共享环境的 pip/conda 操作。
2. K0-01/K0-03 创建包含 `requires-python = ">=3.12,<3.13"` 的 `pyproject.toml`、置入实际补丁号的 `.python-version`、`uv.lock` 和项目 `.venv`。按开发依赖分组。用 `uv lock`、`uv sync --locked --python <uv-managed-executable>` 生成并重建，对约定的 Python 补丁号与 `sys.executable` `.venv` 路径进行断言。Git 纳入配置与锁，忽略虚拟环境、秘密及受限数据。
3. 记录 uv 版本、平台、解释器与 SQLite 版本、锁哈希、装包和离线业务测试证据。移除临时验证环境按项目安全约定处理。依赖重建用新临时环境避免破坏正在使用的环境。运行离线测试时 `uv run --no-sync`，夹具模拟真实 provider，测试主动拦截出网。
4. K0-04 写明两个解析器候选的环境与真实样本评估矩阵。K1 获准时分别建解析器本地环境/容器及锁，验证 Windows 或经同意使用独立 WSL/Linux 后端、CPU/GPU、权重校验与网络依赖、表格和 SI 定位。实际失败按矩阵登记。必要时固定可用后端或更换解析器环境。

本轮仅查本机及公开元数据，未创建或同步环境。 [uv 项目环境配置](https://docs.astral.sh/uv/concepts/projects/config/) · [uv 锁定与同步](https://docs.astral.sh/uv/concepts/projects/sync/)
