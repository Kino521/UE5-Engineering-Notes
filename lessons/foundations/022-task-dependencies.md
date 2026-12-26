# 第 22 课 · 背包统计搬到后台，游戏线程为什么还在等？

[基础课目录](../README.md) · [上一课](021-thread-safety.md) · [离线实验](../../demos/advanced/022-task-dependencies.html) · [C++17 源文件](../../demos/advanced/bag_lab.cpp)

UE5 C++ 基础 · 约 70 分钟 · 2026-12-26 新编

你把背包统计改成了异步任务。测试时，打开背包依然会顿。第一个断点停在 Launch，第二个断点就在下一行的 GetResult。先别急着多开几个线程。**调用方拿到结果以前，还有没有别的事可以先做？**

## 一、从自己创建线程开始 · 10 分钟

我们先设计一个常驻工人。玩家打开背包，你把数值副本交给它，工作做完再通知界面。写着写着，你需要一个待办队列、没事时的休眠机制、唤醒信号，还得决定关卡退出时如何停止和回收线程。如果每个面板都独立做一套，线程数量就会跟功能数量一起长。

对长期阻塞的专用设备读取，独立线程可能合理。对一批短小的 CPU 统计，更自然的做法是描述“做什么、依赖谁”，由调度器复用工作线程。一次 Launch 不承诺创建一条新线程，也不保证两个独立任务同时运行。

| 场景 | 先试哪种方案 | 验证重点 |
| --- | --- | --- |
| 几十个数字求和 | 直接顺序计算 | 排队与分配可能更贵 |
| 多批独立的高成本评分 | UE::Tasks 分批执行 | 批次是否过碎，最慢一批耗时多少 |
| 需要持续等待外部信号 | 专用异步接口或有停止协议的线程 | 谁负责唤醒、退出和回收 |
| 修改 UMG 文字 | 在游戏线程提交 | 界面是否有效，数据是否仍然匹配 |

## 二、亲手排一张时间表 · 10 分钟

假设两批装备分别需要 6 ms 和 4 ms，合并用 1 ms。先省略复制、调度和回写开销。第一批完成后再启动第二批，要 11 ms。两个工作线程都空闲时，第二批可以先完成，合并仍要等第一批。理想耗时为 max(6, 4) + 1 = 7 ms。

![串行和并行时间轴](../../assets/advanced/022-task-dependencies.svg)

如果把第二批优化到 1 ms，总耗时还是 7 ms。因为决定完成时刻的是第一批和合并。现在把第一批优化成 3 ms，第二批恢复 4 ms，答案变成 5 ms。打开[时间轴实验](../../demos/advanced/022-task-dependencies.html)试一次。只有一个可用工作线程时，7 ms 的假设还成立吗？

## 三、先画数据依赖，再写代码 · 15 分钟

沿用上节课末尾的四件物品。左边的 7 和 13 加起来是 20，右边的 4 和 6 加起来是 10。两边各写自己的结果。这样无需争用一个共享总数。

```mermaid
flowchart TD
    S["游戏线程取出 v1 快照"] --> A["任务 A 算出 20"]
    S --> B["任务 B 算出 10"]
    A --> M["两个前置任务都完成后求和"]
    B --> M
    M --> P["投递到游戏线程"]
    P --> Q{"请求和数据版本是否仍匹配？"}
    Q -->|是| R["显示 30"]
    Q -->|否| X["忽略旧值"]
```

下面的教学片段放在测试模块的 .cpp。它只打印总数，先把线程切换验证清楚。实际项目里要把游戏线程回调换成带有效性检查的提交逻辑。

```cpp
#include "CoreMinimal.h"
#include "Tasks/Task.h"
#include "Async/Async.h"

static void RunBagTasksLab()
{
    check(IsInGameThread());
    using namespace UE::Tasks;
    auto A = Launch(UE_SOURCE_LOCATION, []
    {
        return 7 + 13;
    });
    auto B = Launch(UE_SOURCE_LOCATION, []
    {
        return 4 + 6;
    });
    Launch(UE_SOURCE_LOCATION, [A, B]() mutable
    {
        const int32 Total = A.GetResult() + B.GetResult();
        AsyncTask(ENamedThreads::GameThread, [Total]
        {
            check(IsInGameThread());
            UE_LOG(LogTemp, Display, TEXT("Total=%d"), Total);
        });
    }, Prerequisites(A, B));
}
```

