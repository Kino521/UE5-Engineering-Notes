# 第 80 课 · 关掉背包，内存为什么没回到原点？

[目录](../README.md) · [上一课](079-mobile-frame-pacing.md) · [离线实验](../../demos/advanced/080-llm-memory-tags.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第一次打开背包，内存多了 60 MiB。关掉以后只降了 36 MiB。有人说漏了 24 MiB，有人说控件池本来就会缓存。先别急着改代码。让两个人各自预测第二次、第三次和第十次关闭后的读数。

![峰值和持续增长分开看](../../assets/advanced/080-llm-memory-tags.svg)

## 一、区分峰值和关闭后的平台期 · 15 分钟

以启动稳定后的同一条统计曲线为基线，每次关闭后等待相同条件，记录相对基线的增量。以下是三组假想数据，单位 MiB。

| 现象 | 第一次关闭 | 第二次关闭 | 第十次关闭 | 下一步 |
|---|---:|---:|---:|---|
| A | 24 | 24 | 24 | 检查共享资源和池容量 |
| B | 27 | 30 | 54 | 按调用栈找每轮新增的 3 |
| C | 24 | 2 | 2 | 对齐异步释放和回收时点 |

A 可能是预期缓存，也可能长期持有不再需要的对象。B 更值得排查持续增长，但若每次打开都浏览不同的图标，也可能是缓存尚未填满。固定物品集合和滚动路径才好比较。

## 二、看懂两层账 · 15 分钟

在 Runtime/Core/Public/HAL/LowLevelMemTracker.h 查看 LLM 的作用域宏和跟踪器类型。Default Tracker 跟踪引擎分配路径，Platform Tracker 更靠近向操作系统取内存的层次。一个分配器可能先申请大块，再拆成许多小块服务容器。

~~~mermaid
flowchart TD
 A[平台提供内存块] --> B[分配器持有]
 B --> C[背包数组]
 B --> D[其他系统]
 C --> E[数组释放]
 E --> F[空闲空间留在分配器]
 F --> G[下次请求复用]
 F --> H[满足条件后归还平台]
~~~

两个跟踪器可能从不同高度观察同一批内存，不能简单相加。进程驻留、Android 的 PSS、引擎标签统计和纹理资源估算也不是同一口径。记录图表名、单位和采样时点，避免拿其中两项相减推断泄漏量。

## 三、用一个可预测的数组验证标签 · 20 分钟

在支持 LLM 的 Development 构建中使用 -LLM 启动，检查 stat LLM 和 stat LLMFULL 是否有数据。下例在一个 cpp 文件内定义唯一标签。Scratch 是测试面板的 TArray<uint8> 成员，初始为空。

~~~cpp
#include "HAL/LowLevelMemTracker.h"

LLM_DEFINE_TAG(BagLabScratch);

void UBagPanel::MakeScratch()
{
    LLM_SCOPE_BYTAG(BagLabScratch);
    Scratch.SetNumZeroed(4 * 1024 * 1024);
    UE_LOG(LogTemp, Display, TEXT("Num=%d Max=%d"),
        Scratch.Num(), Scratch.Max());
}
~~~

分别调用 Scratch.Reset() 与 Scratch.Empty() 做两次独立实验。记录 Num、Max 和 GetAllocatedSize()。Reset 通常保留已有容量；使用默认堆分配器的 Empty() 以零预留清空，观察容器的分配空间是否下降。即使容器释放，也不能要求平台曲线同帧下降。

沿 Runtime/Core/Public/Containers/Array.h 对比 Reset、Empty 和分配器调整容量的路径。再次执行 MakeScratch 若复用了旧容量，作用域内可能没有新分配。标签记录分配发生时的作用域，给已有指针赋值不会把历史分配改记到新标签。异步工作也要核对实际分配线程。

## 四、回到真实背包 · 15 分钟

打开[交互实验](../../demos/advanced/080-llm-memory-tags.html)，把一次缓存设成 24，每轮新增先设 0 再设 3。比较第十轮峰值和关闭后增量。再把临时工作区加倍，检查哪一项变化。

实际录制十轮，分别记录首次开包前、滚动峰值、关闭后、进入下一轮前。保留一组不打开背包的同时间对照。若增长只发生在背包组，下课用 Memory Insights 回答具体哪一批分配活到了下一轮。

## 资料与验证范围

[低层内存跟踪](https://dev.epicgames.com/documentation/unreal-engine/using-the-low-level-memory-tracker-in-unreal-engine) · [自定义标签](https://dev.epicgames.com/documentation/unreal-engine/using-the-lowlevel-memory-tracker-in-unreal-engine) · [内存分析](https://dev.epicgames.com/documentation/unreal-engine/memory-insights-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 净增长只有 3 MiB，为什么能查到 11 MiB 新分配？](081-memory-insights.md) · [返回目录](../README.md)
