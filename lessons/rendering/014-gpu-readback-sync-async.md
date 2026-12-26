# 第 14 课 · GPU Readback：为什么从 Render Target 读一个像素，也可能把游戏卡住？

> **开放式 UE5 源码进阶 · 第 14 课新编衔接稿 · UE 5.8 · 建议 80–90 分钟**  
> **历史边界：** 原历史第 14 课真实主题与原稿尚未核实。本讲义是基于前两课 RDG、Compute **新编的过渡课**，不冒充历史原文，也不是 UE_DAY 50 天体系中的 Day014（Enhanced Input）。图和实验是教学示意，尚未在 UE5.8 或 Android Vulkan 真机实测。

[上一课：Global Shader 与 RDG Compute](013-global-shader-compute-rdg.md) · [离线交互：同步/异步读回](../../demos/advanced/014-gpu-readback-latency-lab.html) · [课程目录](../README.md)

**本课核心概念：** 在 GPU 上已经计算完成的纹理，并不自动成为 GameThread 可直接读取的数据。Readback（读回）要经过合法的复制、同步和 CPU 可访问的暂存资源；**立即等结果**可能迫使 CPU 等待 GPU。

![图 14-1：GPU Texture 到 CPU Buffer 的读回链路](../../assets/advanced/014-gpu-readback-chain.svg)

*图 14-1 · 自绘教学示意，不是 Vulkan 驱动调用栈或真实 Unreal Insights 截图。*

## 一、GPU 已经显示了一张图，为什么 CPU 还要等？

上一课让 Compute Shader 生成战斗热力图。现在我们希望在 UI 上显示玩家脚下位置的颜色数值。最容易想到的方法是直接读取纹理的某个像素：

~~~text
角色所在位置 → Render Target → Read Pixel → 输出数值到 UI
~~~

但是**屏幕上能显示的图像**与**CPU 随时能读取的对象数组**不是同一个系统。

GameThread 可以早于 GPU 执行进度继续向前；RenderThread/RHI 可能还在提交 GPU 工作；需要的纹理可能位于只适合 GPU 使用的资源中。CPU 要取得结果，必须正确地安排一个读回请求，并确认相关 GPU 写入已经完成。

UE5.8 官方 Blueprint API 在 **Read Render Target Pixel** 页面直接写着英文警告：*Incredibly inefficient and slow operation!*。这并不是说它不能使用，而是不能把它当成普通每帧变量读取。

## 二、如果设计一个“现在马上要结果”的接口，会发生什么？

假设 GameThread 必须立即得到热力图像素：

~~~text
GameThread 提交读回请求
       ↓
GPU 尚有前序渲染与复制工作
       ↓
CPU 被迫等待数据变得可访问
       ↓
CPU 继续 Gameplay / UI
~~~

即使最终只要一个 RGBA8 像素、只有 4 字节，也可能付出等待前序 GPU 工作的成本。

**耗时不仅取决于要拿多少字节，还取决于它依赖的 GPU 工作有没有完成。**

因此我们不能用“读一个像素，所以成本必然极小”推断性能，也不能认定每次读取一定卡顿。若 GPU 已经完成、资源已可访问，时间可能很短；重负载场景下则可能产生明显长帧。需要实际测量。

## 三、从零设计一条不用当帧阻塞的读回路径

思考是否真的需要**这一帧**拿到最新值。例如调试工具、统计信息和某些 UI 数值，可以接受读到稍早一帧的结果。

那么设计改成：

1. 第 N 帧发送 Copy To Readback 请求。
2. CPU 不立即 Wait，继续正常工作。
3. 以后某一帧在合法线程/命令上下文检查 IsReady。
4. GPU 对应复制完成后再 Lock，按照行跨度拷贝到 CPU 自己拥有的缓冲区，随后 Unlock。
5. 把已获取的副本交给业务层，而不是一直持有 GPU 暂存内存。

~~~mermaid
sequenceDiagram
    participant G as GameThread
    participant R as Render/RHI
    participant P as GPU
    participant B as Readback Staging
    G->>R: 请求读回纹理
    R->>P: EnqueueCopy
    G->>G: 继续游戏逻辑
    P-->>B: 完成暂存复制
    G->>R: 稍后查询 Readback 状态
    alt 未就绪
        R-->>G: Not Ready
    else 就绪
        R-->>G: Ready / 已拷贝 CPU 结果
        G->>G: 使用自己的副本
    end
