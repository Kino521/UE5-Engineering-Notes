# UE5 进阶课程目录

[返回仓库首页](../README.md)

课程按技术模块归档，课号沿用原系列。首次阅读可以从第 1 课开始，也可以按模块查找工程问题。

**按主题跳转**

[1 引擎入门](foundations/001-actor-and-component.md) · [11 渲染基础](rendering/011-rhi-render-hardware-interface.md) · [17 对象与引用](foundations/017-uobject-gc.md) · [23 任务调度](foundations/023-thread-pool.md) · [27 数据结构](foundations/027-tarray-storage.md) · [35 资产管理](foundations/035-primary-asset-id.md) · [41 模块与插件](foundations/041-module-boundary.md) · [53 配置与存档](foundations/053-developer-settings.md) · [59 生命周期](foundations/059-game-instance.md) · [65 Tick 与输入](foundations/065-tick-prerequisites.md) · [71 UMG 与 Slate](foundations/071-list-view-items.md) · [77 性能分析](foundations/077-frame-budget.md) · [83 Android 打包](foundations/083-uat-build-cook-run.md) · [89 JNI 与启动](foundations/089-android-launch-activity.md) · [95 真机排障](foundations/095-android-save-path.md) · [101 工具与测试](foundations/101-automation-rule-test.md) · [107 网格绘制](foundations/107-primitive-scene-proxy.md) · [113 移动渲染](foundations/113-mobile-shading-path.md) · [117 Shader 与 PSO](foundations/117-shader-permutations.md) · [122 RHI 与 Vulkan](rendering/122-rhi-vulkan.md) · [125 Pak 专项](packaging/125-platform-file.md) · [135 材质专项](materials/135-material-slots-component-override.md)

