# 关卡专题 W04 · Level Streaming：为什么加载完成不等于关卡可以进入？

2026-12-15（北京时间） · 关卡专题 04/06 · UE 5.8 · 80 分钟

[上一课 W03：Seamless Travel：多人切关如何保留连接与状态？](003-seamless-travel-network-lifecycle.md) · [下一课 W05：World Partition：开放世界怎样自动决定加载哪些内容？](005-world-partition-runtime-streaming.md)

> 核实边界：本文以 UE 5.8 官方公开 API 声明与可读官方资料为准。未取得完整对应版本引擎实现，源码路径是研读入口，流程图是教学模型，实际函数调用顺序和平台分支需本地核实。练习、工程复现、示例日志与模拟数据为原创教学设计，未在 UE 编辑器或 Android 设备编译/实测；菜单为建议操作路线，不是已验证截图。公开案例的核实范围见文末。每课建议用时包含实践步骤。

## 一、问题：为什么走进房间不必重新切 World（10 分钟）

假设角色从室外走进城堡，城堡内容比手机内存余量还大。若所有房间常驻，内存/渲染成本高；若进每个房间就 OpenLevel，角色、玩法框架与主场景不断重建。传统 Level Streaming 的核心设计是**保留运行 World，仅调度场景内容的驻留及加入状态**。这样可将 IO、初始化和场景移除分散到不同时间；代价是状态管理、提前量以及跨区域引用问题。

它与 W03 最大不同：Seamless Travel 更换 World 并迁移满足条件的对象，Level Streaming 通常不换当前 World。

## 二、ULevelStreaming：期望状态与实际状态（15 分钟）

一个 streaming descriptor 不等于 ULevel。它保存要加载的关卡标识和希望达到的状态，加载成功后才引用实际 Level。ShouldBeLoaded/ShouldBeVisible 是目标；IsLevelLoaded/IsLevelVisible 是当前观察值。设置目标不等于加载完成，这是异步系统的基本设计。

~~~mermaid
flowchart TD
    R["业务：请求 Loaded / Visible"] --> P["ULevelStreaming：期望状态"]
    P --> S["World 流送调度：比较目标与实际"]
    S --> A["异步 Package 加载"]
    A --> L["Level Loaded / OnLevelLoaded"]
    L --> V["请求加入 World / AddToWorld 等"]
    V --> H["Level Shown / OnLevelShown"]
    H --> D["隐藏与 RemoveFromWorld"]
    D --> L
    L --> U["卸载与后续 GC"]
~~~

该模型只表达阶段关系，并非引擎枚举完整状态表；失败、取消、网络可见性协调、延迟卸载等分支需在本地核实。

| 状态 | 设计意义 | 不能据此推断 |
| --- | --- | --- |
| Unloaded | 尚无已加载 Level 内容 | 不一定没有相关缓存 |
| Loading | 目标已发出，工作进行中 | 请求何时完成 |
| Loaded / Not Visible | 数据已加载，但还未完全加入/显示 | 碰撞或玩法必定可用 |
| Shown | 已加入 World 并可见 | 所有异步资产/玩法都 Ready |
| Hidden / Unloaded | 从活动场景移除/卸载 | 全部资源立即 GC 或 GPU 释放 |

OnLevelLoaded 与 OnLevelShown 分别供观察加载和加入可见。UI、碰撞与玩家可进入条件应结合实际玩法验证，而非把“可见”作为所有业务已完成的唯一证据。

## 三、性能的真正代价：Async 不等于没有主线程工作（15 分钟）

Package 读取、解压和部分加载工作可能异步，但将 Actor 与组件加入运行 World 仍有注册、初始化、物理与渲染相关工作，可能继续占用 Game Thread 或产生跨线程同步。AddToWorld 提供时间预算相关参数（官方 5.8 API）；这意味着需要管理加入世界的工作量，并不保证任何帧都无峰值。

假设玩家速度 10 m/s，加载+可见最差耗时 0.8 s（模拟值），理论至少在 8 m 之前发请求；考虑波动、拐角、传送以及低端设备负载再加安全范围。提前量太小会等待；太大使更多内容常驻并增大压力。用实测 P95/P99，而不是平均耗时或固定距离套所有场景。

