# 第147课 · 玩家第一次打开背包卡了200ms，这200ms究竟花在哪里？

[课程目录](../README.md) · [上一课：材质交付](../materials/146-material-cook-and-runtime-validation.md) · [第26课：任务等待](026-insights-task-timing.md) · [第77课：帧预算](077-frame-budget.md)

UE5.8 · 2027-01-01 · 85 分钟主动学习，编译及部署另计。

## 展厅纪念品装进背包了（10 分钟）

材质展厅终于可以发到手机。现在玩家第一次点击背包，需要显示刚领到的黄铜纪念品及图标。第二次打开很顺畅。假设首屏从输入到呈现用了 200ms（教学假设，不是设备采样）。策划说：「一定是 Pak 读得太慢。」渲染程序员说：「应该是 PSO。」两个人都有可能对，但现在都缺证据。

**核心：沿同一业务请求的跨线程依赖链找关键路径（critical path），而不是把所有计时器相加，或把等待时间当成 CPU 执行时间。**

先回答：200ms 是一帧耗时，还是一次交互的端到端延迟？如果 UI 仍然在 60FPS 显示加载动画，但图标 200ms 后才出现，这两者就不是一个指标。

## 一张纸上画出这 200ms（15 分钟）

![图1：背包首开关键路径，自绘教学时间线，非 Insights 截图](../../assets/advanced/147-first-use-critical-path.svg)

假设同一个请求 #1 具有如下依赖（各时间戳为相对毫秒）：

| 轨道 | 区间 | 含义 |
| --- | --- | --- |
| Game Thread | 0–5 | 输入与提交加载 |
| IO | 5–95 | 等待和读取所需数据，90ms 不是纯设备读取耗时 |
| 加载工作线程 | 95–130 | 假设反序列化及准备，35ms |
| Game Thread | 5–130 | 同步请求等待依赖，125ms，覆盖以上两个区间 |
| Game Thread | 130–150 | 假设必须在游戏线程完成的 PostLoad，20ms |
| Game Thread | 150–170 | 创建界面及绑定，20ms |
| Render / RHI | 170–185 | 假设渲染准备及提交，15ms |
| GPU | 185–198 | 假设相关绘制执行，13ms |
| Display | 198–200 | 假设等待呈现，2ms |

在这个严格串行的依赖模型中，200 = 5+90+35+20+20+15+13+2。若再把 GT 的 125ms 等待加入，就变成了错误的 325ms。若父作用域 OpenBag 为 0–170、子作用域 Load 为 5–150，则父 inclusive=170ms，exclusive=25ms（假设无其他子作用域）。Exclusive 也不是 CPU 在核上实际运行时间：线程可能被抢占或等待；未埋点的子工作也会算入。

反例：另一个与背包无依赖的后台任务 0–180ms，长度很大，但只要它不争用资源、不阻塞该链，删除它不能缩短背包的 200ms。反过来，若 IO 减少 40ms，且后续依赖均可提前，端到端理想变为 160ms；若显示或线程调度仍卡在原时间边界，则不一定能省满 40ms。60Hz 一帧约 16.67ms，不要据 200ms 断言丢失了恰好 12 帧。

## 为什么引擎要发 Trace，而不是只打印日志（15 分钟）

日志可以说「加载完毕」，却无法自然表达多条线程上大量嵌套区间、任务等待、事件关联及计数器。若每个像素打印文本，记录本身就改变了行为。引擎设计结构化、可按通道选择的事件流，让高频生产者和离线分析解耦。UE 的 TraceLog 发事件，Trace Server 接收及保存记录，TraceAnalysis 解码，Insights 将不同事件组织成可分析的轨道。可用时间戳将同一请求的不同事件对齐；不保证每条轨道的事件都属于同一帧。

~~~mermaid
flowchart LR
    A["游戏线程 / 加载 / 渲染线程的埋点"] --> B["TraceLog 与通道"]
    B --> C["Trace Server / 文件"]
    C --> D[".utrace"]
    D --> E["TraceAnalysis"]
    E --> F["Timing Insights：轨道、帧、Timers"]
    E --> G["LoadTime / 其他分析器"]
~~~

