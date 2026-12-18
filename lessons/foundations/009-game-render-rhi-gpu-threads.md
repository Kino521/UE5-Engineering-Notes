# 第 9 课 · Game Thread、Render Thread、RHI Thread、GPU 到底谁在干什么？

UE5 基础架构 · 渲染入门 · 历史讲义重整理版  
原课日期：2026-08-16（北京时间 08:13，历史记录定位）｜补录日期：2026-12-15（北京时间）  
适用版本：UE 5.8｜建议学习时间：80 分钟

> 归档说明：历史对话检索确认了原课标题、日期、四个执行阶段的分工、流水线与 `stat unit`、跨线程对象访问风险、场景代理、Cube 数量/复杂材质/分辨率对照实验，以及第 10 课调试工具主题。完整历史原文及原始资料链接未能取回。本文按原课主线重整理，并重新核对对应 UE 5.8 的官方文档/API；不是逐字恢复原稿。图、数据和复现实验均为教学设计，未在本地引擎编译、运行或测量，也未逐行核实受限引擎源码。设计动机是根据公开架构资料作出的工程解释，不是未经证实的 Epic 内部历史叙述。

[上一课：Vertex Shader、Pixel Shader、Draw Call 与 PSO](008-vertex-pixel-shader-draw-call-pso.md)

## 一、先问一个问题：为什么画一帧不能由一个线程做完？（8 分钟）

上一课我们已经知道，绘制一个 Cube 并不是简单地把三角形交给 GPU：CPU 需要组织绘制命令，Shader 负责计算，PSO 描述管线状态。

但还有一个更重要的问题：这些事情是谁在做？如果玩家此时按下 W，渲染器正在计算阴影，GPU 正在执行上一帧的绘制，游戏逻辑会不会全部停下来等 GPU？

先设想一种最简单的单线程引擎：

1. 更新玩家输入、角色、AI、动画和世界状态。
2. 根据世界状态决定画什么，准备渲染命令。
3. 向图形 API 提交工作。
4. 等 GPU 完成，再开始下一帧。

这种强制串行的做法很好理解：没有跨线程数据交接，调试也比较直观。但是 CPU 和 GPU 都会有机会闲着；游戏逻辑不能与渲染准备重叠，一次昂贵的绘制还可能把其他工作全部堵住。

对于大型游戏引擎，这样的吞吐量损失很难接受。即使使用一个 CPU 主线程也可以异步驱动 GPU，但当场景复杂、需要大量渲染准备时，CPU 上的逻辑和渲染准备仍可能互相阻塞。UE 通过分离职责和异步交接，让这些工作有机会并行。

**今天的核心概念：渲染流水线是跨执行阶段的数据交接过程。分工的价值是提高并行吞吐；代价是必须管理数据快照、资源生命周期和同步。**

注意：Game Thread、Render Thread、RHI Thread 是常用的 CPU 职责/执行阶段描述；GPU 是另一类计算设备，不是第四个 CPU 线程。UE 的任务系统还会让部分工作在其他线程执行，不要把四个名字理解成整个引擎只有四条线程。

![图 1：GameThread、RenderThread、RHI 与 GPU 处理不同帧的流水线示意](../../assets/advanced/009-thread-frame-pipeline.svg)

*图 1 · 各阶段在同一时间可能处理不同帧。这里用并排的帧编号展示吞吐的原理，不代表 UE5 各线程固定落后多少帧；这是自绘教学示意图，非 UE 编辑器截图。*

**离线交互实验：**[调整 Game / Render / RHI / GPU 耗时，观察理想流水线吞吐与帧排队](../../demos/advanced/009-thread-frame-pipeline-lab.html)。可尝试“Gameplay 计算慢”“Render Thread 繁忙”“同步等待”三个情景。


## 二、四个阶段分别负责什么？（12 分钟）

| 阶段 | 主要职责 | 常见的数据/工作 | 不应该误解成 |
| --- | --- | --- | --- |
| Game Thread（GT） | 推进游戏世界、组织逻辑侧状态 | Actor 生命周期、常规游戏逻辑、许多组件状态更新与任务调度 | 所有 AI、物理和动画运算永远只在 GT |
| Render Thread（RT） | 根据渲染侧状态准备场景和绘制工作 | 场景代理、视图、渲染 Pass、绘制命令的准备与调度 | 亲自逐像素运行 Shader |
| RHI Thread / RHI 提交阶段 | 将 RHI 命令和后端工作交接给具体图形 API | 命令翻译、资源状态、命令提交；实际路径依后端配置而变 | 每台设备都一定存在同名独立物理线程 |
| GPU | 执行已提交的图形或计算工作 | 顶点处理、光栅化、像素着色、Compute、显存访问 | CPU 的一个普通工作线程 |

