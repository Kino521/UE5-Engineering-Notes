# 第 12 课 · RDG：为什么 UE5 不让每个渲染 Pass 自己管理所有 GPU 纹理？

> **开放式 UE5 源码进阶 · 第 12 课（历史主题重建版）** · UE 5.8 · 建议 85–90 分钟  
> **历史定位：** 已能从历史对话确认，原第 12 课主题是 RDG（Render Dependency Graph），承接 RHI，涉及 `FRDGBuilder`、`FRDGTexture`、Pass 依赖、瞬态资源、`AddPass` 与 RHI 的边界。**没有检索到原讲义全文。** 以下根据原主题、UE5.8 官方 RDG 文档与工程教学目标重新编写，不冒称逐字恢复原文，不属于原 50 天课表的 Day012。

[上一课：RHI 的跨平台契约](011-rhi-render-hardware-interface.md) · [离线互动实验：Pass 依赖、Culling 与瞬态纹理复用](../../demos/advanced/012-rdg-dependency-memory-lab.html)

**今天的核心概念：Render Dependency Graph（RDG）先声明各渲染步骤“读什么、写什么”，再让引擎根据依赖关系组织执行、资源状态与临时内存。** 它并非取代 RHI，而是在 RHI 上方承担“整张渲染工作图”的协调职责。

![图 12-1：RDG 以读写资源建立 Pass 依赖](../../assets/advanced/012-rdg-pass-dependencies.svg)

*图 12-1 · Depth、Base、Post 与最终输出通过资源读写关联；没人读取的无外部副作用 Pass 有机会被剔除。自绘教学示意，不是 UE5 的真实 RDG Insights 截图。*

---

## 一、第一道设计题：有了 RHI 为什么还不够？

第 11 课解决了“同样的绘制意图如何由 Vulkan、D3D12、Metal 执行”。现在假设你手里有一组 `FRHICommandList`，要渲染下面这些步骤：

```text
Depth Pass       → 写 Depth Texture
Base Pass        → 写 SceneColor
Post Process     → 读取 Depth + SceneColor，写 PostOutput
UI / Present     → 读取最终输出
```

如果你逐个调用 RHI 命令，似乎可以把画面做出来。

但一旦 GPU 需要执行几十上百个 Pass，你就得自己负责：

- 什么时候创建 `SceneColor` 这样的临时纹理？
- 哪个 Pass 必须等另一 Pass 先写完，才能安全读取？
- Vulkan 的 Image Layout / 资源访问状态如何转换？什么时候需要 Barrier？
- 某个 Debug Pass 写出结果但没人使用，是否可以跳过？
- A 纹理最后使用后，B 纹理才开始使用，能否复用同一片临时内存？
- 哪些无依赖的工作可以并行录制，哪些可以与异步 Compute 重叠？

**RHI 能表达资源与命令，不等于掌握整帧全部 Pass 的依赖关系。**

如果每个功能模块都手动安排这些事，最大的危险不是写更多样板代码，而是**局部模块不知道别的模块怎样使用同一份 GPU 资源**。

这就是 RDG 必须存在的工程动机。

Epic UE 5.8 官方《Render Dependency Graph》把资源状态转换、异步计算 Fence、临时资源生命周期与别名分配、并行记录、Pass Culling、验证及可视化列为核心能力。

## 二、如果从零实现 RDG，先试三种方案

### 方案 A：按书写顺序一条条执行

```text
Draw Depth
Draw Base
Draw Post
Draw Present
```

优点是容易阅读。

但一旦加入异步 Compute、不同平台的资源布局要求或多个临时缓冲区，调用顺序并不能完整表达**谁读了什么、谁写了什么**。你只看到命令排列，没有可供全局优化的资源依赖。

### 方案 B：每个 Pass 自己申请和释放纹理

例如 Post Process 自己分配两张纹理，执行完就释放。这可以避免数据共享中的一些麻烦，但**每帧频繁申请 GPU 内存、重复保留纹理、错过内存别名机会**，在移动端尤其不理想。

更严重的是，CPU 代码执行到 `Release` 并不意味着 GPU 已用完这块资源。你又回到了第 11 课的资源生命周期与 Fence 问题。

### 方案 C：先描述依赖，再编排执行

这就是 RDG 的思想。

给每个 Pass 声明自己的输入、输出与资源访问，形成一张有向图。然后引擎有机会在图级别处理顺序、屏障、资源内存及无用 Pass。

**好处：** 全局信息更多、可自动检查和优化。**代价：** 代码不再总是“写到这里就执行到这里”，异常的真实位置可能在 Graph 执行期；某些本来靠隐式状态侥幸工作的代码会被依赖验证暴露出来。

---

## 三、RDG 不是另一套图形 API：读懂三种对象

