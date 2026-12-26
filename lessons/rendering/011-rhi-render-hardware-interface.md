# 第 11 课 · RHI：为什么 Unreal 可以用同一套渲染器驱动 D3D12、Vulkan 与 Metal？

> **开放式 UE5 源码进阶 · 第 11 课（历史主题重建版）** · UE 5.8 · 建议 80–90 分钟  
> **历史定位：** 历史对话记录确认，第 11 课主题是 RHI（Rendering Hardware Interface），涵盖 RHI 设计、`FRHICommandList`、`FDynamicRHI`、`FRHITexture` 与 Render/RHI/GPU 边界。**原讲义全文未能找回。** 本文依据已确认主题及 UE5.8 官方资料重新编写，不冒充原文，不沿用 50 天课表的 Day011，也不声称已在本地编译和运行。

[上一课：UE5 调试体系](../foundations/010-debugging-tools.md) · [互动实验：切换 D3D12 / Vulkan / Metal 与资源生命周期](../../demos/advanced/011-rhi-backend-lab.html)

**今天只带走一个核心概念：RHI 是渲染器与具体图形 API 之间的契约。** 它让上层描述“我要用哪些 GPU 资源完成哪种绘制”，把“如何在某个平台兑现”交给对应后端。

![图 11-1：Renderer 到 GPU 的跨平台 RHI 职责链](../../assets/advanced/011-rhi-backend-architecture.svg)

*图 11-1 · 上层绘制意图保持相对稳定，具体 Backend 的命令与资源实现随平台变化。自绘教学示意，不是 UE5 编辑器截图，也不是单一线程中的逐函数调用栈。*

---

## 一、从一张显示正确的 Cube 开始：换到手机为什么不改 Draw 逻辑？

第 7 课我们把 Cube 从 `StaticMeshComponent` 一路送到屏幕，第 8 课认识 Shader / PSO / Draw Call，第 9 课发现 Game、Render、RHI 与 GPU 可以跨帧并行，第 10 课学会用日志和时间线留证据。

现在做一个引擎设计题：同一张红色 Cube 场景，Windows 用 D3D12，Android 用 Vulkan，Apple 设备用 Metal。如果没有中间抽象，怎么办？

最直接的代码会变成：

```text
if (Windows) { 创建 D3D12 纹理；设置 D3D12 Pipeline；提交绘制； }
if (Android) { 创建 Vulkan Image；配置 VkPipeline；提交命令缓冲； }
if (Apple)   { 创建 Metal Texture；编码 Metal 绘制命令； }
```

一开始只有一个 Cube，看似没问题。几个月以后你加了阴影、粒子、后处理、动态纹理和新的渲染 Pass，三套分支就会出现三个问题：

1. **高层功能重复开发。** 同样的“画阴影”逻辑在多个后端里改一遍，很容易逐渐不一致。
2. **资源和同步散落各处。** 每个渲染功能都必须熟悉各 API 的布局、Barrier、Command Buffer 与生命周期。
3. **无法统一分析。** 一个渲染功能到底是业务设计错了，还是 Vulkan 后端错了，很难划清边界。

UE 的选择是把“描述图形工作”和“平台兑现图形工作”拆开。这不是声称 D3D12、Vulkan、Metal 具有相同能力；恰恰因为它们不完全相同，UE 才需要统一契约与能力查询。

UE 官方《Graphics Programming Overview》和《Parallel Rendering Overview》把 RHI 描述为平台图形 API 上方的薄抽象层。这是设计意图的公开依据，而不是对 Epic 早期研发决策过程的臆测。

## 二、如果由我们从零设计，会如何演进？

### 方案 A：Renderer 直接调用 Vulkan

简单、可控、方便用 Vulkan 专有工具调试。可一旦要支持 D3D12 和 Metal，Renderer 里到处都是平台分支。最危险的不是多写几行代码，而是**渲染策略与设备驱动细节耦合**。

