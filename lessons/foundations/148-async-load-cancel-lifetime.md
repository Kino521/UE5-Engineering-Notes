# 第148课 · 背包还没加载完，玩家就关闭了界面，异步回调应该交给谁？

[课程目录](../README.md) · [上一课：首开卡顿归因](147-insights-first-use-hitch.md) · [第18课：列表图标错位](018-async-icon.md) · [第134课：资源退出生命周期](../packaging/134-pak-unmount-lifecycle.md)

UE5.8 · 2027-01-02 · 85 分钟主动学习（编译、部署另计）。

## 背包不再卡了，却出现了更奇怪的问题（10 分钟）

上一课的 200ms 是教学假设。现在我们把展厅纪念品图标改为异步加载，背包立即显示占位，动画可以继续。玩家却在图标回来之前关掉背包，并马上打开第二次。这一次他选中的是蓝色纪念品。

假设这两次请求共享同一个仍被 PlayerController 持有的 Widget：

| 相对时间（假设） | 事件 | 当前显示意图 |
| --- | --- | --- |
| 0ms | 请求 A：黄铜 | A |
| 20ms | 关闭背包 | 无 |
| 30ms | 重新打开，请求 B：蓝色 | B |
| 45ms | B 完成 | B |
| 160ms | A 的旧业务结果到达 | 仍是 B |

先别看答案。只检查 Widget 指针是否有效，160ms 会显示哪一种颜色？如果 A 和 B 都请求同一个路径，但背包会话不同，比较路径能不能解决？

![图1：异步结果与业务会话，自绘时序图，非真实截图](../../assets/advanced/148-async-request-ownership.svg)

**本课唯一核心：异步加载把资源生产者与消费者的生命周期分开；资源就绪并不自动授予回调修改当前业务状态的权利。** 第18课已经介绍了列表绑定编号。本课进一步读 Handle 的状态、取消和 GC 保活边界，并把它们应用到完整界面会话，而不是重新讲软引用入门。

## 从零发明请求凭证（15 分钟）

同步函数可以直接返回 Texture，因为调用者在等待它。异步函数返回时，资产还可能没准备好。假如让你设计 API，你至少需要两个东西：一份表示未来工作的凭证，以及一条完成通知。调用者可以不再需要结果，其他系统却可能仍然需要相同的资源。所以不宜把每个界面的关闭直接等价于终止整个加载器。

在 5.8 的公开类型中，FStreamableManager 是 FGCObject 派生的普通 C++ 类型，FStreamableHandle 是由 TSharedPtr 管理的普通 C++ 类型，而 Texture 和 Widget 是 UObject。三者不是一种所有权体系。可使用 UAssetManager::GetStreamableManager() 取得已有的长期管理器，不为每次打开界面临时构造一个管理器。

~~~mermaid
flowchart TD
    A["当前背包会话：generation"] --> B["软引用路径"]
    B --> C["FStreamableManager"]
    C --> D["FStreamableHandle：请求凭证"]
    C --> E["共享 Package 加载 / IO"]
    E --> F["UObject 结果"]
    F --> G["完成通知"]
    D -.->|"活跃句柄的资源保活"| F
    G --> H{"弱引用有效且会话编号匹配？"}
    H -->|"否"| X["拒绝提交"]
    H -->|"是"| I{"纹理有效？"}
    I -->|"否"| J["保留占位并记失败"]
    I -->|"是"| K["先保存强引用，再绑定 Brush"]
~~~

图2：请求、生产与提交的职责图，非逐行调用栈。不同请求可能共用底层资源准备；不能从逻辑句柄推断一一对应的磁盘读。

把这个系统拆成三个状态机：

| 层 | 要回答的问题 | 示例 |
| --- | --- | --- |
| 加载请求 | 还在等吗？完成、取消或释放了？ | Handle |
| 资源对象 | 资产是否成功解析？谁在保活？ | Texture UObject |
| 业务会话 | 结果仍然属于这次打开吗？ | Generation + bOpen |

三个判断必须独立。Handle 完成不等于成功（失败对象仍可为 null），也不保证完成委托已经消费。Widget 没被 GC 不等于还显示在屏幕上。软路径相同不等于同一请求。

### Cancel 与 Release 是一回事吗？

根据 5.8 FStreamableHandle API（文末链接），CancelHandle 会释放本请求并阻止它的完成通知，即使通知已经排入延迟队列；绑定的取消通知可能随取消执行。它不是跨系统撤销事务：已运行的业务回调、另行派发的任务、其他 Handle 与共享底层读取不因此全部撤销。ReleaseHandle 表示不再需要句柄保活；若完成通知尚未执行，释放可能延至通知后。不要用 ReleaseHandle 或 Reset 代替业务取消。