| 对象 | 你可以先这样理解 | 系统边界 |
| --- | --- | --- |
| `FRDGBuilder` | “这次要执行哪些步骤”的构建器 | 创建逻辑资源、配置 Pass、`Execute` |
| `FRDGTexture` | 被 RDG 追踪读写及生命周期的纹理身份 | 创建描述符，不等于立即拿到长期有效的底层 GPU 纹理 |
| RDG Pass / `AddPass` | 本步骤的输入、输出与执行工作 | 在执行期通过 RHI Command List 记录/提交工作 |

注意：`FRDGTexture` 与 `FRHITexture` 有关联，但不是同一个层级的对象。

UE5.8 官方 API 将 `FRDGTexture` 描述为 *Render graph tracked texture*，其 `GetRHI()` 只允许在符合访问约束的 Pass 执行期间使用。**不能创建一个 RDG 临时纹理，然后把裸指针存进 UObject，期待下个关卡还能使用。**

### 为什么 AddPass 要求参数结构体？

如果你在执行 Lambda 里随便捕获外部资源指针，Graph Builder 可能看不见它真实读写的 GPU 资源依赖。

正确的设计是让 Pass 参数明确列出相关 RDG 资源：例如 SceneColor 输入、PostOutput 的 UAV。RDG 可以通过这些结构化参数建立边，安排资源状态与生命周期。

关键思想是：

> **依赖不是“程序员大概记住了”，而是要尽可能让引擎能在数据结构中看见。**

## 四、图真正是怎样运行的？Setup 和 Execute 不能混为一谈

```mermaid
flowchart TD
    A["Renderer：准备本帧需要的功能"] --> B["FRDGBuilder：CreateTexture / CreateBuffer"]
    B --> C["GraphBuilder.AddPass：声明参数和执行 Lambda"]
    C --> D["Graph 编译：建立依赖 / Culling / 转换与分配"]
    D --> E["执行 Pass Lambda：记录 RHI 命令"]
    E --> F["FRHICommandList / 平台后端"]
    F --> G["GPU 执行"]
```

Epic RDG 文档将流程分为 Setup 与 Execute 两条时间线。`CreateTexture` 通常先登记资源描述，底层 RHI 资源要到后续需要时才分配；Pass Lambda 在正常执行模式下会延后调用，且可能并行录制 RHI 命令。

**因此不要把 `AddPass` 理解为“这行立刻让 GPU 运行 Shader”。**

一个几乎能解释所有初学 RDG 崩溃的错误是：在 Pass 以外提前拿 `FRDGTexture::GetRHI()`，或者在 Lambda 里使用了没通过参数声明的资源。这样既破坏资源生命周期，又容易令访问状态与依赖不完整。

官方文档特别强调，Pass Lambda 应尽可能没有任意业务副作用，专注于录制图形命令，因为引擎可能并行执行 Pass 录制。

## 五、为什么 RDG 能帮助节省显存？看两张临时纹理

假设一帧用两张同规格、各需 8 MiB 的临时纹理：

- `Transient A` 在前两个 Pass 用到，后续不用。
- `Transient B` 在后两个 Pass 用到，最初并不存在。

如果它们**使用区间没有重叠、底层分配兼容，并且遵守访问与同步规则**，RDG/临时分配器就可能复用一份底层内存，而不是始终保留两份。

![图 12-2：两张临时纹理的逻辑生命周期可以不重叠](../../assets/advanced/012-rdg-resource-aliasing.svg)

*图 12-2 · 不重叠区间使内存别名成为可能，但不是保证节省 50% 显存的计算公式；实际需考虑格式、用途、对齐、后端支持和分配策略。自绘教学示意。*

这个思想与第 11 课的 “GPU 资源生命周期” 并不冲突。

- **逻辑生命周期**：RDG 知道某个中间结果最后在哪个 Pass 被消费。
- **物理分配生命周期**：底层显存可能被复用或归还池化系统。
- **GPU 完成时机**：在途命令和跨队列同步仍必须正确处理。

你不能把“CPU 不再引用这个纹理”直接当作“GPU 已完成访问”。RDG 能为这些约束提供自动化，但不能凭空消除硬件上的依赖。

如果某个纹理必须跨出本次 Graph 生命周期，则要学习 External Resource 注册或 Extraction 等正式路径，而不是持有悬空的 `FRDGTexture*`。

## 六、只读四个源码入口，今天不写完整 Shader

从 UE 5.8 的 RenderCore 模块入手：