### 方案 B：只抽象“画三角形”

把 `DrawTriangle` 包起来，是否够用？还不够。真正的渲染系统涉及纹理、Buffer、Shader、PSO、资源访问状态、Render Target、Compute Dispatch 与提交/同步。只抽象 Draw 会迫使其它资源操作继续泄漏平台细节。

### 方案 C：定义资源 + 命令接口

于是出现我们今天要读的三类名字：

| 关键对象 | 直白理解 | 不应该误解为 |
| --- | --- | --- |
| `FRHITexture` | “渲染后端可以使用的纹理资源”这一抽象身份 | Content Browser 中的 `UTexture2D` |
| `FRHICommandList` / `FRHICommandListBase` | 一组能描述资源操作、管线设置与绘制/计算工作的命令接口 | 每调用一次就同步执行一条 Vulkan API |
| `FDynamicRHI` | 对具体 RHI 实现的核心接口边界 | 一个可以绕开引擎线程及生命周期规则随处调用的万能对象 |

另外，`IDynamicRHIModule` 负责实现模块的接口，例如检测是否支持和创建相应 RHI 实例。UE5.8 API 在 `DynamicRHI.h` 中明确列出了其 `CreateRHI` / `IsSupported` 接口。

**设计取舍：** 抽象带来统一性，也会带来代码层级、功能能力差异、调试跨层追踪成本。一些后端独有能力仍需通过能力检查、Feature Level 或专用路径处理；RHI 不是强迫所有平台拥有相同特性。

## 三、系统真正怎样连接：命令的“意思”不等于 API 的“实现”

把图 11-1 展开，得到下面的职责图：

```mermaid
flowchart TD
    A["Game Thread：Actor / Component 变化"] --> B["Render Thread：Scene 与 Mesh Pass"]
    B --> C["Mesh Draw Command：Shader、几何、绑定"]
    C --> D["FRHICommandList：平台无关图形意图"]
    D --> E{"当前 RHI 后端"}
    E --> F["D3D12 RHI"]
    E --> G["Vulkan RHI"]
    E --> H["Metal RHI"]
    F --> I["驱动与 GPU"]
    G --> I
    H --> I
```

注意五件容易被图误导的事：

- RHI 命令可能先被记录、稍后提交；并不保证上面每一箭头都在一个线程内即时调用。
- `RHI Thread` 是一种可选的执行/提交安排；**RHI 接口始终存在，不代表一定启用独立 RHI Thread**。
- GPU 不知道 “Actor” 的游戏概念，只看到设备资源、Shader 和命令。
- 同一份 Material Graph 在不同 Shader Platform 下可能生成不同平台的 Shader；这不是“编译一次到处使用”。
- D3D12、Vulkan 与 Metal 即使遵守相同的 RHI 意图，也可能在资源支持、命令提交、内存分配与性能上有所差别。

你可以把这套设计看成“渲染协议”和“平台驱动”分层：高层负责**要做什么**，低层负责**该设备上怎么做**。

## 四、第二个设计难题：UTexture 已经销毁，手机上的 GPU 纹理能立刻释放吗？

不能把这件事简单等同。

![图 11-2：UObject、渲染资源与 GPU 资源的生命周期](../../assets/advanced/011-rhi-resource-lifetime.svg)

*图 11-2 · 游戏对象、Render Resource 与 RHI/GPU 资源分属不同管理层，实际销毁必须尊重在途命令和同步协议。自绘示意。*

举个例子：GameThread 已经取消某张头像纹理的引用，GC 可能随后回收对应 UObject；RenderThread 可能还存在引用旧渲染数据的工作，GPU 可能正在执行此前提交的 Draw。

假如你在 UObject 释放时立刻强行释放原生 VkImage，GPU 的在途命令就可能访问已经不再有效的资源。反过来，无限延迟回收又会造成显存增长。

