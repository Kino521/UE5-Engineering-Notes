# 第 124 课 · GPU Upload 与动态缓冲：为什么每帧更新顶点数据需要 Ring Buffer 和资源重命名？

日期：2026-12-14（北京时间）｜适用 UE 5.8｜建议 80 分钟

[课程目录](../README.md) · [上一课：GPU Resource Lifetime 与 Fence](123-gpu-resource-lifetime-fence.md)

## 一、从工程问题出发（10 分钟）

假设我们开发引擎调试工具，每帧根据角色位置生成碰撞轮廓、导航线、包围盒。第一帧 CPU 写入顶点数据，GPU 尚在绘制；第二帧 CPU 想覆盖相同的 Buffer。对象还活着，指针没有失效，但旧数据依然可能被 GPU 使用。第 123 课研究何时销毁资源，今天研究何时能覆盖其中一段内存。

**核心概念：动态资源更新必须管理数据版本与在途访问范围，而不仅是对象的生命周期。**

如果等待 GPU 完成再写入，就会打断 CPU/GPU 流水线；若直接覆盖，可能发生错乱几何或数据竞争；若每帧创建全新资源，频繁分配、回收及内存峰值也会带来负担。因此现代引擎采用批量上传、临时分配、子区间复用，以及必要时更换底层存储。

## 二、Upload 的系统边界（10 分钟）

| 层次 | 职责 |
| --- | --- |
| Gameplay / 工具 | 生成 CPU 数据；交接独立快照 |
| RenderCore / RDG | 描述上传和消费者；管理数据生命周期 |
| RHI / 后端 | 选择内存类型、记录复制、同步与安全复用 |

独立显卡上常见 staging buffer：CPU 写入可映射内存，再安排 GPU 复制至适合设备访问的目标内存。Khronos 公开教程展示了这一模式，不代表所有 UE 后端每次上传都做同样的复制。移动 GPU 常采用共享物理内存，但缓存、可见性与执行顺序仍受 API 约束；共享内存不等于任意时刻都能覆盖。

```mermaid
flowchart TD
    A["GameThread: 生成独立数据快照"] --> B["RenderThread: 描述上传"]
    B --> C["RDG: upload / consumer dependency"]
    C --> D["RHI: 分配或选择可用存储"]
    D --> E["GPU: copy 或直接读取适当内存"]
    E --> F["GPU: 最后一次访问该范围"]
    F --> G["完成信号允许复用该范围"]
    G --> D
```

图为概念职责链，不是 UE5.8 完整私有调用栈。复制完成后，上传源在满足其他访问约束后可以回收；目标数据必须等最后一个消费者完成。

## 三、Ring Buffer 与 Resource Renaming（15 分钟）

Ring Buffer 是循环使用的地址区间：分配时推进写入位置，完成信号允许回收前面的区间。写指针到末尾可尝试回绕，但新分配绝不能与未完成的访问范围重叠。对齐、跨尾部空间与记录完成信号都会影响实际容量。

| 策略 | 优点 | 代价 |
| --- | --- | --- |
| 等待后覆盖 | 简单、省容量 | 容易阻塞 |
| Ring / 分段子分配 | 减少资源创建与等待 | 管理范围、对齐、完成状态 |
| Renaming（更换底层存储） | 旧版本仍可供 GPU 使用 | 峰值和回收压力增加 |

Renaming 不一定改变上层 FRHIBuffer 身份；具体后端可能选择不同的底层分配策略。Ring Buffer 是通用设计模型，不能认定 UE5.8 所有动态 Buffer 都采用环形分配器。

例如每帧生成 2 MiB，三批数据尚在使用，理想容量下界约 6 MiB；60 FPS 时逻辑上传量为 120 MiB/s。若有四批在途，则下界约 8 MiB。实际容量还要考虑对齐、回绕浪费、不同粒度和并行队列。这是教学模型，不是实测带宽，也不是 UE 固定帧数。

当空间不足：在内存预算内扩容、延迟非关键调试任务、减少上传量，或在必要边界等待。不能覆盖未完成的数据，也不能无限分配。固定三缓冲只能作为容量策略，不能替代安全检查。

## 四、UE 如何描述 Buffer 使用方式？（10 分钟）

