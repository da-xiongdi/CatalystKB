# K0-01 环境执行证据

2026-11-29，Windows x64；本地 Git 2.45.1.windows.1，main 尚无提交，`git remote -v` 无输出。使用 uv 0.10.12，项目环境独立于其他项目及 Conda。

- `uv python install 3.12`：退出码 0，安装 CPython 3.12.13；`uv python find --managed-python 3.12.13` 返回 `C:\Users\dzy\AppData\Roaming\uv\python\cpython-3.12.13-windows-x86_64-none\python.exe`。
- 首次 `uv lock` 退出码 2：PowerShell UTF-8 BOM 导致版本文件请求无法解析，并发现 PATH 上不兼容的 3.8.8；未安装到该解释器。移除三个配置文件 BOM 后重新执行 `uv lock`，退出码 0。
- `uv sync --locked --python <上述解释器>` 和 `uv lock --check` 均退出码 0，生成项目 `.venv`；Pydantic 2.14.4、pytest 9.2.0。硬链接失败后 uv 自动回退文件复制，安装成功。
- 设置 `UV_PROJECT_ENVIRONMENT=D:\work\CatalystKB\artifacts\K0\K0-01\rebuild-venv`，对全新路径执行相同 `uv sync --locked --python <上述解释器>`，退出码 0；原始输出见 rebuild.log。PowerShell 对 native stderr 包装了 NativeCommandError 字样，但 uv 实际退出码为 0，环境创建和安装均完成。
- 项目环境及重建环境分别运行 `python artifacts/K0/K0-01/check_environment.py`，退出码 0；见 project-check.log、rebuild-check.log。实际解释器路径、版本、SQLite 3.50.4、外键拒绝与事务回滚均已验证。
- 配置及锁 SHA-256 见 hashes.txt。重建环境清理命令被执行策略拒绝，暂保留于上述专属目录且被 Git 忽略；未将清理标为成功。

当前配置 `tool.uv.package = false` 支持源码建立前锁定。K0-03 建立 src 包及 CLI 时应统一配置构建后端、包发现和入口点，移除该设置并重新锁定、验证安装与正常 CLI；本任务未测试尚不存在的 CLI。环境记录不构成 M0 验收。
