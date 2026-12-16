# 第 10 课 · 调试工具怎么选——Log、断点、check、ensure、Console、Unreal Insights

UE5 基础架构 · 工程调试 · 历史讲义重整理版  
原课日期：2026-08-17（历史记录定位）｜补录日期：2026-12-16（北京时间）  
适用版本：UE 5.8｜建议学习时间：85 分钟

> 归档说明：第 9 课的历史记录确认了第 10 课主题与日期，未取得完整历史原文。本文按该主题重新编写，沿用第 7–9 课的工程问题、结构图、源码入口、实操与复盘形式。官方文档版本已核对；示例、故障情境及实验均为原创教学设计，未经本地 UE 编译、运行或真机测量，源码调用链需在项目对应版本验证。

[上一课：Game Thread、Render Thread、RHI Thread、GPU](009-game-render-rhi-gpu-threads.md)

## 一、为什么 UE 需要这么多种调试工具？（8 分钟）

假设在编辑器点击 Play 一切正常，但 Android 开发包进入地图后偶尔黑屏，某个模块的初始化还出现重复日志。你会先用什么工具？

在小型程序里，我们往往在可疑处加断点就能解决问题。但 UE 的游戏逻辑、资源加载、任务系统、渲染线程和 GPU 互相协作；断点只能呈现一个暂停瞬间，甚至可能改变原本的并行时序。日志则能跨时间保存证据，却不能自动告诉你每个函数消耗多少毫秒。

UE 调试工具的分工来自不同的工程需求：**观察历史、检查状态、验证不变量、控制实验条件、记录时间线**。它们不是替代关系，而是观察同一个系统的不同角度。

| 我想知道什么 | 首选工具 | 能获得的证据 | 最大局限 |
| --- | --- | --- | --- |
| 发生了什么，哪一步没有执行？ | UE_LOG / Output Log | 有顺序的事件、值及错误信息 | 打印量大时会产生开销，跨线程顺序不等同于因果关系 |
| 此时变量是什么、谁调的我？ | C++ / Blueprint 断点 | 当前调用栈、局部变量、分支 | 会暂停执行、可能扰动时序 |
| 某个绝不能违反的内部条件是否成立？ | check / checkf | 尽可能早地发现逻辑错误 | 不是线上业务异常处理 |
| 有异常但有安全回退，如何记录？ | ensure / ensureMsgf | 非致命诊断及失败条件 | 不会替你完成回退 |
| 改一个开关，现象是否变化？ | Console / CVar | 可重复的 A/B 对照 | 改变参数本身也可能带来其他影响 |
| 哪一帧慢，谁在等待谁？ | stat unit → Unreal Insights | 帧、线程、耗时及已采集的事件 | 没采集的事件无法事后补出；采集会有额外开销 |

```mermaid
flowchart TD
 A["明确问题：记录版本 / 构建 / 设备 / 复现步骤"] --> B{"主要现象"}
 B -->|逻辑错误| C["Log 缩小阶段 → 断点确认调用栈"]
 B -->|内部契约失效| D["check 或 ensure + 明确业务处理"]
 B -->|画面或配置差异| E["Console / CVar 单变量 A/B"]
 B -->|卡顿| F["stat unit 初筛 → Insights 时间线"]
 C --> G["验证根因、最小修复"]
 D --> G
 E --> G
 F --> G
 G --> H["恢复原配置，重复同一测试，保留证据"]
```

图为选型示意，不是引擎源码的调用栈。

## 二、Log：让运行过程留下能串联的证据（12 分钟）

日志不是越多越好。一个有价值的日志应该能回答：哪个系统、哪个事件、哪个对象、哪个阶段、结果如何？例如模块初始化要区分「进入」「成功」「失败」，而不是只写一个 Start。

在项目 C++ 文件中可以先建立模块级类别：