| 操作 | 意义 | 不保证 |
| --- | --- | --- |
| CancelHandle | 取消本请求并抑制其完成通知 | 物理 IO 立即停止、撤回已写 UI |
| ReleaseHandle | 放弃请求的资源保活责任 | 立即卸载资产、一定不回调 |
| TSharedPtr::Reset | 放弃当前 C++ 共享引用 | 其他持有者也放弃、UObject 立刻回收 |
| HasLoadCompleted | 加载流程已完成 | 每项加载成功、通知已执行 |
| GetLoadedAsset / Soft.Get | 取得已解析对象 | 当前会话仍需要它 |
| TWeakObjectPtr::Get | 在 GT 检查对象仍有效 | 控件仍打开、结果归属正确 |

bManageActiveHandle=true 时，管理器还会持有句柄，必须按设计显式释放。这个背包由调用者管理，故使用 false。bStartStalled=true 允许先保存句柄，再启动加载，避免将接收返回值与启动工作混在一起；它不是暂停已运行 IO 的按钮。

**为什么先令旧会话失效，再调用 Cancel？** 因为取消本身也可能调用业务代码。先递增 Generation、标记关闭、移出旧 Handle，任何重入观察到的都不再是旧会话。切忌过期回调一进门就 Reset 当前 Pending，否则会误释放新请求。

## GC 与资源交接（15 分钟）

回想第17课和第140课：C++ shared pointer 不是 UObject 反射强引用。Manager 通过 GC 引用收集机制参与资源保活；活动 Handle 维持相关加载资产。软引用只记录可按需解析的对象路径，不单独保活；弱引用用于观察接收者仍有效。加载结束后，由仍然可达的 Widget 用 UPROPERTY(Transient) TObjectPtr 保存纹理，再将它绑定到 Image 的 Brush，然后释放 Handle。也可在更长生命周期的缓存服务中保存资产，但要有预算和淘汰策略。

~~~mermaid
sequenceDiagram
    participant UI as 背包会话（GT）
    participant M as StreamableManager
    participant L as 加载系统
    UI->>M: A（编号1）
    M->>L: 请求黄铜
    UI->>UI: 关闭，编号2，移出旧Handle
    UI->>M: Cancel A
    UI->>M: B（编号3）
    M->>L: 请求蓝色
    L-->>M: B完成
    M-->>UI: B通知
    UI->>UI: 校验编号3、强引用、绑定
    Note over UI,M: A的Handle通知应被取消抑制
    Note over UI,L: 若另行派发的旧业务结果到达，编号1必须拒绝
~~~

图3：正常取消与业务防线，时序为教学模型。它不声称 UE 会在有效取消后照常调用 A 的完成委托。

当关闭时，显式清除 Brush 和业务强引用。如果别的界面、缓存、Package 依赖、编辑器或活动 Handle 仍持有纹理，GC 不会因此立即回收。即使 UObject 被回收，GPU 资源释放仍有渲染侧完成边界（第123、134课）。不要每次关背包都强制 GC 或 FlushRenderingCommands。

## Rider：从公开接口追向实现（20 分钟）

以 Engine/Source/Runtime/ 为相对根目录。以下入口以 5.8 官方 API 为导航；当前没有读取授权的 5.8 私有实现，需在你的源码分支确认实际调用栈、线程检查、延迟队列和版本差异。

| 文件 | 入口、要观察的证据 |
| --- | --- |
| Engine/Classes/Engine/AssetManager.h | UAssetManager::GetStreamableManager，管理器生命周期 |
| Engine/Classes/Engine/StreamableManager.h | RequestAsyncLoad 重载、FStreamableHandle、RequestedAssets、ManagedActiveHandles |
| Engine/Private/StreamableManager.cpp | RequestAsyncLoad、StartStalledHandle、CancelHandle、ReleaseHandle、ExecuteDelegate、AddReferencedObjects |
| CoreUObject/Public/UObject/SoftObjectPtr.h | TSoftObjectPtr::Get、ToSoftObjectPath；路径和对象身份的关系 |
| CoreUObject/Public/UObject/WeakObjectPtrTemplates.h | TWeakObjectPtr::Get；不要把裸 this 带到延迟回调 |
| UMG/Public/Blueprint/UserWidget.h | NativeDestruct；Slate 生命周期与 UObject 生命周期不同 |
| UMG/Private/UserWidget.cpp | NativeDestruct、RemoveFromParent（本地导航） |
| UMG/Private/Components/Image.cpp | SetBrushFromTexture / SetBrush（本地导航） |

