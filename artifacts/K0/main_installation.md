# K0 项目脚本安装复核

2026-11-29 · Windows x64 · `D:/work/CatalystKB`。K0-01 预安装配置的锁保留在环境证据中。正式工程配置使用可编辑项目条目、本机 uv 0.10.12 自带的同版本 `uv_build` 和项目级 Python 3.12.13。

| 相对路径 | 实际 SHA-256 |
|---|---|
| `pyproject.toml` | `7f34d145a55d34d38402ec9c3b1859b92938e1867c3df24c281c66578a2e4886` |
| `uv.lock` | `8972dc11faab251e3f00c2db09f384df656c691c799de7922fca5fc68730a0d2` |
| `.python-version` | `50b10393ce287fb4af7616d016dd16ac1a56412af4d2c74cde7ddc5ad5c78761` |

| 实际命令 | 结果 |
|---|---|
| `uv lock --offline`、`uv lock --check --offline` | 均退出 0，锁解析 12 个成员。 |
| `uv python find --managed-python 3.12.13`、`uv sync --locked --offline --python <返回的路径>` | 均退出 0，构建并安装 `catalystkb==0.1.0`。uv 硬链接退回复制，项目安装成功。 |
| `uv run --offline --no-sync python -m pytest -q tests/K0` | 退出 0，12 passed。项目导入走已安装的路径。 |
| `uv run --offline --no-sync python -c 'import catalystkb,sys; print(sys.executable); print(catalystkb.__file__)'` | 退出 0，`D:\work\CatalystKB\.venv\Scripts\python.exe` 从 `D:\work\CatalystKB\src\catalystkb\__init__.py` 导入。 |

打包配置说明见 [构建后端](https://docs.astral.sh/uv/concepts/build-backend/#bundled-build-backend)。
