# 第 122 课 · RHI 与 Vulkan：为什么同一个 UE 渲染器能运行在不同图形 API 上？

UE5 渲染架构进阶 · 2026-12-09（北京时间） · 适用 UE 5.8 · 建议学习 75–90 分钟

[上一课 · Shader Compilation 与 PSO](../foundations/121-shader-compilation-pso.md) · [返回课程目录](../README.md)

上一课研究 Shader Compilation 与 PSO：着色器代码准备完成，不代表设备上的完整 GPU 管线已经准备好。今天继续追问：当 Renderer 终于要提交一次绘制时，为什么它不用知道 Android 的 VkDevice 或 Windows 的 ID3D12Device？

**核心概念：RHI（Render Hardware Interface）是引擎与具体图形 API 之间的语义契约。它统一描述资源、管线、命令与同步，但不会抹去设备能力差异。**

## 一、从工程问题出发：为什么不能直接写 Vulkan？

假设开发一个跨平台游戏，PC 使用 D3D12，Android 使用 Vulkan，iOS 使用 Metal。一个简单的全屏模糊算法需要输入纹理、输出纹理、GPU 程序以及执行命令。

如果让每个后处理功能自行实现三套图形 API，那么每次算法更新都要同时维护三份资源管理、状态转换、提交和错误处理。Nanite、Lumen、阴影等系统再各做一次，重复工作会迅速增长。

