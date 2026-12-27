# 第141课 · M07：游戏线程已经写入金色，屏幕什么时候才能看见？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M06](140-mid-lifetime-and-animation.md) · [第123课 GPU Resource Lifetime 与 Fence](../rendering/123-gpu-resource-lifetime-fence.md)

UE5.8 · 2026-12-27 · 85 分钟主动学习（构建等待另计）

## 展厅的灯为什么没有立即变金色？（10分钟）

昨天我们让两个展区各自持有一个 MID。今天参观者按下按钮，左区从红色变成金色。C++ setter 返回以后，立刻调用 getter，得到金色。此刻显示器上还是红色，是不是引擎有 bug？

先在纸上回答：若游戏线程在一次 Tick 里连续写入红、蓝、金，屏幕一定会显示三种颜色吗？若渲染线程已处理更新命令，GPU 是否必然已经执行了对应 Draw？如果要求每次改色都等屏幕呈现后才继续游戏，会损失什么？

本课唯一核心：**游戏对象的参数更新、渲染侧可用的数据、GPU 实际执行以及画面呈现，是不同的完成边界。** 不把 setter 返回当作渲染完成回执。

![图1：一次参数修改的不同完成边界，自绘原理图，非实际帧捕获](141-material-update-timeline.svg)

图1 的横坐标是教学中的相对顺序，不代表固定耗时，也不承诺每次写入一定分别对应一帧。蓝色方块是旧状态，金色方块是新状态。GPU 可能仍在处理之前提交的绘制；显示系统也可能尚未展示已经完成的图像。

## 从零设计一个可并行的材质系统（15分钟）

最简单的实现是让渲染线程直接读取 MID 的参数数组。然而游戏线程可能正在增加一个参数，TArray 扩容会移动数据；读方即使只读，也可能拿到失效指针或不一致的状态。让双方每次访问都加锁又可能将大量工作串行化，且锁不能替代 UObject 生命周期管理。

所以将业务对象状态与渲染侧表示分开。类似第107课的 PrimitiveSceneProxy：游戏线程保存材质身份、父级与参数；渲染器通过材质 Render Proxy 访问对应渲染数据，并按所有者契约安排更新。传递值或有明确生命周期的数据，不让渲染命令随意捕获裸 UObject 指针。普通业务使用 MID 的公开接口，在 Game Thread 调用，由引擎负责渲染侧更新；不要自己跨线程修改参数数组。

为什么还需要缓存？假设一个 Tint 参数被屏幕上十万个像素使用。它对于本次材质绑定不是逐像素变化的数据。每个像素不需要查询 FName、遍历父实例、读 UObject。材质编译时建立可供渲染使用的统一表达式布局，渲染侧可缓存求值结果、准备 uniform buffer 以及对应资源绑定。依赖 UV、法线等逐像素数据的计算仍在对应 Shader 阶段进行，不是整张材质图都能搬到 CPU。

这里有两类变化：值变化（Tint 从红到金）与布局变化（材质重编译导致 uniform buffer 布局改变）。前者通常复用兼容的已编译 Shader，后者可能需要重建缓冲和相关渲染状态。Epic 5.8 的 CacheUniformExpressions_GameThread 文档明确说明，布局改变时重建缓冲涉及缓存的 mesh command 引用，须配合 FMaterialUpdateContext；普通 MID 修改不是让业务手工强制重建的理由。

| 对象/数据 | 解决的问题 |
| --- | --- |
| UMaterialInstanceDynamic | 游戏侧可变参数状态及公开接口 |
| FMaterialInstanceRenderProxy / FMaterialRenderProxy | 渲染器使用的材质表示与参数解析入口 |
| FMaterialShaderMap | 已编译程序的组织；不是每次颜色变化的副本 |
| FUniformExpressionCache | 缓存 uniform 求值结果及有关资源；公开结构含 UniformBuffer、UniformBufferVS 和 CachedUniformExpressionShaderMap |
| RHI 与 GPU | 将正确的程序和资源用于绘制；最终还需呈现 |

这张表说明职责而非一一对应的对象个数，缓存会随平台、材质配置和渲染阶段变化。5.8 还公开 FUniformExpressionCacheAsyncUpdateScope，允许延迟的 uniform 缓存更新在特定范围内异步填充缓冲；因此不要把缓存更新固定为某一线程上一条同步函数调用。