```cpp
#include "CoreMinimal.h"

DEFINE_LOG_CATEGORY_STATIC(LogLesson10, Log, All);

void ObserveInit(int32 Attempt, const FString& OwnerName, bool bSuccess)
{
    UE_LOG(LogLesson10, Display,
        TEXT("Init attempt=%d owner=%s result=%s"),
        Attempt, *OwnerName, bSuccess ? TEXT("OK") : TEXT("FAIL"));
}
```

- Category：筛选系统。大型工程不要把所有长期诊断都放进 LogTemp。
- Verbosity：控制重要程度与可见性；Warning、Error 应有明确含义，不应当作普通高亮。
- 内容：输出请求 ID、阶段、结果等必要字段；不输出密钥、令牌、玩家隐私或大段资源数据。
- 编辑器：打开 Window → Output Log，并检查项目的 Saved/Logs（具体文件名受运行方式影响）。
- 使用 `log LogLesson10 verbose` 修改运行时类别过滤；前提是类别和对应输出在当前编译配置中可用。也可使用启动参数 `-LogCmds="LogLesson10 Verbose"`。

为什么不能在每个 Actor 的 Tick 里打印一次？以 500 个 Actor、60 帧/秒为教学假设，每秒会生成 30,000 条记录。字符串格式化、并发输出和 I/O 可能引入新的卡顿。优先记录状态改变，必要时采样、限频或用 Trace 记录性能。

**结合模块 StartupModule 排错：** 单个进程中函数调用次数、同一个模块实例的生命周期、PIE 多个世界、独立进程并非同一概念。若怀疑重复初始化，应同时记录进程、模块事件、调用栈及作用域。一个静态计数器只能说明它所在的存储实例累计次数；在可能并发调用时需同步，跨进程不能共享该计数，模块被重新加载时也可能重置。先查调用者，再讨论是否应幂等。

## 三、断点：从现象走回调用者（12 分钟）

日志告诉你函数出现过；断点能帮助你回答「谁调用了这个函数、我为什么进入此分支」。

### C++ 调试

1. 在空白 C++ 项目中使用 Development Editor（需要对应调试符号）。通过 Visual Studio/Rider 启动或附加到正确的 UnrealEditor 进程。
2. 在自己 Actor 的 BeginPlay 中放置断点，启动 PIE，查看调用栈和 Locals。
3. 设置条件断点，例如只关注某个测试对象，避免每一个 Actor 都停住。
4. 分别使用 Step Into、Step Over、Step Out，确认自己跨越了哪个系统边界。

若断点灰色或跳到不符合预期的行，先核对已加载二进制、符号、源码版本、进程选择、优化和 Live Coding 状态。Development 也可能因优化而无法准确逐行观察局部变量；使用适合的 DebugGame Editor 等配置进行对照，但它不等于所有引擎模块都采用 Debug。

### Blueprint 调试

- 打开测试 Blueprint，在 PIE 期间选择正确的 Debug Object 实例。
- 在 BeginPlay 或 Branch 节点添加断点，观察执行引脚；右键相关数据引脚添加 Watch。
- 查看 Call Stack / Execution Trace；注意 Watch 显示的是已执行路径计算过的值，未执行的引脚未必已有有效数据。

编辑器可以有多个 PIE 实例与运行世界；若选择错对象，即便业务代码运行，观察到的状态也可能不是你想检查的实例。

**不要用断点测真实帧耗时或证明线程竞态不存在。** 暂停本身改变时序。对偶发、难重现的问题，应结合日志、短 Trace 捕获和可复现测试。

## 四、check、verify、ensure：不是三种普通 if（15 分钟）

UE 将断言分族，是为了在开发过程中低成本地暴露工程契约错误，同时允许项目针对构建配置决定诊断行为。

