# 第 123 课 · GPU Resource Lifetime 与 Fence：为什么 UObject 已销毁，GPU Buffer 却不能立即释放？

日期：2026-12-12（北京时间）｜适用 UE 5.8｜建议 60–90 分钟

[课程目录](../README.md) · [上一课：RHI 与 Vulkan](122-rhi-vulkan.md)

## 1. 从问题出发

玩家离开地图，Actor 被销毁，但 GPU 可能仍在执行上一帧的绘制。若立即释放顶点缓冲，可能发生 use-after-free。若每次销毁都等待 GPU 空闲，则破坏流水线并造成长帧。UE 的设计是分离所有权、逻辑销毁和实际回收，以异步完成边界保证安全。

## 2. 四层生命周期

| 层级 | 职责 |
| --- | --- |
| UObject | GC 可达性与销毁 |
| FRenderResource | 渲染侧初始化、释放 |
| FRHIResource | 引用计数及 RHI 资源管理 |
| GPU 分配 | 后端同步、延迟回收与分配器 |

Actor 销毁不意味着共享 Mesh 被 GC；GC 完成也不意味着 GPU 内存立即归还操作系统。引用计数管理 CPU 所有权，不能单独证明 GPU 已完成访问。正常 UE RHI 路径由引擎维护在途资源及延迟删除，插件不应擅自销毁借用的原生句柄。

```mermaid
flowchart TD
 A[GameThread: 停止使用对象] --> B[提交 Detach 与 Release]
 B --> C[RenderThread: 处理命令]
 C --> D[Render Fence: 对应同步深度完成]
 C --> E[RHI: 提交 GPU 工作]
 E --> F[GPU: 最后一次访问完成]
 F --> G[后端安全回收或复用]
 D --> H[CPU 渲染对象可按所有权规则销毁]
```

这是职责图，不是严格的 UE 私有调用栈。CPU 对象销毁还须满足所有其他引用与任务的约束。

## 3. Fence 与 Barrier

Barrier 解决资源访问顺序和可见性；Fence 提供完成边界。UE5.8 的 FRenderCommandFence::BeginFence 接收 ESyncDepth：RenderThread、RHIThread、Swapchain。RHIThread 深度覆盖此前的并行翻译与提交，不等价于 GPU 执行完毕；Swapchain 深度与呈现节奏有关，也不是任意资源的通用完成证明。FRHIGPUFence::Poll 则查询 GPU 信号。GPU fence 必须位于相关工作之后，并覆盖所有相关队列的依赖。不要用固定等待三帧替代同步。

## 4. 官方真实工程案例

Epic 的 Threaded Rendering 文档以 USkeletalMesh 为例：BeginDestroy 发起渲染资源释放，IsReadyForFinishDestroy 根据 fence 决定是否允许最终销毁，避免渲染线程访问已经释放的 CPU 对象。文档也讨论了骨骼渲染对象的 deferred cleanup。该文档包含历史实现和旧宏，不能直接视为 UE5.8 当前私有源码；它说明的是所有权交接模式，而非某个已确认的 5.8 缺陷。

## 5. C++ 实践：观察 RenderThread 完成边界

在独立测试模块添加 RenderCore、RHI 依赖。以下成员方法属于长期存活的测试对象，在 GameThread 调用，单次请求完成前不重复提交；退出时确保对象和 fence 生命周期覆盖请求。未实际编译运行。

```cpp
#include "RenderCommandFence.h"
#include "RenderingThread.h"

// 测试对象成员
FRenderCommandFence Fence;
bool bPending = false;

void StartProbe()
{
    check(IsInGameThread());
    if (bPending) return;
    ENQUEUE_RENDER_COMMAND(LifetimeProbe)(
        [](FRHICommandListImmediate&)
        {
            UE_LOG(LogTemp, Display, TEXT("Render command processed"));
        });
    Fence.BeginFence(FRenderCommandFence::ESyncDepth::RenderThread);
    bPending = true;
}

void PollProbe()
{
    check(IsInGameThread());
    if (bPending && Fence.IsFenceComplete())
    {
        bPending = false;
        UE_LOG(LogTemp, Display, TEXT("Render fence complete"));
    }
}
```