选择：
- Always Loaded：把内容划分给不同团队，但不靠业务动态卸载。
- Blueprint/Volume：传统非 WP 地图，用事件或空间触发调度。
- Dynamic Level Instance：实例化复用地图内容，生命周期和依赖额外管理；本课不展开。
- World Partition：下节按空间规则自动管理大量内容，不应再手工为每块写独立触发器。

跨 Level 的硬引用可能让加载范围扩大或造成对象继续存活。业务数据可独立于 Actor 存储，回到区域时再恢复状态；不能为了记住一扇门是否打开而让整个旧关卡永不卸载。

## 四、关键源码（15 分钟）

| 路径（Engine/Source 下） | 入口 | 研读任务 |
| --- | --- | --- |
| Runtime/Engine/Classes/Kismet/GameplayStatics.h；Private/GameplayStatics.cpp | LoadStreamLevel、UnloadStreamLevel、GetStreamingLevel | 观察参数、LatentActionInfo、请求完成语义 |
| Runtime/Engine/Classes/Engine/LevelStreaming.h；Private/LevelStreaming.cpp | ULevelStreaming::ShouldBeLoaded、SetShouldBeVisible、IsLevelLoaded、IsLevelVisible、OnLevelLoaded、OnLevelShown | 找四个不同状态的证据 |
| Runtime/Engine/Classes/Engine/World.h；Private/World.cpp | UWorld::AddToWorld、RemoveFromWorld、UpdateLevelStreaming | 区分调度与实际加入退出，观察时间预算 |
| Runtime/Engine/Classes/Engine/Level.h | ULevel、OwningWorld | 验证子关卡所属 World 未改变 |

类和接口来自 5.8 官方 API；cpp 实现位置为 IDE 入口，实际线程、时间片与潜在函数分支未逐行阅读。定位策略：从 Blueprint Latent 节点进入，跟随 descriptor 状态，再到 AddToWorld；不要一开始研究所有调度内部函数。

## 五、Blueprint 实践：先加载再显示（15 分钟）

新建非 World Partition 的 LabRoot，Levels 窗口添加 LabRoom，设为 Blueprint streaming 且初始不加载。LabRoot 中放置按钮或触发器，LabRoom 中放探针 Actor（BeginPlay/EndPlay 打印 World 和 Level）。

1. 在控制 Blueprint 中调用 Load Stream Level (by Name)，LevelName = LabRoom，Make Visible After Load = false，Should Block on Load = false。
2. 触发前通过 Get Streaming Level 获得对象并绑定 On Level Loaded、On Level Shown、On Level Hidden 和 On Level Unloaded（依本地蓝图显示名）；打印状态。也可在 Latent Completed 后查询 Is Level Loaded/Is Level Visible，但不推断精确引擎事件先后。
3. 在已加载且未显示的阶段，打印 Loaded=true、Visible=false 的预期；第二个按钮请求 Set Should Be Visible=true（从流送对象调用对应属性 setter），观察 Shown 和 Actor 日志。
4. 隐藏/卸载子关卡，检查主角、主 World、GameInstance 不变。关闭过程中不要保留长期强引用到房间 Actor；若需要保存门的开关，用稳定 ID 和布尔值作为业务状态。
5. 对照组把 Make Visible After Load=true，并比较事件与交互条件；避免在 Latent 请求未结束时重复发起同名请求，另做快速进出取消/合并测试。

预期结果未实测：先加载而不显示时可以区分 IsLevelLoaded 和 IsLevelVisible；加入后主 World 不变，子 Level 内容进入活动世界；卸载并不保证内存立刻回落。实际节点命名/回调时机在 5.8 本地确认。


### UE 编辑器中怎么做（上述 15 分钟内）