| 宏 | 典型用途 | 失败效果（诊断启用时） | 表达式求值注意事项 |
| --- | --- | --- | --- |
| check / checkf | 内部不变量被破坏，不能合理继续 | 致命诊断，可能进入调试器或终止 | 禁用检查的构建不可依赖表达式执行 |
| verify / verifyf | 有必要执行的表达式，同时需要开发期断言 | 与 check 的诊断类似 | 即使检查被禁用，也保留求值 |
| ensure / ensureMsgf | 记录可恢复的异常条件 | 非致命诊断，允许后续代码继续 | 表达式始终求值；普通 ensure 通常在相同位置抑制重复报告 |
| ensureAlways / ensureAlwaysMsgf | 确有必要重复报告的可恢复异常 | 不采用普通 ensure 的一次性报告抑制机制 | 高频路径应避免造成诊断洪泛 |

UE 5.8 官方 Asserts 文档给出了 Debug、Development、Test、Shipping Editor 及 USE_CHECKS_IN_SHIPPING 等区别。通常独立 Shipping 游戏的 check 不启用，verify 仍求值；ensure 的条件仍求值，但诊断上报受配置与平台限制。分支应由业务逻辑决定，不应把改变全局构建宏当作修复。

### 两种常见陷阱

```cpp
// 错误思想：把必须执行的准备工作放进可能消失的断言。
// check(InitializeSomething());

// 更稳妥：执行操作，再处理失败。
const bool bReady = InitializeSomething();
if (!bReady)
{
    UE_LOG(LogLesson10, Error, TEXT("Required initialization failed"));
    return false;
}
```

上面是放入返回 bool 的函数体的示意；InitializeSomething 代表你自己的初始化函数，不是 UE API。

```cpp
// 教学函数：数组访问中的可恢复异常。
bool TryGetLessonValue(const TArray<int32>& Values, int32 Index, int32& OutValue)
{
    OutValue = 0;
    if (!ensureMsgf(Values.IsValidIndex(Index),
        TEXT("Index=%d Num=%d is invalid"), Index, Values.Num()))
    {
        return false;
    }

    OutValue = Values[Index];
    return true;
}
```

若调用的 Index 不合法，预期条件求值失败并走安全回退，不会访问非法元素；开启诊断时，ensure 可能触发诊断或调试器停顿。对于本来就可能发生的用户输入错误，应直接使用 if 和正常错误处理，不要无意义触发 ensure。

check 也不是对外部输入的校验机制。错误的外部资源、文件缺失、网络失败等均可能是正常失败路径，需保留明确处理及返回结果。反过来，内部明确要求只能在 GT 调用的函数，可以用 `check(IsInGameThread())` 作为开发期契约，但它也不负责线程同步。

## 五、Console 与 CVar：把猜测变成可控试验（10 分钟）

Console Command 是可触发某种行为的命令；Console Variable (CVar) 是可查询或调整的状态值。分离诊断配置与业务源码，有助于不重新编译就做运行时对照。

```cpp
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarLessonDebug(
    TEXT("lesson10.Debug"),
    0,
    TEXT("Enable lesson debug messages: 0=off, 1=on."),
    ECVF_Default);
```

在项目自己的 GT 函数中用 `CVarLessonDebug.GetValueOnGameThread()` 获取值。先输入 `lesson10.Debug` 看状态，再使用 `lesson10.Debug 1` 开启实验，完成后恢复为 0。示例仅注册开关；需要你在目标诊断分支中读取并使用它才会有效果。跨线程读写和回调时机须按该类型的约定处理，不把普通变量和 CVar 都理解为无条件线程安全。

实际控制台功能取决于构建、平台和注册选项。不能因为 Development 能执行就假设 Shipping 一样；不要向正式用户暴露管理或未经授权的调试功能。

例：第 9 课发现 GPU 时间偏高。在固定地图、相机、画质和设备的情况下调整实际渲染分辨率，并用 `stat unit` 比较结果。先保存原值，再做高低两组，最后恢复。若动态分辨率或后端限制改变了实际渲染尺寸，则不能把变量值直接当成实验成功的证据。

## 六、Unreal Insights：从当前帧走向时间线（15 分钟）