## 先算一次，再读源码（10分钟）

假设某教学流水线中，GT 在 0 ms 写入金色，RT 在 4 ms 消费更新，在 8 ms 提交使用新参数的绘制，GPU 在 14 ms 完成这次绘制，显示器在 16.67 ms 的呈现时机显示该图像。若错过这一时机，可能更晚才显示。问：setter 到 RT 消费是4ms，setter 到 GPU 完成是14ms，到假设呈现是16.67ms，它们是同一指标吗？如果游戏线程在0ms、1ms、2ms连续写三次，RT 在4ms才准备一次绘制，三种颜色是否都必须可见？不必；绘制采样的是其实际使用的状态，中间值可能不产生可见帧。

所有时间是手算假设，不是 UE5.8 或手机性能数据。60 Hz 的周期约16.67ms，仅说明刷新间隔，不等于固定输入延迟。线程并行、命令排队、缓存求值、GPU 积压、合成器、刷新策略均可能影响实际延迟；有些配置没有独立 RHI Thread，单线程渲染模式也不同。

~~~mermaid
sequenceDiagram
    participant GT as Game Thread
    participant RT as 渲染侧代理与任务
    participant RHI as RHI 提交路径
    participant GPU as GPU
    participant D as 显示系统
    GT->>GT: SetVectorParameterValue Tint
    GT-->>RT: 传递更新工作
    Note over GT: getter 可读到游戏侧参数
    RT->>RT: 解析参数并更新相关缓存
    RT-->>RHI: 准备使用相应资源的绘制
    RHI-->>GPU: 提交 GPU 工作
    GPU-->>D: 完成图像并进入呈现流程
    Note over D: 实际可见取决于呈现和显示时机
~~~

图2：职责时序示意，非5.8逐函数调用栈。不同更新工作可能合并或延后；并非每次 setter 都产生一次 draw 或 uniform buffer 分配。

## 在 Rider 追踪这次改色（25分钟）

以下路径相对于 Engine/Source/Runtime/。先对照 API 与本地分支，再设断点。公开文档能确认接口与部分路径，不能替代授权私有源码。

| 文件 | 读什么 |
| --- | --- |
| Engine/Public/Materials/MaterialInstanceDynamic.h；Engine/Private/Materials/MaterialInstanceDynamic.cpp | SetVectorParameterValue / ByInfo；入口如何识别参数并转交实例更新逻辑 |
| Engine/Public/Materials/MaterialInstance.h；Engine/Private/Materials/MaterialInstance.cpp | 搜索 SetVectorParameterValueInternal、FMaterialInstanceRenderProxy、参数变更与 RecacheUniformExpressions；前两者具体签名与实现位置须本地核对 |
| Engine/Public/Materials/MaterialRenderProxy.h；Engine/Private/Materials/MaterialRenderProxy.cpp | FUniformExpressionCache、CacheUniformExpressions_GameThread、FUniformExpressionCacheAsyncUpdateScope；搜索缓存失效、延迟求值、缓冲填充及资源绑定 |
| RenderCore/Public/RenderCommandFence.h | BeginFence、IsFenceComplete、ESyncDepth；区分渲染线程进度与 GPU 完成 |

先做一次不同值写入，在 MID setter、内部参数更新和渲染命令实际执行处记录线程、对象身份、参数名和值。然后在代理参数查询、缓存更新/失效及绘制资源绑定处观察实际调用栈。注意 CacheUniformExpressions_GameThread 是已核实的通用入口，不保证每个 MID setter 都必经它；若断点不命中，顺着当前分支查真正路径，不补造调用栈。GetRenderProxy 的 API 页面带有旧注释与渲染资源说明，业务侧不要依赖直接调用它进行同步。

最后找一次实际 draw 使用的 Shader Map 和 uniform buffer；如果能用 RenderDoc 等平台支持的捕获工具，检查该 draw 的资源绑定及常量。捕获会改变时间，不用捕获/断点测正常延迟。Shader Map 相同而参数不同是合理的；参数改变也不等于必然创建新 PSO。缓存重建、渲染命令数、分配次数及性能都要测，不从 setter 次数直接推导。

## 做一个可以反驳自己的实验（20分钟）

