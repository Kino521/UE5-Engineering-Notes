# 第 24 课 · 从 Task Graph 到 UE::Tasks，谁来等任务完成？

[目录](../README.md) · [上一课](023-thread-pool.md) · [离线实验](../../demos/advanced/024-taskgraph-and-tasks.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

代码审查里有条建议，“把背包的 Task Graph 全换成 UE::Tasks，多用一组工作线程”。如果两套接口共用调度器和工作线程，这次改造还值不值得做？

先别动代码。拿一个短问题试试。后台第 6 ms 算出结果，游戏线程从第 0 ms 一直忙到第 12 ms。产品说“统计完成时关闭转圈提示”。你会在第几毫秒关掉它？

![计算结束不等于界面更新完成](../../assets/advanced/024-taskgraph-and-tasks.svg)

## 一、先给“完成”取三个名字 · 10 分钟

图里假设后台一算完就投递回调，投递成本忽略。游戏线程空闲后立即执行，更新文字需要 1 ms。第 6 ms 数据已就绪，第 12 ms 回调开始，第 13 ms 界面状态更新完成。渲染和屏幕显示还在更后面。

如果在第 6 ms 就向后续流程发“用户已看到结果”，自动化截图可能仍截到转圈提示。决定先后关系之前，先约定每个信号承诺了什么。

## 二、从一个串行错误推到依赖图 · 10 分钟

上节课最后有两个工人在等子任务。把每个父任务拆开。前半段提交子任务之后就退出，后半段只在子任务完成后才有资格运行。等待关系现在存储在任务之间，无需专门占一条线程盯着一个布尔值。

~~~mermaid
flowchart TD
    A["筛选出可见条目"] --> B["统计数量"]
    A --> C["求最高评分"]
    B --> D["组成摘要"]
    C --> D
    D --> E["游戏线程应用摘要"]
~~~

B 与 C 之间没有数据依赖，不需要为了看起来整齐而串起来。D 能否直接更新 UMG？要先知道它的执行线程。依赖决定最早何时允许运行，线程约束决定在哪儿运行。

## 三、把同一条边写两遍 · 20 分钟

在游戏线程启动下面两个独立函数。第一个例子从传统 Task Graph 的完成事件开始，目标是观察前置顺序和命名线程。示例用日志代表计算和显示，不传共享可变数据。

~~~cpp
#include "CoreMinimal.h"
#include "Async/TaskGraphInterfaces.h"

static void RunGraphLab()
{
    FGraphEventRef Ready = FFunctionGraphTask::CreateAndDispatchWhenReady(
        [] { UE_LOG(LogTemp, Display, TEXT("A: compute")); },
        TStatId(), nullptr, ENamedThreads::AnyThread);
    FGraphEventArray BeforeApply;
    BeforeApply.Add(Ready);
    FFunctionGraphTask::CreateAndDispatchWhenReady(
        [] {
            check(IsInGameThread());
            UE_LOG(LogTemp, Display, TEXT("B: apply"));
        }, TStatId(), &BeforeApply, ENamedThreads::GameThread);
}
~~~

第二版希望让上游直接返回数量。用类型化任务承载结果，由后继任务取出，再投递到游戏线程。这里有意多保留一次投递，以便观察边界。

~~~cpp
#include "Tasks/Task.h"
#include "Async/Async.h"

static void RunTypedLab()
{
    using namespace UE::Tasks;
    auto Ready = Launch(UE_SOURCE_LOCATION, [] { return 42; });
    Launch(UE_SOURCE_LOCATION, [Ready]() mutable
    {
        const int32 Value = Ready.GetResult();
        AsyncTask(ENamedThreads::GameThread, [Value]
        {
            check(IsInGameThread());
            UE_LOG(LogTemp, Display, TEXT("B: apply %d"), Value);
        });
    }, Ready);
}
~~~

第一版中第二次 CreateAndDispatchWhenReady 返回的事件对应应用任务。第二版中第二次 Launch 的句柄只能描述这段后继任务，投递出去的回调有自己的寿命。两段示例不能直接互换完成信号。若业务只在应用后继续，就在游戏线程更新完毕后发出第 20 课的通知。

**改造选择**　现有模块大量使用 FGraphEventRef，并且下游把它当作命名线程任务的完成条件时，可以保留原边界。新模块需要把多个纯计算结果组合起来时，类型化任务更容易追踪数据来源。不要假设换接口就会多出 CPU 核心。

## 四、源码中找三个分岔口 · 15 分钟

在 Engine/Source/Runtime/Core 范围查定义。公开文档说明两套系统共用底层调度资源。具体路由随版本、线程类型和构建配置变化。

| 源码入口 | 单步动作 | 要解释的现象 |
| --- | --- | --- |
| Public/Async/TaskGraphInterfaces.h，FFunctionGraphTask | 从两个重载调用点观察前置事件数组和目标线程 | 同一套接口能表达后台工作及命名线程提交 |
| Public/Tasks/Task.h，Launch、TTask | 找返回类型推导和前置依赖登记 | 为什么按值捕获 Ready 仍要显式声明依赖 |
| Public/Async/Async.h，AsyncTask | 跳入当前实现，跟踪 GameThread 参数 | 为什么投递语句返回不能作为显示完成标记 |

把断点放在游戏线程回调第一行。记录请求 ID、线程 ID、IsInGameThread() 和时间。任务非常短，两个版本的日志甚至可能交错，比较同一请求内部的先后。不要根据单次线程 ID 相同就推断调度器总会这样选择。

## 五、用反例检验迁移方案 · 10 分钟

打开[交互实验](../../demos/advanced/024-taskgraph-and-tasks.html)，先保持后台耗时 6，游戏线程忙到 12。把后台缩短为 2，应用结束仍在 13。再把游戏线程占用改成 1，应用结束才会提前到 3。模型不含调度抖动、帧边界和渲染。

| 测试 | 你要保护的约束 |
| --- | --- |
| A 很快，登记后续任务时它已完成 | B 仍恰好执行一次 |
| A 完成前界面关闭并复用 | 回调到达后检查第 18 课的代次 |
| 游戏线程还有长任务 | 记录投递到执行的间隔，别把它全算成计算 |
| 后续业务需要最终文字 | 订阅应用后的信号，不依赖后台句柄 |

**复盘**　如果游戏线程正在阻塞等待一个只能由它自己运行的回调，还能指望工作线程解决吗？下一课把范围缩到一个循环，看看拆成多少份才合适。

## 资料与验证范围

[Tasks System 与调度后端](https://dev.epicgames.com/documentation/unreal-engine/tasks-systems-in-unreal-engine) · [FFunctionGraphTask](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FFunctionGraphTask) · [任务追踪](https://dev.epicgames.com/documentation/unreal-engine/task-graph-insights-in-unreal-engine-5)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 把背包评分换成 ParallelFor，为什么反而慢了？](025-parallel-for.md) · [返回目录](../README.md)
