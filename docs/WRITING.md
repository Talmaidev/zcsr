# ZCSR Documentation Writing Rules

适用于本伞仓与各组件仓的 `README.md` 和 `docs/`。

1. **描述能力，不描述规模。** 写产品提供什么、边界在哪、谁拥有什么，不写测试数、通过率、行数、文件数、函数数、条件指令数或“N 项 marker”。规模是实现的副产品，不是产品承诺。同一口径适用于 `CHANGES.txt` 与站点文案。
2. **要证明“能用”，就给可复现命令，不给统计数字。** 需要证据时指向单一事实源：`ctest` 输出、构建日志、运行日志或探针输出。
3. **文档只写当前设计，不写审计存档。** 架构图、算法公式、契约、接入方式和操作说明保持最新；不把历史快照、测试日志、逐轮工作记录、任务过程或 AI 执行痕迹放进 `docs/`。历史由 Git 保存，文档不承担归档职责。
4. **术语分三类处理。**
   - **第 1 类：原产方/标准/项目自有符号与术语，永远保留原 English/ID，不翻译、不造词。** 平台、库、工具、标准、API、CMake target、option、header、文件名、路径、模块名、环境名与代码符号按原名保留；官方手册/标准拥有其术语（如 ISO C/C++ 的 `std::vector` 原名，OpenGL/GLES、FFmpeg、Android NDK 等用各自手册词）。
   - **第 2 类：无歧义通用词**（layout、panel、rectangle、viewport、canvas、preset、host、decode、encode、dock/docking、slope 等）中英均可，但同一文档或术语表只选定一个 canonical 写法，不来回换同义词。
   - **第 3 类：AI 生造、翻译腔或无人使用的词一律不用**，改成真实领域表达。

   Canonical 映射：`path` 仅用于文件/系统路径；图形管线用 `pipeline`，不把管线写成 path。`mask` 按语境用 `shadow mask` / `bitmask` / `coverage mask`，不笼统造词。`平色` 按实际语义改 `flat color` 或 `flat albedo`；`合成` 按语境 `compositing` / `composite`，函数复合/代码符号才用 `composition` / `compose`。`绑定` 区分 `bind`（动作）与 `binding`（对象/契约/状态），`zcsr_linear_space_3d_binding` 等符号保留。`直通` 用 `passthrough`；`斜面` 按几何语境选 `slope` 或 `bevel`，同一文档选一个；`host` 用 `host`；`解码/编码` 用 `decode` / `encode`；`预置根` 统一 `prebuilt root`；`分割树` 属翻译腔，用 `split tree`（或按实际结构 `layout tree`，全文统一），不用“分割树”。`布局 layout`、`面板 panel`、`矩形 rectangle`、`视口 viewport`、`画布 canvas`、`预设 preset` 是通用词，不算 AI 语；`停靠 dock/docking` 是既有标准 UI 术语。模块简写写完整 target ID：`zcsr_glrender`、`zcsr_light2d`、`zcsr_color_pipeline`；散文中 `gl_render3d` 补 `.h` 为 `gl_render3d.h`。相机/投影契约用 `projection space`，封闭渲染环境用 `render environment`，不用混合词 `projection environment`。状态注不中英并列：标题尾中文方括号状态注改纯英文。拿不准是否行业标准词或项目内部术语时，保留原 English/ID 并列入待裁决清单，不造新译名。

契约常量是例外：ABI 布局、容量上限、格式版本、像素格式、版本号等会改变读者对兼容性的判断，必须写死在文档里。能力枚举保留内容，用列表或表格定义集合，不靠数量词。
