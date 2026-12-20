# ZCSR

ZCSR 由以下仓组成：engine（渲染与场景内核）、UIM（UI 组件管理）、runtime（窗口与主循环宿主）、editor（工作区模块）、tools（开发工具层）。本仓只做组件索引、版本口径与验证基线，不含产品代码；各组件的语言与验收以各仓 README 为准。文档写作口径见 [docs/WRITING.md](docs/WRITING.md)。

本仓库是 **元仓库（umbrella repository）**，只做组件索引、版本口径、构建顺序和验证基线说明。每个组件保留自己的源码、提交历史、发布记录和 issue；这里不复制代码，也不使用 git submodule。

## 组件

| 组件 | 仓库 | 职责 |
|---|---|---|
| engine | [zero-coupling-signal-router](https://github.com/Talmaidev/zero-coupling-signal-router) | C17 engine library: four closed projection environments (2D, 2.5D, 3D orthographic, 3D perspective) behind public contract headers. No window, no editor UI. |
| runtime | [zcsr_runtime](https://github.com/Talmaidev/zcsr_runtime) | Runtime host: one OS window, one surface, one input pump, one main loop. |
| editor | [zcsr_editor](https://github.com/Talmaidev/zcsr_editor) | Editor workspace module hosted by runtime. Business code C17; the only C++ is the S1 C++17 `imgui_c_bridge` forwarding layer. Authoring UI, documents, assets, commands. No second window. |
| UIM | [UIM](https://github.com/Talmaidev/UIM) | Smallest UI component manager: component registry, component instance, properties, lifecycle. No page/node document in the canonical contract. |
| setting page container | [UIM](https://github.com/Talmaidev/UIM) (legacy target name) | Independent owner of setting page identity and visibility. Not a route stack, not a menu owner. Settings page source composes rows from UIM component instances; the container does not own component types. |
| tools | [zcsr_tools](https://github.com/Talmaidev/zcsr_tools) | Developer tool layer: debug overlay, debug draw, benchmark, pathfinding/RNG/flow-field/spatial-grid utilities, domain packs and the fixed 2.5D workspace reference; not a product entry. |
| release | [zcsr-release](https://github.com/Talmaidev/zcsr-release) | source snapshots from `main`, checksums, build and verification notes. |

## 版本口径

- 目标版本号：`1.0.0`（内部版本，尚未稳定，不代表已发布）
- 当前不创建任何 tag 或 release；各仓以 `main` 为唯一口径，不使用移动的 tag 快照
- 版本宏：`include/zcsr/version.h`
- engine、UIM、runtime、editor、tools 的源码包按各仓 `main` 当前提交生成
- `zcsr-release` 记录同一组各仓 `main` SHA
- 稳定后是否创建版本 tag 再单独决定；届时统一 pin 同一组 tag/SHA 并重建仓清单

## 架构关系

Ownership (process):

```text
zcsr_runtime                         runtime host: one window, one main loop
  ├── zcsr_editor                    editor workspace module
  └── game module                    scene runtime (one consumer of the engine's render environments)
```

Build links (not ownership):

```text
zcsr_editor ──links──> UIM
zcsr_editor ──links──> zero-coupling-signal-router
game module ──links──> zero-coupling-signal-router
zcsr_runtime ──links──> selected engine targets (surface/render bridge)
```

engine 不知道上层产品存在。组件之间通过 `include/zcsr/` 下的契约头连接，不 include 另一个模块的源码。`zcsr_tools` 是独立 developer tool layer，不是 editor 的固定依赖。

## 构建顺序

1. engine
2. UIM
3. zcsr_runtime
4. zcsr_tools
5. zcsr_editor

## 验证基线

- 构建：CMake 3.16+（engine 3.21；Android 子工程同 3.21）/ Visual Studio 18；语言标准按组件仓 README（engine C17；editor C17 + C++17 bridge，macOS host 为 Objective-C；UIM/runtime/tools 见各自仓）
- 无 prebuilt 干净快照：跳过项由测试自身标注并在输出中可见；是否通过以各仓真实配置、构建与 CTest 输出为准，元仓不代为声明测试结果
- editor：Windows/Linux/macOS 三桌面；Android 不纳入 1.0 editor 支持；macOS Cocoa backend contract 与 acceptance gates 见 `zcsr_editor/README.md` 的 macOS 段。
- 文档 lint：`python tools/check_docs_no_tallies.py --root . --root ../zero-coupling-signal-router --root ../zcsr_editor --root ../zcsr_runtime --root ../zcsr_tools --root ../UIM`；命中散文中的自计量数字即失败。
- 组件索引一致性：`python tools/check_components_consistency.py`；README 与 `components.json` 描述的组件集必须一致。

## 仓库边界

- 本仓库不保存第二份源码，不镜像组件历史
- 组件发布物和校验和放在 `zcsr-release`
- 一次性计划、审计、报告和审阅转储不进入发布面
- 当前不设 tag/release；后续发布必须在各组件仓 pin 同一组 tag/SHA；元仓只做清单和校验，不复制源码
