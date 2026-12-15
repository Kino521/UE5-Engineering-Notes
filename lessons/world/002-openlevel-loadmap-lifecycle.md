# 关卡专题 W02 · OpenLevel 与 LoadMap：为什么切关要重建游戏世界？

2026-12-15（北京时间） · 关卡专题 02/06 · UE 5.8 · 85 分钟

[上一课 W01：UWorld、ULevel 与关卡加载架构：为什么打开地图不等于游戏已经开始？](001-world-level-loading-architecture.md) · [下一课 W03：Seamless Travel：多人切关如何保留连接与状态？](003-seamless-travel-network-lifecycle.md)

> 核实边界：本文以 UE 5.8 官方公开 API 声明与可读官方资料为准。未取得完整对应版本引擎实现，源码路径是研读入口，流程图是教学模型，实际函数调用顺序和平台分支需本地核实。练习、工程复现、示例日志与模拟数据为原创教学设计，未在 UE 编辑器或 Android 设备编译/实测；菜单为建议操作路线，不是已验证截图。公开案例的核实范围见文末。每课建议用时包含实践步骤。

## 一、问题：切关不是更换一张背景图（10 分钟）

上一课区分了 World、Level 和 Package。现在假设玩家在 LabA 中发起 OpenLevel 去 LabB；UI 正显示加载中，旧场景还有 Timer、网络请求回调、物理对象和渲染数据。若直接把新的场景数据覆盖到旧 World，旧 Actor 何时停用？旧的回调指向谁？新 GameMode 如何确定玩法规则？新旧场景是否会被同一轮 Tick 同时推进？

引擎把普通地图切换设计成**由引擎协调的 World 生命周期过渡**。切换不是每个业务对象自行决定何时销毁，也不是一次简单的文件读取。历史工程矛盾是完整场景重建、对象生命周期、玩家初始化与引擎主循环必须协调；这个解释是工程推导，不是 Epic 历史发布记录。

代价是普通切关会经历不可交互阶段，可能出现同步等待、资源峰值、初始化开销。设计目标不是保证无卡顿，而是保证生命周期边界可管理。

## 二、请求与执行：为什么 OpenLevel 返回 void（15 分钟）

OpenLevel 用 WorldContextObject 指定发起请求的世界，以 LevelName、Options、bAbsolute 描述目的地与 travel URL 选项。它并不返回新的 World。bAbsolute 涉及 URL 选项继承，不表示文件绝对路径，也不代表强制立即执行。对地图使用完整逻辑包名（如 /Game/Maps/LabB）比同名短名更明确；也可用 Open Level (by Object Reference) 表达软引用目标。两者都不能代替 Cook 验证。

~~~mermaid
flowchart TD
    A["OpenLevel / WorldContextObject"] --> B["SetClientTravel：记录目标"]
    B --> C["TickWorldTravel：引擎处理 travel"]
    C --> D["Browse：解析 URL / 选择路径"]
    D --> E["普通本地 LoadMap"]
    D --> N["网络连接或其他 travel 路线"]
    E --> F["旧 World 结束与清理"]
    E --> G["目标 Package / UWorld 获取"]
    F --> H["上下文关联与新 World 初始化"]
    G --> H
    H --> I["建立玩法框架，初始化 Actor"]
    I --> J["Gameplay 开始"]
    J --> K["业务 Ready 验证"]
~~~

仅为普通本地非无缝切关的阶段模型，不是 5.8 的逐行调用栈；实际清理、加载委托、GC、联网及 PIE 分支相互穿插。UEngine::Browse、SetClientTravel、TickWorldTravel、LoadMap 的声明已核实。在本地 IDE 单步确认真正的分支，而不要将这些框当成同步函数固定顺序。

## 三、从旧 World 到新 World（15 分钟）

| 阶段 | 谁负责 | 典型风险 |
| --- | --- | --- |
| 请求 | 游戏代码、GameplayStatics | 重复点按钮、URL 错误 |
| 决策 | UEngine / FWorldContext | PIE World 选错、联网状态误判 |
| 旧 World 退出 | 引擎、World、Actor | Timer/异步回调仍访问旧 Actor |
| 资源与 World 初始化 | Package loader、UWorld | Cook 缺失、内存峰值、I/O/反序列化 |
| Actor 与玩法初始化 | UWorld、ULevel、GameMode、Controller | 组件未 ready、依赖顺序错误 |
| 游戏可交互 | 业务状态机 | UI 过早撤销、镜头或 Pawn 未就绪 |

### 退出不是内存立刻归零

AActor::EndPlay 是退出玩法的时机。此处适合解除委托绑定、取消不再需要的请求、释放业务持有的句柄。UObject 后续可能因 GC 才回收；渲染端资源还可能等待线程/GPU 完成。结合第 123 课 Fence 理解：Gameplay 可用性、UObject 存活与 GPU 资源存活不是一回事。