先给请求、启动、取消、通知各设一个断点；比较同一路径的两个 Handle，记录各自地址和 DebugName，再观察 Manager 内同一路径的记录、是否复用加载请求以及完成委托何时被安排。再查 AddReferencedObjects 如何把活跃资源交给引用收集器。不要事先写死 AsyncLoading2 或 IO 路径；第132课已区分普通文件与 Package 路线。缓存命中甚至可能不产生读盘。官方类页确认 ExecuteDelegate 与延迟通知队列有关；断点观察不能替代无断点性能测量。

## 动手：同一个 Widget 两次打开（20 分钟）

创建 Development 独立 C++ 工程，准备两张自制 Texture2D（黄铜 A、蓝色 B），确认 Cook 包含两者；初始 Image 不硬引用目标纹理。创建 UUserWidget 派生类 UBag148，再创建其蓝图子类 WBP_Bag148，在 Designer 添加名为 Icon 的 Image，勾选 Is Variable。Build.cs 在依赖列表加入 Core、CoreUObject、Engine、UMG、SlateCore。使用现有测试 PlayerController 持有 Widget 变量，使关闭后 UObject 仍存活；用测试输入 1/2 分别打开 A/B，关闭键直接调用 CloseBag（内部已做 RemoveFromParent）。若改为 SetVisibility 隐藏而非移除，应在自定义隐藏入口先调用 InvalidateSession（私有 C++ 方法）；不要仅依赖 NativeDestruct。添加到视口之后调用 OpenIcon；连续在同一对象上请求可不重建。

<details><summary>完整最小 C++（两个文件，未在 UE 编译）</summary>

Bag148.h（生成头放最后；同模块使用，跨模块加项目 API 宏）：

~~~cpp
#pragma once
#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Engine/Texture2D.h"
#include "Engine/StreamableManager.h"
#include "Bag148.generated.h"

class UImage;

UCLASS(Abstract)
class UBag148 : public UUserWidget
{
    GENERATED_BODY()

public:
    UFUNCTION(BlueprintCallable, Category="Bag148")
    void OpenIcon(TSoftObjectPtr<UTexture2D> Source);

    UFUNCTION(BlueprintCallable, Category="Bag148")
    void CloseBag();

protected:
    virtual void NativeDestruct() override;

    UPROPERTY(meta=(BindWidget))
    TObjectPtr<UImage> Icon;

private:
    UPROPERTY(Transient)
    TObjectPtr<UTexture2D> Displayed;

    TSharedPtr<FStreamableHandle> Pending;
    uint64 Generation = 0;
    bool bOpen = false;
    void InvalidateSession();
    void ApplyLoaded(uint64 Ticket, TSoftObjectPtr<UTexture2D> Source);
};
~~~

Bag148.cpp：

~~~cpp
#include "Bag148.h"
#include "Components/Image.h"
#include "Engine/AssetManager.h"
#include "Styling/SlateBrush.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"

void UBag148::InvalidateSession()
{
    check(IsInGameThread());
    ++Generation;
    bOpen = false;
    auto Old = MoveTemp(Pending);
    if (IsValid(Icon.Get())) Icon->SetBrush(FSlateBrush{});
    Displayed = nullptr;
    if (Old) Old->CancelHandle();
    TRACE_BOOKMARK(TEXT("Bag148.Invalidate #%llu"),
        static_cast<unsigned long long>(Generation));
}

void UBag148::CloseBag()
{
    InvalidateSession();
    RemoveFromParent();
}

void UBag148::NativeDestruct()
{
    InvalidateSession(); // 安全网；可能不止一次
    Super::NativeDestruct();
}

