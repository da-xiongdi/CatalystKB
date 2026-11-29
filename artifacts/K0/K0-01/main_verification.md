# K0-01 主 Agent 复核

2026-11-29 · 项目根目录 `D:/work/CatalystKB`。

| 实际命令 | 退出码与结果 |
|---|---|
| `uv lock --check --offline` | 0，解析 12 个锁定成员。 |
| `uv --version`、`uv python list --only-installed --managed-python` | 0，uv `0.10.12`，uv 已管理 Windows x64 CPython `3.12.13`。 |
| `uv run --offline --no-sync python artifacts/K0/K0-01/check_environment.py` | 0，项目解释器为 `D:\work\CatalystKB\.venv\Scripts\python.exe`，Python `3.12.13`，SQLite `3.50.4`，Pydantic `2.14.4`，pytest `9.2.0`。SQLite 外键拒绝和事务回滚均实际通过。 |
| `Get-FileHash -Algorithm SHA256 -LiteralPath 'uv.lock','.python-version','pyproject.toml'` | 0，锁 SHA-256 `aae7fdc95c11a81673fedaedc0d6dfba352384dc1a14fff20af559f9f9e3d517`，Python pin SHA-256 `50b10393ce287fb4af7616d016dd16ac1a56412af4d2c74cde7ddc5ad5c78761`。 |

`sys.base_prefix` 为 `C:\Users\dzy\AppData\Roaming\uv\python\cpython-3.12.13-windows-x86_64-none`。Git 忽略检查返回项目规则 `.gitignore:1:.venv/`。临时干净重建由环境执行人实跑，主 Agent 对照其日志与实际解释器复核。后续如更新项目打包及配置，K0-03 再校验最终锁和重建。