UE 因此需要渲染资源管理协议、引用计数、提交队列和相应的同步/Fence 条件。你在第 9 课看到的跨线程所有权，在这里落到 GPU 资源生命周期。

这也解释为什么 `FRHITexture` 不是简单的 `UTexture2D` 的另一个名字。

## 五、少量源码：先顺着四个入口读，而不是钻进 Vulkan 实现

| 源码入口 | UE5.8 对应文件 | 只回答一个问题 |
| --- | --- | --- |
| `FRHICommandListBase` / `FRHICommandListImmediate` | `Runtime/RHI/Public/RHICommandList.h` | 绘制、资源与提交如何通过共同的命令边界表达？ |
| `FDynamicRHI` / `IDynamicRHIModule` | `Runtime/RHI/Public/DynamicRHI.h` | 后端如何作为模块提供 RHI 的具体实现？ |
| `FRHITexture` | `Runtime/RHI/Public/RHIResources.h` | 底层纹理资源和上层资产的身份为何不同？ |
| `FRenderResource::InitRHI` | `Runtime/RenderCore/Public/RenderResource.h` | RHI 资源初始化为什么必须遵守渲染侧时序？ |

从你的本地引擎源码中检索 `RHICommandList.h` 的命令列表类型，然后读 `DynamicRHI.h` 的后端接口，再看 `RHIResources.h` 的资源类型即可。**不需要今天就打开 VulkanRHI 模块追每一个 Vk 调用。**

Epic UE5.8 官方 API 明确给出 `FRHITexture` 的声明在 `RHIResources.h`，`IDynamicRHIModule` 的 `CreateRHI` 也可在官方 API 查证；它们的具体提交路径、线程配置和资源管理细节，需要在目标项目的引擎版本中继续验证。

## 六、Blueprint 实践：同一场景跨 RHI 不改业务逻辑

这是可在独立测试工程执行的验证，不触碰正式项目。

1. 建一个空白 UE5.8 工程，场景只有一个 Cube、一个不透明材质和固定光源；使用 `BP_RHILab` 控制 Cube 旋转或材质参数。
2. 在 Windows 上用项目支持的 D3D12 运行，记录 `Output Log` 中的 RHI 初始化信息、渲染设置、`stat unit` 与 `stat RHI`（若该构建支持）。
3. 在支持 Vulkan 的 Android 测试设备上打对应的 Development 包；确认实际选择了 Vulkan 后端，并记录同样的关键日志。不要只看设备“支持 Vulkan”就推断当前运行已使用它。
4. 保持 Gameplay Blueprint 和材质意图相同，观察**游戏逻辑可以复用，但 Shader Platform、后端日志、GPU 时间和支持能力可能不同**。
5. 如果条件允许，记录第二轮稳定采样；把首次 Shader/PSO 准备从稳态渲染测量中区分出来。

| 验收项 | Windows / D3D12 | Android / Vulkan |
| --- | --- | --- |
| Blueprint 逻辑、Cube 旋转是否一致 | 待实测 | 待实测 |
| 实际 RHI / 图形后端是什么 | 待记录 | 待记录 |
| Shader Platform 与包内资源是否匹配 | 待记录 | 待记录 |
| `Game / Draw / GPU` 帧时间 | 待实测 | 待实测 |
| 是否能直接据此推断 Vulkan 更快 | 不能 | 不能 |

[离线互动模拟器](../../demos/advanced/011-rhi-backend-lab.html) 可以先动手理解切换后端和资源持有关系。它没有真实执行 UE / GPU 命令，也不能用于基准测试。

## 七、真实工程排错：Android Vulkan 后台回来黑屏，先怀疑什么？

假设 Development 版在 Windows 完全正常，但 Android Vulkan 上切到后台再回来，有时画面黑屏。先别认定是 `Widget` 或 `GameMode` 坏了，也不要一开始就“重建所有材质”。

你要按职责层次定位：