第 9 课已经解释了 Game、Draw、RHIT、GPU 的职责差异。假如每隔几秒就突然卡一次，日志也没有 Error，这时重要的不是逐行断点，而是找出慢帧附近有哪些耗时工作以及等待关系。

```mermaid
flowchart LR
 A["Game / Render / 其他线程"] --> B["Trace 事件记录：时间、线程、事件类别"]
 B --> C["Trace Store 或 trace 文件"]
 C --> D["Unreal Insights / Timing Insights"]
 D --> E["选中慢帧 → 查线程区域 → 分析耗时或等待"]
 E --> F["提出假设 → 控制变量修改 → 再采集"]
```

这是数据流示意；GPU、任务、内存等具体通道及事件格式随版本、平台与配置而异。

实操：

1. 按 Epic Trace Quick Start 打开 Unreal Insights（Tools → Unreal Insights，或运行 Engine/Binaries/Win64/UnrealInsights.exe）。
2. 通过编辑器 Trace 入口开始记录，或按对应文档从游戏进程启动 Trace；确认 CPU、Frame 等必要通道开启；通过 `Trace.Status` 核对实际状态（命令可用时）。
3. 在固定测试场景运行约 10–20 秒并重复触发一次待检查行为，停止记录，再打开对应会话或 .utrace 文件。
4. 在 Timing Insights 的 Frames 中选定慢帧，放大到线程时间线。观察区段耗时、嵌套关系、是否有任务等待、是否与加载或自定义事件接近。
5. 若 CPU 事件根本未记录或者 GPU 轨道不可用，先调整采集条件，而不是从空白轨道推断耗时为零。

给自己的一次业务操作增加 CPU scope（原理实验，未编译）：

```cpp
#include "ProfilingDebugging/CpuProfilerTrace.h"

void ProfileLessonWork(const TArray<int32>& Values, int64& OutSum)
{
    TRACE_CPUPROFILER_EVENT_SCOPE(Lesson10_TestWork);
    OutSum = 0;
    for (int32 Value : Values)
    {
        OutSum += Value;
    }
}
```

该 scope 只是标记执行范围，需编译支持和启用相应 Trace 通道才能看到；不要每次循环都创建新名称或插入大量不必要事件。实验可使用两个不同规模的数组（例如 1 万及 10 万个小整数），保持分配与输入条件一致，记录多次稳定运行，不预设具体毫秒数。结果必须参与可观察的后续行为，避免无用计算被优化掉。

## 七、源码研读与 Android 工程排错（8 分钟）

先在对应项目引擎源码中沿这些检索入口找实现，不要求一次读完。路径为 UE 常见源码布局；断言路径由公开文档明确给出，其余为建议本地 IDE 检索入口，未逐行核实 UE 5.8 或项目分支函数体。

| 入口 | 阅读位置或搜索符号 | 重点 |
| --- | --- | --- |
| UE_LOG | Runtime/Core/Public/Logging/LogMacros.h | 编译期过滤、格式化、类别、输出 |
| check / verify / ensure | Runtime/Core/Public/Misc/AssertionMacros.h | 条件求值、编译开关、失败行为 |
| IConsoleManager | Runtime/Core/Public/HAL/IConsoleManager.h | 注册、读取、命令与变量的区别 |
| TRACE_CPUPROFILER_EVENT_SCOPE | Runtime/Core/Public/ProfilingDebugging/CpuProfilerTrace.h | scope 到 Trace 事件的边界 |
| FOutputDevice / 日志重定向 | 搜索 FOutputDeviceRedirector | 日志如何交给不同输出设施，而非假设总能写到文件 |

### 案例：Android 开发包某模块未初始化

