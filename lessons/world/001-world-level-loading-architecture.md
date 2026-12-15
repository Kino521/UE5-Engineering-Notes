# 关卡专题 W01 · UWorld、ULevel 与关卡加载架构：为什么打开地图不等于游戏已经开始？

2026-12-15（北京时间） · 关卡专题 01/06 · UE 5.8 · 85 分钟

前置：[Actor 与 Component](../foundations/001-actor-and-component.md) · [GameMode](../foundations/004-gamemode-default-pawn-player-start.md) · [硬引用、软引用](../foundations/006-hard-soft-references-reference-viewer.md) · [Pak 路径映射](../packaging/128-mount-point-path-pak-order.md)

> 本课以 UE 5.8 官方公开 API 为准，未访问或逐行核实完整引擎实现；源码流程图是针对普通单机切关的教学模型，并非逐行调用栈。文末区分资料版本与核实范围。练习、地图名、日志与排错复现均为原创设计，未在 UE 中实际编译/运行。

## 一、先问一个工程问题（5 分钟）

玩家从主城进副本，要保留账号和会话数据，却要卸载主城的 NPC、碰撞和渲染资源。在野外，玩家只想加载附近区域，并不想重新创建角色。编辑器还可能同时运行两个 PIE 客户端、一个服务器和预览场景。如果引擎只有一张全局 Actor 数组，所有这些场景究竟如何隔离？

单一全局场景的设计会把四件不同的事绑到一起：存储地图、组织 Actor、运行游戏、决定何时加载。关卡数量和协作人数一旦增加，内存、切关状态、多人测试、加载时序都会很难管理。UE 选择把这些职责拆开，而不是把每个地图当作一个独立进程，也不是把所有内容留在内存中。

**今天唯一要掌握的核心概念：World 是运行上下文，而 Level 是可组织、加载和移除的场景内容单元；地图资源是其序列化来源，加载不等于激活。**

这是对引擎架构的工程解释，不是声称 Epic 某次历史版本发布时采用这一设计的逐字记录。

## 二、认识四个不同层次（15 分钟）

| 对象/概念 | 职责 | 不能把它理解成 |
| --- | --- | --- |
| 地图资源（`.umap` / 地图 Package） | 保存关卡及其资源关系的序列化入口 | 当前正在游戏的 World 或单个 ULevel |
| `UWorld` | 管理这一游戏/编辑器世界内的 Actor 活动、时间、关卡、物理和 Gameplay Framework 等 | 单纯装 Actor 的容器 |
| `ULevel` | 管理本关卡的 Actor 集合等场景数据 | 一个完整、独立运行的游戏 |
| `ULevelStreaming` | 管理流式关卡的加载、显示、卸载请求及实际状态 | 已经加载好的 ULevel |

地图通常以 `.umap` 为编辑器资源文件，包内可包含 UWorld 和其 PersistentLevel 等对象。现代 UE 项目可有外部 Actor 包（One File Per Actor 等），因此不能推断所有 Actor 和引用的模型、材质都保存在单个 .umap 中。Cook 后的 Package 也不保证以松散 .umap 文件存在，例如 IoStore 可把数据组织进容器。

### 2.1 UWorld：谁在运行这个游戏？

World 是玩法系统工作的环境。Actor 在特定 World 里活动，世界可以拥有对应的物理、关卡和子系统。GameMode、GameState 等也与当前 World 关联（GameMode 仅存在于权威端）。若你在普通 Actor 中调用 `GetWorld()`，就是要明确后续操作发生在哪个世界，而不是拿到一个任意的全局场景。

编辑器 World 与 PIE World 是不同的运行环境；多人 PIE 可存在多个游戏 World。普通单机通常只有一个活跃 gameplay World，但加载过渡、编辑器和预览情形可以存在其他 World。不要将任意 UObject 的 GetWorld 可用性视作理所当然。

### 2.2 ULevel：World 中哪些场景内容一起管理？

主地图的 PersistentLevel 是当前 World 的基础关卡，World 还可以容纳流式加入的其他 Level。比如固定在主城中的全局设施位于主关卡，城门外的森林和远处城镇按需要加载。