图2：采集与分析职责图，不是固定调用栈。直接记录到文件时不必经过 Server。分析可产生 .ucache 辅助文件。固定名字的作用域比每帧拼接长动态字符串更合适；业务编号放在低频 Bookmark 或日志中。不要把一个 RAII CPU scope 跨线程或跨异步回调保存：开始和结束应该在同一线程的局部生命周期内，跨线程因果用请求 ID、任务依赖和关联事件。

## 在 UE 中亲手录到一次卡顿（25 分钟）

建独立 Development 测试工程，创建空关卡、一个简单背包 Widget（Image 和状态文字），以及一张自制的 T_Icon147 贴图。另建一个 Actor，软引用这张 Texture2D；确认该资产明确纳入 Cook（测试目录 Always Cook 或 Asset Manager 规则），并确认无硬引用提前加载它。不要把资产放在初始 Image 的 Brush 中。记录目标设备和构建版本。

1. Win64 先启动 UnrealInsights.exe，再启动 Development 游戏；命令行追加 -trace=cpu,frame,bookmark,log,loadtime,assetloadtime,gpu -statnamedevents。初次仅用 cpu,frame,bookmark,log 也可以；后续再加通道观察差异。根据 5.8 Reference，AssetLoadTime 需 CPU 与命名事件，LoadTime 需 CPU；Cook 后运行用于加载分析。File 通道在官方表中未列 Android，GPU 轨道亦取决于后端，缺轨道不代表耗时为零。
2. 控制台 Trace.Status 检查正在采集及实际通道。在按键或按钮前后可用 Trace.Bookmark BagManualBegin / BagManualEnd 辅助定位（手动标签并非精确业务边界）。
3. Blueprint 创建一个 Texture2D Soft Object Reference 变量 IconSoft；同步组用 Load Asset Blocking（软引用输入），异步组用 Async Load Asset；完成时检查 Is Valid，再 Set Brush From Texture 或调用同一显示函数。给 Image 初始占位；失败则显示错误，避免把失败当成成功。异步组在返回后仍允许 UI 响应，禁止重复发请求；关闭界面时忽略旧请求的完成通知。
4. 先录首开，再录同一进程热开；在另一次新进程里录异步组。结束 Trace.Stop，打开实际 .utrace，选 Frames 尖峰，拖选从 Begin 到 RowsReady/IconsReady 的时间窗口，展开 GameThread、加载线程、RenderThread、GPU，再从 Timers 看 inclusive/exclusive、Callers/Callees。记录真实选区、计时器、线程、事件数及截图。先判断长 GT scope 是等待还是工作，再沿依赖寻找生产者。
5. 用固定相机、分辨率、限帧、同一资产和 UI；首屏语义为「第一批数据与指定图标已提交」，屏幕可见另用外部录像或有支持的呈现证据。完成回调不等于屏幕已经呈现（第141课）。

<details><summary>最小 C++ 同步探针（可插入现有 Actor .cpp）</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Engine/Texture2D.h"
#include "UObject/SoftObjectPtr.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"

static UTexture2D* LoadBagIcon147(
    const TSoftObjectPtr<UTexture2D>& Icon, int32 RequestId)
{
    check(IsInGameThread());
    TRACE_BOOKMARK(TEXT("Bag147.Begin #%d"), RequestId);
    UTexture2D* Loaded = nullptr;
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(Bag147_LoadIconBlocking);
        Loaded = Icon.LoadSynchronous();
    }
    TRACE_BOOKMARK(TEXT("Bag147.LoadReturned #%d"), RequestId);
    UE_LOG(LogTemp, Display, TEXT("Bag147 #%d icon=%s"),
        RequestId, *GetPathNameSafe(Loaded));
    return Loaded;
}
~~~

给已有 Actor 添加 UPROPERTY(EditAnywhere) TSoftObjectPtr&lt;UTexture2D&gt; IconSoft; 与 UPROPERTY(Transient) TObjectPtr&lt;UTexture2D&gt; CachedIcon;，在 Game Thread 的独立测试事件中 CachedIcon = LoadBagIcon147(IconSoft, ++RequestId);，RequestId 为初值 0 的 int32 成员。加载成功后交给现有 Widget Image，记录 Bag147.BrushAssigned；创建 UI 和实际绑定应使用另外的 scope。不要在 Tick 中调用。模块依赖 Core、CoreUObject、Engine；如果直接引用 UImage 则加 UMG。缓存强引用让热开条件可控；冷开另启进程。探针只测同步加载调用，不包含随后 GPU 呈现。代码未在 UE 编译。

