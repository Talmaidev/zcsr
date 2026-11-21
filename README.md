# ZCSR

ZCSR 1.0 是一个纯 C11 的 2.5D 游戏/渲染内核与工具链。

本仓库是 **元仓库（umbrella repository）**，只做组件索引、版本口径、构建顺序和验证基线说明。每个组件保留自己的源码、提交历史、发布记录和 issue；这里不复制代码，也不使用 git submodule。

## 组件

| 组件 | 仓库 | 职责 |
|---|---|---|
| engine | [zero-coupling-signal-router](https://github.com/Talmaidev/zero-coupling-signal-router) | C11 2.5D 引擎，26 个模块静态库，公开契约头 |
| UIM | [UIM](https://github.com/Talmaidev/UIM) | UI Instance Model + page manager |
| runtime | [zcsr_runtime](https://github.com/Talmaidev/zcsr_runtime) | 窗口、主循环、宿主生命周期 |
| editor | [zcsr_editor](https://github.com/Talmaidev/zcsr_editor) | Windows 开发者入口 |
| tools | [zcsr_tools](https://github.com/Talmaidev/zcsr_tools) | debug overlay + 2.5D workspace |
| release | [zcsr-release](https://github.com/Talmaidev/zcsr-release) | 1.0 源码包、校验和、构建与验证说明 |

## 1.0 版本口径

- 引擎发布版本：`1.0.0`，tag `v1.0.0`
- 版本宏：`include/zcsr/version.h`
- UIM、runtime、editor、tools 跟随 `main`，不单独占用版本 tag
- 后续 `v1.1`、`v1.2` 只在真实功能更新时创建

## 架构关系

```text
zcsr_editor
  ├── UIM
  ├── zcsr_runtime
  ├── zcsr_tools
  └── zcsr engine
       ├── core / signal / hsm / platform
       ├── glrender / light2d / sprite / camera / camera3d / culling / atlas / font / image / color_pipeline
       ├── audio / audiomix / music / input / inputext / assets / resource / file_service
       └── collision / save / ui / viewport
```

engine 不知道上层产品存在。组件之间通过 `include/zcsr/` 下的契约头连接，不 include 另一个模块的源码。

## 构建顺序

1. engine
2. UIM
3. zcsr_runtime
4. zcsr_tools
5. zcsr_editor

## 验证基线

- 构建：CMake 3.16+ / C11 / Visual Studio 18
- engine Debug：31/31 CTest 通过
- engine Release：31/31 CTest 通过
- editor：Windows-only；非 Windows 编译显式拒绝

## 仓库边界

- 本仓库不保存第二份源码，不镜像组件历史
- 组件发布物和校验和放在 `zcsr-release`
- 一次性计划、审计、报告和审阅转储不进入发布面
- 元仓库本身不打版本 tag；发布 tag 只放在 engine