Epic 的选择不是让 Vulkan 模拟 D3D12，而是在上层定义可共享的渲染语义，由平台后端实现。参见 [Parallel Rendering Overview](https://dev.epicgames.com/documentation/en-us/unreal-engine/parallel-rendering-overview-for-unreal-engine)（当前页面显示 5.9，架构参考）。

| 层级 | 负责的问题 | 不负责的问题 |
| --- | --- | --- |
| Gameplay / Component | 世界对象发生了什么变化 | 直接提交 VkCommandBuffer |
| Renderer | 当前视图如何绘制、使用哪些算法 | 维护每一种驱动 API |
| RDG / RenderCore | Pass 依赖、临时资源、同步规划 | 决定材质光照模型本身 |
| RHI | 描述和组织 GPU 资源、命令、管线与同步 | 为游戏决定玩法 |
| VulkanRHI / D3D12RHI / MetalRHI | 将抽象语义落实到后端 | 决定某个 Actor 的行为 |
| Driver / GPU | 驱动翻译、调度及执行 | 管理 UObject |

```mermaid
flowchart TD
    G["GameThread: Actor / Component"] --> S["Scene Proxy / Render Scene"]
    S --> R["Renderer / RDG"]
    R --> C["FRHICommandList"]
    C --> T["RHI translation / submission"]
    T --> V["VulkanRHI"]
    T --> D["D3D12RHI"]
    T --> M["MetalRHI"]
    V --> VG["VkCommandBuffer / VkQueue"]
    D --> DG["D3D12 command list / queue"]
    M --> MG["Metal command buffer / queue"]
    VG --> GPU["Driver / GPU"]
    DG --> GPU
    MG --> GPU
```

这是一张职责图，不是固定的线程拓扑，也不代表每条命令都直接对应一个原生 API 调用。一个运行中的普通渲染实例通常使用所选的后端，而不是同时把每个 Pass 发给三个 API。

## 二、RHI 不等于 Renderer，也不等于 RDG

回顾第 119 课：RDG 知道 Pass A 写入纹理，Pass B 读取纹理，因此可以推导资源依赖。RHI 则提供表达这项工作的底层操作。它不需要知道该纹理是 Lumen 缓存还是某个普通后处理结果。

第 120 课的 Compute Shader 同样适用：Shader 描述算法，Dispatch 描述工作规模，RDG 组织依赖，RHI 命令描述执行，平台后端将其转为原生工作。

如果没有 RHI，RDG 仍然可以存在，但必须为每个平台维护命令翻译和同步实现，或者让每个渲染系统自行维护这些细节。代价是平台代码重复及维护边界混乱。

## 三、为什么既有 FDynamicRHI，又有 FRHICommandList？

不要将 RHI 理解成一个只负责画三角形的 C++ 类。它至少包含三类职责：

| 类 / 概念 | 职责 |
| --- | --- |
| FDynamicRHI | 动态绑定后端的接口，包含初始化、资源及管线创建等操作 |
| FRHICommandList | 记录或组织诸如绘制、复制、Render Pass 等操作 |
| IRHICommandContext | 在命令翻译过程中落实后端命令和状态 |
| FRHIResource / FRHITexture / FRHIBuffer | 引擎侧图形资源表示及生命周期 |
| IVulkanDynamicRHI | 必要时提供 Vulkan 专有能力的接口 |

UE 5.8 官方 API 确认 FDynamicRHI 的 GetName、RHICreateGraphicsPipelineState，以及现代的上下文结束与提交相关接口；FRHICommandList 提供 DrawIndexedPrimitive、CopyTexture、BeginRenderPass 等操作。

[FDynamicRHI 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FDynamicRHI?application_version=5.8) · [FRHICommandList 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FRHICommandList?application_version=5.8)

为什么不直接在 Gameplay Tick 调用 Draw？因为 GameThread 的职责是更新业务状态，而渲染侧需要组织完整的场景和资源关系。把对象的状态转成渲染侧数据，再异步生成命令，既降低跨线程竞争，也提供并行机会。

## 四、跟踪一次普通索引绘制

以普通 Static Mesh 的绘制为教学例子（非 Nanite 路径）：组件已经注册、场景可见性已经确定、资源和 PSO 已经准备好。

```mermaid
flowchart TD
    A["Mesh batch / Mesh Draw Command"] --> B["Raster pass"]
    B --> C["Bind PSO and shader resources"]
    C --> D["FRHICommandList::DrawIndexedPrimitive"]
    D --> E["IRHICommandContext / backend"]
    E --> F["Vulkan: record indexed draw"]
    F --> H["Finalize and submit command buffers"]
    H --> I["GPU executes"]
```

Vulkan 中的概念对应操作是 vkCmdDrawIndexed。注意这里不是完整的 UE 函数调用栈：缓存、批处理、并行翻译、间接绘制、不同材质和渲染路径都可能改变具体链路。

为什么记录绘制和提交绘制要分开？因为 CPU 可以准备多个任务，并集中组织成适合后端提交的批次。调用 DrawIndexedPrimitive 返回，不代表 GPU 已经绘制完毕。

## 五、Vulkan 的几个核心对象究竟在解决什么？

| Vulkan 概念 | 通俗解释 | UE 中的相关概念 |
| --- | --- | --- |
| VkPhysicalDevice | 实际 GPU 及其能力 | Adapter / 能力查询 |
| VkDevice | 创建后的逻辑设备 | RHI 后端设备 |
| VkBuffer / VkImage | 缓冲区与图像对象 | FRHIBuffer / FRHITexture |
| VkImageView | 图像访问范围和解释方式 | 纹理资源视图 |
| VkPipeline | GPU 管线 | Graphics / Compute PSO |
| VkDescriptorSetLayout | 资源绑定的结构约束 | Shader 参数布局 |
| VkDescriptorSet | 某批实际资源的绑定 | Shader 资源绑定 |
| VkPipelineLayout | 管线的集合布局和 push constant 范围 | 管线参数接口 |
| VkCommandBuffer | 记录 GPU 工作的命令容器 | 后端命令记录结果 |
| VkQueue | 提交工作的设备队列 | 图形 / 计算 / 传输队列 |
| VkSwapchainKHR | 用于呈现的图像序列 | RHI Viewport / Present |

这些是概念对应，不是一对一的类映射。例如一个 RHI Command List 可能由多个后端命令缓冲组织，现代绑定模型也可能不采用传统每次 Draw 更新 Descriptor Set 的方式。

**Descriptor Set 与 Pipeline Layout 的区别：**前者是实际绑定的一组资源，后者定义 Pipeline 可接受的绑定结构。更换一张同类型纹理通常不要求重新创建 PSO；改变绑定布局则可能要求不同的兼容管线。

参考 Khronos 官方 [Descriptor Sets](https://docs.vulkan.org/spec/latest/chapters/descriptorsets.html)，适用具体设备时要核查其 Vulkan 版本与扩展。

## 六、为什么命令在同一队列也需要同步？

假设 Compute Shader 向纹理 A 写入结果，随后 Pixel Shader 采样 A。仅仅先记录写入、再记录读取，并不足以保证写入数据已按要求对后续访问可见。

```mermaid
flowchart LR
    W["Compute: write A"] --> B["Transition / memory dependency"]
    B --> R["Graphics: sample A"]
```

Vulkan 中要关注执行依赖、内存可见性以及 Image Layout。Barrier 用于建立适当的资源访问依赖；Semaphore 常用于队列间的同步；Fence 可用于向 CPU 表明相关 GPU 工作已完成。具体实现可以使用不同的 API 与扩展。

RDG 根据声明的访问推导转换，RHI 负责表达和实现后端状态。这就是为什么自定义 Pass 不应偷偷访问未声明的资源。

参考 Khronos 官方 [Synchronization and Cache Control](https://docs.vulkan.org/spec/latest/chapters/synchronization.html)。

**设计取舍：**同步不足可能产生花屏、数据竞争或 GPU 故障；同步范围过大又会消除并行机会。正确的目标是表达真实依赖，而不是让 GPU 在每个 Pass 后完全停下来。

## 七、RenderThread、RHI Thread 与 GPU Queue 为什么不是一回事？

RenderThread 和 RHI 侧翻译、提交任务属于 CPU 端。GPU Queue 是设备执行工作的入口。现代 UE 会根据配置使用专用线程、任务并行和提交机制，不能假定所有后端工作都在唯一固定的 RHI Thread。

例如，在理想的稳定流水线中：

| 阶段 | 示例耗时 |
| --- | ---: |
| GameThread | 8 ms |
| Renderer 工作 | 11 ms |
| RHI 翻译和提交 | 6 ms |
| GPU | 14 ms |

如果各帧充分重叠，吞吐量可能接近由 14 ms 瓶颈决定的约 71 FPS，而不是四段相加的 39 ms 对应 26 FPS。这是理想化教学模型，实际受同步、队列深度、限帧与显示机制影响；输入到显示的延迟也不等于吞吐量。

更深的流水线可以提高并行度，但可能增加输入延迟和在途资源数量。RHI flush 可能只等待 CPU 命令处理到指定边界，不能一概视为 GPU 完成。真正需要 GPU 结果时，应使用相应的 GPU 完成同步，而不是在每帧强制 GPU Idle。

## 八、C++ 实验：同一段代码，确认真实运行的 RHI

目标：在独立 UE C++ 测试工程中，从已经初始化的渲染环境读取后端身份。不要在模块早期初始化时假定 RHI 已经可用。给测试模块的 Build.cs 添加 RHI 私有依赖，在 Actor BeginPlay 中调用下面的函数。

```cpp
#include "CoreMinimal.h"
#include "DynamicRHI.h"
#include "RHI.h"

void LogActiveRHI()
{
    check(IsInGameThread());
    if (!GDynamicRHI)
    {
        UE_LOG(LogTemp, Warning, TEXT("RHI not initialized"));
        return;
    }

    UE_LOG(LogTemp, Display,
        TEXT("RHI=%s FeatureLevel=%d ShaderPlatform=%d"),
        GDynamicRHI->GetName(),
        int32(GMaxRHIFeatureLevel),
        int32(GMaxRHIShaderPlatform));
}
```

这是原创教学示例，API 已依据 UE 5.8 文档核对，未在本地编译或运行。这里记录的是全局最大 Feature Level 与 Shader Platform 枚举值，不代表每个视图或资产的最终编译目标。枚举值不要硬编码解释。

在 Windows 独立游戏中选择已配置并支持的 D3D12 或 Vulkan 路径分别运行；Android 则通过 Project Settings 配置 Vulkan 和对应打包目标，使用 Development 包在真机验证。切换后端需要重启，不能假定运行时任意切换。

对照观察：

- 启动日志中的 RHI、Feature Level、Shader Platform。
- 控制台 stat unit、stat gpu、stat RHI（实际可用性以构建和平台为准）。
- Unreal Insights 的渲染线程、RHI 任务和 GPU 轨道；可用时用 RenderDoc 捕获同一个简单场景。
- 对照实际绘制是否仍使用同样的材质逻辑，并记录是否发生平台回退。

无需修改引擎源码，也无需自行获取 VkDevice。先验证抽象层的存在，再研究后端。

## 九、为什么 Android 支持 Vulkan，不代表支持所有 UE 渲染功能？

| 判断 | 说明 |
| --- | --- |
| GPU / 驱动支持 Vulkan | 说明图形 API 可用 |
| UE Shader Platform | 决定对应编译环境 |
| Feature Level | 代表一组引擎功能等级 |
| Renderer | 决定实际渲染算法及路径 |
| Device Profile | 控制设备分档与配置 |
| 资源格式 / 扩展 / Limits | 决定具体功能可否正确执行 |

VulkanRHI 是后端，Mobile Forward、Mobile Deferred、Desktop Renderer 是渲染路径。它们不在同一个抽象层。Vulkan 设备不因此自动拥有 Nanite、Lumen、VSM 的桌面级能力。

同样，ASTC 纹理压缩与 Vulkan API 不是同一个维度。不要根据 Android 打包纹理格式推断 Shader Platform。

官方 [Android Vulkan Mobile Renderer](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-android-vulkan-mobile-renderer-in-unreal-engine) 当前页面显示 5.9；固定 5.8 地址本次未能打开，具体项目配置以 5.8 实际分支和真机日志为准。

## 十、真实案例：Android Vulkan SM5 启动崩溃

Epic Issue [UE-125906](https://issues.unrealengine.com/issue/UE-125906) 记录了一个历史案例：UE 4.27 在 Android 启用实验性 Vulkan Desktop 支持后，启动时出现 VK_ERROR_INVALID_EXTERNAL_HANDLE_KHR；2021-09-06 创建，2021-09-10 解决，目标修复 4.27.1。

公开记录没有提供完整根因分析，因此不能断言一定是某一种外部内存所有权错误。该案例也不代表 UE 5.8 仍存在此缺陷。

但它很好地说明：设备可以成功提供 Vulkan API，某个高级后端功能仍然可能失败。遇到类似故障时，不应只检查 Shader 编译或重新打包。

### 排错演练：Android Development 包偶发 VK_ERROR_DEVICE_LOST

以下是自拟工程场景，不是实测事故。

第一步：确认错误类型和发生阶段。区分设备创建失败、外部句柄无效、内存分配失败、Pipeline 创建失败和设备丢失。它们的根因类别不同。

第二步：保存最小复现条件，包括设备型号、系统版本、GPU、驱动、RHI、Feature Level、前后台切换、分辨率以及触发功能。通过 adb logcat 和项目日志收集首次错误附近的信息。

第三步：GPU 异步错误可能在后续提交或查询时才被发现，CPU 崩溃栈只是发现错误的位置，不必然是 GPU 故障的根因。用 GPU 事件标记、受支持的验证层和捕获工具缩小范围。

第四步：仅在测试环境中逐项关闭可疑功能、缩减资源规模或更换设备验证。检查 RDG 声明、资源创建格式、生命周期、跨队列依赖与平台能力。不要把关闭异步计算或验证层作为永久修复。

| 现象 | 优先验证 |
| --- | --- |
| 首次绘制长帧 | PSO / Driver Pipeline Cache |
| 固定 Pass 后花屏 | 资源初始化、绑定与 Barrier |
| 前后台切换后黑屏 | Surface / Swapchain / 生命周期 |
| 仅某 GPU 崩溃 | 格式、扩展、驱动与设备能力 |
| CPU 等待、GPU 空闲 | 命令准备、同步与提交瓶颈 |
| GPU 持续高耗时 | Shader、带宽、过绘制等 |

Epic [Dealing with a GPU Crash](https://dev.epicgames.com/documentation/en-us/unreal-engine/dealing-with-a-gpu-crash-when-using-unreal-engine) 当前显示 5.9，主要示例为 Windows D3D12；其异步故障调查思想可借鉴，但 DRED、Aftermath 等不是所有 Android 设备的通用工具。

## 十一、源码阅读：今天只追五个入口

| 入口 | 阅读目标 |
| --- | --- |
| FDynamicRHI::GetName | 确认动态绑定的后端 |
| FDynamicRHI::RHICreateGraphicsPipelineState | 从第 121 课 PSO 进入平台创建接口 |
| FRHICommandList::DrawIndexedPrimitive | 理解上层索引绘制描述 |
| IRHICommandContext | 理解命令翻译和上下文职责 |
| IVulkanDynamicRHI::RHIGetVkCommandBuffer | 理解 Vulkan 专有边界 |

源码导航：Engine/Source/Runtime/RHI/Public/DynamicRHI.h、RHICommandList.h、RHIContext.h，以及 VulkanRHI/Public/IVulkanDynamicRHI.h。私有实现以本地源码为准。

特别注意：UE 5.8 的 IVulkanDynamicRHI 提供接收正在执行的命令列表的命令缓冲查询接口。FRHICommandListImmediate 的 API 还标注了旧的 GetNativeCommandBuffer 弃用说明，强调原生命令缓冲属于 RHI Context。不要在 GameThread 获取并长期保存原生句柄；插件互操作必须遵守后端所有权、命令记录阶段和同步规则。

[IVulkanDynamicRHI 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/VulkanRHI/IVulkanDynamicRHI?application_version=5.8) · [FRHICommandListImmediate 5.8 API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RHI/FRHICommandListImmediate)

## 十二、复盘与下一课

1. 为什么 RHI 不等于 Renderer？
2. 为什么创建 VkImage 与取得可供 Shader 访问的视图是两件事？
3. 为什么 DrawIndexedPrimitive 返回不代表 GPU 完成？
4. Shader 已经 Cook，第一次使用仍然卡顿，该先检查哪个层级？
5. 为什么在同一 Vulkan 队列中，写入和读取依然需要明确依赖？
6. 为什么 Android Vulkan 不能直接等同于 SM5 或桌面 Renderer？
7. 如果关闭 RHI 并行执行后花屏消失，应如何证明真正的根因？

参考答案：1. Renderer 决定渲染算法，RHI 表达硬件操作。2. 资源与访问解释不同。3. 命令记录、提交、执行是不同阶段。4. 用 Insights 和 PSO Validation 查管线准备与实际等待，同时排除资产加载。5. 记录顺序并不保证所有内存依赖。6. API、设备能力、Shader Platform 和 Renderer 是独立层次。7. 检查资源访问和所有权，恢复正常模式再次验证。

**总结：RHI 的核心价值不是把不同 API 伪装成完全相同的硬件，而是提供统一的操作语义和清晰的能力边界。**

下一课（123）：GPU Resource Lifetime 与 Fence——为什么 UObject 已被销毁，GPU Buffer 却不能立即释放？连接引用计数、延迟释放、Render Fence、GPU Fence、在途帧和 Android 内存峰值。

## 官方学习资料与核实说明

资料检索日期：2026-12-09。以下 Epic API 页面已打开并核对 5.8 标记；部分综合文档固定版本访问失败，使用当前可访问页面并注明版本。视频链接为 Epic 官方课程页，页面正文抓取为空，但已通过官方索引和发布者论坛原帖交叉核实主题、发布者和日期；没有逐帧播放核对。

| 资料 | 阅读重点 |
| --- | --- |
| [Epic · RHI 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI?application_version=5.8) | RHI 模块、GDynamicRHI、全局能力与资源类型 |
| [Epic · FDynamicRHI 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FDynamicRHI?application_version=5.8) | 后端接口、资源及 PSO 创建 |
| [Epic · FRHICommandList 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FRHICommandList?application_version=5.8) | 绘制与资源复制 |
| [Epic · IVulkanDynamicRHI 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/VulkanRHI/IVulkanDynamicRHI?application_version=5.8) | 平台专有接口及命令缓冲 |
| [Epic · FRHICommandListImmediate 5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RHI/FRHICommandListImmediate) | 执行、提交与原生接口限制 |
| [Epic · Parallel Rendering Overview，当前 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/parallel-rendering-overview-for-unreal-engine) | 前端命令、后端翻译、同步职责 |
| [Epic · Android Vulkan Mobile Renderer，当前 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-the-android-vulkan-mobile-renderer-in-unreal-engine) | 设备能力与项目配置 |
| [Epic · GPU Crash，当前 5.9](https://dev.epicgames.com/documentation/en-us/unreal-engine/dealing-with-a-gpu-crash-when-using-unreal-engine) | GPU 异步错误诊断原则 |
| [Epic Issue UE-125906](https://issues.unrealengine.com/issue/UE-125906) | 历史 Vulkan SM5 启动故障 |
| [Khronos · Vulkan synchronization](https://docs.vulkan.org/spec/latest/chapters/synchronization.html) | Barrier、Semaphore、Fence |
| [Khronos · Descriptor Sets](https://docs.vulkan.org/spec/latest/chapters/descriptorsets.html) | 资源绑定与布局 |

### Epic 官方视频

[New GPU Profiler and RHI Submission Pipeline — Unreal Fest Stockholm 2025](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline)，Luke Thatcher（Epic Staff），2025-12-09 发布，课程标记 UE 5.6/5.7。重点讲 RHI 提交架构和新版 GPU Profiler，适合作为本课线程与提交部分的官方视频。另见[发布者的官方论坛原帖](https://forums.unrealengine.com/t/tutorial-new-gpu-profiler-and-rhi-submission-pipeline/2683365)。

本次未找到可核实且覆盖 UE 5.8 VulkanRHI 全部 Descriptor、Barrier 和提交私有实现的官方专项视频，因此以上述演讲和 5.8 API、Khronos 规范结合阅读。所有实验、时间数据和架构简图均为教学设计，未在实际硬件运行。

[下一课 · 第 123 课](123-gpu-resource-lifetime-fence.md)