异步工程版从 UAssetManager::GetStreamableManager() 取得管理器，调用 RequestAsyncLoad，保存 FStreamableHandle，并在完成回调检查当前请求编号、对象有效性、实际加载结果；成功后由 UPROPERTY 或 Brush 维持引用，必要时释放 handle。不要捕获没有生命周期保证的裸 this。单独记录提交、回调入口、绑定结束；异步不保证 PostLoad 全部转到后台，也不保证单次总延迟更短。

</details>

## 源码中找证据，不要按猜想给引擎定罪（15 分钟）

路径相对 Engine/Source。公开 5.8 API 和 Trace 文档确认的入口如下，私有调用次序仍须用本地授权源码及实际 trace 核实：

| 文件 | 入口与要问的问题 |
| --- | --- |
| Runtime/Core/Public/ProfilingDebugging/CpuProfilerTrace.h | TRACE_CPUPROFILER_EVENT_SCOPE：作用域事件如何开始与结束 |
| Runtime/Core/Private/ProfilingDebugging/CpuProfilerTrace.cpp | CPU 通道事件如何生成（官方 Reference 路径） |
| Runtime/Core/Public/ProfilingDebugging/MiscTrace.h | TRACE_BOOKMARK：业务边界怎样记入流 |
| Runtime/Core/Private/Serialization/LoadTimeTrace.cpp | Package 加载事件如何生成 |
| Runtime/Engine/Classes/Engine/StreamableManager.h | FStreamableManager::RequestAsyncLoad / LoadSynchronous：是否阻塞调用者，handle 如何管理 |
| Runtime/CoreUObject/Public/UObject/SoftObjectPath.h | FSoftObjectPath::TryLoad：软路径何时尝试实际加载 |
| Runtime/Core/Public/IO/IoDispatcher.h | FIoDispatcher::NewBatch：IO 请求如何按 Chunk ID 组织 |
| Runtime/CoreUObject/Private/UObject/Obj.cpp | UObject::PostLoad：对象加载后初始化，默认在 GT 执行 |
| Runtime/RenderCore/Private/RenderingThread.cpp | 渲染命令追踪，区别于业务调用结束 |
| Runtime/RHI/Private/GpuProfilerTrace.cpp | GPU timer 事件（官方 Reference 路径） |

从 LoadBagIcon147 下断点，先看同步 API 返回前是否进入等待相关逻辑；再查当前构建实际 AsyncLoading2 或其他加载路径，不假定所有 Package 都走 Pak 文件接口。FIoDispatcher NewBatch 是阅读入口，不保证每个资源都触发一次；缓存命中甚至可能不读盘。PostLoad 可能包含对象特有准备，不能把所有 PostLoad 强行归为 IO 或 GPU。断点会改变时序，性能数字取自无断点采集。

~~~mermaid
flowchart TD
    A["定位请求 ID 与时间窗"] --> B{"GT 是执行还是等待？"}
    B -->|"执行"| C["展开 Serialize / PostLoad / UI 作用域"]
    B -->|"等待"| D["查依赖任务与加载请求"]
    D --> E["区分 IO、队列及解压/反序列化"]
    C --> F["检查 RT / GPU / PSO 独立证据"]
    E --> F
    F --> G["只改一个变量，重复录制"]
    G --> H["比较端到端、最长帧与画面"]
~~~

图3：证据驱动的排查顺序。PSO 是候选而非预设结论：上一课已解释 Shader Library 与 PSO 的区别。若 PSO 验证可用，将 Missed/Too Late 与本次请求时间对齐；事件只与尖峰重叠不能单独证明因果。

## 反例与手机验收（5 分钟）

| 实验 | 控制变量 | 预测与可证伪证据 |
| --- | --- | --- |
| A 冷进程同步 | 仅首开 | 若 GT Load 长且依赖等待重叠，支持阻塞猜想；若早已驻留，否定冷加载前提 |
| B 热开 | 保留对象引用 | Load 可能缩短；若仍卡，查 UI 构建、GC、渲染准备 |
| C 冷进程异步 | 相同资产、界面 | GT 最长帧可能缩短；若 PostLoad/绑定仍长，异步不足以解决 |
| D 占位图 | 不加载目标贴图，其余 UI 相同 | 若尖峰仍存在，不能把全部成本归到贴图读取 |
| E 预加载 | 提前请求并持有 | 点击至图标就绪可能缩短；必须另计启动、内存及预取失败代价 |
| F 渲染对照 | 固定已加载对象，改变首次/再次显示 | 若仍首显卡，检查 PSO/上传；不能自动认定缺 Shader |