理解这张表时，要区分 **逻辑状态、渲染表示、命令以及执行结果**。

以角色移动为例：

- GT 负责处理角色的位置变化。它关心这一次移动能否发生、Actor 的 Transform 是什么。
- RT 需要知道渲染场景里相应对象的变换，但不需要随时访问角色的所有游戏规则和 Blueprint 属性。
- RHI 提交侧不需要知道这个对象是角色还是 Cube；它需要处理资源、状态和绘制命令。
- GPU 不知道 UObject 的业务含义，它只执行相应程序并访问命令引用的 GPU 资源。

这不是叫同一个对象在四个地方各自修改一次，而是逐步把上一层的业务语义转换为下一层需要的数据。由此形成系统边界。

```mermaid
flowchart TD
    GT["Game Thread：游戏世界 / Actor / Component"]
    H["跨线程交接：渲染数据更新 / 命令 / 生命周期约束"]
    RT["Render Thread：渲染场景、SceneProxy、Pass 和命令准备"]
    RHI["RHI 命令及后端：翻译、调度、提交"]
    GPU["GPU：执行图形 / 计算工作"]
    OUT["渲染目标与呈现"]
    GT --> H --> RT --> RHI --> GPU --> OUT
    GPU -. "完成信号 / 资源复用条件" .-> RHI
    RT -. "需要时进行同步" .-> GT
```

这是职责与数据依赖示意图，不是 UE 5.8 的完整函数调用栈。具体命令流可能通过并行任务、RDG、命令列表和平台专用路径完成。

### 为什么需要 RHI 这一层？

假如所有游戏项目都只有一种 GPU、一种图形 API，渲染器或许可以直接组织平台 API 命令。但 UE 支持多个图形后端，平台间的资源类型、状态和命令提交方式并不完全一样。

RHI 让渲染器尽量专注于共通的图形意图，再由后端处理平台差异。这个选择也带来抽象开销、后端特性适配成本和更多的同步边界。RHI 也不是 Vulkan 的同义词：Vulkan 是可以承载这套抽象的图形 API 之一。进阶 [第 122 课：RHI 与 Vulkan](../rendering/122-rhi-vulkan.md) 将继续拆解这条链路。

在 Android 上尤其要记住：采用 Vulkan 并不自动意味着设备会启用固定数量的 CPU 渲染线程，也不保证比其他后端更快。应以目标设备的运行配置和性能记录为准。

## 三、流水线：同一时刻为什么可以处理不同帧？（12 分钟）

假设 GT 已经准备好了某帧所需的数据，它不必等所有像素完成才能继续下一轮游戏更新。RT 可以处理已经交接的渲染工作，GPU 可以执行更早提交的工作。

```mermaid
flowchart LR
    subgraph T1["时刻 A"]
        A["GT：N"]
        B["RT：N-1"]
        C["RHI：更早的命令"]
        D["GPU：更早的工作"]
    end
    subgraph T2["时刻 B"]
        E["GT：N+1"]
        F["RT：N"]
        G["RHI：N-1 的部分命令"]
        H["GPU：此前提交的工作"]
    end
    A --> F
    B --> G
    C --> H
```

这只是说明可能存在重叠，并不代表实际固定落后几帧。线程之间会限流、等待和动态调度；CPU 命令提交与 GPU 执行也可能彼此重叠。

用一组自拟数字说明吞吐量：GT 需要 5 ms、RT 8 ms、RHI 3 ms、GPU 12 ms。如果完全串行，四段工作时间的简单和是 28 ms；若它们理想地独立重叠，稳态流水线的出帧间隔理论上接近最慢阶段的 12 ms。这是上限模型，不是实测 FPS 公式。实际结果还取决于依赖、共享 CPU 核心、同步、驱动、帧率限制和呈现。

**吞吐量与延迟不是同一个指标。** 即使出帧频率变高，一帧从输入到画面呈现也可能因排队变得更久。无限向 GPU 提交工作并不可取；引擎需要约束在途工作量。

很多新人第一次发现 GPU 不满载就认为浪费了显卡性能。实际上，如果 GT 卡在游戏逻辑或同步等待，后面的阶段可能缺少工作；GPU 闲着是结果，不一定是原因。

### 工程取舍：为什么不把所有事情都扔给线程池？