1. 先保存设备型号、包版本、构建配置、后端和复现时刻。使用 `adb devices` 确认连接，`adb logcat -v threadtime` 采集相关日志；根据设备支持情况按 PID 或实际 Tag 过滤，保留崩溃上下文。
2. 对照初始化请求、资源检查、初始化完成三处日志，区分「没进入函数」「进入但失败」「成功后又出现问题」。
3. 若能稳定复现并具有匹配的原生符号/调试能力，用原生断点或调用栈缩小根因；没有匹配符号先完成符号确认，不能用错误版本解释地址。
4. 若仅表现为卡顿，采集支持的 Android Insights Trace，并与设备温度、帧率限制和场景控制条件对照。
5. Shipping 包日志可能按项目 TargetRules 与引擎编译设置裁剪，控制台也可能关闭；先用 Development 复现，再按项目发布策略维护必要诊断。不能简单把无输出推断为代码没运行，正式包也不应永久全量开启调试信息。

## 八、综合实践与复盘（5 分钟）

新建一个独立测试 Actor，选择一个安全的可恢复异常（例如数组下标非法），记录一次日志，并在编辑器里通过断点验证调用者。再用 CVar 控制诊断输出，比较开关前后，并做一次短 Trace，找到自己的 CPU scope。**不要在正在开发的业务包上故意触发致命 check。** 如需体验 check，在可以随时重启的独立测试项目进行。

| 证据 | 实测记录（学习者填写） |
| --- | --- |
| 日志中的模块、阶段、结果 | 待测 |
| 断点停下时的调用栈、对象 | 待测 |
| ensure 条件为 false 后是否安全返回 | 待测 |
| CVar 开关改变了什么、是否复原 | 待测 |
| Trace 中找到的 scope 及耗时、线程 | 待测 |

复盘题：

1. 为什么打断点不能直接测性能？为什么高频日志可能制造新的问题？
2. 为什么不能写 check(必须执行的业务函数)？verify 与它有什么不同？
3. ensure 失败之后为什么仍要显式安全返回？
4. 如果 Android Development 有日志，Shipping 没有，应该先查什么？
5. stat unit 中 Game 较高，Insights 中 GT 却大段在等待，能否立即断定 GT 的业务代码太复杂？
6. 选择一次最近遇到的工程故障，列出你会先收集的三种证据以及它们如何相互验证。

验收标准：能用自己的话讲清六类工具的使用边界，复现一次可恢复错误并记录证据，完成一组可恢复的 CVar 对照，最终在 Trace 时间线中定位一次自定义工作。学习完成状态需用户实际验证，不随课程发布自动勾选。

## 九、Epic 官方学习资源

下列 UE 5.8 文档页面已重新核对标题与相关内容（2026-12-16）；不冒充历史原课资料。页面内附对应界面的图文，实际 UI 以本地版本为准。

- [Logging in Unreal Engine（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/logging-in-unreal-engine?application_version=5.8)：日志类别、等级、输出及过滤。
- [Asserts（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/asserts-in-unreal-engine?application_version=5.8)：三种断言族与构建配置差异。
- [Blueprint Debugging Example（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/blueprint-debugging-example-in-unreal-engine?application_version=5.8)：选择对象、断点、Watch 与调用栈的官方界面图。
- [Console Variables and Commands（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/console-variables-cplusplus-in-unreal-engine?application_version=5.8)：Console Manager、CVar 注册和访问。
- [Unreal Insights Trace Quick Start Guide（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/trace-quick-start-guide-in-unreal-engine?application_version=5.8)：启动、采集与打开 Trace 的图文教程。

官方视频：[Profiling with Purpose: Performance Lessons from a Real Unreal Project | Unreal Fest Stockholm 2025](https://www.youtube.com/watch?v=C-AjCqjKRSs) · [Epic 学习页面](https://dev.epicgames.com/community/learning/tutorials/qEzo/unreal-engine-profiling-with-purpose-performance-lessons-from-a-real-unreal-project)。发布者为 Unreal Engine 官方，公开页面标注 UE 5.6/5.7；其主题是实际项目性能定位方法。已核实公开标题、版本与描述，未逐段观看或复核视频，不引用其具体实验数据。

---

**今天的结论：调试的核心是用成本合适的工具缩小不确定性。从现象到证据、假设、实验，再验证修复。会选择工具，比会背所有命令更重要。**
