# 关卡专题 W03 · Seamless Travel：多人切关如何保留连接与状态？

2026-12-15（北京时间） · 关卡专题 03/06 · UE 5.8 · 85 分钟

[上一课 W02：OpenLevel 与 LoadMap：为什么切关要重建游戏世界？](002-openlevel-loadmap-lifecycle.md) · [下一课 W04：Level Streaming：为什么加载完成不等于关卡可以进入？](004-level-streaming-state-lifecycle.md)

> 核实边界：本文以 UE 5.8 官方公开 API 声明与可读官方资料为准。未取得完整对应版本引擎实现，源码路径是研读入口，流程图是教学模型，实际函数调用顺序和平台分支需本地核实。练习、工程复现、示例日志与模拟数据为原创教学设计，未在 UE 编辑器或 Android 设备编译/实测；菜单为建议操作路线，不是已验证截图。公开案例的核实范围见文末。每课建议用时包含实践步骤。

## 一、问题：多人游戏切关，为什么不能让所有客户端各自 OpenLevel（10 分钟）

大厅等待组队完成，服务器需要带所有玩家进入竞技地图。若每个客户端自己 OpenLevel，本地世界变了，但并不等于连接仍指向正确的服务器，也不等于服务器同意迁移角色与比分。普通非无缝网络切关通常涉及断开与重连；反复登录/匹配、恢复身份、网络握手会带来体验和一致性问题。

Seamless Travel 的核心概念是**在同一服务器的地图转换中保持网络沟通并按规则交接有限的 Actor 和数据**。它不是不切换 UWorld，也不是所有对象保留、零耗时或跨物理服务器迁移。

## 二、四种接口与权威边界（5 分钟）

| 接口 | 发起者/作用域 | 工程判断 |
| --- | --- | --- |
| UGameplayStatics::OpenLevel | 当前 World 的本地 travel 请求 | 适用于本地场景切换；不应当作多人房间统一切关 API |
| UWorld::ServerTravel | 服务器推进地图切换，并引导已连接客户端 | 多人大厅进入匹配地图的入口 |
| APlayerController::ClientTravel | 客户端或服务器指示特定客户端 travel | 连接服务器或引导客户端；语义依调用角色及 travel 参数 |
| UWorld::SeamlessTravel | 进入同服务器的无缝 travel 路线 | 引擎内部协调过渡地图和目标世界 |

使用 GameMode 的 bUseSeamlessTravel 与 Maps & Modes 的 Transition Map 配置；普通项目经服务器 ServerTravel 进入合适分支。是否成功选中 Seamless 分支，以本地调用链为准（包括 URL、是否已有切关等状态）。不直接让每个客户端并发执行自定义的服务器迁移。

## 三、为什么需要 Transition Map（15 分钟）

如果大厅和竞技图都很大，直接尝试同时持有全部旧世界与完整新世界，内存可能出现危险峰值；若直接丢掉旧世界而不给引擎过渡，又破坏了在切换期间维持世界上下文的需求。UE 引入小型过渡世界，让旧图与过渡图、过渡图与新图分别重叠，而不是默认长期同时持有两张大图。

~~~mermaid
flowchart LR
    S["服务器：ServerTravel"] --> A["World A 大厅"]
    A --> B["收集可迁移 Actor，加载 Transition"]
    B --> C["Transition World"]
    C --> D["再次收集可迁移 Actor，加载目的地"]
    D --> E["World B 竞技地图"]
    E --> F["重新初始化已连接玩家"]
    P["客户端：遵循服务器 travel"] -. 网络持续与各自加载 .-> F
~~~

两段之间会有加载与清理重叠，不承诺旧资源立刻完全释放。若强引用、共享缓存或大型过渡地图存在，峰值仍高。用手机预算推导（假设旧图 500 MB、新图 650 MB、过渡图 40 MB，不含引擎基础开销和共享资源）：直接完全重叠可能逼近 1150 MB；两段重叠的理想化模型约 540/690 MB，并非实测，更不能直接加总 RSS。重点是控制大地图同时存活，而非魔法消除内存。

## 四、到底谁可以保留（15 分钟）

官方 UE 5.8 API 的 GetSeamlessTravelActorList 指出，这个列表在两次 transition 阶段都会调用；只有符合条件的动态 Actor（位于 PersistentLevel 等约束）可迁移。服务端 GameMode 负责服务端列表，本地 PlayerController 路线负责客户端列表。列表不是无条件保留指令。