并行不是免费优化。有依赖的工作必须保证顺序，线程之间交换状态会增加复制、排队和同步开销。任务切得太碎也会产生调度成本。引擎选择有明确输入、输出和所有权的工作并行化，而不是让所有线程随意读写任意游戏对象。

![图 2：GameThread 的 Actor 与 RenderThread 的 SceneProxy 数据所有权](../../assets/advanced/009-sceneproxy-ownership.svg)

*图 2 · UObject 的状态更新与渲染侧使用通过受控交接联系；RT 随意访问 GT 的 Actor 会带来数据竞态和生命周期风险。自绘教学示意图。*


## 四、SceneProxy：为什么 RT 不应直接读取 Actor？（12 分钟）

想象 GT 正在销毁一个 Actor，RT 刚好需要它来决定画什么。如果 RT 直接通过裸指针读取该 Actor 的字段，有可能读到已经改变甚至失效的数据；如果每读一个字段都向 GT 请求锁，渲染器又会被游戏逻辑牵制。

第 1 课讲过 Actor 与 Component 的职责，第 5–6 课讲过对象及资源引用。这里继续问：渲染器需要的状态与 UObject 的生命周期必须一致吗？

UE 采用渲染侧表示来降低这类耦合。对许多可渲染的 Primitive Component 来说，`FPrimitiveSceneProxy` 是理解这个设计的入口。组件与代理不是一对可以随意互访问的同线程对象。引擎通过约定的创建、更新和销毁流程，将渲染需要的数据交给渲染侧。

```mermaid
flowchart TD
    A["GT：组件状态 / UObject"]
    B["安全交接：复制必要状态或按协议传递资源引用"]
    C["RT：FPrimitiveSceneProxy 等渲染侧状态"]
    D["更新场景 / 生成绘制工作"]
    E["GPU 引用的资源 / 在途命令"]
    A --> B --> C --> D --> E
    A -. "组件销毁须按生命周期协议交接" .-> C
    E -. "等待相应完成条件后才能安全回收" .-> E
```

不要理解成每帧必须完整复制整个 UObject，也不要以为把一个裸指针放进命令队列就完成了线程安全的数据交接。不同数据有不同更新路径；资源引用和回收也有专门的协议。

例如 Epic 的 Threaded Rendering 文档用场景代理访问游戏侧对象的风险来说明竞态：RT 读取与 GT 修改/GC 可能重叠。本文沿用该问题而不复制文档源码。文档保留的历史示例不代表该代码仍原样存在于 UE 5.8。

### C++ 验证片段：只把需要的值交给渲染工作

以下为原创教学片段，未编译、未运行。可加入一个空白 C++ 项目的模块，用自己的 Actor 在 BeginPlay 内调用一次。模块 Build.cs 按实际引用增加 RenderCore 和 RHI 依赖；不要在 Tick 中高频打印。

```cpp
#include "CoreMinimal.h"
#include "RenderingThread.h"
#include "RHICommandList.h"

// 由 GT 调用；示例不创建 GPU 资源，也不捕获 Actor。
void QueueRenderThreadLesson(int32 GameValue)
{
    check(IsInGameThread());
    const int32 Snapshot = GameValue;
    ENQUEUE_RENDER_COMMAND(Lesson09Snapshot)(
        [Snapshot](FRHICommandListImmediate&)
        {
            UE_LOG(LogTemp, Log, TEXT("Render snapshot: %d"), Snapshot);
        });
}
```

传入值 42 后，若命令正常执行，预期日志中的值仍是 42，即使调用方后来改变自己的变量。根据线程/命令录制配置，执行位置和时机可能不同，不承诺在下一帧或某条固定物理线程打印。这个例子验证的是值复制与交接的理念，并不是完整 GPU 绘制实验。

不要将捕获方式换为 `[this]` 后任意访问 Actor；也不能在命令入队后立即释放它仍依赖的外部内存。对于真正的 GPU 资源，RT 已消费命令也不等价于 GPU 已使用完毕。渲染命令 Fence 的同步深度和 GPU 完成信号需要区分，详见 [第 123 课：GPU Resource Lifetime 与 Fence](../rendering/123-gpu-resource-lifetime-fence.md)。

## 五、源码研读：只找这几个入口（10 分钟）

今天不要求读完整 Renderer。先从名称、所有权和调用边界入手。路径相对于引擎根目录；下表的头文件与类名由公开 UE 5.8 API 页面确认，具体实现与调用者请在自己的对应版本源码中验证。