```mermaid
flowchart TD
    WC["FWorldContext：当前世界及切关状态"] --> W["UWorld：主城运行环境"]
    GI["UGameInstance：本次游戏会话"] -. 关联 .-> W
    W --> P["PersistentLevel"]
    W --> S["ULevelStreaming：森林"]
    W --> T["ULevelStreaming：远处城镇"]
    S --> L["已加载的 ULevel：森林"]
    T -. 尚未加载 .-> E["未就绪"]
    P --> A["Actor / Component"]
    L --> B["Actor / Component"]
```

图中箭头表示职责或运行时关联，不表示 C++ 继承、Outer 或 GC 强引用的完整结构。`PersistentLevel` 的“持久”是相对于同一个 World 中的流式子关卡而言，不是保证它跨普通 OpenLevel 切关存活。

### 2.3 一个容易被忽略的细节：Outer 与 OwningWorld

UE 5.8 ULevel API 明确区分 `Outer` 与 `OwningWorld`。一个 Level 原来来自自己的地图包，流式加入另一个 World 时，其 Outer 所代表的世界与实际所属的运行世界可能不同。`OwningWorld` 用于记录实际管理该 Level 的 World。

因此：
- Actor 属于哪个关卡：查看 `GetLevel()`。
- Actor 当前在哪个世界中工作：查看 `GetWorld()`。
- Level 是由哪个运行 World 管理：阅读 `OwningWorld` 的语义。
- UObject 的 Outer 关系属于 UObject 组织体系，不应当作为判断游戏 World 或 GC 存活的通用保证。

特别在引擎工具中，不能靠一个全局缓存的 World 或机械地沿 Outer 找到任意 UWorld 来代替正确的 WorldContext。

### 2.4 FWorldContext：为什么还需要这一层？

普通切图会更换 UWorld，但引擎仍要知道“这是同一次游戏会话正在进行的 travel”，并追踪 URL、下一步切关等状态。FWorldContext 是引擎维护的世界上下文，它关联当前 UWorld；当前 World 可随 travel 被替换。它不是长期缓存给业务系统使用的 World 指针。

UGameInstance 是游戏会话级对象，在同一实例的普通切关中通常保留；它不是进程级唯一对象（例如不同 PIE 实例各自创建），也不是网络复制的数据容器。GameInstance 可保存跨关卡的普通会话数据与服务，但不能因为它存活就认为它引用的旧 Actor 仍然可用。

## 三、打开地图的底层链路（15 分钟）

本节先建立地图加载的阶段模型，下一课专门跟踪 LoadMap 实现。

`OpenLevel` 是地图切换请求接口，返回 void，不返回一个可用的新 World。对于普通单机非无缝 travel，可以从下面这些符号入手跟踪：

```mermaid
flowchart TD
    A["Blueprint Open Level / UGameplayStatics::OpenLevel"] --> B["UEngine::SetClientTravel：记录请求"]
    B --> C["TickWorldTravel / Browse：处理请求与 URL"]
    C --> D["UEngine::LoadMap：普通本地切关入口"]
    D --> E["旧 World 清理、目标地图 Package 与 World 取得"]
    E --> F["FWorldContext 关联目标 World；InitWorld 等初始化"]
    F --> G["按角色与模式建立 Gameplay Framework、初始化 Actor"]
    G --> H["启动 Gameplay / Actor BeginPlay"]
    H --> I["业务自行判断真正可交互的时刻"]
```

箭头表示普通单机切关的教学级主线；不意味着图中每个阶段都是单一函数或严格固定的执行顺序。网络 travel、Seamless Travel、PIE 复制世界及特殊启动方式需分别阅读分支。不要用该图断言所有 OpenLevel 都异步，也不要断言 OpenLevel 返回后地图已完成。

分阶段理解尤其重要：

| 阶段 | 代表工作 | 还不能保证 |
| --- | --- | --- |
| Package 读取/反序列化 | Loader 构造或恢复 UObject，处理依赖、PostLoad | Actor 已经开始游戏 |
| World 建立与初始化 | 关联 PersistentLevel、创建所需运行系统 | 每个目标 Actor 都已初始化 |
| Actor 加入并初始化 | 组件注册、初始化、连接运行系统 | 每项业务异步准备都结束 |
| Gameplay 开始 | World/框架推动 Actor 的 BeginPlay | 所有流式区块、网络数据、PSO 和业务资源均已 ready |

