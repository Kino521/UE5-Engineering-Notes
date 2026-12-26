# 第 26 课 · 评分只算了 2 ms，为什么背包要等 18 ms？

[目录](../README.md) · [上一课](025-parallel-for.md) · [离线实验](../../demos/advanced/026-insights-task-timing.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

测试同事录下了一次明显的迟滞。你打开性能工具，评分函数只花了 2 ms。接下来是优化这两毫秒，还是沿着这次点击继续查？

先把玩家感受到的时间定义成“发出请求到界面数据写完”。下面是一组教学时间戳，图中三行共用同一条时间轴。

![请求 #42 从提交到应用的时间线](../../assets/advanced/026-insights-task-timing.svg)

## 一、拿纸算出消失的 16 ms · 10 分钟

| 同一次请求 #42 | 相对时刻 |
| --- | ---: |
| 游戏线程开始复制 | 0 ms |
| 发出后台任务 | 1 ms |
| 评分任务进入函数 | 9 ms |
| 评分完成并立即投递回调 | 11 ms |
| 游戏线程进入回调 | 17 ms |
| 数据写完 | 18 ms |

先算相邻事件的差。复制 1，发出到开始 8，评分 2，回调投递到进入 6，应用 1。五段相加是 18。即使评分瞬间完成，别的阶段是否跟着缩短也取决于调度。若游戏线程固定到 17 ms 才空闲，早点投递也得排队。

最容易犯的错是把 8 ms 全记在线程池头上。如果任务在第 7 ms 才满足前置条件，前 6 ms 在等数据，就绪到开始只有 2 ms。还要核对任务是否有其他限制，不能仅凭两个函数入口断言线程池饱和。

## 二、先埋三个点，别把一次点击切成三次请求 · 15 分钟

在上一课的工程里做一个独立入口。这个示例一次只发一个请求。静态计时器名称用于在轨道中找位置，序号用于关联日志。把下面函数放在 .cpp 中，游戏线程调用，传入只含整数的数组。计时范围在各线程本地进入和退出。

~~~cpp
#include "CoreMinimal.h"
#include "Tasks/Task.h"
#include "Async/Async.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

static void TraceBagLab(const TArray<int32>& Input, int32 RequestId)
{
    check(IsInGameThread());
    TRACE_CPUPROFILER_EVENT_SCOPE(Bag_Submit);
    TArray<int32> Copy = Input;
    UE::Tasks::Launch(UE_SOURCE_LOCATION,
        [Data = MoveTemp(Copy), RequestId]()
        {
            TRACE_CPUPROFILER_EVENT_SCOPE(Bag_Work);
            int64 Sum = 0;
            for (int32 Value : Data) Sum += Value;
            AsyncTask(ENamedThreads::GameThread, [Sum, RequestId]()
            {
                TRACE_CPUPROFILER_EVENT_SCOPE(Bag_Apply);
                check(IsInGameThread());
                UE_LOG(LogTemp, Display, TEXT("Bag #%d Total=%lld"),
                       RequestId, static_cast<long long>(Sum));
            });
        });
}
~~~

Bag_Submit 包含复制和提交，Bag_Work 包含投递，Bag_Apply 在本例仅打印结果。真实项目需要将应用范围覆盖真正的 UI 更新。提交返回之前后台就可能开始，回调也可能在后台作用域结束前进入。**不能简单拿两个范围的边缘相减就断言是精确排队时间。** 精细分析要看调度事件，或在实际交接点单独记时间。

只有一条完成日志不足以区分并发请求。第二轮并发测试时，在提交、工作入口、投递和应用入口各记同一个 ID 与单调时间。避免在循环里逐项打印。若日志影响明显，改用低频追踪事件，并对照关闭埋点的构建。

## 三、打开一份能回答问题的 Trace · 15 分钟

1. 先在桌面 Development 练习包运行。启动 Unreal Insights，在 Session Browser 检查 Trace Store。按项目启动方式附带 `-trace=default,task`，目标是同时记录 CPU 和 Task 事件。若使用本地 Trace Server，可在桌面测试进程明确指定 `-tracehost=127.0.0.1`。手机上的回环地址只指向手机自己。
2. 安静停留几秒，打开一次背包，关闭，再打开一次。先让请求数量足够少，确保每个计时范围都能被认出来。停止录制后保留构建号、平台和操作顺序。
3. 打开会话的 Timing Insights，在 Timing 视图查找 Bag_Apply，选中对应事件并向左追到 Bag_Work 和 Bag_Submit。把三个作用域分别落在哪条线程轨道写下来。
4. 对包含任务的事件，在 Timing View 的 Other → Tasks 查看任务连接、转换与关键路径。菜单随版本及事件类型变化。缺少关系线时先确认采集了 Task 事件，选中的范围确实在任务里。跨业务队列的关联可能还要靠请求编号。

**没有看到任何自定义范围怎么办？** 在 Engine/Source/Runtime/Core/Public/ProfilingDebugging/CpuProfilerTrace.h 查 TRACE_CPUPROFILER_EVENT_SCOPE 和 CPUPROFILERTRACE_ENABLED。先确认编译时启用，再检查采集通道和代码路径。空白轨道不能证明工作没有发生。

## 四、找出最晚解除的限制 · 15 分钟

打开[交互实验](../../demos/advanced/026-insights-task-timing.html)，保持游戏线程忙到第 17 ms，把评分从 2 降为 1。观察最终时间。再把游戏线程空闲时刻调为 9，恢复评分到 2。两次实验分别是谁决定了应用时间？

~~~mermaid
flowchart TD
    A["发出请求"] --> B["前置条件全部满足"]
    B --> C["工作开始并算出结果"]
    C --> D["回调可执行"]
    E["游戏线程完成已有工作"] --> F["进入界面回调"]
    D --> F
    F --> G["写入 UI 数据"]
~~~

| 现象 | 下一次只改一个条件 | 什么结果会让你改变判断 |
| --- | --- | --- |
| 开始前有长空档 | 暂停无关预取 | 开始时刻没变，继续查前置条件 |
| 多数线程很快结束，某一条特别长 | 用相同输入改分批大小 | 尾部不变，查是否单件计算过重 |
| 后台很早结束，回调很晚 | 暂停同帧另一项 UI 构建 | 间隔不变，查回调是否另有排队约束 |
| 数据已写完，画面仍迟 | 继续追帧、渲染和显示 | UI 路径已结束，不再把延迟归到评分函数 |

## 五、交一份能复查的结论 · 10 分钟

在同一设备、同一背包数据、相近温度下交替执行两种方案。冷启动首次打开单列，预热后重复不少于 30 次。按请求记录，丢弃的旧结果另计，不把它们记成零耗时。将有效样本从小到大排序，取向上取整的 0.95 × 样本数所对应的第几项，注明样本量。

| 版本 | 有效数 / 丢弃数 | 点击到应用 P50 / P95 | 游戏线程帧时间 P95 | 最长等待的证据 |
| --- | --- | --- | --- | --- |
| A 原方案 | 待填 | 待填 | 待填 | 记录请求号与轨道 |
| B 单一改动 | 待填 | 待填 | 待填 | 同上 |

**结课自检**　能否指出具体的一次请求、最晚满足的条件，以及改动后哪一段确实提前了？若把多条线程重叠的 CPU 时间相加，会得到工作量，却无法还原玩家等待的时长。

## 资料与验证范围

[Task Graph Insights 操作与截图](https://dev.epicgames.com/documentation/unreal-engine/task-graph-insights-in-unreal-engine-5) · [Insights 通道与编译开关](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-reference-in-unreal-engine-5)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 背包扩容后，保存的装备地址还能用吗？](027-tarray-storage.md) · [返回目录](../README.md)
