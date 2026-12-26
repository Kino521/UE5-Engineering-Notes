# 第 10 课 · UE5 如何设计调试体系？从两条相同的初始化日志说起

基础架构 · UE 5.8 · 85 分钟 · [第 9 课：一帧中的线程分工](009-game-render-rhi-gpu-threads.md) · [课程目录](../README.md)

原课日期 2026-08-17，2026-12-16 按历史主题重新编写。原始全文未找回。下文用自拟故障推导设计，未取得项目引擎实现或实机数据。图中会区分公开 API、示例调用和待验证的实现。

## 一、两条日志，能证明初始化执行了两次吗？（5 分钟）

接着上一课。你在 Android 开发包里切换地图，画面停了一下。测试同事发来两行截取过的日志。

```text
LogLesson10: Init complete
LogLesson10: Init complete
```

你打算给初始化函数加一个静态布尔值，让它只跑一次。先停一下。假如这个初始化动作是给当前世界注册回调，切关后第二个世界恰好需要重新注册。加了这行保护，日志看着正常了，新地图却收不到事件。

**先在纸上写出“只允许一次”的范围。** 进程、模块的一次加载、一个 World、一个对象，还是一次请求？这几个答案对应不同的代码放置位置。

再把测试同事的描述拆开。我们看到了两行文字，怀疑有两次调用，还怀疑它们造成了卡顿。每往前推一步，都缺一份证据。今天我们自己设计一套能把这三件事分开的调试系统。

![图 1：两次请求进入，但去重后实际初始化只执行一次](../../assets/advanced/010-dedupe-requests-vs-work.svg)

*图 1 · 两次 Enter 不一定代表两次 Work，关键是把真实工作计时范围放在去重分支之后。教学示意图，非 Unreal Insights 实测截图。*

**离线交互实验：**[打开/关闭去重、切换日志接收端、比较 check / verify 求值行为](../../demos/advanced/010-log-trace-dedupe-lab.html)。


## 二、从零设计，先给每次调用编号（8 分钟）

最简单的方案是在函数入口放一个局部静态计数器，随后打印序号。先假设所有调用都在游戏线程上。连续看到 1、2，说明这份计数器被递增了两次。若看到 1、1 呢？

想一个反例。两个独立进程各启动一次，各自的静态变量都从零开始。合并日志后，你会看到两次 1。即使进程相同，模块重新加载也可能重建静态存储。另一个反例是同一份输出被采集两遍。

所以我们再加三组信息。

| 记录字段 | 它能排除什么 | 它仍然回答不了什么 |
| --- | --- | --- |
| 本轮测试标记、PID、模块加载标记 | 混合了不同运行或模块加载周期 | 是否属于同一个世界 |
| World、对象路径、业务请求号 | 不同对象恰好走了相同代码 | 谁发起了调用 |
| 入口序号、阶段、结果 | 进入、跳过、失败和完成被混为一谈 | 这一段工作是否拖慢了该帧 |

模块的 StartupModule 可能发生在目标 World 创建之前。那里的 World 字段允许为空。等业务把工作交给某个世界时再补记录，比在启动阶段随便找一个全局 World 更可靠。

## 三、给最小方案制造三个困难（7 分钟）

**第一个困难是输出位置。** 假如业务函数直接写文件，编辑器想实时查看、手机想接平台日志，就得让每个业务模块都了解这些目标。我们需要把“生成一条记录”和“把记录送到哪里”分开。

**第二个困难是失败策略。** 数组下标非法时，日志打印完，下一行仍可能越界。我们要决定能否安全继续，并把恢复路径写出来。开发期还希望尽早停在破坏约定的位置。

**第三个困难是时间。** 断点能找到第二次调用的发起者，但你停在那里读了半分钟，这一帧的耗时已经失去比较价值。如果目标是解释卡顿，就要让程序继续运行，保留带时间信息的事件。

现在再看 UE 里的日志、断言和 Trace，每一组设施都有了具体的设计约束。这是根据需求做的教学推导，Epic 内部的开发先后顺序无法由这些接口推知。