避免把 World A 的 Actor 强引用存在 GameInstance 中并用于 World B。长寿命服务保存纯数据/稳定标识，切关后重新查找当前对象；TWeakObjectPtr 只能减弱 GC 持有关系，回调仍需判断有效性和所属世界/请求代次。

### Actor 初始化和框架职责

磁盘加载 Actor 会经历 PostLoad 等对象恢复阶段；组件的注册与初始化、Pre/PostInitializeComponents、BeginPlay 需要对应环境。GameMode 权威端决定规则与玩家启动，GameState 向网络参与者提供相应状态，PlayerController 管理控制关系，Pawn 是可被控制对象。不要依赖不同 Actor BeginPlay 的偶然顺序；网络客户端也不能假设本地有 GameMode。普通切关之后通常保留同一 GameInstance，但不能把它当成旧世界的延寿机制。

### 两类加载完成通知

FCoreUObjectDelegates 的 PreLoadMap / PostLoadMapWithWorld 提供 LoadMap 级别的观察点；后者不是“所有流式关卡、网络复制、PSO、业务资源已完成”的承诺。针对当前 travel 的状态机可区分 Requested、MapLoaded、PlayerReady、AssetsReady、Interactive、Failed，给每次请求代次 ID、拒绝重复请求、重置失败状态并提供超时/返回流程。不要用固定 Delay(3s) 当作证明。

## 四、关键源码：用断点确认三个边界（15 分钟）

以官方 API 已核实声明为依据；cpp 实现文件为本地研读入口，未逐行验证本次 UE 5.8 私有实现。

| 路径（Engine/Source 下） | 类/函数 | 断点任务 |
| --- | --- | --- |
| Runtime/Engine/Classes/Kismet/GameplayStatics.h；Private/GameplayStatics.cpp | UGameplayStatics::OpenLevel | 观察 WorldContextObject、URL、返回时机 |
| Runtime/Engine/Classes/Engine/Engine.h；Private/UnrealEngine.cpp | UEngine::SetClientTravel、TickWorldTravel、Browse、LoadMap | 跟踪本地地图分支、WorldContext 与错误字符串 |
| Runtime/Engine/Classes/Engine/World.h；Private/World.cpp | UWorld::InitWorld、InitializeActorsForPlay、BeginPlay、CleanupWorld | 比较每次 World 与阶段 |
| Runtime/Engine/Classes/GameFramework/GameModeBase.h | AGameModeBase::InitGame、StartPlay、RestartPlayer | 观察规则建立、玩家启动；实际调用次序受模式影响 |
| Runtime/CoreUObject/Public/UObject/UObjectGlobals.h | FCoreUObjectDelegates::PreLoadMap、PostLoadMapWithWorld | 结合事件/断点确定 LoadMap 边界，不要求业务全部 ready |

只跟踪一次 LabA → LabB；写下每个断点中的 World 名称、是否游戏 World、调用者和当前帧。勿在全局委托长期捕获旧 Actor；若实验绑定，应随宿主生命周期 Remove 对应 Handle，并过滤 World。

## 五、实践：让日志说明什么时候真正可玩（15 分钟）

延续 W01 两张已保存的非 WP 地图、Standalone 测试和 GameInstance 中的 SessionCounter。创建 ALabTravelProbe（两图各放一个），声明 BeginPlay 及 EndPlay 重写。以下片段未编译：

~~~cpp
void ALabTravelProbe::BeginPlay()
{
    Super::BeginPlay();
    UE_LOG(LogTemp, Display, TEXT("BeginPlay: %s"), *GetNameSafe(GetWorld()));
}

void ALabTravelProbe::EndPlay(const EEndPlayReason::Type Reason)
{
    UE_LOG(LogTemp, Display, TEXT("EndPlay: %s Reason=%d"),
        *GetNameSafe(GetWorld()), static_cast<int32>(Reason));
    Super::EndPlay(Reason);
}
~~~

1. 给 LabA 的 UI 按钮调用 Open Level (by Name)，使用 /Game/Maps/LabB；按钮点击先打印 Request，再打印节点之后的本地执行分支（它不代表完成）。
2. 让 LabB 的 PlayerController 或 UI 在确认 Pawn 已准备、约定的数据已准备后打印自定义 Interactive。不要用 BeginPlay 单独作为门槛；把业务就绪条件写明。
3. 在新 World 读 SessionCounter，确认会话数据保留；比较 EndPlay 与 BeginPlay 日志及本地断点。
4. 故意输入一个不存在的地图名，观察 travel failure 或日志。实验不需要在旧场景失败情况下保证恢复，生产需设计回退。重复点击时应只接受第一条有效请求。

预期（未实测）：普通成功切关旧探针 EndPlay、新探针 BeginPlay、同一 GI 数据保留；请求发出与可交互不是同一事件。失败时不会得到目标地图的成功业务通知。PIE 可能有额外世界和不同顺序，优先 Standalone 对照。


