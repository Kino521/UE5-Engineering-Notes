# 关卡专题 W05 · World Partition：开放世界怎样自动决定加载哪些内容？

2026-12-15（北京时间） · 关卡专题 05/06 · UE 5.8 · 85 分钟

[上一课 W04：Level Streaming：为什么加载完成不等于关卡可以进入？](004-level-streaming-state-lifecycle.md) · [下一课 W06：Cook、Pak、IoStore 与 Android：为什么手机上加载不了地图？](006-map-cook-pak-iostore-android.md)

> 核实边界：本文以 UE 5.8 官方公开 API 声明与可读官方资料为准。未取得完整对应版本引擎实现，源码路径是研读入口，流程图是教学模型，实际函数调用顺序和平台分支需本地核实。练习、工程复现、示例日志与模拟数据为原创教学设计，未在 UE 编辑器或 Android 设备编译/实测；菜单为建议操作路线，不是已验证截图。公开案例的核实范围见文末。每课建议用时包含实践步骤。

## 一、工程问题：几千个传统子关卡该由谁管理？（10 分钟）

W04 的传统 Level Streaming 适合房间、舞台切换，但百平方公里世界、多个玩家、传送以及团队并行编辑时，逐个维护子关卡边界与触发条件非常难。旧式 World Composition 等手动世界组织方案也面临协作与依赖管理成本。UE5 World Partition 不是抛弃 UWorld/ULevel，而是在这一基础上增加**依据空间与规则自动计算应加载内容的策略层**。这里的历史动机是工程解释，不是引用 Epic 私有决策记录。

如果不用这种策略，要么常驻大量世界内容，要么为每块地图写加载规则、管理边界和引用，易产生遗漏、抖动和团队冲突。World Partition 以组织与自动调度降低人工成本，却需要分区生成、Cook、Data Layer、依赖以及运行时 cell 状态等额外知识。

## 二、编辑时与运行时是两条链（15 分钟）

~~~mermaid
flowchart TD
    A["编辑器：Persistent World / Actor"] --> B["OFPA 与 Actor 元数据"]
    B --> C["Streaming Generation / Cook"]
    C --> D["Runtime Hash 与 Cells / 生成包"]
    E["运行时 Streaming Sources"] --> F["空间与目标状态查询"]
    G["Runtime Data Layers"] --> F
    D --> F
    F --> H["World Partition 流送策略与调度"]
    H --> I["相关 Level 加载及加入 World"]
    I --> J["Actor / Component 可用性"]
~~~

这是一张责任图，不是固定内部类调用顺序。Runtime Cell 与生成包是运行时分区单位；不能假设每个编辑器网格都与单个 ULevel 或文件一一对应。UE 5.8 API 暴露多种 RuntimeHash 派生实现，不能把旧版二维 Runtime Spatial Hash 算法直接当成所有 5.8 项目默认值。以项目实际配置为准。

| 概念 | 职责 | 常见误解 |
| --- | --- | --- |
| OFPA（One File Per Actor） | 改善编辑端单 Actor 存储与协作 | 它保证每个 Actor 单独运行时流送 |
| Actor Descriptor | 描述 Actor 的分区、范围及相关元数据；实际结构按版本核对 | 它本身就是已加载 Actor |
| Runtime Hash / Cell | 组织运行时空间或策略划分、查询目标内容 | 固定等尺寸二维文件切片 |
| Streaming Source | 提供位置、范围/形状、目标状态等加载需求 | 只能来自玩家相机 |
| Runtime Data Layer | 在空间条件外表达内容状态/组合 | 只是编辑器文件夹 |
| HLOD | 以较简化代理呈现远处内容，减少细节负担 | 能取代碰撞、NPC、业务状态与完整原 Actor |

Editor Data Layer 与 Runtime Data Layer 用途不同，Data Layer Assets 与 map-specific Instances 也不等同；具体加载/激活及网络过滤以项目策略核对。Is Spatially Loaded=false 通常不按距离卸载，但仍可能受 Data Layer 等规则影响，不是所有情形永久常驻。

## 三、为什么决定要加载和实际已激活还要分开（15 分钟）

以玩家传送为例。现在角色在 A 区，却要传送到 B 区。如果先 Teleport 然后让玩家位置产生 B 区加载需求，可能踩空、看到代理或空白场景。更合理的设计是使用以目标区域为位置的 Streaming Source 预取内容，观察其流送完成，再结合目标碰撞、目标 Gameplay 与网络状态确认可进入。完成查询只代表相应流送目标，不代表所有业务与渲染异步工作结束。