![图 2：UE_LOG、check / verify / ensure 与 CPU Trace 分别留下什么证据](../../assets/advanced/010-debugging-three-evidence-layers.svg)

*图 2 · Logging 记录事实、断言负责不变量与失败策略、CPU Trace 测量实际工作区间。三个工具的证据层不同，不应用日志行数推断真实执行次数。自绘教学示意图。*


## 四、UE 怎样分配这些职责？（8 分钟）

| 问题 | 选用的工具 | 观察时要保留的边界 |
| --- | --- | --- |
| 入口和完成各发生几次？ | UE_LOG，按类别与请求号筛选 | 不同输出渠道可能包含同一条记录 |
| 哪条路径第二次进来？ | 条件断点、Call Stack、Blueprint Debug Object | 断点看到当前线程的栈，异步提交者可能早已返回 |
| 内部约定在哪里被破坏？ | check、verify、ensure | 业务仍需处理可预期失败 |
| 重复请求是否导致重复工作？ | CVar 切换实验条件 | 对照组保持同样的输入、场景和采集条件 |
| 重复工作影响了哪一帧？ | stat unit 初筛，Timing Insights 对齐线程与帧 | 时间上相邻只能提供线索，还需对照验证 |

换个角度看，Console 允许我们主动改变实验条件，Log 和 Trace 记录改变之后发生的事情。将两者连接起来，你就能设计一个可能推翻自己判断的实验。

## 五、核心类关系图，为什么一个输出设备还能管理其他设备？（8 分钟）

```mermaid
classDiagram
    class FOutputDevice {
        +Serialize()
    }
    class FOutputDeviceRedirector {
        +AddOutputDevice()
        +RemoveOutputDevice()
        +FlushThreadedLogs()
    }
    FOutputDevice <|-- FOutputDeviceRedirector
    FOutputDeviceRedirector --> FOutputDevice : 转发到已注册的设备
```

沿空心箭头读，重定向器本身也符合输出设备的接口。沿普通箭头读，它可以把记录转交给其他输出设备。**同一个抽象同时出现在调用端和接收端。** 上层只需要面向输出设备工作，增加一个接收端时，业务代码可以保持原样。

再往深处想。工作线程产生一条日志，接收端却可能只适合在特定线程运行。让所有工作线程等它写完，会把接收端开销带回业务线程。允许缓冲，就得处理刷新时机、顺序与退出时尚未交付的数据。公开 API 中的 FlushThreadedLogs 正好给了我们一个查实现的入口。

图省略了参数，普通箭头只表示注册与转发关系。仅凭 AddOutputDevice 的名字无法推断谁负责释放设备，也不能断定每条记录必经缓冲。请在对应版本检查注册、移除及已有回调结束的条件。

## 六、源码精读，检查被编译掉以后，谁还会执行初始化？（14 分钟）

打开 `Engine/Source/Runtime/Core/Public/Misc/AssertionMacros.h`。先别从头读。带着下面这个问题，分别查找 check、verify、ensureMsgf 的定义，再切到检查关闭的分支。

```cpp
// 对比用的反例，两个写法分别阅读，不要连续调用。
check(RegisterCallback());
verify(RegisterCallback());
```

假设 RegisterCallback 修改注册表并返回成功与否。请先预测关闭检查之后，注册表里还有没有这条回调。

| 阅读步骤 | 要追踪的表达式 | 根据 Epic 文档可以预测的结果 |
| --- | --- | --- |
| 1. 找 check 的启用分支 | 条件为假时走到哪里 | 启用时触发致命检查，不能依赖继续执行 |
| 2. 找关闭检查的分支 | 注册调用是否仍有求值保证 | check 中不能放必须执行的副作用 |
| 3. 对照 verify | 诊断消失后，函数调用是否保留 | 表达式仍求值，但关闭检查后失败可能无人处理 |
| 4. 追踪 ensureMsgf | 条件返回值和报告频率分别受什么控制 | 条件仍求值，普通 ensure 同一位置通常只首次报告，仍可按返回值走回退 |