void UBag148::OpenIcon(TSoftObjectPtr<UTexture2D> Source)
{
    check(IsInGameThread());
    InvalidateSession();
    if (!IsValid(Icon.Get()) || Source.IsNull())
    {
        UE_LOG(LogTemp, Warning, TEXT("Bag148 invalid input"));
        return;
    }
    bOpen = true;
    const uint64 Ticket = Generation;
    TWeakObjectPtr<UBag148> WeakThis(this);
    TRACE_BOOKMARK(TEXT("Bag148.Request #%llu"),
        static_cast<unsigned long long>(Ticket));

    // 先获得 stalled handle，再启动。无 manager 长期托管。
    auto NewHandle = UAssetManager::GetStreamableManager().RequestAsyncLoad(
        Source.ToSoftObjectPath(),
        FStreamableDelegate::CreateLambda([WeakThis, Ticket, Source]()
        {
            check(IsInGameThread());
            if (UBag148* Self = WeakThis.Get())
                Self->ApplyLoaded(Ticket, Source);
        }),
        FStreamableManager::DefaultAsyncLoadPriority,
        false, true, TEXT("Bag148.Icon"));

    if (!NewHandle || !NewHandle->IsActive())
    {
        UE_LOG(LogTemp, Warning, TEXT("Bag148 request failed: %s"),
            *Source.ToSoftObjectPath().ToString());
        return;
    }
    Pending = NewHandle;
    NewHandle->StartStalledHandle();
}

void UBag148::ApplyLoaded(
    uint64 Ticket, TSoftObjectPtr<UTexture2D> Source)
{
    check(IsInGameThread());
    TRACE_CPUPROFILER_EVENT_SCOPE(Bag148_ApplyLoaded);
    // 任何对 Pending、Brush 的写入都必须位于校验之后。
    if (!bOpen || Ticket != Generation)
    {
        UE_LOG(LogTemp, Display, TEXT("Bag148 stale result ignored"));
        return;
    }

    auto Completed = MoveTemp(Pending);
    if (UTexture2D* Loaded = Source.Get();
        IsValid(Loaded) && IsValid(Icon.Get()))
    {
        Displayed = Loaded;
        Icon->SetBrushFromTexture(Loaded, false);
        TRACE_BOOKMARK(TEXT("Bag148.BrushAssigned #%llu"),
            static_cast<unsigned long long>(Ticket));
    }
    else
    {
        UE_LOG(LogTemp, Warning, TEXT("Bag148 missing: %s"),
            *Source.ToSoftObjectPath().ToString());
    }
    if (Completed) Completed->ReleaseHandle();
}
~~~

约束：所有业务入口、回调和 UI 写入在 GT；示例不绑定会重入业务的 CancelDelegate，也不在 SetBrush 中引入业务重入；生产封装如另行派发到其他线程，必须回到 GT 再解析弱引用、检查代次、提交。若有自定义重入点，跨调用后重新核对代次再写状态。空结果保持空 Brush（可替换为常驻占位图），日志用于观察失败；不偷偷同步补加载。示例不把 Handle 的 shared pointer 捕获进自身委托，避免引用环。Request 失败仍可由用户关闭或重试；项目可显式扩展 Loading/Ready/Failed 状态和重试策略。

</details>

Blueprint 接线：BeginPlay Create Widget（保存变量）；键1 Add to Viewport（若不在视口）→ Open Icon（软引用 A）；键2 同样传 B；键3 Close Bag。保持同一 Widget 引用，不每次 Create Widget。用日志及第147课 Trace 记录 Request/Invalidate/BrushAssigned。真实取消若成功，A 的完成委托不会出现，这不是 Generation 保护无效。

### 必须做一组不依赖 IO 快慢的反例

在独立测试 BP 中用预加载且强持有的两张图模拟下游业务通知，不走已被取消的 Handle。建立 CurrentGeneration（Integer64）、bOpen、图标变量；发 A 时递增编号并记录 TicketA，关闭时递增并标记 false，再打开 B 递增并记录 TicketB。用两个一次性 Timer by Event：45ms 尝试提交 B，160ms 尝试提交 A；两次均调用 ApplySimulated(Ticket, Texture)，先比较 bOpen 和编号，再写 Image。Timer 延迟只是实验参数，实际帧调度可能改变时间；若完成顺序不符，改为手动按键先提交 B、再提交 A，得到确定顺序。不要复用同一个 TimerHandle 覆盖另一计时器。比较只检查 IsValid 与完整检查的结果。这是模拟已排队业务工作，不是故意绕过真实 Cancel 的合同。

| 对照组 | 唯一变化 | 预期 / 如何推翻 |
| --- | --- | --- |
| A | 只检查接收者有效 | 旧 A 覆盖 B；若对象已销毁，则实验未保持复用前提 |
| B | 增加编号和 bOpen | B 保留；若旧编号仍写入，查旁路提交点 |
| C | 真实加载途中关闭 | Cancel 抑制未执行的本 Handle 完成通知；若仍看到 A，区分已执行、其他 Handle、另行派发 |
| D | 已加载的 A，同一事件立即关闭 | 检查延迟队列取消；若通知已运行，不能当作 Cancel 失效 |
| E | A→B→A，模拟第一份 A 晚到 | 路径相同但编号不同，旧 A 仍拒绝 |
| F | 当前路径故意无效（仅测试） | 不出现旧图、不退回同步加载；记录 null 或请求失败 |
| G | 两个独立消费者请求同一纹理，只取消一个 | 另一消费者不应被本请求取消所误伤；不能推断磁盘读次数 |
| H | 关闭后比较保留 / 清除缓存强引用 | 可达性不同；实际回收需观察引用链及 GC，不是即时内存下降 |