~~~mermaid
flowchart LR
    A["请求传送 B"] --> S["启用 B 区 Streaming Source"]
    S --> Q{"目标流送已完成？"}
    Q -->|否| W["等待并继续观测，具备超时"]
    W --> Q
    Q -->|是| R["验证碰撞、目标玩法、网络"]
    R --> T["执行传送，释放不再需要的预取源"]
~~~

范围过大导致常驻资产增长，过小导致穿越边界来不及加载。多 Streaming Source（玩家、预取点等）可能扩大总需求。Data Layer 激活和硬引用也会改变实际流送集合；服务端与客户端的配置/策略可能不同，不能从客户端可见性直接推导服务器状态。

## 四、源码阅读（15 分钟）

| 5.8 API 声明路径（Engine/Source 下） | 类/入口 | 建议观察 |
| --- | --- | --- |
| Runtime/Engine/Public/WorldPartition/WorldPartitionSubsystem.h | UWorldPartitionSubsystem、RegisterStreamingSourceProvider、IsStreamingCompleted、IsAllStreamingCompleted | 谁收集需求、怎样判断流送完成 |
| Runtime/Engine/Classes/Components/WorldPartitionStreamingSourceComponent.h | UWorldPartitionStreamingSourceComponent、IsStreamingCompleted、IsStreamingSourceEnabled | 一条 Streaming Source 如何参与调度 |
| Runtime/Engine/Public/WorldPartition/WorldPartitionRuntimeHash.h | UWorldPartitionRuntimeHash 及派生类型 | 抽象层为何不绑死一种空间数据结构 |
| Runtime/Engine/Public/WorldPartition/WorldPartition.h | UWorldPartition::CheckForErrors | 分区生成前的检查与错误定位 |
| Runtime/Engine/Classes/Engine/World.h | UWorld::IsPartitionedWorld | 判定 World 是否关联分区系统 |

可定位 Private/WorldPartition 目录，IDE 查找实际实现。建议先从 StreamingSourceComponent 查询，向 Subsystem、RuntimeHash、生成检查逐层追踪。官方 API 说明了符号/声明与部分实现路径；本课不假定具体 RuntimeHash 下层调用、锁或线程细节已核实。

## 五、实践：传送之前等目标流送完成（15 分钟）

创建专用 Open World 测试关卡，检查 World Settings 的 World Partition 与 Enable Streaming。放置两组明显可识别的远隔场景元素，资源要足够轻量。将远区普通 Actor 配成 Spatially Loaded（不使用额外 Data Layer 作为初次变量），近区放控制按钮。创建一个专用于目标区预取的 Actor（确保它本身在需要时可用，例如非空间加载、没有限制 Layer），添加 World Partition Streaming Source Component，初始禁用；目标位置 B。实验可以通过 Blueprint 控制：

1. 对照：直接 Teleport，从日志与场景观察是否需要等待（不要在无地板位置让角色掉落；可使用安全观察台）。
2. 预取：启用 B 的 Streaming Source 后，在 Timer/事件驱动逻辑中调用组件 Is Streaming Completed。不要在 Game Thread while 循环忙等。设退出条件和超时，防止永久等待。
3. 当完成时再验证目标处地面/角色安全与业务条件，然后服务器权威执行传送（单机实验直接执行）；玩家的新常规 Streaming Source 实际覆盖区域后，再禁用额外预取源。
4. 使用 World Partition 调试显示（如本地可用的 wp.Runtime.ToggleDrawRuntimeHash2D，具体命令依 RuntimeHash 与构建）和 Insights 记录源位置、目标区 Actor 的 BeginPlay/EndPlay、等待耗时。
5. 将某组 Actor 放入 Runtime Data Layer，观察其状态如何与空间加载需求共同决定是否出现（由蓝图控制层状态，具体版本节点以编辑器搜索动作为准）。

预期：预取减少目标区域未就绪的风险，但不会自动把 GPU PSO/业务数据准备变成同步条件。若某 Actor 一直未出现，检查 Data Layer、空间规则、依赖和生成包。示例未编译/运行；不要公布内部真机路径。


### UE 编辑器中怎么做（上述 15 分钟内）