### UE 编辑器中怎么做（上述 15 分钟内）

- File → New Level → Basic（非 WP），分别 Save Current Level As 保存到 Content/Maps/LabA 与 LabB；在两张图放 PlayerStart 与测试 Actor，并让地图画面明显不同。
- Edit → Project Settings → Maps & Modes：Game Default Map 选 LabA，Game Instance Class 选自定义 GI 蓝图，World Settings 中核对各图的 GameMode Override。
- 建一个 Actor Blueprint（例如 BP_TravelTrigger），添加 Box Collision；Event Graph 中使用 OnComponentBeginOverlap → Cast To 你的玩家角色或核对与 Get Player Pawn 的身份 → Do Once → Print String → Open Level (by Name)，Level Name 填 /Game/Maps/LabB；只做单机教学触发。或者在 Widget Button 的 OnClicked 连接同一节点。
- 点击 Play 下拉选择 Standalone Game，复现普通切关；打开 Window → Output Log（若布局不同使用菜单搜索），按 Request/EndPlay/BeginPlay 关键字查看。修改目标为不存在的地图，验证错误分支。
- 蓝图操作参考 [Open Level (by Name) 节点文档（实际可读 UE 5.9）](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Game/OpenLevel_byName)；节点底层签名以 5.8 GameplayStatics API 为准。菜单与英文显示名为 UE 常规入口，本次未直接运行编辑器。

## 六、工程场景：加载屏很快消失，但玩家黑屏（10 分钟）

公开视频 Async Loading Screens and Transition Levels（2019 UE4.22）来自 Epic 工程师，讨论单人/多人游戏的资源加载与转场体验。它支撑“加载屏应该围绕加载流程设计”的问题，不是 5.8 实现证明。以下为原创复现，不引用真实项目日志。

用 Unreal Insights Timing Insights、Development 日志和断点划分：请求时刻、LoadMap 区间、Actor 初始化、首次可交互。在观测到黑屏时先检查目标 World 是否存在，再检查 Pawn/镜头、组件、UI 遮罩、异步依赖。若 LoadMap 区间 600 ms（假设数据），业务完成又等待 200 ms，不能简单归因为磁盘慢；分解 I/O、对象反序列化、Game Thread 初始化及渲染等待。若同步切关使普通 UMG 无法刷新，考虑适合加载期间的独立加载画面机制；读取 MoviePlayer 相关实现另做专项，不承诺普通 UMG 在阻塞的 Game Thread 上继续 Tick。

## 七、复盘（5 分钟）

1. OpenLevel 为什么不返回 UWorld？
2. FWorldContext 在普通切关前后扮演什么角色？
3. 何时用 GameInstance 保存数据，何时必须重新获取 Actor？
4. EndPlay、GC、GPU Fence 各意味着什么？
5. 看到 PostLoadMapWithWorld 后为什么仍然不能保证玩家就绪？
6. 如何将黑屏拆成 travel、初始化、UI 和渲染问题？

验收：能记录一次正常和一次失败 travel 的证据，画出旧世界退出与新世界启动的边界。下一课研究多人切关中哪些对象可以被迁移。

## Epic 官方学习资料（2026-12-15）

### UE 5.8 C++ API

已打开并核对页面标题、适用版本和相关符号；不把声明等同于完整实现。

- [UEngine — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEngine?application_version=5.8)：SetClientTravel、TickWorldTravel、Browse、LoadMap。
- [UWorld — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorld?application_version=5.8)：InitWorld、InitializeActorsForPlay、BeginPlay 等。
- [UGameplayStatics — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameplayStatics?application_version=5.8)：OpenLevel 签名与 travel 意义。
- [FCoreUObjectDelegates — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FCoreUObjectDelegates?application_version=5.8)：PreLoadMap、PostLoadMapWithWorld。
- [AGameModeBase — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)：InitGame 与 RestartPlayer 等。

### 官方指南

[Actor Lifecycle（UE 5.9）](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-actor-lifecycle)：磁盘加载、PIE 复制、初始化与销毁流程；作为架构背景。

### 官方视频

[Async Loading Screens and Transition Levels | Unreal Fest Europe 2019](https://www.youtube.com/watch?v=ON1_dEHoNDg) — Unreal Engine 官方认证频道，2019-05-20；[Epic 活动页](https://dev.epicgames.com/community/learning/talks-and-demos/db7/async-loading-screens-and-transition-levels-unreal-fest-europe-2019-unreal-engine?locale=zh-cn) 标注 UE 4.22、Epic Education and Training Staff，主讲 Axel Riffard。YouTube 直接打开失败、Epic 活动页正文不可读，标题、主讲、频道与版本由检索元数据交叉核实；未核实视频内容及时间戳。不作为 5.8 LoadMap 逐行源码的证据。