| 观察到的证据 | 优先调查 |
| --- | --- |
| Gameplay Tick、输入、网络都还正常，画面不更新 | Surface / Swapchain、Present、RHI 后端与 GPU 同步 |
| 返回前后 RHI / Vulkan 错误日志出现设备或资源状态异常 | 后端资源生命周期、平台暂停恢复流程 |
| GPU 有持续工作但 Render Target 内容错误 | RDG Pass、资源读写状态、Shader/PSO；留到第 12 课 |
| 设备恢复后创建大量 PSO 或上传资源 | 恢复期管线/资源准备成本，不能直接等同于 GPU 算力不足 |

Android Lifecycle 与 UE 的资源重建不总等价于普通 Gameplay 对象的 BeginPlay/EndPlay。需要核对实际的 Activity/Surface 事件、引擎分支以及后台恢复日志，尤其不能只用 `stat unit` 的一项指标推断原因。

**今天要学会的不是“所有 Android 黑屏都是 RHI”。而是先确认故障发生在哪一层，再决定是否需要进入 VulkanRHI。**

## 八、复盘：请先预测，再看答案

1. RHI 是哪个模块与哪个模块之间的契约？如果没有它，Renderer 里最容易出现什么重复？
2. `FRHITexture` 与 `UTexture2D` 是不是一个东西？为什么？
3. 为什么说“RenderThread 把命令交给 RHI”不意味着 GPU 已完成？
4. RHI 存在是否意味着独立 RHI Thread 一定存在？
5. 换成 Vulkan 后还需要重新准备平台 Shader 与 PSO 吗？
6. 仅凭同场景 Android 比 Windows 慢，能否断言 RHI 层设计有问题？

<details>
<summary>展开思考方向</summary>

一层渲染意图与一层设备兑现的边界是关键；资源抽象不等于 UObject 资产；提交与 GPU 完成之间有队列和同步；RHI 线程配置依后端决定；Shader/PSO 是平台相关构建或运行时准备结果；性能结论必须控制设备、分辨率、功能支持和采样条件。

</details>

## 九、UE5.8 官方阅读与视频

- **[Graphics Programming Overview — RHI](https://dev.epicgames.com/documentation/en-us/unreal-engine/graphics-programming-overview-for-unreal-engine?application_version=5.8)**：从 Renderer 的视角理解 RHI 的接口边界。此文档有历史章节，具体实现以 5.8 API 为准。
- **[Parallel Rendering Overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/parallel-rendering-overview-for-unreal-engine?application_version=5.8)**：RHI 命令列表、RHI 提交阶段与平台后端；含历史架构背景。
- **[UE 5.8 C++ API — FRHICommandListBase](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RHI/FRHICommandListBase?application_version=5.8)**：命令列表的共同接口。
- **[UE 5.8 C++ API — IDynamicRHIModule](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RHI/IDynamicRHIModule?application_version=5.8)**：`CreateRHI` 与 `IsSupported`。
- **[UE 5.8 C++ API — FRHITexture](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RHI/FRHITexture?application_version=5.8)**：底层纹理资源抽象。

**今日直接相关 Epic 官方视频：**
[New GPU Profiler and RHI Submission Pipeline | Unreal Fest Stockholm 2025](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline)。Epic 官方发布者 Luke Thatcher；公开课程标注 UE 5.6/5.7，内容重点是现代 RHI 提交流水线与 GPU Profiler，而不是 UE5.8 的逐函数教学。讲解今天的 RHI 线程与提交边界时优先看这一段。

**核验范围：** 已通过 Epic 官方文档及 API 页面核对主题与主要类名/文件；未检验你本地 UE5.8 分支的实际调用栈和真机结果。原创图、数字与交互均属于教学示意。

---

**下节已确认的历史主题：** 第 12 课 `RDG` —— 既然 RHI 已经抽象了绘制命令，UE 为什么还要再引入一层 Render Dependency Graph？

[课程目录](../README.md) · [下一课 · 第 12 课](012-rdg-render-dependency-graph.md)