现在把问题分成两行来写。第一行完成注册，第二行决定失败后程序该怎么办。以下是返回 bool 的业务函数片段，RegisterCallback 是示例占位函数。

```cpp
const bool bRegistered = RegisterCallback();
if (!bRegistered)
{
    UE_LOG(LogLesson10, Error, TEXT("Callback registration failed"));
    return false;
}
return true;
```

如果失败属于可预期情况，正常处理即可。如果很意外且有安全回退，可用 `if (!ensureMsgf(bRegistered, TEXT("Unexpected registration failure")))` 进入同样的回退。删掉 return，再继续使用未注册的状态，ensure 也救不了后续逻辑。需要每次报告时再考虑 ensureAlways，频繁失败时要评估开销。

**在 IDE 里验证。** 查找当前目标的 DO_CHECK、DO_ENSURE 与 USE_CHECKS_IN_SHIPPING，查看实际预处理结果。对比 Development 和游戏 Shipping，区分 Shipping Editor。把“表达式求值”“中断执行”“发送报告”分三列记录。上述结论来自公开文档，项目分支的宏展开尚待本地核对。

继续沿 `Engine/Source/Runtime/Core/Public/` 阅读以下文件，每个入口只回答一个问题。

| 文件 | 搜索符号 | 带走的证据 |
| --- | --- | --- |
| Logging/LogMacros.h | UE_LOG | 哪些过滤发生在输出以前？ |
| Misc/OutputDeviceRedirector.h | AddOutputDevice、FlushThreadedLogs | 谁注册接收端，何时刷新其他线程的记录？ |
| HAL/IConsoleManager.h | TAutoConsoleVariable | 谁保存实验开关，哪个线程读取？ |
| ProfilingDebugging/CpuProfilerTrace.h | TRACE_CPUPROFILER_EVENT_SCOPE | 计时作用域从哪行开始，在哪里结束？ |

## 七、调用时序图，分清请求次数与工作次数（7 分钟）

下面是下一节实验中开启去重后的预期时序。两次请求使用同一个对象和请求号。图里每条实线都对应示例中的主动调用，省略引擎内部输出细节。

```mermaid
sequenceDiagram
    participant B as BeginPlay
    participant R as Request
    participant L as 日志
    participant W as 实际计算
    B->>R: Request(42)
    R->>L: Enter 1
    R->>W: Lesson10_Work
    W-->>R: 返回结果
    R->>L: Complete 1
    R-->>B: 返回
    B->>R: Request(42)
    R->>L: Enter 2
    R->>L: Skip 2
    R-->>B: 复用本轮结果
```

请把手指停在第二个 Enter。此时你已经能证明调用发生了两次，却还不能断言计算做了两遍。把 Trace 标记放在函数入口会得到两个请求区间，放在去重分支之后才能统计实际执行的工作。**埋点位置决定了测量对象。**

## 八、工程实验，两个入口记录，一个工作区间（20 分钟）

### 1. 在空白 C++ 项目准备探针（6 分钟）

新建 Actor 子类 ALessonProbe，头文件声明 `virtual void BeginPlay() override;`。保留生成的构造函数，用下面的实现替换原 BeginPlay。只将一个实例放进单玩家测试地图，使用 Development Editor。这里把状态放在一次 BeginPlay 的局部作用域中，实验结束即丢弃。不要直接拿它管理跨关卡的真实模块。