这些是预测，未在 UE 实测。离线逻辑仅验证会话提交规则；不能替代引擎委托、GC 或 IO 验收。

## 安卓真机与复盘（5 分钟）

使用 Development 包和自制资产，在同一设备上快速开关 30 次（实验次数，不是性能数据）。把日志中的 Widget、Ticket、CurrentGeneration、路径、Handle 状态、提交结果与 Insights 中的 Request / Invalidate / BrushAssigned 对齐。先验证正确性，再比较第147课最长 Game Frame 和点击到 BrushAssigned 的时间；后者不等于真实可见时间。测量冷、热进程、缓存、设备温度及构建版本；iOS 同样须单独验证。若路径在编辑器可用而包内为空，先检查 Cook、Chunk、挂载；若对象加载正确但 UI 不对，检查绑定、旧回调、Brush 或 Retainer 更新；若 UI 已正确绑定而仍首显慢，继续查第146课 PSO、上传与渲染边界。

记录：设备 / 构建 / 会话编号 / 请求路径 / 是否取消 / 是否完成 / 是否提交 / 当前图标 / 最长帧 / GC 引用来源。所有真实数据待填写，用户掌握未确认。

复盘题：

1. Widget 被 PlayerController 缓存，RemoveFromParent 之后为什么弱引用可能有效？
2. 为什么 CancelHandle 必须和会话失效配合？ReleaseHandle 为什么不能用来保证没有完成通知？
3. HasLoadCompleted=true、GetLoadedAsset=null 是否矛盾？
4. 为什么先赋值 Displayed 再释放 Handle？谁给 UObject 保活？
5. 两个业务请求同一资源，取消一个为什么不能假定磁盘 IO 一定结束？
6. 日志显示 BrushAssigned，能否证明 GPU 已呈现？如果旧请求没有回调，怎样独立验证编号防线？

交付：一段 A→关闭→B 的日志，确定顺序的反例，真实取消对照、引用链和冷/热 Trace。下一课可继续探讨多个界面共用同一预加载缓存时的所有权与内存预算（实际课号按仓库实时状态）。

<details><summary>官方资料（2027-01-02 核实，固定 UE5.8）</summary>

- [Asynchronous Asset Loading 5.8](https://dev.epicgames.com/documentation/unreal-engine/asynchronous-asset-loading-in-unreal-engine?application_version=5.8)：软引用与 Streamable 请求。
- [RequestAsyncLoad 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableManager/RequestAsyncLoad?application_version=5.8)：重载、完成委托、托管与 stalled 参数。
- [FStreamableHandle 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableHandle?application_version=5.8)：Cancel、StartStalled、完成/成功与延迟通知；[ReleaseHandle 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableHandle/ReleaseHandle?application_version=5.8)：释放边界。
- [FStreamableManager 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableManager?application_version=5.8)、[UAssetManager 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UAssetManager?application_version=5.8)：FGCObject、AddReferencedObjects 与全局管理器。
- [Object Pointers 5.8](https://dev.epicgames.com/documentation/unreal-engine/object-pointers-in-unreal-engine?application_version=5.8)、[UUserWidget 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UUserWidget?application_version=5.8)：GC 引用与控件入口。
- [Asset Manager Explained | Inside Unreal](https://www.youtube.com/watch?v=9MGHBU5eNu0)：Unreal Engine 官方频道，2021-02-16，Ben Zeigler。建议 10:00 Blueprint、16:58 C++、20:30 加载实践；已核实标题、频道、简介及章节，未完整观看。是相关的资产管理官方课程，不是 UE5.8 CancelHandle 源码专项。

CancelHandle、StartStalledHandle、GetStreamableManager、NativeDestruct 独立页未打开，以 5.8 对应类页核实。完整私有源码、UE 编译、Blueprint、Trace、GC 与 Android/iOS 均未实测；图为自绘，未实际浏览器渲染，Mermaid 尚未实际渲染。无性能实测数字。

</details>