在 Tick 或 Timer 中轮询，不要忙等。观察两条日志的顺序；这只能验证 CPU 渲染命令完成边界，不能验证 GPU 已完成。若需要 GPU 结果，使用适当的 GPU fence 或 FRHIGPUBufferReadback 的就绪检查。不要在普通 Gameplay 每帧调用 FlushRenderingCommands。

## 6. 性能排错：切图后内存没有立即下降

自拟复现实验：连续加载与卸载含大量独立纹理的测试地图，记录 stat RHI、memreport -full、Unreal Insights 以及 Android adb shell dumpsys meminfo <测试应用包名>。在地图卸载前、卸载后、GC 后及稳定数秒后采样，重复五次。不要在生产包强制每帧 GC 或 GPU idle。

| 现象 | 调查方向 |
| --- | --- |
| UObject 数量持续增加 | 引用链、缓存、异步加载句柄 |
| UObject 下降而 RHI 资源暂未下降 | 在途命令、延迟删除、共享资源 |
| RHI 资源下降但进程内存未下降 | 分配器保留、驱动缓存、统计口径 |
| 每次切图稳定后仍持续增长 | 检查真实泄漏及未完成任务 |

模拟：每批 64 MiB，若三批尚未安全回收，可能额外占用 192 MiB；这是容量模型，不是实测，也不代表 UE 固定保留三帧。应结合 GPU 完成进度与资源所有权判断，不能只看 PSS。

## 7. 源码阅读

- FRenderResource::InitResource / ReleaseResource：渲染侧资源生命周期。
- FRenderCommandFence::BeginFence / IsFenceComplete：同步深度与完成查询。
- FRHIGPUFence::Poll：GPU 完成信号。
- 在本地搜索 BeginReleaseResource、IsReadyForFinishDestroy、FRHIResource::Release 与后端 deferred deletion，核对实际分支，不假定私有函数签名。

## 8. 知识连接与复盘

GC 解决 UObject 可达性；RDG 管理图内资源依赖；RHI 管理底层资源；GPU fence 解决设备完成边界。它们相互协作而非互相替代。

1. 为什么 Actor 销毁不等于 GPU Buffer 释放？（共享所有权及异步访问。）
2. RenderThread fence 完成是否证明 GPU 完成？（否，需检查同步深度与相关 GPU 工作。）
3. 为什么不能用固定三帧延迟保证安全？（GPU 延迟可变。）
4. 为什么内存不下降不能直接认定泄漏？（池化、驱动缓存、在途资源及统计差异。）
5. 为什么不应每次释放都 Flush？（阻塞流水线，增加长帧。）

下一课 124：GPU Upload 与动态缓冲——为什么每帧更新顶点数据需要 Ring Buffer 和资源重命名？

## 9. 官方学习资料

2026-12-12 已打开核对以下 Epic 页面。API 为 5.8；Threaded Rendering 当前显示 5.9，含历史示例。

- [Threaded Rendering](https://dev.epicgames.com/documentation/en-us/unreal-engine/threaded-rendering-in-unreal-engine)：官方骨骼资源销毁案例与线程所有权。
- [FRenderResource 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderResource?application_version=5.8)：初始化和释放。
- [FRenderCommandFence 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderCommandFence?application_version=5.8)：完成查询。
- [ESyncDepth 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderCommandFence/ESyncDepth?application_version=5.8)：三种同步深度。
- [FRHIGPUFence 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FRHIGPUFence?application_version=5.8)：Poll 与 Wait。

官方视频：[New GPU Profiler and RHI Submission Pipeline](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline)，Unreal Fest Stockholm，Luke Thatcher，2025-12-09 官方论坛发布，涉及 UE5.6 引入的 GPU Profiler 与 RHI 提交架构。[官方论坛原帖](https://forums.unrealengine.com/t/tutorial-new-gpu-profiler-and-rhi-submission-pipeline/2683365) 已核实主题及作者；课程页面正文不可读取，未播放验证。未找到可完整核实的 UE5.8 GPU 延迟删除专项视频，以上为最接近的官方演讲。

[下一课 · 第 124 课](124-gpu-upload-dynamic-buffer.md)