```cpp
#include "LessonProbe.h"
#include "HAL/IConsoleManager.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

DEFINE_LOG_CATEGORY_STATIC(LogLesson10, Log, All);
static TAutoConsoleVariable<int32> CVarLessonDedupe(
    TEXT("lesson10.Dedupe"), 0, TEXT("0: run twice, 1: reuse result"));

void ALessonProbe::BeginPlay()
{
    Super::BeginPlay();
    check(IsInGameThread());
    const bool bDedupe = CVarLessonDedupe.GetValueOnGameThread() != 0;
    const FString Owner = GetPathName();
    int32 Calls = 0;
    TOptional<int32> CompletedId;
    int64 Sum = 0;
    TArray<int32> Values;
    Values.Init(7, 100000);

    auto Request = [&](int32 Id)
    {
        ++Calls;
        UE_LOG(LogLesson10, Display, TEXT("%s id=%d call=%d Enter dedupe=%d"),
            *Owner, Id, Calls, int32(bDedupe));
        if (bDedupe && CompletedId.IsSet() && CompletedId.GetValue() == Id)
        {
            UE_LOG(LogLesson10, Display, TEXT("id=%d call=%d Skip"), Id, Calls);
            return;
        }
        {
            TRACE_CPUPROFILER_EVENT_SCOPE(Lesson10_Work);
            Sum = 0;
            for (int32 Value : Values)
            {
                Sum += Value;
            }
        }
        CompletedId = Id;
        UE_LOG(LogLesson10, Display, TEXT("id=%d call=%d Complete sum=%lld"),
            Id, Calls, static_cast<long long>(Sum));
    };
    Request(42);
    Request(42);
}
```

这里的引用捕获只用于同步调用，不能直接把这个 lambda 交给稍后执行的异步任务。CompletedId 仅记住最近一次完成的请求。想一想，改为 42、43、42 会发生什么？

### 2. 先查调用者，再放开断点（4 分钟）

在编辑器 Output Log 的命令栏确认 `lesson10.Dedupe 0`，然后启动 PIE。在 ++Calls 后的语句加条件断点 `Calls == 2`，比较调用栈与两处 Request 的源码行。若优化使变量不可见，改用适合项目的调试配置或直接在第二处调用停下。蓝图版本可在 BeginPlay 后用 Sequence 两次调用同一个自定义事件，选对 Debug Object，再看断点与 Watch。

### 3. 不暂停，重新采集（6 分钟）

关闭断点，先打开 Unreal Insights 会话浏览器，使用编辑器 Trace 控件在 **进入 PIE 前** 开始采集，核对 CPU 和 Frame 通道，必要时用 `Trace.Status` 检查。测试 Actor 的工作发生在 BeginPlay，晚一步启动采集就可能错过全部事件。

先跑 A 组，停止 PIE 和采集，再在同一个编辑器进程设置 `lesson10.Dedupe 1`，重新采集 B 组。每次通过 Enter 日志核对实际开关。打开对应 .utrace，在 Timing Insights 中选中本次启动区间，在 Game Thread 上查找 Lesson10_Work。比较对应区间内的实例数，结束后恢复开关原值。

| 单个实例，单次 BeginPlay | Enter | Complete | Skip | 工作区间 | 每次完成的 Sum |
| --- | ---: | ---: | ---: | ---: | ---: |
| A 关闭去重，预期 | 2 | 2 | 0 | 2 | 700000 |
| B 开启去重，预期 | 2 | 1 | 1 | 1 | 700000 |
| A 实测 | 待填 | 待填 | 待填 | 待填 | 待填 |
| B 实测 | 待填 | 待填 | 待填 | 待填 | 待填 |

若有 Complete 却找不到区间，先查采集范围、CPU Trace 编译支持和通道。若出现四次 Enter，先按对象路径和 PIE 会话分组。若结果符合表格，只能说明少算了一次。十万个整数求和可能极快，两组日志也有差异，无法据此宣称整帧明显提速。

### 4. 回到 Android 真机（4 分钟）

在同一设备和开发包上记录包版本、进程、本轮启动标记及切关操作。用 `adb devices` 确认设备，在启动前用 `adb logcat -v threadtime` 开始保留上下文。只比较同一轮、同一进程、同一采集来源的记录。Shipping 的日志与控制台可用性取决于构建设置。

若怀疑 StartupModule 重入，把入口序号放在模块侧，再将 World 和请求号放在业务侧。若模块只进入一次、业务请求到了两次，就沿业务回调的绑定和解绑继续查。若工作确实执行两次，再对齐慢帧与等待区间，控制温度、场景和加载缓存，多次复现。没有调用栈或同步依赖证据时，保留其他原因。

## 九、如果是你，会将去重状态放在哪里？（5 分钟）