- File → New Level → Basic，保存 LabRoot，再建 Basic 地图 LabRoom；打开 LabRoot 后使用 Window → Levels，Levels 菜单 Add Existing（或 Create New）加入 LabRoom，右键子关卡 Change Streaming Method → Blueprint。若 Levels 窗口不支持当前地图，检查是否误建 World Partition 关卡；传统子关卡实验不使用 WP。
- 在 Levels 面板激活 LabRoom 作为当前编辑关卡后放下可识别网格、灯和探针；再将 LabRoot 设为当前关卡，创建根关卡触发器和控制逻辑。保存所有关卡。
- Blueprint 控制器优先通过两个 UMG 按钮或根关卡的两个 Trigger Box 依次发出 Load Stream Level / 显示请求；把 Get Streaming Level 的返回值存为适当引用，绑定流送事件，确认节点或属性访问器可用。
- Play Standalone，先按加载按钮再按显示按钮；在 Output Log、屏幕 Print String 与主角移动情况中对照。再触发 Unload Stream Level（非阻塞），观察 OnLevelUnloaded。把第二个按钮禁用至完成，以避免重复请求；需要快速区域进入/退出的生产状态机是进一步实验。
- 理解传统 Levels 面板可参看 [Level Streaming Overview（UE 5.9）](https://dev.epicgames.com/documentation/unreal-engine/level-streaming-overview-in-unreal-engine?lang=en-US)。以上是可操作的建议路线，不是实际截图；5.8 节点以本地搜索核对。

## 六、排错与性能分析（5 分钟）

公开官方 Blueprint 教程用可控制区域的 actor 演示加载/卸载；本课实验再加入状态与内存观测，不声称是该教程提供的性能数据。自拟复现：玩家到门口，首次出现 40 ms Game Thread 尖峰，而 IO 完成得很早（假设值）。用 Development 包 Unreal Insights Timing Insights 对比加载请求、Loaded、Shown 与探针 BeginPlay；关注 Game Thread 上组件注册、物理和渲染状态创建，比较相同相机/路线的多次运行。若可能，结合 stat levels（命令和输出依构建）、MemReport 与引用追踪。不要仅从 GPU Frame Time 判断关卡加载。

若看不到房间，先检查 descriptor 是否正确、目标 Loaded/Visible、是否真的加入同一 World、是否被其他 Volume/逻辑改变请求；在联网环境还应检查两端流送/可见性及服务器校验策略。释放压力时先查长寿命引用，非必要勿强制 GC 每次切区。

## 七、复盘（5 分钟）

1. ShouldBeLoaded 与 IsLevelLoaded 为什么不同？
2. OnLevelLoaded 和 OnLevelShown 各表示哪道边界？
3. 为什么资源异步加载仍可能让 Game Thread 卡顿？
4. 如何根据速度和加载耗时设计预加载范围？
5. 为什么卸载后内存没有立刻降低？
6. Level Streaming 与 Seamless Travel 对 World 生命周期的作用有什么不同？

验收：成功记录 Loaded 与 Visible 分离的对照；能说明一次加载时的 I/O 和加入世界的不同成本。下一课从手写区域调度进入 World Partition。

## Epic 官方学习资料（2026-12-15）

### UE 5.8 C++ API

已打开并核对页面标题、适用版本和相关符号；不把声明等同于完整实现。

- [ULevelStreaming — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULevelStreaming?application_version=5.8)：目标/实际状态、Loaded 与 Shown 委托。
- [ULevelStreaming::ShouldBeLoaded — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULevelStreaming/ShouldBeLoaded?application_version=5.8)：发出目标不代表即时完成。
- [UGameplayStatics — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UGameplayStatics?application_version=5.8)：流送 Latent 接口。
- [UWorld — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorld?application_version=5.8)：AddToWorld 与时间预算相关参数。

### 官方指南

[Loading and Unloading Levels using Blueprints（UE 5.9）](https://dev.epicgames.com/documentation/en-us/unreal-engine/loading-and-unloading-levels-using-blueprints-in-unreal-engine)：传统流送操作教程，按 5.8 API 核对接口，而非逐字照搬界面。

### 官方视频

[Getting Started with Level Streaming | Live Training | Unreal Engine](https://www.youtube.com/watch?v=GkDg9GPpzXE) — Unreal Engine 官方认证频道，2017-04-11，视频描述注明 UE 4.15.1 和 Content Examples，讨论传统关卡加载、卸载及蓝图控制。打开视频详情失败，标题、版本和主题仅由检索元数据核实；未播放，勿将旧版演示用作 5.8 界面或 World Partition 源码证明。