1. File → New Level → Open World（或者 Empty Open World）；另存为 LabWP。检查 World Settings → World Partition Setup / Enable Streaming。新旧模板差异大，不在正式地图上直接运行 Convert Level。
2. 打开 Window → World Partition → World Partition Editor（布局不同可搜索 World Partition），观察编辑器网格和 Load Region/Unload Region 操作。编辑器加载区域只是编辑工作流，不代表打包运行时流送状态。
3. 放置两个测试区域。在 Actor Details 搜索 Is Spatially Loaded 并确认勾选；不要对两个区域建立不必要的强引用。在 World Partition/Data Layers 面板建立测试的 Runtime Data Layer（如用此对照），观察层的 Runtime State。
4. 创建 BP_PrefetchPoint：Add Component 搜索 World Partition Streaming Source，拖到目的地；将此控制 Actor 配成需要时不依赖被预取区的空间加载（避免循环依赖）。在 Event Graph 中通过 Enable Streaming Source 与 Is Streaming Completed，使用 Set Timer by Event 定期查询，成功后 Clear Timer；目标准备后再触发传送，超时则退出，预取释放后使用 Disable Streaming Source。
5. PIE 先检查状态，再 Standalone 或 Development 包比较；用 World Partition 编辑器的可视化与运行时调试分别检查。界面和节点按本地版本明细，不把公开 5.9 指南当作实测 5.8 截图。

## 六、公开工程经验与排错（10 分钟）

Unreal Fest Chicago 2026 上 Unknown Worlds 分享 Subnautica 2 大世界多人开发经验，涉及 World Partition、OFPA、Level Instances、植被/PCG、运行时和编辑器性能。Epic 官方视频与活动页的公开简介可核实上述主题；并未在本课查看完整演示，因此不引用其具体性能指标或未验证结论。

自拟排错：手机在城区转动相机时卡顿，并非所有卡顿都来自 cell 加载。先检查 Streaming Source 是否频繁穿越阈值、目标范围重叠；随后判断新 cell 加入时 Actor/组件注册、碰撞、渲染或 PSO 占用；最后检查长期引用或 Data Layer 扩张。对照固定路线，在同一设备 2–3 次运行记录加载耗时分布、Game Thread 峰值与内存，不伪造实测。若生成包在 Android 缺失，下一课从 Cook 与容器边界定位。

## 七、复盘（5 分钟）

1. 为什么 OFPA 和 runtime streaming 不是同一个机制？
2. Runtime Hash 与 Cell 为什么不等于固定二维 .umap？
3. Streaming Source 与 Runtime Data Layer 如何共同影响内容？
4. 为什么传送前预取比传送后才触发更可靠？
5. IsStreamingCompleted 为真后为什么还检查玩法条件？
6. 用户角色是否可见，与远距离 HLOD 的职能有什么不同？

验收：能用两个源位置与一项 Layer 变化解释实际加载集合，并指出运行时调度成本而非只会勾 Enable Streaming。下一课接入 Cook、Pak 和 IoStore。

## Epic 官方学习资料（2026-12-15）

### UE 5.8 C++ API

已打开并核对页面标题、适用版本和相关符号；不把声明等同于完整实现。

- [UWorldPartitionSubsystem — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorldPartitionSubsystem?application_version=5.8)：Streaming Source 注册及完成查询。
- [UWorldPartitionStreamingSourceComponent — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorldPartitionStreamingSourceCo-?application_version=5.8)：IsStreamingCompleted、启用状态。
- [UWorldPartitionRuntimeHash — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorldPartitionRuntimeHash?application_version=5.8)：多种 RuntimeHash 实现。
- [UWorldPartition::CheckForErrors（页面标示 UE 5.8） — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorldPartition/CheckForErrors)：分区生成错误检查。
- [UWorld::IsPartitionedWorld（页面标示 UE 5.8） — UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UWorld/IsPartitionedWorld)：世界是否包含关联的分区对象。

### 官方指南

[World Partition（UE 5.9）](https://dev.epicgames.com/documentation/unreal-engine/world-partition-in-unreal-engine?lang=es-MX) 与 [World Partition - Data Layers（UE 5.9）](https://dev.epicgames.com/documentation/unreal-engine/world-partition-data-layers-in-unreal-engine)：自动空间流送与数据层概览。本文核心类接口仍以 5.8 API 为准。

### 官方视频

[Lessons Learned from Building a Very Large Open World Game in UE5 | Unreal Fest Chicago 2026](https://www.youtube.com/watch?v=AalP65lrtpo) — Unreal Engine 官方认证频道，2026-07-22，Unknown Worlds 的 Subnautica 2 案例；[Epic 活动页](https://dev.epicgames.com/community/learning/tutorials/bLEZ0/unreal-engine-lessons-learned-from-building-a-very-large-open-world-game-in-ue5-unreal-fest-chicago-2026)。视频页打开成功但仅返回少量文本，活动页正文不可读，标题、频道、讲者、案例与主题由公开简介交叉核实；确切小版本和时间戳未核实，未播放验证。
