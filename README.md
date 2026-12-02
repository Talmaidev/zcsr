# ZCSR

ZCSR 是一套 2.5D 游戏/渲染内核与工具链组件集合。本仓库是 **legacy 元仓库（umbrella index）**，只做组件索引和边界说明；它本身不含产品代码，也不是 1.0 发布证据。各组件的语言/标准以各仓 README 为准：当前 engine 为 C17；editor 业务码为 C17，唯一 C++ 是 S1 的 C++17 `imgui_c_bridge` 翻译层；UIM/runtime/tools 见各自 README。五个组件仓的 `v1.0.0` tag 已创建并 pin 同一组 commit SHA；验收以各组件仓的 README、测试日志和 `zcsr-release` 清单为准。

本仓库是 **元仓库（umbrella repository）**，只做组件索引、版本口径、构建顺序和验证基线说明。每个组件保留自己的源码、提交历史、发布记录和 issue；这里不复制代码，也不使用 git submodule。

## 组件

| 组件 | 仓库 | 职责 |
|---|---|---|
| engine | [zero-coupling-signal-router](https://github.com/Talmaidev/zero-coupling-signal-router) | C17 2.5D engine library, static modules behind public contract headers. No window, no editor UI. |
| runtime | [zcsr_runtime](https://github.com/Talmaidev/zcsr_runtime) | Runtime host: one OS window, one surface, one input pump, one main loop. |
| editor | [zcsr_editor](https://github.com/Talmaidev/zcsr_editor) | Editor workspace module hosted by runtime. Business code C17; the only C++ is the S1 C++17 `imgui_c_bridge` forwarding layer. Authoring UI, documents, assets, commands. No second window. |
| UIM | [UIM](https://github.com/Talmaidev/UIM) | Smallest UI component manager: component registry, component instance, properties, lifecycle. No page/node document in the canonical contract. |
| setting page container | [UIM](https://github.com/Talmaidev/UIM) (legacy target name) | Independent owner of setting page identity and visibility. Not a route stack, not a menu owner. Settings page source composes rows from UIM component instances; the container does not own component types. |
| tools | [zcsr_tools](https://github.com/Talmaidev/zcsr_tools) | Developer tool layer and domain packs. Not a product entry. |
| release | [zcsr-release](https://github.com/Talmaidev/zcsr-release) | 1.0 source package, checksums, build and verification notes. |

## 1.0 版本口径

- 目标版本：`1.0.0`；五仓 `v1.0.0` tag 已创建并指向同一组 commit SHA
- 版本宏：`include/zcsr/version.h`
- engine、UIM、runtime、editor、tools 的 1.0 清单以各仓 `v1.0.0` 为准，不使用移动的 `main`
- `zcsr-release` 记录同一组五仓 SHA
- 后续 `v1.1`、`v1.2` 只在真实功能更新时创建，并同时重建五仓清单

## 架构关系

```text
zcsr_runtime                         runtime host: one window, one main loop
  ├── zcsr_editor                    editor workspace module
  │     ├── UIM                      smallest UI component manager
  │     ├── setting page container  setting page identity and visibility
  │     └── scene authoring            editor Scene mode and .uiscene
  ├── game module                    2.5D scene runtime
  └── zero-coupling-signal-router    engine libraries
       ├── core / signal / hsm / platform
       ├── glrender / light2d / sprite / camera / camera3d / culling / atlas / font / image / color_pipeline
       ├── audio / audiomix / music / input / inputext / assets / resource / file_service
       └── collision / save / ui / viewport
```

engine 不知道上层产品存在。组件之间通过 `include/zcsr/` 下的契约头连接，不 include 另一个模块的源码。`zcsr_tools` 是独立 developer tool layer，不是 editor 的固定依赖。

## 构建顺序

1. engine
2. UIM
3. zcsr_runtime
4. zcsr_tools
5. zcsr_editor

## 验证基线

- 构建：CMake 3.16+ / Visual Studio 18；语言标准按组件仓 README（engine C17；editor C17 + C++17 bridge；UIM/runtime/tools 见各自仓）
- Windows 当前：五仓 CTest 全绿，2 项显式跳过（engine `format_gate`、`audio_switch`）；项数以各仓 README 与构建日志为准
- 无 prebuilt 干净快照：engine 0 失败，skip 均显式标注
- editor：Windows/Linux/macOS 三桌面；Android 不纳入 1.0 editor 支持；macOS Cocoa backend contract 与 acceptance gates 见 `docs/MACOS_VERIFICATION.md`。

## 仓库边界

- 本仓库不保存第二份源码，不镜像组件历史
- 组件发布物和校验和放在 `zcsr-release`
- 一次性计划、审计、报告和审阅转储不进入发布面
- 1.0 发布必须在五个组件仓 pin 同一组 tag/SHA；元仓只做清单和校验，不复制源码
