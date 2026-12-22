# ZCSR

ZCSR 由 engine（渲染与场景内核）、UIM（UI 组件管理）、runtime（窗口与主循环宿主）、editor（工作区模块）、tools（开发工具层）和 release（源码快照与校验和）组成。本仓是 **元仓库（umbrella repository）**，只做组件索引、版本口径、构建顺序、验证基线和仓库边界，不含产品代码；各组件的能力规格、语言标准和验收方式以各仓 README 为准。文档写作口径见 [docs/WRITING.md](docs/WRITING.md)。

## Components

| 组件 | 仓库 | 索引职责 |
|---|---|---|
| engine | [zero-coupling-signal-router](https://github.com/Talmaidev/zero-coupling-signal-router) | C17 渲染与场景内核，静态库加公共契约头，不创建窗口；projection environment、模块划分与实现状态见引擎仓 README 与 docs |
| UIM | [UIM](https://github.com/Talmaidev/UIM) | 最小 UI 组件管理器：注册表、组件实例、属性与生命周期；契约边界见 UIM 仓 README |
| runtime | [zcsr_runtime](https://github.com/Talmaidev/zcsr_runtime) | 运行宿主：单一 OS 窗口、surface、输入泵与主循环 |
| editor | [zcsr_editor](https://github.com/Talmaidev/zcsr_editor) | 由 runtime 宿主承载的编辑器工作区模块；语言边界、platform backend 与 1.0 边界见 editor 仓 README |
| setting page container | [UIM](https://github.com/Talmaidev/UIM) (legacy target name) | 设置页身份与可见性的独立 owner，归属 UIM 仓；不是路由栈，也不持有菜单或组件类型 |
| tools | [zcsr_tools](https://github.com/Talmaidev/zcsr_tools) | 独立开发工具层：调试、基准、领域工具与固定工作区参考，不是产品入口；工具清单见 tools 仓 README |
| release | [zcsr-release](https://github.com/Talmaidev/zcsr-release) | 来自 `main` 的源码快照、校验和与构建验证记录 |

## Version Policy

- 目标版本号：`1.0.0`（内部版本，尚未稳定，不代表已发布）
- 当前不创建任何 tag 或 release；各仓以 `main` 为唯一口径，不使用移动的 tag 快照
- 版本宏：`include/zcsr/version.h`
- engine、UIM、runtime、editor、tools 的源码包由 `git archive` 从各仓 `main` 的切点提交生成，不含 `.git` 历史；当前 `dist/` 的切点为 2026-12-19，落后于各仓当前 `main`，切点明细与是否重建以 `zcsr-release/README.md` 为准
- `zcsr-release` 记录快照切点、校验和与构建验证口径
- 稳定后是否创建版本 tag 再单独决定；届时统一 pin 同一组 tag/SHA 并重建仓清单

## Architecture

Ownership (process):

```text
zcsr_runtime                         runtime host: one window, one main loop
  ├── zcsr_editor                    editor workspace module
  └── game module                    scene runtime (one consumer of the engine)
```

Build links (not ownership):

```text
zcsr_editor ──links──> UIM
zcsr_editor ──links──> engine
game module ──links──> engine
zcsr_runtime ──links──> engine targets（导出的 runtime 库不依赖 UIM）
zcsr_runtime player ──links──> UIM（可选 player / settings page 消费方）
zcsr_tools ──consumes──> engine CMake targets; runtime/UIM headers only for its fixed workspace reference
```

engine 不知道上层产品存在。组件之间通过 `include/zcsr/` 下的契约头连接，不 include 另一个模块的源码。`zcsr_tools` 是独立 developer tool layer，不是 editor 的固定依赖。

## Build Entry

元仓提供唯一 workspace 级构建管理脚本 `tools/zcsr_build.py`：它从 `components.json` 读取组件与依赖顺序，为每个组件使用独立 out-of-tree 构建目录，并分开报告 configure、build 与 ctest 状态。组件 README 只保留 standalone 接入说明，不复制 workspace 构建命令矩阵。

```powershell
python tools/zcsr_build.py
python tools/zcsr_build.py --only runtime
python tools/zcsr_build.py --only editor,tools --config Debug
python tools/zcsr_build.py --build-root D:/zcsr-build --dry-run
```

On POSIX shells (Linux, macOS, Git Bash, MSYS2, WSL), the same entry has an
optional thin frontend `tools/zcsr_build.sh`: run
`sh tools/zcsr_build.sh --only runtime`. The frontend only finds a Python
interpreter and execs the Python entry; it is not a second build manager. On
Windows, invoke `python tools/zcsr_build.py` directly from cmd or PowerShell.

构建根目录默认位于系统临时目录；脚本拒绝把构建根目录放进任何组件 checkout 或 workspace 目录。ctest 原始输出写入对应组件日志，脚本不汇总测试数量或通过率。

## Build Order

按各仓 CMakeLists 记录的实际依赖：

- 依赖链顺序：engine → UIM → runtime。editor 链接 UIM 与 engine，并由 runtime 宿主承载，随 runtime 之后接入。
- tools 是独立开发工具层：消费 engine CMake target；仅其固定工作区参考引用 runtime/UIM 头文件。它不在 editor 的依赖链上，不阻塞 editor，可与 editor 并行构建。

## Maintenance Baseline

本项目只对未来主流系统负责维护，不对更老系统承诺兼容：

- Windows 10+
- macOS 15+
- Android 13+（API 33+）
- Linux 2026 基线（SteamOS 当前 PC 基线）

各仓具体的 platform backend 与依赖以其 README 和 CMakeLists 为准。

## Verification Baseline

- 构建工具：各仓独立配置 CMake 3.16；engine 自身要求 CMake 3.21，凡是把 engine 作为子目录接入的 consumer 实际按 3.21+ 配置；以各仓 `CMakeLists.txt` 实际为准。语言标准按组件仓 README。
- 无 prebuilt 干净快照：跳过项由测试自身标注并在输出中可见；是否通过以各仓真实配置、构建与 CTest 输出为准，元仓不代为声明测试结果。

交付能力与 CI 自动化验证是两个口径，不互相替代：

- 交付目标与 1.0 范围：见各仓 README 与 `docs/`；本元仓不代为声明各平台构建或验收结果。
- 平台验证矩阵：Windows 10+、macOS 15+、Android 13+（API 33+）、Linux 2026 / SteamOS 当前 PC 基线各系统的 backend、依赖、验证证据与未验证项，统一记录在引擎仓单一矩阵 `zero-coupling-signal-router/docs/PLATFORM_VERIFICATION.md`；本仓不复制该矩阵，不把未验证项写成已通过，也不单挑某个系统写例外条款。
- CI 自动化验证：以各仓 `.github/workflows` 为准；各仓 CI 作业与 engine workflow 的 runner 配置见各自仓与上述矩阵。

- 文档 lint：`python tools/check_docs_no_tallies.py --root . --root ../zero-coupling-signal-router --root ../UIM --root ../zcsr_runtime --root ../zcsr_editor --root ../zcsr_tools --root ../Talmaidev --root ../Talmaidev.github.io --root ../zcsr-release`；命中散文中的自计量数字即失败。
- 组件索引一致性：`python tools/check_components_consistency.py`；README 与 `components.json` 描述的组件集必须一致。

## Repository Boundaries

- 本仓库不保存第二份源码，不镜像组件历史
- 组件发布物和校验和放在 `zcsr-release`
- 一次性计划、审计、报告和审阅转储不进入发布面
- 当前不设 tag/release；后续发布必须在各组件仓 pin 同一组 tag/SHA；元仓只做清单和校验，不复制源码