| 类 / 接口 | 文件（相对 Engine/Source/Runtime） | 今天要验证的问题 |
| --- | --- | --- |
| `FRDGBuilder` / `AddPass` / `Execute` | `RenderCore/Public/RenderGraphBuilder.h` | 构建和执行为何分离？ |
| `FRDGTexture` / `FRDGTextureDesc` | `RenderCore/Public/RenderGraphResources.h` | 逻辑纹理身份、描述及底层 RHI 资源如何关联？ |
| `FComputeShaderUtils::AddPass` | `RenderCore/Public/RenderGraphUtils.h` | 常见 Compute Pass 为什么不必手写所有样板？ |
| `FRDGBuilder` 实现 | `RenderCore/Private/RenderGraphBuilder.cpp` | Graph 执行前哪些步骤处理依赖、分配、Pass？ |

可用下面五行**结构示意**读源码。它是解释 API 的非完整伪代码，不是可直接编译粘贴的 UE 模块：

```cpp
// 伪代码：省略真正的 Shader FParameters / TextureDesc / Flags
FRDGBuilder GraphBuilder(RHICmdList);
auto* Temp = GraphBuilder.CreateTexture(/*Desc*/, TEXT("Lesson12.Temp"));
auto* Params = GraphBuilder.AllocParameters<FMyShader::FParameters>();
// Params 声明读取 / 写入的 RDG 资源
GraphBuilder.AddPass(/*Event, Params, Flags, Lambda*/);
GraphBuilder.Execute();
```

**今日关键阅读动作：** 在 Epic 的 RDG 文档中找到 `CreateTexture`、`AllocParameters`、`AddPass`、`Execute` 的顺序，然后找到 `GetRHI()` 的访问限制。比复制一整段 Compute Shader 更重要。

## 七、动手实验：不改引擎源码，也能看到 RDG 解决的问题

### 实验 A：先用离线模拟器建立判断

[打开 RDG Pass / 资源生命周期互动实验](../../demos/advanced/012-rdg-dependency-memory-lab.html)。

1. 默认启用“Pass Culling”。你会看到 `UnusedDebug` 被标记为可以删除，因为它没有对最终输出贡献可观察的结果，也没有声明的外部副作用。
2. 关闭 Culling，对照无消费者 Pass 为什么还要执行——**这是实验模型，不代表引擎中任何无消费者 Pass 都必然删掉**。
3. 在“瞬态纹理”实验中先保持 A/B 生命周期不重叠，再打开“重叠”，比较理想条件下 8 MiB 复用与 16 MiB 独立分配的假设。
4. 启用 ImmediateMode，理解它使 Graph 调试更直接，却会关闭许多优化。不能用这项模式比较正式游戏 GPU 速度。

### 实验 B：真实 UE5.8 工程里怎么观察？

在独立开发测试工程中使用能够正常渲染的场景（例如几个 Cube、一个后处理效果），保留 Development 运行配置。

1. 在 `Edit → Plugins` 中搜索并启用 `RDG Insights`（插件名及位置以当前版本显示为准）。
2. 启动测试应用并开启跟踪：`-trace=rdg,defaults`，或在 Unreal Insights 的 Trace 控件中启用 RDG Channel。
3. 打开 Timing Insights 的 RDG 相关轨道，观察 Pass、资源生命周期、Culling、Merge 和瞬态内存分配信息。
4. 需要排错时，在独立的 A/B 运行中尝试控制台 `r.RDG.CullPasses 0`；完成实验后恢复默认。**不能把 Culling 关闭后的资源使用当成正常运行的预算。**
5. 如果执行 Lambda 崩溃、堆栈难以追到 `AddPass`，可在 Development 下临时使用 `r.RDG.ImmediateMode 1` 辅助找设置点。注意它会改变执行时序与优化；问题可能消失或变成另一种形式。

| 验收证据 | 预期 | 实际记录 |
| --- | --- | --- |
| RDG Insights 是否可打开并采集 | 对应插件和 Trace Channel 可用 | 待实测 |
| 能否看到某个 Render Pass 的读写资源 | 观察 Pass 与资源关联 | 待实测 |
| Culling A/B 产生哪些可见变化 | 未使用且可剔除的 Pass 可能消失 | 待实测 |
| ImmediateMode 是否改变堆栈与行为 | 有可能，更直接但偏离正常执行 | 待实测 |
| 能否在移动端复现问题 | 设备与构建配置决定 | 待实测 |

上面引用的 `r.RDG.CullPasses`、`r.RDG.ImmediateMode` 与 Trace 参数都可以在 Epic RDG 官方文档中找到；它们不是凭空编造的控制台命令。不要在 Shipping 生产环境随意开启大型 RDG Trace。

## 八、真实工程场景：为什么 Android Vulkan 才会出现一块随机黑色区域？

假设你自己写了一个后处理 Pass，在 Windows D3D12 画面正常，但 Android Vulkan 偶尔出现黑块。

第一反应是材质 Shader 错了吗？先别急。

这个问题可能来自四种不同边界：