以门为例：门的 UObject 已经存在，不代表碰撞已注册，也不代表玩家已经生成或门的业务逻辑已准备完毕。`PostLoad` 主要是反序列化后的处理，不应作为玩法已经启动的判据。`BeginPlay` 也不是整个地图所有异步系统的全局屏障。不要假设不同 Actor 的 BeginPlay 先后总能满足业务依赖。

## 四、OpenLevel、Level Streaming、World Partition 的设计边界（10 分钟）

| 机制 | 主要职责 | 典型场景 | 代价 |
| --- | --- | --- | --- |
| 普通 Open Level | 切换到另一地图运行环境 | 登录 → 主城、主城 → 副本 | 旧世界清理、重建、加载屏与状态迁移 |
| 传统 Level Streaming | 同一 UWorld 内增减关卡内容 | 室内/室外、区域按需加载 | 异步状态、Actor 激活顺序、跨 Level 引用 |
| World Partition | 根据空间、数据层等管理大世界内容流送 | 大型开放世界 | Runtime Cell、依赖、Cook、流送与调试复杂度 |
| Seamless Travel | 网络游戏切关过渡及有条件地保留特定 Actor | 多人匹配与地图轮换 | 参与端和迁移规则较复杂，不保证所有 Actor 存活 |

传统 Streaming 特意把“是否加载”与“是否加入 World、成为可见”分开：

```mermaid
flowchart LR
    A["未加载"] --> B["加载请求处理中"]
    B --> C["Level 已加载"]
    C --> D["请求加入 World：AddToWorld 等"]
    D --> E["Level 已加入且可见"]
    E --> F["隐藏 / 从 World 移除"]
    F --> C
    C --> G["卸载请求与后续回收"]
    G --> A
```

这是简化状态示意，不是 ECurrentState 全部枚举或唯一合法状态转移表。实际失败、取消、时间分片及网络可见性协调更加复杂。

`ULevelStreaming::IsLevelLoaded()` 与 `IsLevelVisible()` 的查询分开；`OnLevelShown` 用于通知关卡已加入 World 并可见。可见也不等同于“所有粒子、贴图、PSO、网络与玩法均 ready”。游戏必须按自身条件建立独立的 Ready 状态。

World Partition 延续的是“World 内按需流送”思想，但引入了自己的分区与运行时流送策略，不应把每个空间格子简单等同于手工维护的子地图。后续 W05 专讲。

## 五、关键源码研读（15 分钟）

先用 UE 5.8 官方 API 确认类和入口；然后在本地符合权限条件的引擎源码中搜索符号，不要求一次把 LoadMap 全读完。下表声明头文件已由 API 核对；实现文件为推荐本地查找入口，未在本次取得并逐行核实对应版本实现。

| 声明位置（Engine/Source 下） | 类/字段/函数 | 阅读问题 |
| --- | --- | --- |
| Runtime/Engine/Classes/Engine/World.h | UWorld、PersistentLevel、InitWorld、InitializeActorsForPlay、BeginPlay、AddToWorld | 为什么 World 自己负责游戏开始和关卡加入？ |
| Runtime/Engine/Classes/Engine/Level.h | ULevel、Actors、OwningWorld | 为什么 Actor 集合按 Level 管理？Outer 为什么不够？ |
| Runtime/Engine/Classes/Engine/Engine.h | FWorldContext、UEngine::SetClientTravel、TickWorldTravel、Browse、LoadMap | 世界指针在哪个上下文里替换？ |
| Runtime/Engine/Classes/Engine/LevelStreaming.h | ULevelStreaming、IsLevelLoaded、IsLevelVisible、OnLevelShown | Loaded 和 Visible 为什么要区分？ |
| Runtime/Engine/Classes/Kismet/GameplayStatics.h | UGameplayStatics::OpenLevel、OpenLevelBySoftObjectPtr、LoadStreamLevel | 接口要求传 WorldContextObject 的原因是什么？ |

推荐在本地查找这些实现文件（目录可能因定制分支而不同，以 IDE 跳转定义为准）：`Runtime/Engine/Private/UnrealEngine.cpp`、`World.cpp`、`Level.cpp`、`LevelStreaming.cpp`、`GameplayStatics.cpp`。