| 对象 | 判断原则 |
| --- | --- |
| GameInstance | 同一次实例跨切关存活；是本地对象而非复制状态 |
| PlayerController | 常见保留候选；若目标模式需不同 Controller 类，可能更换，需核实 |
| PlayerState | 玩家状态有框架迁移/复制机制；不能把同一指针视作永久契约 |
| GameMode | 权威端参与过渡；不能据此假设旧模式实例永久作为目标地图规则 |
| Pawn | 不保证自动保留；目标地图通常依模式重建/重新 Possess |
| GameState | 与当前玩法世界关联；目标地图可能重建，不保证所有比分延续 |
| 动态自定义 Actor | 需符合迁移资格、列表策略、对应网络角色 |
| 流式子关卡或地图中摆放 Actor | 不能用普通列表承诺持久；更宜保存纯数据、稳定 ID 与重新构建 |

特别注意：官方概览对默认保留对象做的是高层描述；跨第一段和第二段的具体对象选择、替换及调用顺序须在对应版本源码和运行日志中核对。不要把 GameMode 或 PlayerState 的指针跨图不变作为本课结论。

迁移对象可能仍握有旧 World 的引用、Timer、组件资源或目标关卡失效对象。对象“留下来”与“重新初始化后可用”是两回事；把背包数据、匹配身份或得分放入适当权威状态，区分会话内、跨服务器和持久化存档三种要求。服务器不能依赖客户端 GameInstance 声明的得分或权限。

## 五、源码入口（15 分钟）

| 路径（Engine/Source 下） | 符号 | 阅读问题 |
| --- | --- | --- |
| Runtime/Engine/Classes/Engine/World.h；Private/World.cpp | UWorld::ServerTravel、SeamlessTravel、FSeamlessTravelHandler | 请求、过渡、目标地图如何协调？ |
| Runtime/Engine/Classes/GameFramework/GameModeBase.h；Private/GameModeBase.cpp | bUseSeamlessTravel、GetSeamlessTravelActorList、PostSeamlessTravel、HandleSeamlessTravelPlayer | 服务器如何选取与重新初始化玩家？ |
| Runtime/Engine/Classes/GameFramework/PlayerController.h | APlayerController::GetSeamlessTravelActorList | 客户端如何提供候选对象？ |
| Runtime/EngineSettings/Classes/GameMapsSettings.h | UGameMapsSettings::TransitionMap | 配置如何决定中转地图？ |

在 IDE 搜索 FSeamlessTravelHandler 的 StartTravel、Tick（以 API/本地跳转确认实际实现）、两次 GetSeamlessTravelActorList 与 HandleSeamlessTravelPlayer。声明与职责已核对官方 API；实现路径为本地建议，不公开受限源码，也未逐行核实对象筛选算法。

## 六、实践：两名玩家切关，观察被保留的 Actor（15 分钟）

创建 Lobby、TravelTransition、Match 三个小地图并确保 Cook；在 Maps & Modes 设置 Transition Map；Lobby 与 Match 先采用同一个自定义 GameMode/Controller 类，便于区分显式更换类的后果。使用独立的 Listen Server 和客户端（或专用服务器开发环境），先成功连接玩家。PIE 单进程支持与设置可能不同，避免仅凭 PIE 失败断言引擎机制不存在。

在服务器 GameMode 的受控实验事件中发起：

~~~cpp
// 教学片段：只在权威端且已连接玩家、未在 travel 中时触发一次。
bUseSeamlessTravel = true;
if (UWorld* World = GetWorld())
{
    World->ServerTravel(TEXT("/Game/Maps/Match"), false, false);
}
~~~

此为 GameMode 成员方法中的片段，需包含 Engine/World.h。未编译。返回值不代表完整切关成功。对照组关闭 bUseSeamlessTravel 并重新启动会话，触发同样服务器 travel；记录连接、登录/重新初始化、World、Controller 名称与临时 ID。不要以 ID 复用推断永久对象身份。

可在 GameMode 子类中声明 GetSeamlessTravelActorList(bool bToTransition, TArray<AActor*>& ActorList) override；实现先 Super，再只将经验证的动态 PersistentLevel 教学 Actor 加入，打印 bToTransition 与列表。先不加 Actor 比较默认行为，再加入一个候选；不要强行迁移整个旧场景。预期（未实测）：无缝路线有过渡阶段，客户端通常不经历普通断开重连；目标世界改变，特定可迁移对象可能延续，但新玩法数据应按目标规则初始化。


### UE 编辑器中怎么做（上述 15 分钟内）