UE5.8 的 EBufferUsageFlags 将 Static、Dynamic、Volatile 区分开；Static 面向一次写入，Dynamic 面向偶尔 CPU 写入、GPU 读取，Volatile 的数据按帧使用。Usage 是使用意图与约束，不保证特定物理内存、映射方式或零复制。

FGlobalDynamicVertexBuffer 是 RenderCore 的动态顶点内存分配设施；Allocate 返回 FAllocation，包含 CPU 可写地址、供绘制绑定的 FVertexBuffer 和偏移。Commit 后不可把分配当成永久地址使用；官方 API 索引提醒下一次 Allocate 会结束旧分配的有效范围。不要跨帧保存映射指针，也不要私自 Commit 引擎拥有的分配器。

RDG 路径优先使用 QueueBufferUpload。官方 RDG 指南指出，Pass 内直接用 immediate command list 做 lock/unlock 可能形成同步点，削弱并行执行。CPU upload buffer 会被标为非 transient，不能与图内瞬时别名资源混淆。

## 五、源码研读（15 分钟）

以下为公开 API 所列头文件及阅读路线，未访问授权私有引擎实现。路径相对引擎根目录。

| 入口 | 路径及阅读问题 |
| --- | --- |
| FGlobalDynamicVertexBuffer::Allocate / Commit | Engine/Source/Runtime/RenderCore/Public/GlobalRenderResources.h；Private/GlobalRenderResources.cpp：何时分配、提交、停止写入？ |
| FGlobalDynamicVertexBufferAllocation | 同上：CPU 地址、顶点缓冲和偏移为何分开？ |
| EBufferUsageFlags | Engine/Source/Runtime/RHI/Public/RHIDefinitions.h：使用意图有什么区别？ |
| FRDGBuilder::QueueBufferUpload | Engine/Source/Runtime/RenderCore/Public/RenderGraphBuilder.h、.inl：初始数据由谁持有、何时上传？ |
| FRHICommandListBase::LockBuffer / UnlockBuffer | Engine/Source/Runtime/RHI/Public/RHICommandList.h：调用者和后端之间的边界？ |

先看结构成员，再找调用者，最后观察提交与回收；可选搜索 VulkanRHI 中的 buffer lock、upload、rename 相关实现，函数名称和实际策略以本地源码为准。

## 六、C++ 验证：RDG 上传后读回（15 分钟）

目标是验证数据所有权，而不是实现自己的环形分配器。独立渲染实验模块添加 RenderCore、RHI 私有依赖。函数在已有合法渲染图的 setup 阶段调用；Readback 由长生命周期的渲染侧测试对象创建（FRHIGPUBufferReadback，指定 FName），必须存活至请求完成，不得在在途时复用。图由原调用者执行。

```cpp
#include "RenderGraphBuilder.h"
#include "RenderGraphUtils.h"
#include "RHIGPUReadback.h"

void AddUploadProbe(FRDGBuilder& GraphBuilder,
                    FRHIGPUBufferReadback& Readback)
{
    const uint32 Values[] = {7, 11, 23, 42};
    FRDGBufferRef Buffer = GraphBuilder.CreateBuffer(
        FRDGBufferDesc::CreateStructuredDesc(sizeof(uint32), 4),
        TEXT("UploadLab.Values"));
    GraphBuilder.QueueBufferUpload(
        Buffer, Values, sizeof(Values), ERDGInitialDataFlags::None);
    AddEnqueueCopyPass(GraphBuilder, &Readback, Buffer, sizeof(Values));
}
```

None 允许 RDG 保存初始数据副本，局部数组返回后不会被当成延迟读取的借用内存。NoCopy 则要求调用者保证数据在图执行时仍有效。不要把本实验的局部数组直接改成 NoCopy。若希望避免额外 CPU 副本，先阅读官方 RDG 指南的 FRDGUploadData，用图自身内存管理建立正确生命周期。

后续在渲染侧 Tick/任务中轮询 Readback.IsReady()；就绪才 Lock(16)，复制四个 uint32 到自己持有的数组，再 Unlock。预期为 7、11、23、42；检查未就绪时是否确实没有读取。退出时处理尚未完成的请求。

代码是教学片段，省略实验宿主、调度及退出清理，未实际编译或运行；需要先确认目标 RHI 支持相应 Buffer readback。Readback 本身有成本，不能用于测量纯上传性能。

## 七、工程排错：Android 每帧绘制调试线导致长帧（10 分钟）