只追三个问题：谁持有当前 World，谁触发 travel，何时加载的 Level 并入运行 World。不是去背完整函数代码。W02 再读旧 World cleanup、GameInstance 关联和框架初始化顺序。

## 六、实践：观察 OpenLevel 到底换了什么（12 分钟）

使用一个新建空白教学 C++ 工程，在非 World Partition 的两个简单地图 LabA、LabB 中各放置同一个自定义 AActor；不要使用已有业务工程。为生成的 ALabWorldProbe 声明 `virtual void BeginPlay() override;`（protected 区域），在 cpp 中写：

```cpp
#include "LabWorldProbe.h"
#include "Engine/World.h"
#include "Engine/Level.h"
#include "Engine/GameInstance.h"

void ALabWorldProbe::BeginPlay()
{
    Super::BeginPlay();

    UWorld* World = GetWorld();
    if (!World)
    {
        return;
    }

    ULevel* Level = GetLevel();
    ULevel* Persistent = World->PersistentLevel;
    UGameInstance* GI = World->GetGameInstance();

    UE_LOG(LogTemp, Display,
        TEXT("World=%s [%u] Level=%s Persistent=%s GI=%s [%u]"),
        *GetNameSafe(World), World->GetUniqueID(),
        *GetNameSafe(Level), *GetNameSafe(Persistent),
        *GetNameSafe(GI), GI ? GI->GetUniqueID() : 0u);
}
```

示例未编译或运行。GetUniqueID 只作同次观察的辅助标识，ID 可能复用，不是永久身份。若要确认 GI 保留，用自定义 GameInstance 蓝图的普通整数变量 SessionCounter；在 LabA 设为 42，进入 LabB 后读取。不要使用静态变量代替这项实验。

在 Standalone 中启动 LabA，使用可触发一次的 UI 按钮调用 `Open Level (by Name)` 或 `Open Level (by Object Reference)` 进入 LabB（确保两张地图已保存、引用正确）。打印新的 World、Level 及 GI 数据。若打包测试，确保两张地图被 Cook。

| 观察项目 | 预计结果（未实测） |
| --- | --- |
| LabA → LabB | 地图运行 World 更换；World 中普通 Actor 生命周期随切关改变 |
| PersistentLevel | 归属目标地图，不是跨关卡保留的对象 |
| GameInstance SessionCounter | 同一实例普通单机 travel 后仍为 42 |
| Actor BeginPlay 日志 | 目标地图中放置的探针开始游戏后再次打印 |

进阶对照（时间不足可留给 W04）：在 LabA 的传统 Levels 窗口添加一个 Blueprint Streaming 子关卡 LabForest，子关卡放探针。用 `Load Stream Level`（不阻塞、先不勾 Make Visible After Load）加载它；通过 `Get Streaming Level` 获取流送对象，再查看 Is Level Loaded 和 Is Level Visible。随后请求可见（可用流送对象的 Should Be Visible 设置），并观察 OnLevelShown 与探针日志；不要在第一条请求尚未完成时重复调用 Load Stream Level 期望立即修改状态。预期主 World 和 GI 不更换，但 Level 内容与显示状态改变。以本地 Step/日志核对实际触发时机。

### UE 编辑器中如何使用（本节练习的 GUI 路线，2026-12-15 补充）

1. 在 UE 的 File → New Level 选择 Basic（非 World Partition），另存为 Content/Maps/LabA；复制或再次创建 LabB，分别放置明显不同的网格、灯和 PlayerStart。Content Browser 中看到的是地图资产；Play 时编辑器才会建立对应的游戏 World。
2. 在 World Settings 查看 GameMode Override，通过 Edit → Project Settings → Maps & Modes 选择 Game Default Map；创建 GameInstance 类型 Blueprint（例如 BP_LabGI），在 Project Settings 的 Game Instance Class 选择它，添加整数 SessionCounter。
3. 在 LabA 的 Level Blueprint（工具栏 Blueprints → Open Level Blueprint）或一个专用 Actor Blueprint 中添加 Trigger Box 的 OnActorBeginOverlap → Do Once → Open Level (by Name)，将 Level Name 设置为 /Game/Maps/LabB。仅在确认是玩家触发后执行；也可使用 UMG 按钮。为 LabA 与 LabB 的 BeginPlay 分别添加 Print String，显示 Get Current Level Name。
4. Play 下拉先选 Standalone Game 实验普通切关，再用 PIE 对照；打开 Window → Output Log 观察 Print String 与 C++ 探针输出。LabA 给 GI 的 SessionCounter 设 42，LabB 读取并打印。默认地图不代表每张目标图已被打包，移动端参见 W06。
5. 若要在同一 World 中增加传统子关卡，打开 Window → Levels，选择 Add Existing，右键子关卡设 Blueprint streaming；详细使用步骤见 [W04](004-level-streaming-state-lifecycle.md)。若地图使用 World Partition，转入 [W05](005-world-partition-runtime-streaming.md) 的操作路线。
   