| 阅读入口 | 路径 | 阅读目标 |
| --- | --- | --- |
| `FPrimitiveSceneProxy` | `Engine/Source/Runtime/Engine/Public/PrimitiveSceneProxy.h` | 渲染器如何使用 Primitive 的渲染表示；哪些数据属于渲染侧 |
| `ENQUEUE_RENDER_COMMAND`、`FRenderCommandList` | `Engine/Source/Runtime/RenderCore/Public/RenderingThread.h` | 找调用者、记录作用域、关闭与提交，理解工作怎样被交接 |
| `FRenderResource` | `Engine/Source/Runtime/RenderCore/Public/RenderResource.h` | 理解 `InitResource` / `ReleaseResource` 与 `InitRHI` / `ReleaseRHI` 的职责区别 |
| `FRenderCommandFence` | `Engine/Source/Runtime/RenderCore/Public/RenderCommandFence.h` | 读 `BeginFence`、`IsFenceComplete`、`Wait`，注意同步深度与 GPU 完成不是无条件等价 |

建议在 IDE 中搜索 `CreateSceneProxy` 的调用者（以你本地版本为准），然后沿一个组件的场景代理创建及更新路径追踪到渲染命令入口。记录每一步：调用者属于什么线程/任务？传递的是值、借用引用还是持有资源的对象？什么时候可以销毁？

公开 API 核对只能证明类、声明和相关文档存在，不能证明当前项目启用了所有并行分支，也不能替代对应源码版本的断点验证。特别是 UE 5.8 的渲染命令记录/提交设施更丰富，不要把早期的单一队列模型当作所有实现的严格描述。

在源码中只要找到一次真实的 GT 到渲染侧交接，以及相应的释放路径，本节源码任务就达标。

## 六、Blueprint/编辑器实践：用 stat unit 找出瓶颈（16 分钟）

### 1. 建立可复现的测试环境

使用空白地图、固定相机、固定光照，放一个带普通材质的 Cube。建议以 Development 独立运行或开发包观察，避免编辑器 UI、其它视口和首次 Shader 编译干扰；如果只能用 PIE，则所有组都采用同样的运行方式。

打开控制台运行：

```text
stat unit
stat unitgraph
stat scenerendering
stat RHI
```

若某个统计在目标平台/构建中没有启用或不可用，记录这一点，不把空值当作零耗时。先看 `stat unit`：

| 指标 | 含义与注意点 |
| --- | --- |
| Frame | 帧间隔的统计，受帧率限制、呈现等待及同步等影响 |
| Game | 游戏线程耗时，不代表所有 CPU 工作 |
| Draw | 渲染线程耗时的统计项，不是 Draw Call 的数量 |
| RHIT | RHI 线程耗时统计，是否可见/有意义取决于后端与运行配置 |
| GPU | GPU 帧时间，来自 GPU 计时机制，不能直接指认具体昂贵 Pass |

CPU 和 GPU 执行在不同时间线上，不要把上述数字简单加总，也不要仅凭单帧最大值就认定根因。线程时间可能包含等待。

### 2. 做三组单变量实验（沿用历史第 9 课的主题）

| 组别 | 操作 | 预期观察（需要实测确认） |
| --- | --- | --- |
| A：物体数量 | 同一简单材质，逐步复制到 100/500 个独立 Cube；保持可见、相机和分辨率不变 | 场景处理与提交开销可能增加，观察 Game、Draw、RHIT、GPU 及绘制统计；自动合批、实例化和剔除会改变结果 |
| B：材质复杂度 | 固定物体数、分辨率，替换成具有更多可见像素计算的实验材质 | GPU 时间可能增加；先等 Shader 编译完成，避免把编译卡顿当作稳定 GPU 开销 |
| C：分辨率 | 固定场景和材质，比较实际渲染分辨率较高/较低两组 | 像素相关 GPU 工作可能随分辨率下降而变少；几何、固定开销等未必改善 |

每组先预热，再连续记录一段稳定区间（建议约 10 秒）；保持 VSync、帧率限制、动态分辨率、画质等条件一致，必要时关闭会自动改变分辨率的设置。对于 C 组，用相同视场和可比较的渲染比例；实际输出像素与内部渲染像素不一定相同。

如有余力，用一个 Blueprint Actor 添加可控的 Event Tick 计算（少量运算，不打印日志），复制若干实例，观察 Game 指标；然后禁用这组 Tick 对照。核心是学会验证 CPU 逻辑负担，而非刻意制造死循环。