请从最后一行往上读。Prerequisites 表达执行顺序，按值捕获 A、B 让合并任务持有结果句柄。GetResult 出现在前置条件已满足的任务里。若把取结果移到游戏线程发起后的下一行，调用方就可能等待。等待的实现也可能让当前线程参与执行工作，别把所有耗时都理解为睡眠。

**还有一个容易漏掉的完成点**。合并任务把回调投递出去就可以结束，此刻不能据此断言控件已经更新。若业务要求“显示完成后才能截图”，在游戏线程应用结果后再发信号。若需要实际渲染帧，还要额外观察渲染流程。

## 四、源码断点应该放在哪里 · 15 分钟

在 Engine/Source/Runtime/Core 下查找。先用少优化构建和本地符号。不同版本的内部函数名可能变化，沿当前重载跳转即可。

1. **提交**。在 Public/Tasks/Task.h 找 Launch 和 TTask。对比无前置条件与传入 Prerequisites 的重载，追踪任务体怎样被保存。对照第 20 课，为什么不能把栈上的局部数组按引用交出去？
2. **就绪**。从任务的前置关系跳往 Public/Tasks/TaskPrivate.h 或本分支对应实现。找最后一个依赖完成后解除执行限制的位置。如果 A 在合并任务登记前就完成，调度器仍要处理这一情况。用快任务和慢任务分别验证。
3. **取结果**。跟进 GetResult 对完成状态的检查。先记下线程 ID，再在独立测试中将取结果移回发起处。只有结果尚未就绪时才有等待成本。
4. **提交显示**。在 Public/Async/Async.h 查 AsyncTask，再在回调里断下。比较任务体和回调的 IsInGameThread()。不要把普通任务的执行位置当作 UI 线程契约。

## 五、让旧请求晚到一次 · 10 分钟

运行[上节的 C++17 实验](../../demos/advanced/bag_lab.cpp)。输出应包含 `discard v1 = 30, accept v2 = 35`。主线程在接收旧结果前放入数值 5，旧快照算出的 30 完全正确。控制台用 future.get 汇合，新的 35 用串行求和作对照。UE 里用依赖与回调交付结果。

把这个判断移到游戏里。下列为项目伪代码，所有检查和修改都发生在游戏线程。

~~~text
开始统计时，保存弱面板引用、打开代次和背包版本
回调到达时，若面板已失效或代次不同，丢弃
若背包版本已改变，合并重复刷新请求，只安排最新一次
其他情况，更新文本并记录应用时间
~~~

关掉面板再打开，数据版本可能没变，打开代次却变了。反过来，面板一直开着，玩家拾取了新物品，只有数据版本改变。两种情况各测一次。弱引用解决对象存活，另外两个编号解决业务归属。

## 六、手机上到底快了多少 · 10 分钟

在 Development 包里用 Unreal Insights 采集 CPU 与任务事件，按项目版本启用 task 通道。在相同数据量、相同温度条件下重复打开。上面的常量求和会被编译器折叠，测量时应换成实际评分逻辑和运行时数据。

| 版本 | 游戏线程提交耗时 | 等待时间 | 点击到结果可用 | 顿帧情况 |
| --- | --- | --- | --- | --- |
| 单线程顺序计算 | 待测 | 待测 | 待测 | 待测 |
| Launch 后立即取结果 | 待测 | 待测 | 待测 | 待测 |
| 前置依赖与异步提交 | 待测 | 待测 | 待测 | 待测 |

如果最后一组点击到结果更慢，但滚动流畅了，先问产品是否允许稍后显示统计。若需要首帧立即给出精确结果，可以在物品变化时增量维护总数，避免打开时重新遍历。

[Epic · Tasks System](https://dev.epicgames.com/documentation/en-us/unreal-engine/tasks-systems-in-unreal-engine) · [AsyncTask 接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/Async/AsyncTask?application_version=5.5)（旧版入口参考） · [Unreal Insights](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-insights-in-unreal-engine)

---

HTML 下载后在本地浏览器打开。网页是教学模型，已验证脚本逻辑。独立 C++17 实验已编译运行。引擎源码按 UE 5.8 研读，在线资料可能默认显示其他版本。UE 片段未在定制分支编译，Android 性能数据待实测。

[下一课 · 线程池还有工作线程，为什么图标仍在排队？](023-thread-pool.md) · [返回目录](../README.md)