说明：这些菜单、节点和配置是教学操作路径，未在当前 UE 编辑器中实测或截屏；如 5.8 定制分支显示项不同，使用设置/Blueprint 搜索并以本地实际界面为准。Open Level 节点说明可查 [Epic 文档（实际可读 UE 5.9）](https://dev.epicgames.com/documentation/en-us/unreal-engine/BlueprintAPI/Game/OpenLevel_byName)，C++ API 仍以本文 5.8 为准。

## 七、工程排错与性能：为什么地图加载成功，手机上仍然黑屏？（8 分钟）

### 7.1 官方公开工程场景

Unreal Fest Chicago 2026 的 Epic 讲座 The Player Was Here 讨论了一类生产问题：玩家离开再回到某一区域，已修改的门、拾取物等状态应如何恢复；远处实体保持完整形态又会带来性能压力。与讲座配套的 Epic 员工文章 Saving World State with Actors, Instanced Actors and Mass 描述了 PersistenceLab 示例、状态保存和恢复问题；检索页注明示例面向 UE 5.8，文章标签为 5.4–5.7。它说明“世界内容按需移除”和“业务状态跨加载继续存在”是不同职责，不宜为了保存状态而保持整个区域常驻。本文不把该文的实验功能当作 5.8 稳定接口承诺。链接及访问限制见文末。

### 7.2 Android 自拟复现实验（非真实项目日志）

假设 LabB 在 PIE 正常，Android 包里触发切图后没有画面。不要马上认定是 Vulkan 或 Pak 签名问题。按边界定位：

| 观察证据 | 优先检查 |
| --- | --- |
| 目标地图 Package 无法解析 | 地图路径、Cook 列表、容器安装/挂载、目标平台和资源依赖 |
| OpenLevel 被触发但目标 World 未建立 | travel URL、travel failure、Browse/LoadMap 日志与断点 |
| 目标 World 存在，但探针没有 BeginPlay | 初始化状态、Gameplay Framework、相关 Level 是否加入 World |
| World 和 Actor 均开始游戏但画面黑 | Pawn/Controller、摄像机、遮挡 UI、渲染与 PSO 等 |
| 切关卡顿而磁盘日志显示加载已结束 | 用 Unreal Insights 分别定位加载、Game Thread 的 Actor/组件初始化与渲染工作 |

调试时优先使用 Development 包、日志（例如 LogLoad、LogWorld，类别与输出依配置）、IDE 断点和 Unreal Insights。传统流式关卡可尝试 `stat levels`，具体命令可用性取决于构建配置。若只知道 Pak Mount 成功，仍需核对逻辑地图 Package 是否可读以及 Cooker 是否生成目标平台数据；PakOrder 正确也不能保证已经加载的旧对象立即重建。IoStore 的 UTOC/UCAS 路线需另行验证，不把 .pak 的目录索引当作它的通用诊断接口。

切关后若 GI 或长寿命管理对象仍持有旧 World/Actor 强引用，可能妨碍相应对象回收；读取旧 Actor 即使指针不为空也可能逻辑失效。业务可使用弱引用、EndPlay 清理、切关事件重新获取对象，并按所属 World 检查有效性。EndPlay、UObject GC、渲染资源回收并不代表同一时刻完成。

## 八、复盘（合计 85 分钟的最后 5 分钟）

1. 地图资源、UWorld、ULevel、ULevelStreaming 的职责各是什么？
2. 为什么手工沿 Outer 查找 World 在流式关卡中可能选错？
3. 普通 OpenLevel 后，PersistentLevel、GameInstance 哪一个通常会跟随 World 更换？
4. Level Loaded 但未 Visible 时为什么不能让玩家立刻进入该区域？
5. 为什么 PostLoad 和 BeginPlay 不能互相替代？为什么 BeginPlay 也不代表所有业务完成？
6. Android Pak 已正确挂载但 OpenLevel 失败，你会先用哪些证据定位 Package、World 与 Actor 分别卡在哪里？
7. 如果 PIE 里同时有服务器和客户端，引擎工具应如何避免将 Actor 创建在错误的 World？

验收标准：能不看代码画出 World—Level—Actor 与 WorldContext 的关系；能用一次切关前后观察验证会话作用域；区分资源进入内存、世界初始化、Actor 加入和业务 Ready 四个阶段。发表讲义不意味着用户完成练习。

**[下一课 W02](002-openlevel-loadmap-lifecycle.md)**：LoadMap 与 OpenLevel 的生命周期，从普通单机 travel 请求到旧 World 清理、目标 GameMode 与 PlayerController/Pawn 启动；再逐步进入 W03 Seamless Travel、W04 Level Streaming、W05 World Partition、W06 Cook/Pak/IoStore 与 Android 地图加载。原 Pak 专项从第 129 课独立续写。

## 九、Epic 官方学习资料（2026-12-15 核实）

### UE 5.8 C++ API（均已打开并核对对应版本、声明/成员）

- [UWorld — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorld?application_version=5.8)：World、PersistentLevel、InitWorld、InitializeActorsForPlay、BeginPlay、AddToWorld 等。
- [ULevel — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULevel?application_version=5.8)：Actors、Outer 和 OwningWorld 的区别。
- [FWorldContext — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FWorldContext?application_version=5.8)：世界上下文的职责。
- [UEngine — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UEngine?application_version=5.8)：SetClientTravel、TickWorldTravel、Browse、LoadMap 的声明。
- [UGameplayStatics — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameplayStatics?application_version=5.8)：OpenLevel 与 LoadStreamLevel 的签名及语义。
- [ULevelStreaming — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULevelStreaming?application_version=5.8)：Loaded/Visible 两个查询及 OnLevelShown。

### Epic 官方架构指南

下列两页可读正文，但当前检索返回 UE 5.9；5.8 固定版本的指南链接本次无法读取，因此只用作架构背景，并以 5.8 API 确定上述符号，而不把指南当作 5.8 内部实现证明。

- [Level Streaming Overview](https://dev.epicgames.com/documentation/unreal-engine/level-streaming-overview-in-unreal-engine?lang=en-US)：Persistent Level、传统流式加载及显隐管理。
- [Actor Lifecycle](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-actor-lifecycle)：加载/PIE 复制、组件初始化、BeginPlay 和销毁阶段的概念。

### 官方视频与公开案例（最接近本课主题）

- [The Player Was Here: Persisting World State and Actor LOD Systems | Unreal Fest Chicago 2026](https://www.youtube.com/watch?v=KBn62trwkLw) — Unreal Engine 官方认证频道，视频检索元数据为 2026-07-23；[Epic 官方活动页面](https://dev.epicgames.com/community/learning/tutorials/7xO26/unreal-engine-the-player-was-here-persisting-world-state-and-actor-lod-systems-unreal-fest-chicago-2026) 的检索元数据标注 Epic Education and Training Staff、UE 5.7。重点是切关、流送与状态持久性，不是 UWorld/ULevel 的 5.8 源码逐行讲解。YouTube 详情页打开失败，EDC 页面打开后正文不可读；已通过检索元数据交叉核实标题、发布者、主题，未核实视频播放内容或准确时间戳。本次未找到能完整验证且专门讲解 UE 5.8 UWorld/ULevel 源码的官方视频，因此不冒充该视频完整对应 5.8。
- [Saving World State with Actors, Instanced Actors and Mass（Epic Developer Community）](https://dev.epicgames.com/community/learning/tutorials/1mj4/unreal-engine-persisting-world-state-with-actors-instanced-actors-and-mass)：Epic 员工 Zhi Kang Shao 配套文章；检索摘要标注 5.4–5.7，示例工程 PersistenceLab 面向 UE 5.8。该页面正文同样未能直接读取，公开案例介绍仅据可核实的检索摘要，未验证示例或性能指标。