独立 MaterialLab 工程，沿用 M06 的 M_Lamp140（Surface、Opaque、Unlit；Tint 的 RGB 接 Emissive）。停止 Timeline，固定曝光、相机、几何体，关掉干扰画面判断的后处理；左方 Cube 的槽0在 BeginPlay 创建并保存唯一 MID，右方用固定红色材质作对照。保持两者可见。红色为线性(1,0,0,1)，教学金色为(0.8,0.5,0.1,1)，不是物理黄铜。

Blueprint：从测试 Actor 的 BeginPlay 创建 MID（组件版 Create Dynamic Material Instance，Element Index=0），保存变量。用 Set Timer by Event 每2秒触发一次自定义事件（Looping），以 FlipFlop 在红/金之间切换；每次执行 Set Vector Parameter Value 后紧接 Get Vector Parameter Value，再 Print String。首先验证 Get Material(0) 与缓存变量对象相同。对照轮次可在单次事件中串接红→蓝→金三个 setter，只打印最终 getter；另外在隔开的三个计时事件中写入相同顺序。测试完清除 Timer。PIE 中不要让旧 Timeline 同时写值。

~~~mermaid
flowchart TD
    A["BeginPlay: 创建并保存 MID"] --> B["每2秒触发事件"]
    B --> C{"槽0仍绑定 MID？"}
    C -->|否| D["记录绑定错误，停止写入"]
    C -->|是| E["设置 Tint 红/金"]
    E --> F["立即读取 getter，记录 CPU 值"]
    F --> G["独立观察渲染线程与可见帧"]
~~~

图3：Blueprint 执行逻辑，不是编辑器截图。定时器不承诺精确的2秒墙钟时间。

<details>
<summary>最小 C++ 探针：放进自建 Actor 的 .cpp（未编译）</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

static void WriteTint141(UStaticMeshComponent* Mesh,
                         UMaterialInstanceDynamic* MID,
                         const FLinearColor& Tint)
{
    check(IsInGameThread());
    if (!IsValid(Mesh) || !IsValid(MID) ||
        Mesh->GetNumMaterials() < 1 ||
        Mesh->GetMaterial(0) != MID) return;

    static const FName Key(TEXT("Tint"));
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(MaterialLab141_SetTint);
        MID->SetVectorParameterValue(Key, Tint);
    }
    const FLinearColor Actual = MID->K2_GetVectorParameterValue(Key);
    UE_LOG(LogTemp, Display, TEXT("M141 MID=%s requested=%s GTRead=%s"),
        *MID->GetName(), *Tint.ToString(), *Actual.ToString());
}
~~~

使用 M06 已有的 UPROPERTY MID 持有方式；测试按钮/定时器调用函数，预期同一次调用中 getter 返回刚写入的值。此函数只测游戏侧状态与 setter CPU scope，不是 GPU 读回；也不是不存在参数的可靠校验方法。先确认 Tint 确实连接到有效材质输出。正式性能采样减少日志。

若有 C++ 源码环境，可另做一次非阻塞观察：在 Actor 中持有 FRenderCommandFence（需 RenderCore 模块依赖及 RenderCommandFence.h），调用 setter 后 BeginFence(FRenderCommandFence::ESyncDepth::RenderThread)，后续 Tick 中用 IsFenceComplete 轮询并仅记录一次完成时刻。禁止每帧重置未完成的 fence；不要在渲染线程轮询或忙等，不要捕获已销毁 Actor。这个 fence 仅证明对应深度的前序工作达到其同步点，不能证明 deferred uniform 更新已被某个 draw 使用，也不能证明屏幕已显示金色。不要在业务改色时调用 FlushRenderingCommands 或 GPU 全局等待。

</details>

| 轮次 | 唯一主动修改 | 预期证据 / 可证伪结果 |
| --- | --- | --- |
| A | 2秒切换一次 | getter 与请求匹配，左区随后变化，右区不变；若槽位不同，先修绑定 |
| B | 同一次事件三次写入 | 最终 getter 为金；不要求红蓝各呈现一帧，记录实际可见结果 |
| C | 三次写入分别间隔2秒 | 场景稳定时应能分别看到三种颜色；若中间色始终缺失，查其他写入、输出、可见性与帧捕获 |
| D | 只修改同一值 | 记录调用次数和实际内部更新次数；若实现仍提交更新，不宣称必然去重 |
| E | 改为另一个固定材质但仍持有原 MID | 原 MID 可继续读写（故意绕过探针绑定检查），屏幕不再使用它 |
| F | 一次 RenderThread fence 观察 | 记录同步点与 CPU 时间，不以完成标记代替 GPU 或显示证据 |