填写自己的数据，不要照抄其它电脑的数字：

| 条件 | Frame ms | Game ms | Draw ms | RHIT ms | GPU ms | 绘制统计/备注 |
| --- | --- | --- | --- | --- | --- | --- |
| 基准 | 待测 | 待测 | 待测 | 待测 | 待测 | 待测 |
| A：数量变化 | 待测 | 待测 | 待测 | 待测 | 待测 | 待测 |
| B：材质变化 | 待测 | 待测 | 待测 | 待测 | 待测 | 待测 |
| C：分辨率变化 | 待测 | 待测 | 待测 | 待测 | 待测 | 待测 |

验收：能解释至少一组变化，能分辨测量结果与假设是否吻合；如果结果不符合预期，也应记录实际现象并提出下一次实验，而不是修改数字。

## 七、真实工程排查方法：帧率低到底先改哪里？（6 分钟）

公开案例入口是 Epic 的 [Profiling with Purpose: Performance Lessons from a Real Unreal Project](https://dev.epicgames.com/community/learning/tutorials/qEzo/unreal-engine-profiling-with-purpose-performance-lessons-from-a-real-unreal-project)（Unreal Fest Stockholm 2025，Epic 工作人员 Ari Arnbjörnsson 发布，课程标注 UE 5.6/5.7）。该资料以实际 Unreal 项目的性能调查为主题。由于本次无法读取完整视频内容，不转述其具体项目数值；以下三个场景为自拟的典型工程复现实验，不冒充该演讲的实测。

| 假想统计（ms） | 初步判断 | 下一步 |
| --- | --- | --- |
| Game 22 / Draw 7 / GPU 9 | 优先检查 GT 工作或等待 | Insights CPU 时间线；找 Tick、Blueprint、任务等待、同步加载等 |
| Game 6 / Draw 19 / GPU 8 | 优先检查渲染准备或同步 | 比较可见对象、Mesh Pass、绘制命令及 Render/RHI 时间线 |
| Game 7 / Draw 8 / GPU 26 | 优先检查 GPU | 降低分辨率对照，进一步定位 GPU Pass、带宽、阴影或材质等 |

这些数值故意简化，不能据此精确推导帧率。RHI/提交侧也可能是瓶颈或回压传导的环节。现代 GPU 有多个执行队列和重叠工作，GPU 计时的解读需要结合当前 profiler 版本。

一次正确的 Android 排错应先对照同一设备和后端，控制温度、功耗模式及场景；如果首现卡顿与持续慢帧不同，应分别检查 PSO/资源加载和稳态性能。不要见到 GPU 指标高就盲目改 AI，也不要见到 GT 指标高就直接删 Tick。

用 `stat unit` 做初筛后，在编辑器的 Trace/Insights 状态栏开始采集，根据可用渠道记录 CPU/GPU 数据，再用 Unreal Insights 看慢帧周围的工作和等待关系。先确定是谁阻塞谁，再决定优化哪个系统。

## 八、复盘与进入下一课（4 分钟）

1. GPU 是 CPU 线程吗？为什么使用 RHI 不保证独立 RHI Thread 存在？
2. 一个 Actor 移动时，GT 和 RT 各自需要知道什么？
3. 为什么不能让 RT 直接读取 GT 随时修改或销毁的 UObject？
4. 为什么不能把 Game、Draw、RHIT、GPU 的时间简单相加计算 FPS？
5. 某场景 Draw 耗时很长，但 GPU 不忙，该优先做哪两项验证？如果 Draw 正在等待其他阶段怎么办？
6. 投递渲染命令、RT 消费命令、GPU 执行完毕是同一件事吗？
7. 减少物体数量与降低分辨率，分别更适合确认哪些瓶颈？为什么两者不是严格的一一映射？

**本课验收标准：** 不看讲义能画出 GT → 渲染数据交接 → RT → RHI/后端 → GPU 的职责图；能完成一组对照实验，并用证据说明下一步应该采集哪种时间线。

**历史下一课（第 10 课）：[调试工具怎么选——Log、断点、check、ensure、Console、Unreal Insights](010-debugging-tools.md)。** 历史检索确认原第 10 课日期为 2026-08-17（北京时间）。今天先学会定位性能发生在哪个阶段，下一课再系统学习如何获取证据。该基础课的补录不改变正在开展的第 125–134 课 Pak 专项。

## 九、官方学习材料与核实状态

以下文档/API 是本次补录重新选取，不冒充历史原课资料。核对日期为 2026-12-15。文档和 API 链接使用 5.8 版本参数，页面标题/主要内容已读取；涉及历史设计描述时按其架构思想解释，不视为最新实现的逐行证据。

- Epic Developer Community：[Threaded Rendering（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine?application_version=5.8) —— 重点看跨线程数据访问、同步、资源释放的设计动机。
- Epic Developer Community：[Parallel Rendering Overview（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/parallel-rendering-overview-for-unreal-engine?application_version=5.8) —— 重点看渲染前端、RHI 翻译/提交、任务并行和平台差异；其中包含历史架构描述。
- Epic Developer Community：[Stat Commands（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/stat-commands-in-unreal-engine?application_version=5.8) —— 对照 Unit 的 Frame、Game、Draw、GPU、RHIT。
- Epic Developer Community：[Unreal Insights（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-in-unreal-engine?application_version=5.8) —— 查看 Trace 采集和时间线分析入口。
- Epic C++ API：[FPrimitiveSceneProxy（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimitiveSceneProxy?application_version=5.8) —— 渲染侧对象表示与声明位置。
- Epic C++ API：[FRenderCommandList（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderCommandList?application_version=5.8) —— 查看与 ENQUEUE_RENDER_COMMAND、录制作用域、Close/Submit 的关系。
- Epic C++ API：[FRenderResource（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderResource?application_version=5.8) —— 渲染资源初始化与释放的接口。
- Epic C++ API：[FRenderCommandFence（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FRenderCommandFence?application_version=5.8) —— 观察同步接口，尤其注意同步深度。

### 官方视频

**[New GPU Profiler and RHI Submission Pipeline | Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=vnbARZHccpQ)**

- 发布者：Unreal Engine 官方 YouTube；公开元数据发布于 2025-12-02。
- 相关 [EDC 官方学习页](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline)：Epic 工作人员 Luke Thatcher 发布，标注 UE 5.6/5.7，主题为新版 GPU Profiler 与 RHI 提交流水线。
- 与本课对应：从 CPU 渲染准备走向 RHI 提交和 GPU 性能计时。建议先完成本课，再观看；视频版本早于 5.8，UI/实现以自己的版本为准。
- 已核对搜索元数据、官方发布者和 EDC 页面标题；本次 YouTube 页面无法直接读取/播放，EDC 动态页面未取得完整内容，故不能提供已看完整视频或逐段核实的结论，也未找到可完整核实的 5.8 专属同主题视频。

补充案例视频：[Profiling with Purpose: Performance Lessons from a Real Unreal Project | Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=C-AjCqjKRSs)（Unreal Engine 官方，2025-12-10 发布；EDC 同主题页面标注 UE 5.6/5.7）。公开元数据及主题已核对，完整视频内容未核实；用于后续学习实际工程 profiling 方法，不引用未经验证的数字。

---

今天的结论：引擎拆分 Game、Render、RHI 与 GPU 的职责，是为了让不同性质的工作可以并行，同时隔离数据和平台细节。把数据交接、同步与资源所有权想清楚，才能判断慢帧真正卡在哪里。

---

## UE_DAY 配套图文与交互实验（2026-12-17）

本课在保留原有历史课程、Blueprint/编辑器对照、关键源码、性能排查与复盘的基础上，补充两张中文自绘 SVG 和一个离线 HTML 操作实验。建议在阅读[Threaded Rendering（UE 5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/threaded-rendering-in-unreal-engine?application_version=5.8)、[Stat Commands](https://dev.epicgames.com/documentation/en-us/unreal-engine/stat-commands-in-unreal-engine?application_version=5.8) 时，先操作模拟器，再用开发机上的 Unreal Insights / `stat unit` 寻找实际工作区间。

这里的“理想重叠稳态出帧间隔”是纯教学模型，默认阶段独立、可完全重叠、无 VSync 和资源等待；不能用它替代 UE5 真实帧率和输入到显示延迟。Game/Draw/RHIT 高值也可能包含等待。历史原课所引用的 Epic 视频为 [New GPU Profiler and RHI Submission Pipeline · Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=vnbARZHccpQ)，公开资料对应 UE 5.6/5.7，不等于本次已经实测 UE 5.8 的线程调度。本次完成的是 GitHub 内容及路径核验，未运行 UE5.8 Editor / Android 真机测试，不能据此标记学习已掌握。

[上一课](008-vertex-pixel-shader-draw-call-pso.md) · [下一课](010-debugging-tools.md) · [进阶课程目录](../README.md) · [归档进度](../../../ADVANCED_PROGRESS.md)