## 基础架构

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| 1 | [Actor 和 Component 到底是什么](foundations/001-actor-and-component.md) | 已补录 · 2026-12-08 |
| 2 | [UObject → Actor → Pawn → Character](foundations/002-uobject-actor-pawn-character.md) | 已补录 · 2026-12-08 |
| 3 | [输入系统——为什么按下 W，角色会向前走？](foundations/003-enhanced-input-character-movement.md) · [交互演示](../demos/advanced/003-enhanced-input-lab.html) | 已补录 · 2026-12-08 |
| 4 | [GameMode——点击 Play 后，UE 为什么知道要生成哪个角色？](foundations/004-gamemode-default-pawn-player-start.md) · [交互演示](../demos/advanced/004-gamemode-spawn-lab.html) · [Epic 图文教程](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/setting-up-a-game-mode-in-unreal-engine) · [官方视频（UE 4.8）](https://www.youtube.com/watch?v=r2flZ-rqQ2k) | 已补录 · 2026-12-09 |
| 5 | [Class、Object、Reference——Blueprint 里最容易混淆的三个概念](foundations/005-blueprint-class-object-reference.md) · [交互模拟](../demos/advanced/005-class-object-reference-lab.html) · [Epic 图文教程](https://dev.epicgames.com/documentation/unreal-engine/blueprint-communications-in-unreal-engine?lang=zh-CN) · [官方视频（UE 4.2）](https://www.youtube.com/watch?v=xu7ymhN_7Lo) | 已补录 · 2026-12-09 |
| 6 | [Hard Reference、Soft Reference 与 Reference Viewer](foundations/006-hard-soft-references-reference-viewer.md) · [交互模拟](../demos/advanced/006-hard-soft-loading-lab.html) · [Epic 图文教程](https://dev.epicgames.com/documentation/unreal-engine/reference-viewer-in-unreal-engine?lang=zh-CN) · [官方视频（UE 4.25）](https://www.youtube.com/watch?v=K0ENnLV19Cw&t=933s) | 已补录 · 2026-12-10 |
| 7 | [从 StaticMesh 到屏幕像素——UE 到底是怎么把一个 Cube 画出来的？](foundations/007-static-mesh-to-screen.md) · [离线交互实验](../demos/advanced/007-staticmesh-pipeline-lab.html) · [Epic 网格绘制管线（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine?application_version=5.8) · [官方视频（UE 4.22）](https://www.youtube.com/watch?v=UJ6f1pm_sdU) | 已补录（重整理版） · 2026-12-15 |
| 8 | [Vertex Shader、Pixel Shader、Draw Call 与 PSO](foundations/008-vertex-pixel-shader-draw-call-pso.md) · [离线交互实验](../demos/advanced/008-shader-pso-drawcall-lab.html) · [Epic Shader Development（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine?application_version=5.8) · [官方视频：Shader Stuttering](https://www.youtube.com/live/i35yf-wh3Bs) | 已补录（重整理版） · 2026-12-15 |
| 9 | [Game Thread、Render Thread、RHI Thread、GPU 到底谁在干什么？](foundations/009-game-render-rhi-gpu-threads.md) · [离线交互实验](../demos/advanced/009-thread-frame-pipeline-lab.html) · [Epic Threaded Rendering（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine?application_version=5.8) · [官方视频（UE 5.6/5.7）](https://www.youtube.com/watch?v=vnbARZHccpQ) | 已补录（重整理版） · 2026-12-15 |
| 10 | [UE5 如何设计调试体系？从两条相同的初始化日志说起](foundations/010-debugging-tools.md) · [离线交互实验](../demos/advanced/010-log-trace-dedupe-lab.html) · [Epic Asserts（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/asserts-in-unreal-engine?application_version=5.8) · [官方视频（UE 5.6/5.7）](https://www.youtube.com/watch?v=C-AjCqjKRSs) | 已补录（架构推导版） · 2026-12-16 |

## 渲染

**历史课程补录：** 第 11、12 课的主题可从历史对话核实，但原始 Markdown 未找回；因此现有两篇是按官方资料重建的讲义。**第 13、14 课历史主题和原稿目前都无法核实**，以下新增的 Global Shader / GPU Readback 是根据 RDG 后续知识关系设计的**新编衔接稿**，不能当作历史课原文或原主题恢复。它们也不是 UE_DAY 的 Day013/Day014。第 122 课则继续深入 RHI/Vulkan 的工程职责。

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| 11 | [RHI：为什么同一渲染器能驱动 D3D12、Vulkan 与 Metal？](rendering/011-rhi-render-hardware-interface.md) · [交互实验](../demos/advanced/011-rhi-backend-lab.html) · [Epic 官方 RHI 视频](https://dev.epicgames.com/community/learning/tutorials/7Ox6/unreal-engine-new-gpu-profiler-and-rhi-submission-pipeline) | **历史主题重建版** · 2026-12-17 · 原文未找回 |
| 12 | [RDG：为什么 UE5 不让每个 Pass 自己管理所有 GPU 纹理？](rendering/012-rdg-render-dependency-graph.md) · [交互实验](../demos/advanced/012-rdg-dependency-memory-lab.html) · [Epic 官方 RDG 文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/render-dependency-graph-in-unreal-engine?application_version=5.8) | **历史主题重建版** · 2026-12-17 · 原文未找回 |
| 13 | [Global Shader / RDG Compute：为什么 GPU 计算不一定要经过 Material？](rendering/013-global-shader-compute-rdg.md) · [离线交互](../demos/advanced/013-global-shader-dispatch-lab.html) | **新编衔接稿** · 2026-12-17 · 原历史主题未查明 |
| 14 | [GPU Readback：为什么读一个像素也可能卡顿？](rendering/014-gpu-readback-sync-async.md) · [离线交互](../demos/advanced/014-gpu-readback-latency-lab.html) | **新编衔接稿** · 2026-12-17 · 原历史主题未查明 |
| 15 | [Texture Streaming：为什么地面先糊后清晰？](rendering/015-texture-streaming-mip-budget.md) · [交互实验](../demos/advanced/015-texture-streaming-budget-lab.html) | **新编衔接稿，历史原题未知** · 2026-12-17 |
| 16 | [Streaming Virtual Texturing：为什么超大贴图按 Tile 加载？](rendering/016-streaming-virtual-texturing-tile-pool.md) · [交互实验](../demos/advanced/016-virtual-texture-tile-cache-lab.html) | **新编衔接稿，历史原题未知** · 2026-12-17 |

## C++ 基础续课

接续第 16 课，从纹理驻留走到对象生命周期。第 17–121 课为新编练习，独立于进阶连载。

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| 17 | [关掉背包，谁还在留着图标？](foundations/017-uobject-gc.md) · [离线实验](../demos/advanced/017-uobject-gc.html) | 新编 · 2026-12-24 |
| 18 | [快速滑动背包，为什么图标会显示错位？](foundations/018-async-icon.md) · [离线实验](../demos/advanced/018-async-icon.html) | 新编 · 2026-12-24 |
| 19 | [背包关了，为什么 C++ 数据还活着？](foundations/019-smart-pointer-ownership.md) · [离线实验](../demos/advanced/019-smart-pointer-ownership.html) | 新编 · 2026-12-24 |
| 20 | [背包开了三次，为什么一次更新响三次？](foundations/020-delegate-lambda-lifetime.md) · [离线实验](../demos/advanced/020-delegate-lambda-lifetime.html) | 新编 · 2026-12-24 |
| 21 | [两个线程各加一次，为什么背包只多了一件？](foundations/021-thread-safety.md) · [离线实验](../demos/advanced/021-thread-safety.html) | 新编 · 2026-12-26 |
| 22 | [背包统计搬到后台，游戏线程为什么还在等？](foundations/022-task-dependencies.md) · [离线实验](../demos/advanced/022-task-dependencies.html) | 新编 · 2026-12-26 |
| 23 | [线程池还有工作线程，为什么图标仍在排队？](foundations/023-thread-pool.md) · [离线实验](../demos/advanced/023-thread-pool.html) | 新编 · 2026-12-26 |
| 24 | [从 Task Graph 到 UE::Tasks，谁来等任务完成？](foundations/024-taskgraph-and-tasks.md) · [离线实验](../demos/advanced/024-taskgraph-and-tasks.html) | 新编 · 2026-12-26 |
| 25 | [把背包评分换成 ParallelFor，为什么反而慢了？](foundations/025-parallel-for.md) · [离线实验](../demos/advanced/025-parallel-for.html) | 新编 · 2026-12-26 |
| 26 | [评分只算了 2 ms，为什么背包要等 18 ms？](foundations/026-insights-task-timing.md) · [离线实验](../demos/advanced/026-insights-task-timing.html) | 新编 · 2026-12-26 |
| 27 | [背包扩容后，保存的装备地址还能用吗？](foundations/027-tarray-storage.md) · [离线实验](../demos/advanced/027-tarray-storage.html) | 新编 · 2026-12-26 |
| 28 | [给背包装一个 TMap，为什么还是找错装备？](foundations/028-tmap-instance-index.md) · [离线实验](../demos/advanced/028-tmap-instance-index.html) | 新编 · 2026-12-26 |
| 29 | [批量选择三次，为什么只有两件装备？](foundations/029-tset-selection.md) · [离线实验](../demos/advanced/029-tset-selection.html) | 新编 · 2026-12-26 |
| 30 | [IronSword 和 ironsword，在 UE 里算同一个名字吗？](foundations/030-fname-fstring.md) · [离线实验](../demos/advanced/030-fname-fstring.html) | 新编 · 2026-12-26 |
| 31 | [切到英文后，为什么背包还在说“获得了”？](foundations/031-ftext-localization.md) · [离线实验](../demos/advanced/031-ftext-localization.html) | 新编 · 2026-12-26 |
| 32 | [策划把攻击力改到 50，为什么背包仍显示 42？](foundations/032-data-table-rows.md) · [离线实验](../demos/advanced/032-data-table-rows.html) | 新编 · 2026-12-26 |
| 33 | [只显示四个格子，为什么表里的图标都来了？](foundations/033-table-icon-loading.md) · [离线实验](../demos/advanced/033-table-icon-loading.html) | 新编 · 2026-12-26 |
| 34 | [三把传奇武器需要专属展示，要给全表加字段吗？](foundations/034-data-asset-boundary.md) · [离线实验](../demos/advanced/034-data-asset-boundary.html) | 新编 · 2026-12-26 |
| 35 | [内容浏览器里有两把武器，为什么主资产列表为空？](foundations/035-primary-asset-id.md) · [离线实验](../demos/advanced/035-primary-asset-id.html) | 新编 · 2026-12-26 |
| 36 | [只找传说装备，得把每件配置都加载一次吗？](foundations/036-asset-registry-tags.md) · [离线实验](../demos/advanced/036-asset-registry-tags.html) | 新编 · 2026-12-26 |
| 37 | [列表只要图标，怎样让预览网格晚一点加载？](foundations/037-asset-bundles.md) · [离线实验](../demos/advanced/037-asset-bundles.html) | 新编 · 2026-12-26 |
| 38 | [关掉详情页，为什么商店预览也没了？](foundations/038-shared-bundle-state.md) · [离线实验](../demos/advanced/038-shared-bundle-state.html) | 新编 · 2026-12-26 |
| 39 | [商店还没点开，值得提前加载下一把剑吗？](foundations/039-preload-handle.md) · [离线实验](../demos/advanced/039-preload-handle.html) | 新编 · 2026-12-26 |
| 40 | [编辑器里能预览，为什么 Android 手机上只有占位图？](foundations/040-asset-delivery-audit.md) · [离线实验](../demos/advanced/040-asset-delivery-audit.html) | 新编 · 2026-12-26 |
| 41 | [只搬了一个评分函数，为什么工程就编不过了？](foundations/041-module-boundary.md) · [离线实验](../demos/advanced/041-module-boundary.html) | 新编 · 2026-12-26 |
| 42 | [依赖明明加了，为什么另一个模块仍然编不过？](foundations/042-build-cs-dependencies.md) · [离线实验](../demos/advanced/042-build-cs-dependencies.html) | 新编 · 2026-12-26 |
| 43 | [Development Editor 能编，为什么 Development Game 报错？](foundations/043-target-rules.md) · [离线实验](../demos/advanced/043-target-rules.html) | 新编 · 2026-12-26 |
| 44 | [找不到 generated.h，是谁忘了提交文件？](foundations/044-uht-generated-headers.md) · [离线实验](../demos/advanced/044-uht-generated-headers.html) | 新编 · 2026-12-26 |
| 45 | [没改过的 .cpp 为什么今天突然编不过？](foundations/045-unity-pch-iwyu.md) · [离线实验](../demos/advanced/045-unity-pch-iwyu.html) | 新编 · 2026-12-26 |
| 46 | [声明和实现都有，链接器为什么还说找不到？](foundations/046-linker-module-api.md) · [离线实验](../demos/advanced/046-linker-module-api.html) | 新编 · 2026-12-26 |
| 47 | [点了三次 Play，StartupModule 应该执行几次？](foundations/047-startup-module-count.md) · [离线实验](../demos/advanced/047-startup-module-count.html) | 新编 · 2026-12-26 |
| 48 | [把启动阶段调晚，为什么反而收不到通知？](foundations/048-module-loading-phase.md) · [离线实验](../demos/advanced/048-module-loading-phase.html) | 新编 · 2026-12-26 |
| 49 | [把背包工具拷到另一个项目，为什么插件能看到却用不了？](foundations/049-plugin-descriptor.md) · [离线实验](../demos/advanced/049-plugin-descriptor.html) | 新编 · 2026-12-26 |
| 50 | [插件里的默认图标，为什么用 /Game 找不到？](foundations/050-plugin-content-paths.md) · [离线实验](../demos/advanced/050-plugin-content-paths.html) | 新编 · 2026-12-26 |
| 51 | [插件里有一份文本，为什么打包后找不到了？](foundations/051-runtime-dependencies.md) · [离线实验](../demos/advanced/051-runtime-dependencies.html) | 新编 · 2026-12-26 |
| 52 | [改了 DefaultGame.ini，为什么手机还在用旧值？](foundations/052-config-hierarchy.md) · [离线实验](../demos/advanced/052-config-hierarchy.html) | 新编 · 2026-12-26 |
| 53 | [策划改了预览数量，为什么游戏还在读 2？](foundations/053-developer-settings.md) · [离线实验](../demos/advanced/053-developer-settings.html) | 新编 · 2026-12-26 |
| 54 | [点了取消，为什么重开游戏还是 30 帧？](foundations/054-game-user-settings.md) · [离线实验](../demos/advanced/054-game-user-settings.html) | 新编 · 2026-12-26 |
| 55 | [背包关掉再打开，究竟要保存什么？](foundations/055-save-game-slot.md) · [离线实验](../demos/advanced/055-save-game-slot.html) | 新编 · 2026-12-26 |
| 56 | [存档已经异步了，为什么捡到物品还会卡？](foundations/056-async-save-load.md) · [离线实验](../demos/advanced/056-async-save-load.html) | 新编 · 2026-12-26 |
| 57 | [新版把药水改名，老玩家的 7 瓶去了哪里？](foundations/057-save-migration.md) · [离线实验](../demos/advanced/057-save-migration.html) | 新编 · 2026-12-26 |
| 58 | [连续捡了三瓶药，为什么最后只存下一瓶？](foundations/058-save-queue.md) · [离线实验](../demos/advanced/058-save-queue.html) | 新编 · 2026-12-26 |
| 59 | [背包关了，谁来等存档写完？](foundations/059-game-instance.md) · [离线实验](../demos/advanced/059-game-instance.html) | 新编 · 2026-12-26 |
| 60 | [三个插件都想接管 GameInstance，怎么办？](foundations/060-game-instance-subsystem.md) · [离线实验](../demos/advanced/060-game-instance-subsystem.html) | 新编 · 2026-12-26 |
| 61 | [点的是第二个窗口，怎么改了第一个背包？](foundations/061-pie-world-context.md) · [离线实验](../demos/advanced/061-pie-world-context.html) | 新编 · 2026-12-26 |
| 62 | [地牢卸载后，寻路提示怎么还指向旧宝箱？](foundations/062-world-subsystem.md) · [离线实验](../demos/advanced/062-world-subsystem.html) | 新编 · 2026-12-26 |
| 63 | [分屏时，为什么两个人的背包一起翻页？](foundations/063-local-player-subsystem.md) · [离线实验](../demos/advanced/063-local-player-subsystem.html) | 新编 · 2026-12-26 |
| 64 | [宝箱离场又回来，旧回调为什么还能点亮它？](foundations/064-actor-end-play.md) · [离线实验](../demos/advanced/064-actor-end-play.html) | 新编 · 2026-12-26 |
| 65 | [箭头总慢一帧，该让谁先 Tick？](foundations/065-tick-prerequisites.md) · [离线实验](../demos/advanced/065-tick-prerequisites.html) | 新编 · 2026-12-26 |
| 66 | [附近有多少宝箱，需要每帧都查吗？](foundations/066-gameplay-timers.md) · [离线实验](../demos/advanced/066-gameplay-timers.html) | 新编 · 2026-12-26 |
| 67 | [按一次确认，怎么把背包外的宝箱也开了？](foundations/067-input-context.md) · [离线实验](../demos/advanced/067-input-context.html) | 新编 · 2026-12-26 |
| 68 | [按住一秒，为什么喝掉了六瓶药？](foundations/068-input-trigger-events.md) · [离线实验](../demos/advanced/068-input-trigger-events.html) | 新编 · 2026-12-26 |
| 69 | [背包开关三次，为什么刷新回调来了三遍？](foundations/069-widget-lifetime.md) · [离线实验](../demos/advanced/069-widget-lifetime.html) | 新编 · 2026-12-26 |
| 70 | [鼠标能点，为什么手柄确认键没反应？](foundations/070-ui-input-focus.md) · [离线实验](../demos/advanced/070-ui-input-focus.html) | 新编 · 2026-12-26 |
| 71 | [三千件物品，要创建三千个背包控件吗？](foundations/071-list-view-items.md) · [离线实验](../demos/advanced/071-list-view-items.html) | 新编 · 2026-12-26 |
| 72 | [滚动背包后，药水怎么戴上了头盔的红点？](foundations/072-list-entry-reuse.md) · [离线实验](../demos/advanced/072-list-entry-reuse.html) | 新编 · 2026-12-26 |
| 73 | [数量从 7 变成 6，为什么 RequestRefresh 没改文字？](foundations/073-list-item-notify.md) · [离线实验](../demos/advanced/073-list-item-notify.html) | 新编 · 2026-12-26 |
| 74 | [只改一个数字，为什么旁边的图标也动了？](foundations/074-slate-invalidation.md) · [离线实验](../demos/advanced/074-slate-invalidation.html) | 新编 · 2026-12-26 |
| 75 | [换一张高清图标，为什么整行突然变高？](foundations/075-image-brush-size.md) · [离线实验](../demos/advanced/075-image-brush-size.html) | 新编 · 2026-12-26 |
| 76 | [明明只要一瓶药，为什么显示了整张图集？](foundations/076-atlas-region.md) · [离线实验](../demos/advanced/076-atlas-region.html) | 新编 · 2026-12-26 |
| 77 | [背包首开卡了 42 毫秒，先查谁？](foundations/077-frame-budget.md) · [离线实验](../demos/advanced/077-frame-budget.html) | 新编 · 2026-12-26 |
| 78 | [平均帧率很高，怎么还看得见卡顿？](foundations/078-frame-percentiles.md) · [离线实验](../demos/advanced/078-frame-percentiles.html) | 新编 · 2026-12-26 |
| 79 | [同样是 45 帧，为什么换块屏幕就顺了？](foundations/079-mobile-frame-pacing.md) · [离线实验](../demos/advanced/079-mobile-frame-pacing.html) | 新编 · 2026-12-26 |
| 80 | [关掉背包，内存为什么没回到原点？](foundations/080-llm-memory-tags.md) · [离线实验](../demos/advanced/080-llm-memory-tags.html) | 新编 · 2026-12-26 |
| 81 | [净增长只有 3 MiB，为什么能查到 11 MiB 新分配？](foundations/081-memory-insights.md) · [离线实验](../demos/advanced/081-memory-insights.html) | 新编 · 2026-12-26 |
| 82 | [明明配了低档，为什么手机还在用高档参数？](foundations/082-android-device-profile.md) · [离线实验](../demos/advanced/082-android-device-profile.html) | 新编 · 2026-12-26 |
| 83 | [打包显示成功，手机上为什么还是昨天的背包？](foundations/083-uat-build-cook-run.md) · [离线实验](../demos/advanced/083-uat-build-cook-run.html) | 新编 · 2026-12-26 |
| 84 | [Android Studio 能编译，为什么 UE 说 SDK 不可用？](foundations/084-turnkey-toolchain.md) · [离线实验](../demos/advanced/084-turnkey-toolchain.html) | 新编 · 2026-12-26 |
| 85 | [提高 targetSdk，老手机就一定装不上了吗？](foundations/085-android-api-levels.md) · [离线实验](../demos/advanced/085-android-api-levels.html) | 新编 · 2026-12-26 |
| 86 | [我没加过这个 AAR，它怎么进了安装包？](foundations/086-gradle-dependency.md) · [离线实验](../demos/advanced/086-gradle-dependency.html) | 新编 · 2026-12-26 |
| 87 | [插件写进了 XML，为什么最终清单里没有？](foundations/087-android-upl-manifest.md) · [离线实验](../demos/advanced/087-android-upl-manifest.html) | 新编 · 2026-12-26 |
| 88 | [base.apk 里没有游戏 so，手机怎么还能运行？](foundations/088-android-bundle-splits.md) · [离线实验](../demos/advanced/088-android-bundle-splits.html) | 新编 · 2026-12-26 |
| 89 | [点下桌面图标，第一段游戏代码在哪里？](foundations/089-android-launch-activity.md) · [离线实验](../demos/advanced/089-android-launch-activity.html) | 新编 · 2026-12-26 |
| 90 | [已经进了 JNI_OnLoad，为什么游戏还没开始？](foundations/090-android-native-entry.md) · [离线实验](../demos/advanced/090-android-native-entry.html) | 新编 · 2026-12-26 |
| 91 | [Java 方法明明存在，JNI 为什么找不到？](foundations/091-jni-method-signature.md) · [离线实验](../demos/advanced/091-jni-method-signature.html) | 新编 · 2026-12-26 |
| 92 | [Android 回调到了，为什么不能直接改背包？](foundations/092-jni-thread-handoff.md) · [离线实验](../demos/advanced/092-jni-thread-handoff.html) | 新编 · 2026-12-26 |
| 93 | [弹窗一出现就停渲染，焦点能代表前后台吗？](foundations/093-android-surface-focus.md) · [离线实验](../demos/advanced/093-android-surface-focus.html) | 新编 · 2026-12-26 |
| 94 | [回到游戏后，为什么背包动画有时不动，有时跑两倍？](foundations/094-application-lifecycle.md) · [离线实验](../demos/advanced/094-application-lifecycle.html) | 新编 · 2026-12-26 |
| 95 | [手机里找不到存档，游戏怎么还能读到？](foundations/095-android-save-path.md) · [离线实验](../demos/advanced/095-android-save-path.html) | 新编 · 2026-12-26 |
| 96 | [没有看到那条 UE_LOG，就能判定函数没执行吗？](foundations/096-android-logcat.md) · [离线实验](../demos/advanced/096-android-logcat.html) | 新编 · 2026-12-26 |
| 97 | [崩溃栈只有 so 名和 pc，怎么回到自己的 C++？](foundations/097-android-native-symbols.md) · [离线实验](../demos/advanced/097-android-native-symbols.html) | 新编 · 2026-12-26 |
| 98 | [游戏没崩，系统为什么说应用无响应？](foundations/098-android-anr.md) · [离线实验](../demos/advanced/098-android-anr.html) | 新编 · 2026-12-26 |
| 99 | [刚进游戏很流畅，十分钟后为什么开始掉帧？](foundations/099-android-thermal.md) · [离线实验](../demos/advanced/099-android-thermal.html) | 新编 · 2026-12-26 |
| 100 | [优化了三周，怎么证明这版背包真的更顺？](foundations/100-mobile-performance-review.md) · [离线实验](../demos/advanced/100-mobile-performance-review.html) | 新编 · 2026-12-26 |
| 101 | [一瓶药能不能堆到 99，为什么要等打包后才发现？](foundations/101-automation-rule-test.md) · [离线实验](../demos/advanced/101-automation-rule-test.html) | 新编 · 2026-12-26 |
| 102 | [策划把上限填成 0，能不能在提交前指出具体资产？](foundations/102-asset-data-validation.md) · [离线实验](../demos/advanced/102-asset-data-validation.html) | 新编 · 2026-12-26 |
| 103 | [验证全绿，怎么证明它真的扫到了四份资产？](foundations/103-editor-python-inventory.md) · [离线实验](../demos/advanced/103-editor-python-inventory.html) | 新编 · 2026-12-26 |
| 104 | [两份物品都合法，为什么组合起来就出错？](foundations/104-audit-commandlet.md) · [离线实验](../demos/advanced/104-audit-commandlet.html) | 新编 · 2026-12-26 |
| 105 | [只检查这次 P4 改动，为什么还是漏了重复 ID？](foundations/105-perforce-change-scope.md) · [离线实验](../demos/advanced/105-perforce-change-scope.html) | 新编 · 2026-12-26 |
| 106 | [流水线亮了绿灯，为什么一条测试都没跑？](foundations/106-ci-buildgraph.md) · [离线实验](../demos/advanced/106-ci-buildgraph.html) | 新编 · 2026-12-26 |
| 107 | [宝箱已经移动，渲染线程为什么还要一份代理？](foundations/107-primitive-scene-proxy.md) · [离线实验](../demos/advanced/107-primitive-scene-proxy.html) | 新编 · 2026-12-26 |
| 108 | [主相机看得到宝箱，小地图里为什么没有？](foundations/108-view-relevance.md) · [离线实验](../demos/advanced/108-view-relevance.html) | 新编 · 2026-12-26 |
| 109 | [一个宝箱分两种材质，到底要画几次？](foundations/109-mesh-batch-elements.md) · [离线实验](../demos/advanced/109-mesh-batch-elements.html) | 新编 · 2026-12-26 |
| 110 | [拿到顶点编号 4，GPU 怎么找到它的 UV？](foundations/110-vertex-factory.md) · [离线实验](../demos/advanced/110-vertex-factory.html) | 新编 · 2026-12-26 |
| 111 | [同一块锁扣，为什么在不同 Pass 里画法不同？](foundations/111-mesh-pass-processor.md) · [离线实验](../demos/advanced/111-mesh-pass-processor.html) | 新编 · 2026-12-26 |
| 112 | [命令已经缓存，为什么每帧还在画二十只箱子？](foundations/112-mesh-draw-cache.md) · [离线实验](../demos/advanced/112-mesh-draw-cache.html) | 新编 · 2026-12-26 |
| 113 | [手机用的是 Vulkan，怎么还要问前向还是延迟？](foundations/113-mobile-shading-path.md) · [离线实验](../demos/advanced/113-mobile-shading-path.html) | 新编 · 2026-12-26 |
| 114 | [多写了几张 GBuffer，为什么外存带宽没翻倍？](foundations/114-tile-memory.md) · [离线实验](../demos/advanced/114-tile-memory.html) | 新编 · 2026-12-26 |
| 115 | [宝箱没多画几个，为什么开光晕就掉帧？](foundations/115-mobile-overdraw.md) · [离线实验](../demos/advanced/115-mobile-overdraw.html) | 新编 · 2026-12-26 |
| 116 | [分辨率降到 80%，为什么帧时间只省了两毫秒？](foundations/116-resolution-budget.md) · [离线实验](../demos/advanced/116-resolution-budget.html) | 新编 · 2026-12-26 |
| 117 | [只加三个开关，为什么着色器编译量突然变大？](foundations/117-shader-permutations.md) · [离线实验](../demos/advanced/117-shader-permutations.html) | 新编 · 2026-12-26 |
| 118 | [编辑器秒开材质，为什么 Android 包还会缺 Shader？](foundations/118-shader-map-cook.md) · [离线实验](../demos/advanced/118-shader-map-cook.html) | 新编 · 2026-12-26 |
| 119 | [顶点和像素着色器都一样，为什么还要第二条管线？](foundations/119-graphics-pso.md) · [离线实验](../demos/advanced/119-graphics-pso.html) | 新编 · 2026-12-26 |
| 120 | [预缓存开了，第一次打开宝箱为什么还会卡？](foundations/120-pso-precache-validation.md) · [离线实验](../demos/advanced/120-pso-precache-validation.html) | 新编 · 2026-12-26 |
| 121 | [着色器已经打进包，怎样把第一次绘制的等待提前？](foundations/121-shader-compilation-pso.md) · [离线实验](../demos/advanced/121-shader-compilation-pso.html) | 新编 · 2026-12-26 |

## 第 122 课起的渲染进阶

第 121 课介绍了着色器与管线状态对象（PSO）。第 122 课从这里接着问：当 UE 发起一次绘制，哪些工作由 RHI 描述，哪些工作由 Vulkan 后端完成？

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| 122 | [RHI 与 Vulkan：为什么同一个 UE 渲染器能运行在不同图形 API 上？](rendering/122-rhi-vulkan.md) | 已发布 · 2026-12-09 |
| 123 | [GPU Resource Lifetime 与 Fence：为什么 UObject 已销毁，GPU Buffer 却不能立即释放？](rendering/123-gpu-resource-lifetime-fence.md) | 已发布 · 2026-12-12 |
| 124 | [GPU Upload 与动态缓冲：为什么每帧更新顶点数据需要 Ring Buffer 和资源重命名？](rendering/124-gpu-upload-dynamic-buffer.md) | 已发布 · 2026-12-14 |

## Pak 专项

[Pak EX01 · 雪山集市分包八课](packaging/EX01-shared-asset-chunk-rules.md)

[雪山集市 · Pak 构建、分包与补丁 EX02–EX11](packaging/README.md) · [下载互动练习](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html) · [大厅按钮让首包多了 20 MB](packaging/EX02-uat-to-unrealpak.md) · [返场补丁里怎么没有海报？](packaging/EX08-generate-patch.md)

[Pak 源码研读 · 第 125–134 课、EX01–EX11 与实验](packaging/PAK_SERIES.md)

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| 125 | [假如让你从零发明 Pak](packaging/125-platform-file.md) | 已发布 · 2026-12-14 · 源码推演版 |
| 126 | [30 万个文件，怎么找到那 9 个字节？](packaging/126-pak-format-index.md) | 已发布 · 2026-12-15 · 源码推演版 |
| 127 | [游戏没重启，新下载的文件怎么就能读了？](packaging/127-pak-platform-file-mount.md) | 已发布 · 2026-12-15 · 源码推演版 |
| 128 | [两个包里有同名文件，游戏读哪份？](packaging/128-mount-point-path-pak-order.md) | 已发布 · 2026-12-15 · 源码推演版 |
| 129 | [补丁变小了，进地图怎么反而更卡了？](packaging/129-pak-file-read-compression.md) | 已发布 · 2026-12-16 · 源码推演版 |
| 130 | [加密了，为什么还要签名？](packaging/130-pak-encryption-signing.md) | 已发布 · 2026-12-17 · 源码推演版 |
| 131 | [从零写一个自己的 Pak 分析工具](packaging/131-pak-list-audit.md) · [Python 工具](packaging/131-tool/pak_audit.py) | 已发布 · 2026-12-18 · 源码推演版 |
| 132 | [有了 Pak，为什么还要引入 IoStore？](packaging/132-pak-iostore-zen-loader.md) | 已发布 · 2026-12-18 · 源码推演版 |
| 133 | [给手游设计一套能回退的热更新系统](packaging/133-android-patch-rollback.md) · [实验记录](packaging/133-lab-record.md) | 已发布 · 2026-12-19 · 源码推演版 |
| 134 | [玩家还在游戏里，怎么安全地换掉旧资源？](packaging/134-pak-unmount-lifecycle.md) · [实验记录](packaging/134-lab-record.md) | 已发布 · 2026-12-20 · 源码推演版 |

### Pak 构建加课 · 雪山集市

| 课次与实验 | 目标 |
| --- | --- |
| [EX02 · 大厅里一个小按钮，怎么让玩家多下了 20 MB？](packaging/EX02-uat-to-unrealpak.md) | 把大厅缩略图和活动大图分开，再跟 UAT 看海报怎么写进 Pak |
| [EX03 · 编辑器里有海报，装到手机怎么就没了？](packaging/EX03-cook-roots-and-dependencies.md) | 查出哪条引用让海报进入 Cook，补上服务器才知道的图 |
| [EX04 · 集市和雪道都用同一枚印章，谁来带？](packaging/EX04-asset-manager-chunk-ids.md) | 用两条独立玩法追踪同一枚印章的 Chunk ID |
| [EX05 · 优先级调到 100，怎么还打了两份？](packaging/EX05-primary-asset-label-rules.md) | 分清标签按目录、手动选择和沿引用找资源的区别 |
| [EX06 · 只开一个活动，为什么要下两个 Pak？](packaging/EX06-chunk-manifests.md) | 查清单与分卷，区分下了两遍和还缺一卷 |
| [EX07 · 八兆的开场动画，值得单独打包吗？](packaging/EX07-delivery-layout.md) | 算四类玩家的下载量，检查公共包由谁先下载 |
| [EX08 · 返场换回夜景，补丁里怎么没有海报？](packaging/EX08-generate-patch.md) | 用 UnrealPak 做出开幕、返场两份补丁，核对海报和删除记录 |
| [EX09 · 进度条满了，为什么还领不到雪币？](packaging/EX09-chunkdownloader.md) | 在下载中断、编号填错、未挂载时保住大厅 |
| [EX10 · 游戏里有海报，翻遍 Pak 怎么找不到？](packaging/EX10-iostore-patch.md) | 打开 IoStore 清单，核对哪些数据块变了 |
| [EX11 · 返场那天，老玩家看到的怎么还是金色？](packaging/EX11-android-release-lab.md) | 对照新装、老玩家更新和试用中断，检查海报与奖励 |

## 材质专项

[材质第一课 · 追踪一个像素](materials/trace-a-pixel/README.md)（已发布，先修实验，正文约 20 分钟）。

[材质加课 EX01 · 我只改了左边的颜色，为什么右边也变了？](materials/EX01-two-cubes-one-material.md)（已发布，独立实验）。

[材质专项 M01–M12 · 从两个立方体到一座材质展厅](materials/MATERIAL_SERIES.md)。计划在 Pak 第 134 课后连续讲授，预计主线 135–146。M01–M12 已发布，开放式主线继续。

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| 135 / M01 | [假如让你从零发明材质系统](materials/135-material-slots-component-override.md) | 已发布 · 2026-12-21 |
| 136 / M02 | [同样是黄色，为什么一个像黄铜，另一个像塑料？](materials/136-pbr-metallic-roughness.md) | 已发布 · 2026-12-22 |
| 137 / M03 | [把金属立方体搬到阴影里，颜色去哪儿了？](materials/137-material-lighting-and-reflections.md) | 已发布 · 2026-12-23 |
| 138 / M04 | [一根材质连线，怎样变成 Shader 里的计算？](materials/138-material-graph-to-shader.md) | 已发布 · 2026-12-24 |
| 139 / M05 | [每种表面复制一份材质，改一次磨损效果要改几处？](materials/139-material-instance-inheritance.md) | 已发布 · 2026-12-25 |
| 140 / M06 | [展灯持续变色，是否需要每帧创建新实例？](materials/140-mid-lifetime-and-animation.md) | 已发布 · 2026-12-26 |
| 141 / M07 | [游戏线程已经写入金色，屏幕什么时候才能看见？](materials/141-material-parameter-render-thread.md) | 已发布 · 2026-12-27 |
| 142 / M08 | [调颜色很快，换个开关怎么开始编译了？](materials/142-static-switch.md) | 已发布 · 2026-12-27 |
| 143 / M09 | [一千个立方体共用材质，绘制次数会是多少？](materials/143-material-instancing-draw-calls.md) | 已发布 · 2026-12-28 |
| 144 / M10 | [电脑上流畅，手机进入展厅却掉帧，先查哪一层？](materials/144-mobile-material-performance.md) | 已发布 · 2026-12-29 |
| 145 / M11 | [怎样把展厅调光旋钮画成一圈会变化的刻度？](materials/145-ui-material-radial-progress.md) | 已发布 · 2026-12-30 |
| 146 / M12 | [展厅打包后，怎样验证每种表面都正确显示？](materials/146-material-cook-and-runtime-validation.md) | 已发布 · 2026-12-31 |

## 开放式进阶 · 性能分析

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| 147 | [玩家第一次打开背包卡了200ms，这200ms究竟花在哪里？](foundations/147-insights-first-use-hitch.md) | 已发布 · 2027-01-01 |
| 148 | [背包还没加载完，玩家就关闭了界面，异步回调应该交给谁？](foundations/148-async-load-cancel-lifetime.md) | 已发布 · 2027-01-02 |

## 关卡专题

独立于每日进阶主线的 W01–W06 课程，先理解 World/Level，再研读切关、流式加载、World Partition 与移动端地图资源。

| 课次 | 主题 | 状态 |
| --- | --- | --- |
| W01 | [UWorld、ULevel 与关卡加载架构：为什么打开地图不等于游戏已经开始？](world/001-world-level-loading-architecture.md) | 已发布 · 2026-12-15 |
| W02 | [OpenLevel 与 LoadMap：为什么切关要重建游戏世界？](world/002-openlevel-loadmap-lifecycle.md) | 已发布 · 2026-12-15 |
| W03 | [Seamless Travel：多人切关如何保留连接与状态？](world/003-seamless-travel-network-lifecycle.md) | 已发布 · 2026-12-15 |
| W04 | [Level Streaming：为什么加载完成不等于关卡可以进入？](world/004-level-streaming-state-lifecycle.md) | 已发布 · 2026-12-15 |
| W05 | [World Partition：开放世界怎样自动决定加载哪些内容？](world/005-world-partition-runtime-streaming.md) | 已发布 · 2026-12-15 |
| W06 | [Cook、Pak、IoStore 与 Android：为什么手机上加载不了地图？](world/006-map-cook-pak-iostore-android.md) | 已发布 · 2026-12-15 |

[学习进度与知识体系](../PROGRESS.md)


> **唯一新课发布位置：**2026-12-18 起统一在 [UE5-Engineering-Notes](../README.md) 更新。[归位记录](../MIGRATION_STATUS.md)。