~~~

示意图里的 GameThread 查询代表**业务层状态机**，不是允许你在 GameThread 任意直接调用 RHI 资源函数。真实 IsReady/Lock 的线程归属、队列同步和资源所有权必须按目标 API 调用约束实现。

**这套设计的代价是延迟**。第 N 帧的结果可能要到更晚才能交给 CPU。它换取的是避免本帧为 GPU 强制等待的机会。

![图 14-2：同步读取与异步请求的时间线对照](../../assets/advanced/014-sync-vs-async-readback.svg)

*图 14-2 · 数值是自拟的教学时间，不代表特定 Android 型号的实测性能。*

## 四、字节数量怎么估算？为什么 Pitch 很重要？

以 RGBA8、每像素 4 字节的**理想紧凑数据**计算：

| 尺寸 | 原始像素字节数 |
| --- | ---: |
| 256×256 | 256 KiB |
| 512×512 | 1 MiB |
| 1920×1080 | 约 7.91 MiB |

例如 512×512×4 = 1,048,576 字节，也就是 1 MiB。

但真正的暂存数据可能有格式转换、行对齐、GPU 布局、拷贝区域等因素。Texture Readback 的 Lock 可能同时返回 Row Pitch，因而不能假设每行一定紧密排列为 Width×4 字节。

尤其是 HDR/Float 纹理与 LDR/sRGB 像素不应混淆，颜色错误要先查格式与 Gamma，再去怀疑你的计算算法。

## 五、UE5 的四个责任边界

~~~text
UTextureRenderTarget2D（业务可见对象）
       ↓
FRHITexture（图形后端资源）
       ↓
FRHIGPUTextureReadback / EnqueueCopy
       ↓
Staging Resource + GPU Fence / IsReady
       ↓
Lock → CPU 拷贝 → Unlock
       ↓
业务自己拥有的 CPU Buffer / UI
~~~

两个“完成”一定要分开：

- **提交完成**：CPU 将请求安排给图形命令系统，不等于 GPU 执行结束。
- **Readback 就绪**：暂存数据满足对应同步条件，才允许按 API 规定访问。

UE5.8 的 FRHIGPUMemoryReadback API 明确描述了 Staging Buffer 与 GPU Fence，并提供 EnqueueCopy、IsReady、Wait、Lock、Unlock 等接口；FRHIGPUTextureReadback 还涉及纹理区域和行跨度。**看到 Wait 不等于应该在每次 Tick 中 Wait**，这很可能抵消异步设计的全部收益。

## 六、Blueprint 实践：有意制造一次同步 Readback

使用**独立测试工程**，不要在正式 Android 项目中直接上来每帧采样。

1. 创建 Texture Render Target 2D：**RT_ReadbackLab**，尺寸 256×256。
2. 在独立 Blueprint 中执行 **Clear Render Target 2D**，设成容易观察的颜色。
3. 添加一个按钮或按键事件，调用 **Read Render Target Pixel**，输入 RT_ReadbackLab、X=16、Y=16。
4. 将返回的颜色使用 Print String 输出一次，确认数据路径。
5. 开启 stat unit / Unreal Insights，记录事件出现时的 Game/Draw/GPU 和等待区间；对照组不执行读取。
6. 如果基线可靠，再比较低频读取（如受控 Timer）与按需读取，但要保持渲染分辨率、负载和设备环境尽量一致。

**预期**：读取节点有可能让 CPU 等待 GPU；但本次没有实测，不能虚构具体毫秒数字。不要把读回成本与 Print String、首次 Shader 编译或 UI 初始化混在一起。

本课还配有 [离线交互实验](../../demos/advanced/014-gpu-readback-latency-lab.html)：手动推进 GPU 完成状态，对比“现在必须同步读到”与“以后 Poll”的差别。它只有教学逻辑，不运行 Vulkan、UE5 或真正的数据复制。

## 七、源码阅读入口