1. **每个 World 都需注册一次，能用进程级静态 bool 吗？** 画出两个世界的创建与清理时刻。状态跟随对应 World 所有者，在退出时解绑。进程级开关无法表达这两个独立生命周期。
2. **同一异步请求在第一次完成前又到达怎么办？** 只记录已完成请求会漏掉进行中的工作。至少区分未开始、进行中、成功与失败，定义谁能重试，以及后来者如何获得结果。跨线程还要明确同步方式。
3. **去重有效，卡顿却没有改善，接下来查什么？** 检查被省掉的工作是否位于慢帧关键路径，查看 GT 是否在等待其他任务，结合第 9 课的 Render、RHI、GPU 时间线继续验证。

本课验收时交出一张按对象分组的日志表、一份第二次调用栈和两组 Trace 计数。用一句话说明你排除了哪个假设，以及哪个问题还没有答案。

## 十、延伸阅读（3 分钟）

先看 [FOutputDeviceRedirector（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FOutputDeviceRedirector?application_version=5.8)，对照第 5 节的两条关系，再查断言文档。视频建议课后观看。

下列 UE 5.8 文档页面已重新核对标题与相关内容（2026-12-16）；不冒充历史原课资料。页面内附对应界面的图文，实际 UI 以本地版本为准。

- [Logging in Unreal Engine（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/logging-in-unreal-engine?application_version=5.8)：日志类别、等级、输出及过滤。
- [Asserts（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/asserts-in-unreal-engine?application_version=5.8)：三种断言族与构建配置差异。
- [Blueprint Debugging Example（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/blueprint-debugging-example-in-unreal-engine?application_version=5.8)：选择对象、断点、Watch 与调用栈的官方界面图。
- [Console Variables and Commands（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/console-variables-cplusplus-in-unreal-engine?application_version=5.8)：Console Manager、CVar 注册和访问。
- [Unreal Insights Trace Quick Start Guide（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/trace-quick-start-guide-in-unreal-engine?application_version=5.8)：启动、采集与打开 Trace 的图文教程。

官方视频：[Profiling with Purpose: Performance Lessons from a Real Unreal Project | Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=C-AjCqjKRSs) · [Epic 学习页面](https://dev.epicgames.com/community/learning/tutorials/qEzo/unreal-engine-profiling-with-purpose-performance-lessons-from-a-real-unreal-project)。发布者为 Unreal Engine 官方，公开页面标注 UE 5.6/5.7；其主题是实际项目性能定位方法。已核实公开标题、版本与描述，未逐段观看或复核视频，不引用其具体实验数据。

---

## UE_DAY 配套图文与交互实验（2026-12-17）

本课保留原架构推导版的日志接收链、断言编译配置、Trace 埋点、A/B 实验和 Android 真机排错步骤。新增两张中文 SVG 和一个无需外部依赖的交互 HTML：修改 `lesson10.Dedupe` 的教学模拟值，可比较 Enter/Work/Complete/Skip；改变日志接收端数，理解可见日志副本不必然对应两次调用；切换“检查开启/关闭”，观察模型中 `check` 与 `verify` 对包含副作用的表达式的区别。

注意：此模拟器不执行真正的 UE C++ 宏，也不读取具体项目的编译配置；实际 `check` / `verify` / `ensure` 的行为须对照 [Epic 官方 Asserts（UE 5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/asserts-in-unreal-engine?application_version=5.8)、源码预处理结果和构建设置。建议配合 [Unreal Insights 官方资料](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-insights-in-unreal-engine?application_version=5.8) 验证工作区间。对应官方视频 [Profiling with Purpose · Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=C-AjCqjKRSs) 是较接近的真实工程剖析实践，不是日志宏专项视频；不从其内容中推断本课实验的实测值。本次未编译运行 UE5.8 / Android 工程，学习掌握状态未确认。

[上一课](009-game-render-rhi-gpu-threads.md) · [进阶课程目录](../README.md) · [归档进度](../../PROGRESS.md)

[下一课 · 第 11 课](../rendering/011-rhi-render-hardware-interface.md)
