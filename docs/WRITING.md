# ZCSR Documentation Writing Rules

适用于本伞仓与各组件仓的 `README.md` 和 `docs/`。

1. **描述能力，不描述规模。** 写产品提供什么、边界在哪、谁拥有什么，不写测试数、通过率、行数、文件数、函数数、条件指令数或“N 项 marker”。规模是实现的副产品，不是产品承诺。同一口径适用于 `CHANGES.txt` 与站点文案。
2. **要证明“能用”，就给可复现命令，不给统计数字。** 需要证据时指向单一事实源：`ctest` 输出、构建日志、运行日志或探针输出。
3. **文档只写当前设计，不写审计存档。** 架构图、算法公式、契约、接入方式和操作说明保持最新；不把历史快照、测试日志、逐轮工作记录、任务过程或 AI 执行痕迹放进 `docs/`。历史由 Git 保存，文档不承担归档职责。
4. **术语分三类处理。**
   - **第 1 类：原产方/标准/项目自有符号与术语，永远保留原 English/ID，不翻译、不造词。** 平台、库、工具、标准、API、CMake target、option、header、文件名、路径、模块名、环境名与代码符号按原名保留；官方手册/标准拥有其术语（如 OpenGL/GLES、FFmpeg、Android NDK 等用各自手册词）。
   - **第 2 类：无歧义通用词**（layout、panel、rectangle、viewport、canvas、preset、host、decode、encode、dock/docking 等）中英均可，但同一文档或术语表只选定一个 canonical 写法，不来回换同义词。
   - **第 3 类：AI 生造、翻译腔或无人使用的词一律不用**，改成真实领域表达。

   Canonical 裁决：
   - **`path` 按语义分工。** 文件/系统路径用 `path` / `filesystem path`；图形处理链用 `pipeline`，不把管线写成 path；性能热点用 `hot path`；故障分支用 `error path` / `failure path`；升级路线用 `upgrade path` / `migration path`；认证与更新流程用 `authentication flow` / `update flow`；发布配置用 `release configuration` / `shipping build`；实例提交链用 `instanced draw path`；场景加载路线用 `scene loading pipeline`，场景层次地址保留为地址语义；解码链用 `decode pipeline`；`Path A` / `Path B` 是固定标签，原样保留；光线遍历用 `ray traversal`；输入法标准词 `preedit path` 与 CSS `mask` 原样保留；仍可能歧义的词加限定词（`filesystem path`、`comparison metric`）。`render path` 指渲染处理链时写 `render pipeline`。
   - **`mask` 按语义拆分。** 阴影用 `shadow mask`；位标志用 `bitmask`；覆盖与选择用 `coverage mask` / `selection mask`；差值与非零规则写 `difference mask` / `non-zero` / `alpha coverage mask`；CSS `mask` 保留；不笼统用 `mask`。
   - **颜色与几何词形。** `flat color` 仅指 geometry program variant；表面常量颜色用 `constant albedo`；`slope` 与 `bevel` 按真实几何分别选用，同一文档选一个。
   - **歧义单词必须落到明确复合术语。** 单个词存在专业术语歧义时，按实际含义使用明确复合术语说清；中英文皆然，且不止 `surface` 一处。窗口可绘表面用 `window surface` / `native window surface`（代码类型、函数名等符号如 `zcsr_surface`、`zcsr_runtime_shell_surface()` 保留原名）；对外契约用 `public API surface` / `ABI surface`；材质或几何表面按含义用 `material surface` / `surface normal`；若实际是渲染目标，写 `offscreen render target`，不用 `surface`；架构文档或层用 `architecture control document` / `architecture control layer`。裸 `space`、`target`、`control` 等也按真实含义加限定复合词；不做无意义统一，不同概念不硬并。
   - **`composition` 只用于数学函数复合与代码符号 `zcsr_linear_compose`；** Light2D 累积与图层用 `compositing` / `composite`。
   - `render-neutral` 一律写 `renderer-agnostic`。
   - 通用词直接用英文：`layout`、`panel`、`rectangle`、`viewport`、`canvas`、`preset`、`dock` / `docking`；`split tree` 或 `layout tree` 按实际结构选定并全文统一，不用“分割树”。
   - **`Light2D` 不作品牌、产品或手册标签。** 代码标识符 `zcsr_light2d`、`modules/light2d`、`light2d.h` 原样保留；文档指模块用完整 target/ID，指功能用 `2D/2.5D lighting`；不存在 `light3d` 模块，不造新名。
   - 英文术语与相邻中文/代码之间保留空格，不拼黏连词（如 `bindinging`、`colorvertex`）；词形与语法按英文技术散文修正。
   - 其余既有映射：`bind` 是动作，`binding` 是对象/契约/状态，`zcsr_linear_space_3d_binding` 等符号保留；`passthrough`；`decode` / `encode`；`prebuilt root`；模块简写写完整 target ID：`zcsr_glrender`、`zcsr_light2d`、`zcsr_color_pipeline`；散文中 `gl_render3d` 补 `.h` 为 `gl_render3d.h`；相机/投影契约用 `projection space`，封闭渲染环境用 `render environment`，不用混合词 `projection environment`；状态注不中英并列：标题尾中文方括号状态注改纯英文。拿不准是否行业标准词或项目内部术语时，保留原 English/ID 并列入待裁决清单，不造新译名。

契约常量是例外：ABI 布局、容量上限、格式版本、像素格式、版本号等会改变读者对兼容性的判断，必须写死在文档里。能力枚举保留内容，用列表或表格定义集合，不靠数量词。