| 源码/API | 阅读问题 |
| --- | --- |
| UKismetRenderingLibrary::ReadRenderTargetPixel | 为什么官方把这个 Blueprint 调用标为非常慢？ |
| FRHIGPUTextureReadback | 如何对纹理执行 EnqueueCopy？Lock 输出的 Row Pitch 怎么理解？ |
| FRHIGPUMemoryReadback::IsReady | 怎样知道 GPU 的复制已经完成？ |
| FRHIGPUBufferReadback | Buffer Readback 与 Texture Readback 的边界有什么不同？ |

源码相对路径主要为 **Engine/Source/Runtime/Engine/Classes/Kismet/KismetRenderingLibrary.h** 与 **Engine/Source/Runtime/RHI/Public/RHIGPUReadback.h**。公开 UE5.8 API 已核对，项目分支和真实设备的具体调用路径**未进行编译及断点确认**。

## 八、Android Vulkan 实际工程排错思路

假设 Android 游戏新增一个颜色识别功能之后，每隔数秒出现一个短暂卡顿。

先确定**到底是 GPU 计算慢，还是 CPU 在等待它**。使用 Unreal Insights 的线程轨道、stat unit、GPU Profiler 与可用的平台 Trace 观察症状；不要单凭一个 RenderThread 时间高就断言 Vulkan 驱动错了。

随后做对照：

- 关闭 Readback，保持其它逻辑不变。如果卡顿仍存在，必须考虑其它根因。
- 降低请求频率，观察是否与慢帧关联。
- 对不需要 CPU 结果的路径改成 GPU 内部消费，验证是否可以避免 CPU/GPU 往返。
- 对确实需要 CPU 的数据，考虑在合法 Render/RHI 路径实现异步请求、延后轮询和明确所有权。
- 校验颜色格式、sRGB、分辨率与 Row Pitch，避免把错误数值归咎于计算本身。

**正确的优化目标不是“永远不用 Readback”，而是只为必须回 CPU 的结果支付成本，并明确何时必须支付等待。**

## 九、复盘

1. 为什么 GPU 上可以显示的纹理，不保证 GameThread 能当帧读取？
2. 只读一个像素为什么仍可能造成等待？
3. EnqueueCopy、IsReady、Lock、Unlock 分别承担什么责任？
4. 同步与异步 Readback 主要在时间和延迟之间交换什么？
5. Row Pitch 为什么不能始终假设等于 Width×4？
6. 如果业务必须同一帧拿到 GPU 结果，有哪些上层设计应该先重新思考？

<details><summary>提示</summary>

思考：命令已经提交、GPU 已经计算完、CPU 已持有副本，是三件不同的事。如果数据能够留在 GPU 或允许晚一帧使用，就可能减少本帧同步要求。

</details>

## UE5.8 官方资料与视频

- [Read Render Target Pixel — UE5.8 Blueprint API](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Rendering/ReadRenderTargetPixel)：官方明确警告这一操作非常低效且缓慢。
- [UKismetRenderingLibrary::ReadRenderTargetPixel — UE5.8 C++ API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UKismetRenderingLibrary/ReadRenderTargetPixel?application_version=5.8)
- [FRHIGPUTextureReadback — UE5.8 C++ API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RHI/FRHIGPUTextureReadback?application_version=5.8)
- [FRHIGPUMemoryReadback::IsReady — UE5.8 C++ API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RHI/FRHIGPUMemoryReadback/IsReady?application_version=5.8)
- [Render Dependency Graph — UE5.8](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-dependency-graph-in-unreal-engine?application_version=5.8)

**Epic / Unreal Engine 官方视频（最近似）：**[New GPU Profiler and RHI Submission Pipeline | Unreal Fest Stockholm 2025](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline)。Luke Thatcher 的 Epic 官方演讲介绍 RHI 工作提交和 GPU 性能调查（资料标注 UE5.6/5.7）。**此视频并非专讲 UE5.8 FRHIGPUTextureReadback 的编程教程**；最适合作为本课 CPU/GPU 等待与性能定位的进阶参考。本文的 API 以 UE5.8 文档为准。

[下一课 · 第 15 课](015-texture-streaming-mip-budget.md)
