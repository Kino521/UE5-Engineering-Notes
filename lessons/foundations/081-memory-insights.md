# 第 81 课 · 净增长只有 3 MiB，为什么能查到 11 MiB 新分配？

[目录](../README.md) · [上一课](080-llm-memory-tags.md) · [离线实验](../../demos/advanced/081-memory-insights.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 80 课每次关闭后多出 3 MiB。打开 Memory Insights，Growth 查出来却有 11 MiB。先不要拿两张截图对质。假设旧图标缓存释放了 8 MiB，新一批对象占用 11 MiB，两个观察结果能不能同时成立？

![同一查询区间里的四类分配](../../assets/advanced/081-memory-insights.svg)

## 一、用两把时间标尺切开分配记录 · 15 分钟

选 A 为第二次关闭并稳定之后，B 为第三次关闭并稳定之后。区间中完整经历一次打开、滚动、关闭。这里假定两端都没有刚好落在边界上的分配。

| 分配 | A 时存在 | B 时存在 | 大小 | 对应查询 |
|---|---|---|---:|---|
| 常驻定义表 | 是 | 是 | 20 MiB | Long Living Allocs |
| 旧缓存 | 是 | 否 | 8 MiB | Decline |
| 新图标与行数据 | 否 | 是 | 11 MiB | Growth |
| 临时排序区 | 否 | 否，期间用过 | 36 MiB | Short Living Allocs |

只看表内对象，A 有 28，B 有 31。Growth Vs Decline 将释放项按负值聚合，11 减 8 正好等于 3。临时排序区虽然不增加端点差值，仍可能把过程峰值推高。仅凭表格不知道四项是否曾同时存活。

## 二、让采集从启动开始 · 15 分钟

准备带匹配符号的 Development 测试构建，在进程启动参数中加入下列通道。先用小场景验证能看见分配事件和符号，再进行完整采集。

~~~text
-trace=default,memory
~~~

内存跟踪需要在启动时打开。等进游戏才临时接入不能补回此前完整的分配历史。Epic 文档说明 UE 5.4 起支持 Android 内存跟踪调用栈，实际可读程度仍取决于构建和符号。用项目支持的启动参数传递方式，保存同一构建的未剥离符号与追踪文件。

在背包流程里插入 TRACE_BOOKMARK 标记，例如 Bag.Closed.02 和 Bag.Closed.03。关闭后若还有异步任务，另加稳定标记。记录追踪本身的开销，本次内存采样不直接替代第 78 课的帧率基线。

## 三、从 Growth 追到所有者 · 20 分钟

1. 在 Memory Insights 时间线上放置 A、B，分别用 Active Alloc 查询两端。保持标签、线程、堆和过滤条件一致。
2. 执行 Growth Vs Decline，按标签分组，再展开分配调用栈。某一组净值接近零时也检查 Growth 和 Decline 两侧，频繁换入换出仍可能造成卡顿。
3. 追到项目代码后，查清谁保存了分配。分配栈告诉你在哪里创建，无法单凭它确定是哪条引用阻止了释放。

在 Runtime/Core 中搜 MemoryTrace_Alloc、MemoryTrace_Free，沿本分支的内存跟踪入口找分配和释放事件。在项目的行数据创建处与关闭处各打断点。下面是只统计指针容器自身的探针，Rows 假设为模型持有的 TArray。

~~~cpp
UE_LOG(LogTemp, Display, TEXT("rows=%d cap=%d storage=%llu"),
    Rows.Num(), Rows.Max(),
    static_cast<unsigned long long>(Rows.GetAllocatedSize()));
~~~

这个值不包含每个 UObject 的对象体和它引用的纹理。若数组一直保持十个元素，图标缓存却不断追加，单看 Num 会误判。

## 四、给猜想找反例 · 15 分钟

打开[交互实验](../../demos/advanced/081-memory-insights.html)，把旧释放量调成 11，观察净值为 0 时新增量还有多少。再把临时区调大，比较端点。随后做一轮只复用固定十个图标的真实测试，再做一轮更换全部图标。若只有后者持续上涨，检查缓存键、容量与淘汰策略。

最后在两台手机上重复。低端设备反而分配更多资源时，先确认它启动时到底匹配了哪一套设备配置。

## 资料与验证范围

[内存查询规则](https://dev.epicgames.com/documentation/unreal-engine/memory-insights-in-unreal-engine) · [时间轨道](https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 明明配了低档，为什么手机还在用高档参数？](082-android-device-profile.md) · [返回目录](../README.md)
