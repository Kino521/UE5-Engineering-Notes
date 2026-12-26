# 第 25 课 · 把背包评分换成 ParallelFor，为什么反而慢了？

[目录](../README.md) · [上一课](024-taskgraph-and-tasks.md) · [离线实验](../../demos/advanced/025-parallel-for.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

你有八件装备要评分。第一件要遍历很多词条，后面七件都很便宜。把数组一刀切成两半，每边各四件。现在问题来了，工作量真的平分了吗？

假设第一件需要 8 ms，另外七件各 1 ms。每批另付 0.5 ms 的调度成本。下图按两个执行者、连续分批、空闲者先取下一批推演。

![同样八件装备，不同分批方式](../../assets/advanced/025-parallel-for.svg)

## 一、别急着计时，先算下限 · 10 分钟

顺序计算一共 15 ms。就算完全没有调度开销，两人也不可能在 7.5 ms 内完成，因为单独第一件就要 8 ms。若把前四件交给 A，后四件交给 B，A 要 11.5 ms，B 只要 4.5 ms。你看见 B 闲下来，A 却还在处理第一批。

把每批缩成一件。A 的第一件用 8.5 ms，B 完成五件耗时 7.5 ms，再领一件到 9 ms。A 在 8.5 ms 时接最后一件，做到 10 ms。这样比两大批快。但若每批开销涨到 2 ms，八次领工也可能吃光收益。

**先写预测**　打开[交互实验](../../demos/advanced/025-parallel-for.html)，把首件工作量调到 1，把每批开销调到 2，再比较每批一件和每批四件。实验给出的是自定义调度模型。UE 的 MinBatchSize 约束分批粒度，不能据此保证实际批数和分派顺序。

## 二、先写一份能逐项比较的答案 · 15 分钟

每件物品只读自己的输入，写入已经分配好的独立槽位。用普通 int64 元素，避免位压缩容器让两个逻辑位置共享一个机器字。把下面片段放到测试模块 .cpp，使用支持带调试名重载的分支。

~~~cpp
#include "CoreMinimal.h"
#include "Async/ParallelFor.h"

static TArray<int64> ScoreLab(const TArray<int32>& Input,
                              EParallelForFlags Flags, int32 MinBatch)
{
    TArray<int64> Out;
    Out.SetNumUninitialized(Input.Num());
    if (Input.IsEmpty()) return Out;
    ParallelFor(TEXT("BagScore"), Input.Num(), FMath::Max(1, MinBatch),
        [&Input, &Out](int32 I)
        {
            const int64 V = Input[I];
            Out[I] = V * V;
        }, Flags);
    return Out;
}

static void CheckScores()
{
    const TArray<int32> Input{7, 13, 4, 6};
    const auto Serial = ScoreLab(Input, EParallelForFlags::ForceSingleThread, 1);
    const auto Split = ScoreLab(Input, EParallelForFlags::None, 1);
    const TArray<int64> Expected{49, 169, 16, 36};
    check(Serial == Expected && Split == Serial);
}
~~~

为什么这里能捕获局部数组的引用，第 22 课却要特别当心？普通 ParallelFor 在循环工作完成后才返回。若循环体又发起了独立异步任务，这份保证不会自动延伸到那些任务。调用期间外部也不得修改输入。

第二个细节更重要。即使调度器决定串行执行，检查仍能通过。正确性通过只证明答案一致，不能拿来证明发生了并行。

## 三、改坏三处，看看各自违反了什么 · 10 分钟

| 改法 | 风险 | 修复 |
| --- | --- | --- |
| 多个迭代调用同一个 Out.Add | 共享长度、分配与顺序发生冲突 | 先定长，再按索引写 |
| 所有迭代直接累加同一普通变量 | 并发写引入数据竞争 | 先算局部结果，再顺序归并 |
| 每件物品单独持锁并广播 | 锁把工作串行化，监听者还可能操作 UI | 收集差异，游戏线程集中通知 |

如果有些装备不通过筛选，结果长度事先未知，可以先按输入索引写独立的 uint8 标志，再顺序压缩。需要稳定次序时，一边完成一边加锁追加仍可能得到不同排列。

## 四、沿着 ParallelFor.h 读一次 · 15 分钟

在 Engine/Source/Runtime/Core/Public/Async/ParallelFor.h 搜索带 DebugName、Num、MinBatchSize 的重载。对下列三处分别记下源码分支条件。

1. 强制单线程时，Body 在哪一层被调用？切换到默认标志，再给只有一个元素的输入，观察是否创建额外工作。
2. 找到批大小和工作数量的计算，观察可用并行度、Num 与 MinBatchSize 如何进入判断。把最小批次从 1 调到 64，再看一次循环领取的索引范围。
3. 最后在调用者返回前查看尚未完成的工作。调用线程是否也执行了部分迭代？找一个确实出现多条工作线程的采样，再讨论负载分布。

遇到长短差异特别大的循环，可以把 EParallelForFlags::Unbalanced 作为一组对照。更细的协调也有成本。不要把磁盘阻塞或等待网络塞进循环体。

## 五、在目标手机上确定分界点 · 15 分钟

用同一份运行时输入，先跑普通 for，再跑 ForceSingleThread，最后跑默认模式与不同 MinBatchSize。分别试 32、1024、32768 条，检查逐项结果。平方只是正确性探针，正式对照换成真实、纯数值的词条评分。

| 采集项 | 它能回答什么 |
| --- | --- |
| 调用前后总耗时 | 调用者实际等了多久 |
| 最晚完成批次和其他批次的差距 | 是否存在少数慢任务 |
| 排队时间和任务数量 | 是否划分过细 |
| 游戏线程帧时间第 95 百分位 | 偶发卡顿有没有改善 |

轮换各版本的测试顺序，预热后再录制，避免把手机升温当作算法差异。保持结果被使用，避免编译器删去工作。不要在每次迭代里打印日志。

**复盘**　如果总 CPU 工作量上升而单帧耗时下降，你会在发热明显的手机上默认打开并行吗？下一课在 Insights 里同时看调用方与工作线程。

## 资料与验证范围

[ParallelFor 重载](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/ParallelFor) · [EParallelForFlags](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/EParallelForFlags)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 评分只算了 2 ms，为什么背包要等 18 ms？](026-insights-task-timing.md) · [返回目录](../README.md)