- **Shader 内容错误**：数学计算或 UV 采样本身有问题。
- **RDG 资源声明不完整**：Pass Lambda 读取了某个纹理，却没有在参数中正确声明访问依赖。
- **未初始化就读取**：新申请的 Render Target 没有被完整写入，某些区域携带未定义内容；LoadAction 选择可能放大这个问题。
- **后端和 GPU 同步**：资源状态转换、跨队列 Barrier 或驱动行为的时序问题。

调查步骤：

先采集出现异常的 Pass 和纹理；再比较 RDG Insights 中的生产者/消费者关系。如果关掉 transient aliasing 后问题消失，这只能说明**别名或生命周期问题值得优先查**，不代表分配器一定有 Bug。应进一步检查 Pass 是否完整写入、访问标志是否正确，以及资源是否在有效作用域内被使用。

Epic 文档给出 `r.RDG.Debug.ExtendResourceLifetimes`、`r.RDG.Debug.DisableTransientResources` 等诊断方法。它们是**定位工具**，不是建议直接发布时关闭优化的解决方案。

这也回答了今天最初的设计题：RDG 的意义不只是快，还在于把原本分散的资源依赖与安全约束变得可以检查。

## 九、复盘：能说清 RDG 与 RHI 的差别吗？

1. RHI 已经能创建 Texture、设置 PSO、提交 Draw，为什么仍需要 RDG？
2. `CreateTexture` 返回 `FRDGTexture*`，是否表示 GPU 此时已经分配了独立纹理？
3. `AddPass` 为什么要使用参数结构体，而不允许所有资源任意隐藏在 Lambda 捕获里？
4. 为什么两个纹理生命周期不重叠，可以考虑复用内存，却不能保证一定复用？
5. `FRDGTexture::GetRHI()` 为什么不允许在任意时间访问？
6. 为什么打开 ImmediateMode 之后不适合再比较正式运行的性能？
7. 一张 Render Target 在 Android 随机黑屏时，怎样在“Shader 算错”“依赖没声明”“资源未初始化”“GPU 同步”之间收集证据？

<details>
<summary>展开提示</summary>

RHI 解决底层接口，RDG 管全图关系；CreateTexture 首先登记逻辑描述；Pass 参数让依赖可被图系统检查；物理内存复用受兼容性和 GPU 同步限制；GetRHI 的访问阶段受约束；ImmediateMode 为调试简化时序并关闭多项优化，不能当正式性能基准。

</details>

## 十、UE5.8 官方资料和官方视频

- **[Render Dependency Graph — UE 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-dependency-graph-in-unreal-engine?application_version=5.8)**：本课最重要的官方资料。优先阅读 Render Graph Builder、Setup & Execute、Transient / External Resource、Debugging、RDG Insights 小节。
- **[UE 5.8 C++ API — FRDGBuilder](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RenderCore/FRDGBuilder?application_version=5.8)**：图构建入口。
- **[UE 5.8 C++ API — FRDGTexture](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RenderCore/FRDGTexture?application_version=5.8)**：跟踪资源的描述及访问限制。
- **[RDG Insights 插件 API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/PluginIndex/RenderGraphInsights?application_version=5.8)**：可视化依赖、Pass、内存生命周期。
- **[GPUDump Viewer Tool — UE 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/gpudump-viewer-tool-in-unreal-engine?application_version=5.8)**：当输出画面异常时，检查中间 Render Target。是否可用取决于平台和构建配置。

**Epic / Unreal Engine 官方视频说明：** 本次没有找到可核实、主题高度聚焦于“RDG 全图依赖、临时资源别名和 `FRDGBuilder` 源码”的 Epic 官方视频；不把社区作者视频冒充官方。最接近的 Unreal Fest 官方视频是 [New GPU Profiler and RHI Submission Pipeline | Unreal Fest Stockholm 2025](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline)，其中的现代渲染工作提交和 Profiler 设计可以帮助理解 RDG 往下交给 RHI 的边界；官方活动页标记 UE 5.6/5.7。**RDG 具体开发 API 仍以上述 UE5.8 文档为主。**

**真实性记录：** 已核对公开 UE5.8 RDG 文档/API、调试命令及官方演讲主题；未直接读取你本地全部引擎实现，未编译伪代码，未在 Windows/Android 设备测量。本课全部示例图和交互图表为独立教学模型。

---

**与后续课程连接：** 现在你已经能区分 **GameThread 的对象 → RenderThread 的场景状态 → RDG 的 Pass/资源依赖 → RHI 的平台命令 → GPU 的真实执行**。第 13 课以后必须以能够恢复的历史主题为准继续补录，不擅自把 50 天体系的 Day013 当作开放式第 13 课。

[课程目录](../README.md) · [下一课 · 第 13 课](013-global-shader-compute-rdg.md)
