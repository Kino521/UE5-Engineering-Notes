# 第 77 课 · 背包首开卡了 42 毫秒，先查谁？

[目录](../README.md) · [上一课](076-atlas-region.md) · [离线实验](../../demos/advanced/077-frame-budget.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

图集改完了，测试反馈第一次开包还有一下停顿，第二次就顺了。你打开 stat unit，看到 Game、Draw、GPU 各有一个数字。把它们全加起来，似乎连平时都跑不到 30 帧。问题出在这道加法里。

![理想稳态流水线的最长阶段](../../assets/advanced/077-frame-budget.svg)

## 一、先把目标换成毫秒 · 10 分钟

目标 60 FPS，每帧预算约 16.67 ms。30 FPS 对应 33.33 ms。42 ms 的帧对两个目标都超了预算。这里先用一组假设记录练习定位，实际采样时保留设备、构建、分辨率和限帧状态。

| 场景 | Frame | Game | Draw | GPU | 第一处要展开的证据 |
|---|---:|---:|---:|---:|---|
| 首开 | 42 | 41 | 9 | 11 | 游戏线程在执行还是在等 |
| 热开 | 12 | 8 | 7 | 11 | 首开多出来的事件 |
| 滚动 | 23 | 9 | 12 | 22 | GPU 通道及分辨率对照 |

不同线程和 GPU 可以重叠处理不同帧，采样还可能包含等待和统计平滑。这些列不能直接相加，也不能用最大值精确重建真实 Frame。它们帮助我们决定下一步看哪条轨道。

## 二、把一次打开拆成三个时间点 · 20 分钟

在控制器收到开包请求、面板完成首批行数据准备、图标完成回填时分别打标。下面是插入既有函数的片段，包含 ProfilingDebugging/CpuProfilerTrace.h 和 ProfilingDebugging/MiscTrace.h。BuildRows 代表第 71 课构造数据的逻辑。

~~~cpp
TRACE_BOOKMARK(TEXT("Bag.Open"));
{
    TRACE_CPUPROFILER_EVENT_SCOPE(Bag_BuildRows);
    BuildRows();
}
TRACE_BOOKMARK(TEXT("Bag.RowsReady"));
~~~

在图标批次完成处补 Bag.IconsReady。若同一时间存在多次开包，给事件带上批次号。RowsReady 只表示数据准备完成，画面可能还没经过 Slate 绘制和呈现。若验收目标是玩家看到首屏，需要另取显示侧证据。

~~~mermaid
flowchart TD
 A[找到首开尖峰] --> B{Game 长在哪里}
 B -->|执行| C[展开创建和绑定作用域]
 B -->|等待| D[追任务或渲染同步点]
 C --> E[替换为固定十行]
 D --> F[找被等待的生产者]
 E --> G[复测冷开和热开]
 F --> G
~~~

## 三、源码里找一帧的边界 · 15 分钟

在 Runtime/Launch/Private/LaunchEngineLoop.cpp 搜 FEngineLoop::Tick，观察引擎 Tick 和帧末同步的位置。再在 Runtime/Engine 下搜 FFrameEndSync::Sync 和 FStatUnitData，结合 Insights 分清采样显示和实际执行。分支若使用不同的帧同步实现，以当前调用栈为准。

拿游戏线程 41 ms 举例，若 34 ms 在等同步加载，单独把余下 7 ms 的行创建优化一半，理论上只省 3.5 ms。反过来，如果 34 ms 是自己在创建对象，先改贴图压缩并不能验证这条猜想。做一次只保留十个 Item 的对照，记录究竟哪个事件缩短。

## 四、对照实验 · 20 分钟

打开[交互实验](../../demos/advanced/077-frame-budget.html)，保持 Draw 与 GPU 不变，逐步降低 Game 的有效工作量。等 Game 低于 GPU，再减半会怎样？模型刻意去掉等待和限帧，只用于说明稳定流水线的吞吐上限。

用同一份 Development 包，分别记录进程重启后的第一次打开、关闭后再开、连续滚动五秒。固定摄像机和列表数据，每组多跑几次。若 GPU 计时不可用，写明缺测，别填 0。先保存原始记录，再替换单个变量。进程重启不保证操作系统文件缓存也清空。

最后问一句，若 100 帧里 99 帧都是 12 ms，只有一次 42 ms，平均帧率能说明这个停顿吗？

## 资料与验证范围

[统计命令](https://dev.epicgames.com/documentation/unreal-engine/stat-commands-in-unreal-engine) · [Trace 工具](https://dev.epicgames.com/documentation/unreal-engine/trace-in-unreal-engine-5)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 平均帧率很高，怎么还看得见卡顿？](078-frame-percentiles.md) · [返回目录](../README.md)