验收记录模板：轮次、客户端构建、RHI、MID 与槽身份、请求序号、GT setter 时间和 getter、RT 栈与事件、GPU 捕获 draw、可见画面证据、未观测项目。没有时间戳就写未测。记录 A/B/C 的截图或录屏只用于外观验证；要测真实按键到显示延迟，需要能关联输入与显示的测量方法（例如带共同时间基准的高速摄影），普通屏幕录制并非光子时间测量。

## 移动端与 UI：不要用同步等待解决所有问题（5分钟）

回顾第9、123、134课的线程/资源生命周期。FRenderCommandFence 在5.8有 RenderThread、RHIThread 和 Swapchain 深度；按实际深度理解同步含义。RHI 提交/翻译完成不是某 draw 的 GPU 执行完成，Swapchain 同步也不自动证明指定材质值已显示。真正需要 GPU 任务完成证据时按任务与队列的 GPU fence 契约处理，不为改色随意插入等待。

Android Development 包固定设备、后端、分辨率、帧率目标及热状态，分别测单次改色、每帧更新及按变化触发更新。用 Unreal Insights 的可用 CPU/GPU 轨迹查看 Game Thread、Render Thread、RHI 工作和帧边界，记录实际 setter 数、CPU scope 和帧时间分布；GPU 计时依设备/后端支持。若手机颜色不对先核对槽、参数、材质输出、Cook 与平台 Shader，若颜色对但有卡顿才分辨 CPU/RT/GPU 成本。UMG Image 使用其实际 Brush 的 MID；Slate 绘制与网格绘制路径不同，不能直接套用 SceneProxy 调用栈，M11 再验证。

## 复盘（5分钟）

1. getter 已经读到金色，能证明哪一层？不能证明哪一层？
2. 为什么渲染线程不能直接访问游戏线程正在改动的参数 TArray？
3. 何谓 uniform expression cache？它与 Shader Map 有什么差别？
4. 同一次 Tick 写三种颜色，为何不保证出现三帧？
5. 为什么在每个 setter 后强制 FlushRenderingCommands 是错误的常规优化？

[下一课 M08](142-static-switch.md)：普通参数变化为何通常不重新编译，而 Static Switch 可能产生不同的 Shader 变体？

<details>
<summary>官方文档、API、视频及验证边界（2026-12-27）</summary>

- [UE5.8 Threaded Rendering](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine?application_version=5.8)：线程所有权、异步命令与资源退役；部分代码是历史示例，不当作5.8当前宏或调用栈。
- [UE5.8 UMaterialInstanceDynamic](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic?application_version=5.8)：setter 和 getter 类接口；[SetVectorParameterValueByInfo](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic/SetVectorParameterValueByInfo)：文件与层参数入口。
- [UE5.8 FUniformExpressionCache](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FUniformExpressionCache?application_version=5.8)、[CacheUniformExpressions_GameThread](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterialRenderProxy/CacheUniformExpressions_GameThre-?application_version=5.8)、[UMaterialInstance::RecacheUniformExpressions](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstance/RecacheUniformExpressions)、[FUniformExpressionCacheAsyncUpdateScope](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FUniformExpressionCacheAsyncUpda-)：uniform 缓存及更新边界。
- [UE5.8 FRenderCommandFence](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderCommandFence?application_version=5.8)、[ESyncDepth](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderCommandFence/ESyncDepth)：同步深度。
- [New GPU Profiler and RHI Submission Pipeline | Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=vnbARZHccpQ)，Unreal Engine 官方频道，2025-12-02，讲 UE5.6 的渲染线程与提交架构以及 GPU profiler。最接近本课线程边界的官方视频，非5.8 MID 私有源码专项；核实标题、频道与简介，未完整观看。
- 5.8 普通 SetVectorParameterValue 的独立 API 搜索未取得对应版本页面，以5.8类 API 和 ByInfo 页面为依据；Timing Insights 检索返回5.9页面，不以其细节作为5.8核实依据。

图为自绘；时序与时间数字均为推导/假设；未获得完整授权引擎源码，私有调用链、C++、Blueprint、Insights、GPU 捕获及 Android/iOS 均未实测。用户掌握未确认。

</details>
