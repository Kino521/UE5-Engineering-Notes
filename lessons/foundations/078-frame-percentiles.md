# 第 78 课 · 平均帧率很高，怎么还看得见卡顿？

[目录](../README.md) · [上一课](077-frame-budget.md) · [离线实验](../../demos/advanced/078-frame-percentiles.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

在第 77 课的首开记录里，99 帧各花 12 ms，另一帧花 42 ms。测试同事明确看见一次停顿，报告却写着平均 81.3 FPS，P99 也是 12 ms。先别怀疑测试，按报告使用的统计口径把数字算一遍。

![同一批慢帧，改变发生顺序](../../assets/advanced/078-frame-percentiles.svg)

## 一、100 帧为何能藏住一帧 · 15 分钟

100 帧耗时 99 × 12 + 42 = 1230 ms。用总帧数除以总秒数得到约 81.3 FPS。不能把每帧的 1000/ms 直接算术平均，那会给耗时短的帧和耗时长的帧相同的权重来估计时间吞吐。

本课约定按帧时间从小到大排序，最近秩取第 ceil(p × N) 个值，序号从 1 开始。100 帧的 P99 取第 99 个，刚好是最后一个 12。若再有一帧变成 42，P99 就跳到 42。其他软件可能做插值，比较前先统一算法。

| 记录 | 能回答什么 | 看不到什么 |
|---|---|---|
| 总量 FPS | 这一段单位时间跑了几帧 | 哪一帧特别慢 |
| P95 和 P99 帧时间 | 分布靠后位置的耗时 | 原始先后顺序 |
| 最大值 | 最慢一次多长 | 出现频率 |
| 最长连续超预算帧数 | 慢帧有没有成串 | 单帧具体严重程度 |

## 二、写一段能手算核对的统计代码 · 20 分钟

输入是同一观测点按时间顺序记录的有效毫秒数。以下片段假设样本量适合 int32，先数连续慢帧再对副本排序。

~~~cpp
static void SummarizeFrames(const TArray<double>& Ms)
{
    if (Ms.IsEmpty()) return;
    int32 Run = 0, Longest = 0, Slow = 0;
    double Total = 0.0;
    for (double X : Ms)
    {
        if (!FMath::IsFinite(X) || X <= 0.0) return;
        Total += X;
        Run = X > 1000.0 / 60.0 ? Run + 1 : 0;
        Slow += Run > 0 ? 1 : 0;
        Longest = FMath::Max(Longest, Run);
    }
    auto Sorted = Ms;
    Sorted.Sort();
    const int32 Index = int32((99LL * Ms.Num() + 99) / 100) - 1;
    UE_LOG(LogTemp, Display,
        TEXT("fps=%.1f p99=%.2f max=%.2f slow=%d run=%d"),
        Ms.Num() * 1000.0 / Total, Sorted[Index], Sorted.Last(), Slow, Longest);
}
~~~

不要在被测的每一帧复制、排序和打印。预先 Reserve，结束采样后再汇总。无效样本在正式工具里应明确标记为无效批次，不能当成零耗时。

## 三、明确你测的是哪一种帧 · 15 分钟

从 Runtime/Launch/Private/LaunchEngineLoop.cpp 查 FEngineLoop::Tick 中帧边界和时间更新位置，再读 Runtime/Core/Public/Misc/App.h 的 FApp::GetDeltaTime。检查项目是否使用固定步长、时间钳制或暂停。玩法模拟时间不能直接代替屏幕呈现间隔。

在 Timing Insights 的 Frames 轨道选同口径的 Game Frames，按 Bag.Open 等书签分出首开、滚动、静止。首开单独报告事件延迟和最慢帧，多次重启重复取样。稳态滚动再报分布。不能把十秒空闲拼到首开里稀释问题。

## 四、把顺序改掉，数字会怎样 · 15 分钟

打开[交互实验](../../demos/advanced/078-frame-percentiles.html)，先用一帧 42 ms，再设五帧。切换排列方式，观察 P99 和最长连续慢帧。若慢帧都挤在一次滑动中，五个 42 ms 就占去 210 ms。

真实测试固定设备和刷新率，保留原始帧序列。给最慢一组标出开始时间，再回到第 77 课的线程轨道找原因。若引擎每帧都在 16 ms 以内，手机画面仍忽快忽慢，下一步该看显示器什么时候真正换了一张图。

## 资料与验证范围

[Timing Insights](https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine) · [应用时间接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FApp/GetDeltaTime)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 同样是 45 帧，为什么换块屏幕就顺了？](079-mobile-frame-pacing.md) · [返回目录](../README.md)