1. Content Browser 建立 Lobby、TravelTransition、Match。Transition 只放必要内容；项目设置 Maps & Modes → Advanced 中找 Transition Map 配置，或搜索字段名。Lobby 与 Match 设置 GameMode Override 为相同的测试 GameMode；在其 Blueprint Class Defaults 搜索 Use Seamless Travel 并勾选。
2. 将下方 C++ travel 片段放到 GameMode 的测试方法中，可声明 BlueprintCallable 后由权威端实验触发器调用，或用 Listen Server 主机的 Development 控制台执行 servertravel /Game/Maps/Match 进行验证；不要在普通客户端控制台上试图控制他人切关。
3. Play 下拉中设置 Number of Players=2、Net Mode=Play As Listen Server。先测试连接与打印，再在 Editor Preferences → Level Editor → Play 高级 Multiplayer Options 中关闭 Run Under One Process 进行独立进程对照。若 PIE 对 seamless 的支持分支或配置限制实验，使用独立 Development/Standalone Listen Server 及客户端（服务端以 Lobby?listen 启动，客户端通过实际实验地址连接）；不要改变正式配置。
4. 使用 Blueprint Class Defaults 将 Use Seamless Travel 切到 false，重新建会话作非无缝对照。记录各窗口地图名、网络角色、Pawn 与游戏状态；为客户端加 Ready 条件，不在服务器一开始就宣布所有客户端已完成。
5. [Epic PIE Multiplayer Options（实际可读 UE 5.9）](https://dev.epicgames.com/documentation/en-us/unreal-engine/play-in-editor-multiplayer-options-in-unreal-engine) 用于配置概念；具体 UE 5.8 UI 和 PIE 支持条件需本地核对，未运行编辑器。

## 七、工程排错：有的玩家进入了副本，有的仍黑屏（5 分钟）

自拟多客户端复现：服务端已加载 Match，慢客户端还在载入，或客户端已经切图但尚未拥有正确 Pawn。分别记录各端 travel 起点、连接状态、地图与 World、玩家重新初始化时刻，检查目标地图是否在各端 Cook；对 ClientTravel/ServerTravel 是否误用、GameMode 选择、Controller 替换和 UI Ready 条件逐一确认。不要用服务端 BeginPlay 当所有客户端加载结束的证明。

若重连没有发生但装备丢失，先查数据所属对象与迁移规则（不要盲目保留 Pawn），再查 HandleSeamlessTravelPlayer 的目标模式逻辑。官方 2019 转场讲座对多人加载流程提供背景，专门的 5.8 迁移列表行为应以本地断点为准。

## 八、复盘（5 分钟）

1. ServerTravel 和客户端主动 OpenLevel 的边界是什么？
2. Transition Map 为什么应尽可能小？何种情况下峰值仍高？
3. GetSeamlessTravelActorList 为什么可能调用两次？
4. 为什么 Pawn、GameMode、PlayerState 不能一律假设指针不变？
5. 客户端 GameInstance 可否作为服务器权威状态来源？
6. 如何让慢客户端按自身 Ready 时刻撤销加载 UI？

验收：能画出两段 travel，观察至少两端日志，明确区分连接保留与 Actor 迁移。下一课切换到同一 World 内的流式加载。

## Epic 官方学习资料（2026-12-15）

### UE 5.8 C++ API

已打开并核对页面标题、适用版本和相关符号；不把声明等同于完整实现。

- [UWorld — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorld?application_version=5.8)：ServerTravel 声明。
- [UWorld::SeamlessTravel — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorld/SeamlessTravel?application_version=5.8)：同服务器与过渡地图。
- [FSeamlessTravelHandler — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FSeamlessTravelHandler?application_version=5.8)：无缝 World travel 管理。
- [AGameModeBase — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)：保留列表、玩家重新初始化。
- [UGameMapsSettings — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/EngineSettings/UGameMapsSettings?application_version=5.8)：TransitionMap。
- [APlayerController — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/APlayerController?application_version=5.8)：ClientTravel 与客户端保留列表。

### 官方指南

[Travelling in Multiplayer（UE 5.9）](https://dev.epicgames.com/documentation/en-us/unreal-engine/travelling-in-multiplayer-in-unreal-engine)：服务器/客户端 travel、过渡图及对象保留概览。未将此版本指南当成 5.8 私有实现。

### 官方视频

[Async Loading Screens and Transition Levels | Unreal Fest Europe 2019](https://www.youtube.com/watch?v=ON1_dEHoNDg) — Unreal Engine 官方频道，2019-05-20；[Epic 活动页](https://dev.epicgames.com/community/learning/talks-and-demos/db7/async-loading-screens-and-transition-levels-unreal-fest-europe-2019-unreal-engine?locale=zh-cn) 标注 UE 4.22。与多人转场及加载相关，但未找到能够核实的专门讲 5.8 Seamless Travel Actor 筛选源码的官方视频。YouTube 详情页不可读，活动页正文不可读，标题、作者与版本由检索摘要核实，未播放验证；迁移规则以文档及本地源代码为准。