Android 使用 Development 构建，按实际可用启动参数启用 trace 并连接同一可信开发网络中的 Trace Server（默认 recorder 1981，使用 -tracehost=开发机地址；实际验证防火墙与通道），或用构建支持的文件记录路径。不得把 PC 编辑器结果作为 Android 结论。iOS 同样须在目标构建、设备和可用通道下验证。记录设备、系统、后端、温度、内部分辨率、进程冷热状态、缓存状态、构建 Commit、通道列表和是否有 Trace 开销；每组至少三次独立样本用于初筛，正式 P95 使用更多重复样本并注明 N。冷进程不等于冷 OS 页缓存/驱动缓存。对照无 trace 的帧时间，避免观测开销主导结果。

记录表（全部待实测）：

| 组别/请求ID | 点击→数据就绪 ms | 点击→可见 ms（需独立证据） | 最大 Game Frame ms | 关键路径及反证 |
| --- | --- | --- | --- | --- |
| A/B/C/D/E/F | 待测 | 待测 | 待测 | 待测 |

## 复盘（5 分钟）

1. 为什么 125ms GT 等待与 90+35ms 的生产者区间不能再加一次？
2. Inclusive 170ms、子 scope 145ms，Exclusive 是多少？它为何不等于 CPU 实际执行？
3. 改成异步后首屏仍需 200ms，为什么仍可能明显改善体验？
4. Trace 中看不到 Android File/GPU 轨道，你能证明 IO/GPU 为零吗？
5. 预加载和无限缓存有什么代价？如何用第134课 GC/渲染生命周期知识设计清理？
6. 首次显示慢，哪个反例能排除单纯 Pak 读取？如何把 PSO 候选变为证据？

今日交付：一份可打开的 trace、A/B/C 对照时间窗、带请求编号的事件与最长帧、两条支持或反驳的证据；没有设备就保留待测。不宣称用户已经掌握。下一课可沿依赖链深入异步加载与取消，实际课号按仓库实时状态。

<details><summary>官方资料（2027-01-01 核实）</summary>

- [Timing Insights 5.8](https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine?application_version=5.8)：帧、轨道、Timers、调用层级。
- [Trace 5.8](https://dev.epicgames.com/documentation/unreal-engine/trace-in-unreal-engine-5?application_version=5.8)、[Trace Quick Start 5.8](https://dev.epicgames.com/documentation/unreal-engine/trace-quick-start-guide-in-unreal-engine?application_version=5.8)、[Insights Reference 5.8](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-reference-in-unreal-engine-5?application_version=5.8)、[Trace Developer Guide 5.8](https://dev.epicgames.com/documentation/unreal-engine/developer-guide-to-tracing-in-unreal-engine?application_version=5.8)：通道、宏与采集。
- [FStreamableManager 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableManager?application_version=5.8)、[FSoftObjectPath 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FSoftObjectPath?application_version=5.8)、[UObject::PostLoad 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UObject/PostLoad?application_version=5.8)、[FIoDispatcher 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FIoDispatcher?application_version=5.8)：源码导航与边界。
- [Mastering Performance Analysis with Unreal Insights | Unreal Fest Bali 2025](https://www.youtube.com/watch?v=HQLYkwoDoT4)（Unreal Engine 官方频道，2025-10-13，Epic Ken Kuwano，CPU/GPU 与资产加载分析）；[Collect, Analyze, and Visualize Your Data with Unreal Insights](https://www.youtube.com/watch?v=Rf6oNkcGmX4)（官方，2020-08-07，Trace 架构历史背景）。均非 5.8 专项源码演示，已核实标题、频道、简介，未完整播放。

FCpuProfilerTrace 独立 API 与 TryLoad 独立页面未打开，使用 5.8 官方 Trace 指南及 FSoftObjectPath 类页核实。完整私有源码、UE 编译、Blueprint、Trace 采集与 Android/iOS 均未实测。图为教学模型，非真实性能数据；SVG 尚未实际渲染验收，Mermaid 尚未实际渲染验收。

</details>