公开工程依据：Khronos staging buffer 教程展示等待复制与批量处理的差异；Epic RDG 指南说明手动 lock/unlock 的同步问题。以下为自拟复现实验，不是已确认的线上 Bug。

固定测试设备、分辨率、镜头和线段数量；Development 包分别测试 A（大量零散上传）和 B（每帧先聚合数据再批量上传），保持几何与画质一致。先关闭回读诊断，预热，再各捕获至少 300 帧，重复三轮。用 Unreal Insights 比较 RenderThread、RHI 任务、GPU 时间及等待位置，记录每帧上传字节、调用次数、P95/P99 帧时与峰值内存；stat unit 和 stat RHI 作辅助，Android 可用 adb logcat 记录设备与实际后端。

| 观察 | 调查方向 |
| --- | --- |
| RHI/RenderThread 长帧且 GPU 存在空闲 | lock 等待、命令提交、分配器压力 |
| 上传次数下降但字节相同 | 比较 CPU 调度与提交成本 |
| GPU 高耗时但 CPU 正常 | 绘制成本、带宽、格式及设备能力 |
| 稳定内存持续增长 | 未完成的队列、资源引用、池容量上限 |
| 更换数据区间后花屏消失 | 检查在途范围冲突，恢复正常模式验证 |

不要用全局 GPU Idle 作为正式优化，也不要将 Android 共享物理内存误认为无同步成本。上述只是排查假设；必须用实际捕获数据证明原因。

## 八、复盘与下一课（5 分钟）

1. 为什么 GPU Buffer 尚未释放仍可能发生数据竞争？
2. Ring Buffer 何时可以回绕，容量不足怎么办？
3. 为什么 RenderThread 完成不一定代表某段 GPU 数据可以覆盖？
4. None 与 NoCopy 的区别是什么？为什么局部数组不能借用到延迟执行？
5. 如何区分上传过多、调用过碎和 GPU 绘制过慢？

参考思路：数据范围的最后访问、完成信号、独立数据快照、实际时间线和内存预算。连接第 122 课 RHI、第 123 课 Fence，并复用第 6 课资源引用与生命周期的分层思维。

下一课（125）：RenderThread 与 GameThread 数据交接——Scene Proxy、快照和渲染命令捕获；重点从动态上传回到 C++ 所有权与引擎工具的线程安全。

## 官方学习资料（2026-12-14 核实）

- [FGlobalDynamicVertexBuffer，UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FGlobalDynamicVertexBuffer?application_version=5.8)：已打开，Allocate、Commit、头文件。
- [FGlobalDynamicVertexBufferAllocation，UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FGlobalDynamicVertexBufferAlloca-)：已打开，分配成员。
- [Commit，UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FGlobalDynamicVertexBuffer/Commit?application_version=5.8)：索引可读，正文直连失败；有效期警告由索引核实。
- [FRDGBuilder，UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRDGBuilder?application_version=5.8)：已打开，QueueBufferUpload。
- [RenderCore，UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore?application_version=5.8)：索引核实 AddEnqueueCopyPass。
- [ERDGInitialDataFlags，UE 5.8 API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RenderCore/ERDGInitialDataFlags)：索引可读，正文未能获取。
- [RDG Programming Guide](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-dependency-graph-in-unreal-engine)：已打开，当前显示 5.9；固定 5.8 URL 无法读取。关注 Upload Buffers 与 Memory Lifetimes，实际接口以 5.8 API 和本地源码为准。
- [Khronos Vulkan Staging Buffer](https://docs.vulkan.org/tutorial/latest/04_Vertex_buffers/02_Staging_buffer.html)：已打开，公开跨平台原理参考，不是 UE 源码。
- [New GPU Profiler and RHI Submission Pipeline — Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=vnbARZHccpQ)：Unreal Engine 官方频道，2025-12-02 发布，介绍 UE5.6 起的提交机制与性能分析。[Epic 课程页](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline)标注 UE5.6/5.7，Luke Thatcher，2025-12-09。两个视频页面正文未能完整访问，已用官方检索索引核对标题和发布者，未播放验证。未找到可核实且专讲 UE5.8 动态顶点分配器的官方视频，以上为相关提交与性能分析补充。

本课未读取私有引擎源码、未实机编译、未测量 Android 性能；架构图、容量和实验均为原创教学设计。

[下一课 · 第 125 课](../packaging/125-platform-file.md)
