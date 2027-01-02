# UE5 引擎工程笔记

> **唯一课程写入仓库：Kino521/UE5-Engineering-Notes（main）**。每日北京时间 08:00 按开放式进阶课号继续，不设 50 天上限。2026-12-18 已将此前在 UE_DAY 发布的新课程及配套图文归位到本仓库，历史副本暂保留。详情见[归位记录](MIGRATION_STATUS.md)。

这是一套面向 Unreal Engine 5 开发者的中文进阶课程。每课从一个工程问题出发，结合架构图、源码阅读和 C++ 实验讲清原理，再用排错步骤和复盘题检验理解。随文附上对应引擎版本和已核实的官方资料。

第一次接触 UE5，可以从第 1 课的蓝图实验开始，观察网格和灯光如何跟随根组件移动。每日进阶连载从第 122 课接续，沿一次绘制调用追踪 RHI 与 Vulkan 后端的分工。

## 课程索引

[按主题跳转](lessons/README.md) · [第 1 课起步](lessons/foundations/001-actor-and-component.md) · [第 23 课起的基础续课](lessons/foundations/023-thread-pool.md) · [第 121 课衔接 PSO](lessons/foundations/121-shader-compilation-pso.md) · [学习进度](PROGRESS.md)

[从第 125 课开始 · 假如让你从零发明 Pak](lessons/packaging/125-platform-file.md)

[Pak EX01 · 雪山集市分包八课](lessons/packaging/EX01-shared-asset-chunk-rules.md)

[雪山集市 · Pak 构建、分包与补丁 EX02–EX11](lessons/packaging/README.md) · [下载互动练习](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html) · [大厅按钮让首包多了 20 MB](lessons/packaging/EX02-uat-to-unrealpak.md) · [返场补丁里怎么没有海报？](lessons/packaging/EX08-generate-patch.md)

[Pak 源码研读 · 第 125–134 课、EX01–EX11 与实验](lessons/packaging/PAK_SERIES.md)

[材质第一课 · 追踪一个像素](lessons/materials/trace-a-pixel/README.md)　从红车上的一道高光追到贴图采样、光照与着色器编译，附互动实验、PDF 和源码。

[材质加课 EX01 · 我只改了左边的颜色，为什么右边也变了？](lessons/materials/EX01-two-cubes-one-material.md)（已发布，约 30 分钟）。

Pak 第 134 课后接续[材质专项 M01–M12 · 从两个立方体到一座材质展厅](lessons/materials/MATERIAL_SERIES.md)（M01–M12 已发布）。

| 模块 | 课次 | 主题 | 状态 |
| --- | --- | --- | --- |
| 基础架构 | 1 | [Actor 和 Component 到底是什么](lessons/foundations/001-actor-and-component.md) | 已补录 · 2026-12-08 |
| 基础架构 | 2 | [UObject → Actor → Pawn → Character](lessons/foundations/002-uobject-actor-pawn-character.md) | 已补录 · 2026-12-08 |
| 基础架构 | 3 | [输入系统——为什么按下 W，角色会向前走？](lessons/foundations/003-enhanced-input-character-movement.md) | 已补录 · 2026-12-08 |
| 基础架构 | 4 | [GameMode——点击 Play 后，UE 为什么知道要生成哪个角色？](lessons/foundations/004-gamemode-default-pawn-player-start.md) · [Epic 图文教程](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/setting-up-a-game-mode-in-unreal-engine) · [官方视频（UE 4.8）](https://www.youtube.com/watch?v=r2flZ-rqQ2k) | 已补录 · 2026-12-09 |
| 基础架构 | 5 | [Class、Object、Reference——Blueprint 里最容易混淆的三个概念](lessons/foundations/005-blueprint-class-object-reference.md) · [Epic 图文教程](https://dev.epicgames.com/documentation/unreal-engine/blueprint-communications-in-unreal-engine?lang=zh-CN) · [官方视频（UE 4.2）](https://www.youtube.com/watch?v=xu7ymhN_7Lo) | 已补录 · 2026-12-09 |
| 基础架构 | 6 | [Hard Reference、Soft Reference 与 Reference Viewer](lessons/foundations/006-hard-soft-references-reference-viewer.md) · [Epic 图文教程](https://dev.epicgames.com/documentation/unreal-engine/reference-viewer-in-unreal-engine?lang=zh-CN) · [官方视频（UE 4.25）](https://www.youtube.com/watch?v=K0ENnLV19Cw&t=933s) | 已补录 · 2026-12-10 |
| 基础架构 | 7 | [从 StaticMesh 到屏幕像素——UE 到底是怎么把一个 Cube 画出来的？](lessons/foundations/007-static-mesh-to-screen.md) · [Epic 网格绘制管线（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine?application_version=5.8) · [官方视频（UE 4.22）](https://www.youtube.com/watch?v=UJ6f1pm_sdU) | 已补录（重整理版） · 2026-12-15 |
| 基础架构 | 8 | [Vertex Shader、Pixel Shader、Draw Call 与 PSO](lessons/foundations/008-vertex-pixel-shader-draw-call-pso.md) · [Epic Shader Development（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine?application_version=5.8) · [官方视频：Shader Stuttering](https://www.youtube.com/live/i35yf-wh3Bs) | 已补录（重整理版） · 2026-12-15 |
| 基础架构 | 9 | [Game Thread、Render Thread、RHI Thread、GPU 到底谁在干什么？](lessons/foundations/009-game-render-rhi-gpu-threads.md) · [Epic Threaded Rendering（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine?application_version=5.8) · [官方视频（UE 5.6/5.7）](https://www.youtube.com/watch?v=vnbARZHccpQ) | 已补录（重整理版） · 2026-12-15 |
| 基础架构 | 10 | [UE5 如何设计调试体系？从两条相同的初始化日志说起](lessons/foundations/010-debugging-tools.md) · [Epic Asserts（UE 5.8）](https://dev.epicgames.com/documentation/unreal-engine/asserts-in-unreal-engine?application_version=5.8) · [官方视频（UE 5.6/5.7）](https://www.youtube.com/watch?v=C-AjCqjKRSs) | 已补录（架构推导版） · 2026-12-16 |
| 历史渲染主题重建 | 11 | [RHI：跨平台渲染硬件接口](lessons/rendering/011-rhi-render-hardware-interface.md) · [离线交互](demos/advanced/011-rhi-backend-lab.html) | **重建版** · 2026-12-17 · 原文未找回 |
| 历史渲染主题重建 | 12 | [RDG：渲染依赖图与资源生命周期](lessons/rendering/012-rdg-render-dependency-graph.md) · [离线交互](demos/advanced/012-rdg-dependency-memory-lab.html) | **重建版** · 2026-12-17 · 原文未找回 |
| 新编衔接专题（原历史主题待查） | 13 | [Global Shader / RDG Compute：为什么不让 Material 承担所有 GPU 计算？](lessons/rendering/013-global-shader-compute-rdg.md) · [交互模拟](demos/advanced/013-global-shader-dispatch-lab.html) | **新编，不是历史原文** · 2026-12-17 |
| 新编衔接专题（原历史主题待查） | 14 | [GPU Readback：为什么读一个像素也可能卡顿？](lessons/rendering/014-gpu-readback-sync-async.md) · [交互模拟](demos/advanced/014-gpu-readback-latency-lab.html) | **新编，不是历史原文** · 2026-12-17 |
| 新编衔接专题（原历史主题待查） | 15 | [Texture Streaming：为什么地面先糊后清晰？](lessons/rendering/015-texture-streaming-mip-budget.md) · [交互模拟](demos/advanced/015-texture-streaming-budget-lab.html) | **新编，不是历史原文** · 2026-12-17 |
| 新编衔接专题（原历史主题待查） | 16 | [Streaming Virtual Texturing：为什么按 Tile 加载？](lessons/rendering/016-streaming-virtual-texturing-tile-pool.md) · [交互模拟](demos/advanced/016-virtual-texture-tile-cache-lab.html) | **新编，不是历史原文** · 2026-12-17 |
| C++ 基础 | 17 | [关掉背包，谁还在留着图标？](lessons/foundations/017-uobject-gc.md) · [离线实验](demos/advanced/017-uobject-gc.html) | 新编 · 2026-12-24 |
| C++ 基础 | 18 | [快速滑动背包，为什么图标会显示错位？](lessons/foundations/018-async-icon.md) · [离线实验](demos/advanced/018-async-icon.html) | 新编 · 2026-12-24 |
| C++ 基础 | 19 | [背包关了，为什么 C++ 数据还活着？](lessons/foundations/019-smart-pointer-ownership.md) · [离线实验](demos/advanced/019-smart-pointer-ownership.html) | 新编 · 2026-12-24 |
| C++ 基础 | 20 | [背包开了三次，为什么一次更新响三次？](lessons/foundations/020-delegate-lambda-lifetime.md) · [离线实验](demos/advanced/020-delegate-lambda-lifetime.html) | 新编 · 2026-12-24 |
| C++ 基础 | 21 | [两个线程各加一次，为什么背包只多了一件？](lessons/foundations/021-thread-safety.md) · [离线实验](demos/advanced/021-thread-safety.html) | 新编 · 2026-12-26 |
| C++ 基础 | 22 | [背包统计搬到后台，游戏线程为什么还在等？](lessons/foundations/022-task-dependencies.md) · [离线实验](demos/advanced/022-task-dependencies.html) | 新编 · 2026-12-26 |
| C++ 基础 | 23 | [线程池还有工作线程，为什么图标仍在排队？](lessons/foundations/023-thread-pool.md) · [离线实验](demos/advanced/023-thread-pool.html) | 新编 · 2026-12-26 |
| C++ 基础 | 24 | [从 Task Graph 到 UE::Tasks，谁来等任务完成？](lessons/foundations/024-taskgraph-and-tasks.md) · [离线实验](demos/advanced/024-taskgraph-and-tasks.html) | 新编 · 2026-12-26 |
| C++ 基础 | 25 | [把背包评分换成 ParallelFor，为什么反而慢了？](lessons/foundations/025-parallel-for.md) · [离线实验](demos/advanced/025-parallel-for.html) | 新编 · 2026-12-26 |
| C++ 基础 | 26 | [评分只算了 2 ms，为什么背包要等 18 ms？](lessons/foundations/026-insights-task-timing.md) · [离线实验](demos/advanced/026-insights-task-timing.html) | 新编 · 2026-12-26 |
| C++ 基础 | 27 | [背包扩容后，保存的装备地址还能用吗？](lessons/foundations/027-tarray-storage.md) · [离线实验](demos/advanced/027-tarray-storage.html) | 新编 · 2026-12-26 |
| C++ 基础 | 28 | [给背包装一个 TMap，为什么还是找错装备？](lessons/foundations/028-tmap-instance-index.md) · [离线实验](demos/advanced/028-tmap-instance-index.html) | 新编 · 2026-12-26 |
| C++ 基础 | 29 | [批量选择三次，为什么只有两件装备？](lessons/foundations/029-tset-selection.md) · [离线实验](demos/advanced/029-tset-selection.html) | 新编 · 2026-12-26 |
| C++ 基础 | 30 | [IronSword 和 ironsword，在 UE 里算同一个名字吗？](lessons/foundations/030-fname-fstring.md) · [离线实验](demos/advanced/030-fname-fstring.html) | 新编 · 2026-12-26 |
| C++ 基础 | 31 | [切到英文后，为什么背包还在说“获得了”？](lessons/foundations/031-ftext-localization.md) · [离线实验](demos/advanced/031-ftext-localization.html) | 新编 · 2026-12-26 |
| C++ 基础 | 32 | [策划把攻击力改到 50，为什么背包仍显示 42？](lessons/foundations/032-data-table-rows.md) · [离线实验](demos/advanced/032-data-table-rows.html) | 新编 · 2026-12-26 |
| C++ 基础 | 33 | [只显示四个格子，为什么表里的图标都来了？](lessons/foundations/033-table-icon-loading.md) · [离线实验](demos/advanced/033-table-icon-loading.html) | 新编 · 2026-12-26 |
| C++ 基础 | 34 | [三把传奇武器需要专属展示，要给全表加字段吗？](lessons/foundations/034-data-asset-boundary.md) · [离线实验](demos/advanced/034-data-asset-boundary.html) | 新编 · 2026-12-26 |
| C++ 基础 | 35 | [内容浏览器里有两把武器，为什么主资产列表为空？](lessons/foundations/035-primary-asset-id.md) · [离线实验](demos/advanced/035-primary-asset-id.html) | 新编 · 2026-12-26 |
| C++ 基础 | 36 | [只找传说装备，得把每件配置都加载一次吗？](lessons/foundations/036-asset-registry-tags.md) · [离线实验](demos/advanced/036-asset-registry-tags.html) | 新编 · 2026-12-26 |
| C++ 基础 | 37 | [列表只要图标，怎样让预览网格晚一点加载？](lessons/foundations/037-asset-bundles.md) · [离线实验](demos/advanced/037-asset-bundles.html) | 新编 · 2026-12-26 |
| C++ 基础 | 38 | [关掉详情页，为什么商店预览也没了？](lessons/foundations/038-shared-bundle-state.md) · [离线实验](demos/advanced/038-shared-bundle-state.html) | 新编 · 2026-12-26 |
| C++ 基础 | 39 | [商店还没点开，值得提前加载下一把剑吗？](lessons/foundations/039-preload-handle.md) · [离线实验](demos/advanced/039-preload-handle.html) | 新编 · 2026-12-26 |
| C++ 基础 | 40 | [编辑器里能预览，为什么 Android 手机上只有占位图？](lessons/foundations/040-asset-delivery-audit.md) · [离线实验](demos/advanced/040-asset-delivery-audit.html) | 新编 · 2026-12-26 |
| C++ 基础 | 41 | [只搬了一个评分函数，为什么工程就编不过了？](lessons/foundations/041-module-boundary.md) · [离线实验](demos/advanced/041-module-boundary.html) | 新编 · 2026-12-26 |
| C++ 基础 | 42 | [依赖明明加了，为什么另一个模块仍然编不过？](lessons/foundations/042-build-cs-dependencies.md) · [离线实验](demos/advanced/042-build-cs-dependencies.html) | 新编 · 2026-12-26 |
| C++ 基础 | 43 | [Development Editor 能编，为什么 Development Game 报错？](lessons/foundations/043-target-rules.md) · [离线实验](demos/advanced/043-target-rules.html) | 新编 · 2026-12-26 |
| C++ 基础 | 44 | [找不到 generated.h，是谁忘了提交文件？](lessons/foundations/044-uht-generated-headers.md) · [离线实验](demos/advanced/044-uht-generated-headers.html) | 新编 · 2026-12-26 |
| C++ 基础 | 45 | [没改过的 .cpp 为什么今天突然编不过？](lessons/foundations/045-unity-pch-iwyu.md) · [离线实验](demos/advanced/045-unity-pch-iwyu.html) | 新编 · 2026-12-26 |
| C++ 基础 | 46 | [声明和实现都有，链接器为什么还说找不到？](lessons/foundations/046-linker-module-api.md) · [离线实验](demos/advanced/046-linker-module-api.html) | 新编 · 2026-12-26 |
| C++ 基础 | 47 | [点了三次 Play，StartupModule 应该执行几次？](lessons/foundations/047-startup-module-count.md) · [离线实验](demos/advanced/047-startup-module-count.html) | 新编 · 2026-12-26 |
| C++ 基础 | 48 | [把启动阶段调晚，为什么反而收不到通知？](lessons/foundations/048-module-loading-phase.md) · [离线实验](demos/advanced/048-module-loading-phase.html) | 新编 · 2026-12-26 |
| C++ 基础 | 49 | [把背包工具拷到另一个项目，为什么插件能看到却用不了？](lessons/foundations/049-plugin-descriptor.md) · [离线实验](demos/advanced/049-plugin-descriptor.html) | 新编 · 2026-12-26 |
| C++ 基础 | 50 | [插件里的默认图标，为什么用 /Game 找不到？](lessons/foundations/050-plugin-content-paths.md) · [离线实验](demos/advanced/050-plugin-content-paths.html) | 新编 · 2026-12-26 |
| C++ 基础 | 51 | [插件里有一份文本，为什么打包后找不到了？](lessons/foundations/051-runtime-dependencies.md) · [离线实验](demos/advanced/051-runtime-dependencies.html) | 新编 · 2026-12-26 |
| C++ 基础 | 52 | [改了 DefaultGame.ini，为什么手机还在用旧值？](lessons/foundations/052-config-hierarchy.md) · [离线实验](demos/advanced/052-config-hierarchy.html) | 新编 · 2026-12-26 |
| C++ 基础 | 53 | [策划改了预览数量，为什么游戏还在读 2？](lessons/foundations/053-developer-settings.md) · [离线实验](demos/advanced/053-developer-settings.html) | 新编 · 2026-12-26 |
| C++ 基础 | 54 | [点了取消，为什么重开游戏还是 30 帧？](lessons/foundations/054-game-user-settings.md) · [离线实验](demos/advanced/054-game-user-settings.html) | 新编 · 2026-12-26 |
| C++ 基础 | 55 | [背包关掉再打开，究竟要保存什么？](lessons/foundations/055-save-game-slot.md) · [离线实验](demos/advanced/055-save-game-slot.html) | 新编 · 2026-12-26 |
| C++ 基础 | 56 | [存档已经异步了，为什么捡到物品还会卡？](lessons/foundations/056-async-save-load.md) · [离线实验](demos/advanced/056-async-save-load.html) | 新编 · 2026-12-26 |
| C++ 基础 | 57 | [新版把药水改名，老玩家的 7 瓶去了哪里？](lessons/foundations/057-save-migration.md) · [离线实验](demos/advanced/057-save-migration.html) | 新编 · 2026-12-26 |
| C++ 基础 | 58 | [连续捡了三瓶药，为什么最后只存下一瓶？](lessons/foundations/058-save-queue.md) · [离线实验](demos/advanced/058-save-queue.html) | 新编 · 2026-12-26 |
| C++ 基础 | 59 | [背包关了，谁来等存档写完？](lessons/foundations/059-game-instance.md) · [离线实验](demos/advanced/059-game-instance.html) | 新编 · 2026-12-26 |
| C++ 基础 | 60 | [三个插件都想接管 GameInstance，怎么办？](lessons/foundations/060-game-instance-subsystem.md) · [离线实验](demos/advanced/060-game-instance-subsystem.html) | 新编 · 2026-12-26 |
| C++ 基础 | 61 | [点的是第二个窗口，怎么改了第一个背包？](lessons/foundations/061-pie-world-context.md) · [离线实验](demos/advanced/061-pie-world-context.html) | 新编 · 2026-12-26 |
| C++ 基础 | 62 | [地牢卸载后，寻路提示怎么还指向旧宝箱？](lessons/foundations/062-world-subsystem.md) · [离线实验](demos/advanced/062-world-subsystem.html) | 新编 · 2026-12-26 |
| C++ 基础 | 63 | [分屏时，为什么两个人的背包一起翻页？](lessons/foundations/063-local-player-subsystem.md) · [离线实验](demos/advanced/063-local-player-subsystem.html) | 新编 · 2026-12-26 |
| C++ 基础 | 64 | [宝箱离场又回来，旧回调为什么还能点亮它？](lessons/foundations/064-actor-end-play.md) · [离线实验](demos/advanced/064-actor-end-play.html) | 新编 · 2026-12-26 |
| C++ 基础 | 65 | [箭头总慢一帧，该让谁先 Tick？](lessons/foundations/065-tick-prerequisites.md) · [离线实验](demos/advanced/065-tick-prerequisites.html) | 新编 · 2026-12-26 |
| C++ 基础 | 66 | [附近有多少宝箱，需要每帧都查吗？](lessons/foundations/066-gameplay-timers.md) · [离线实验](demos/advanced/066-gameplay-timers.html) | 新编 · 2026-12-26 |
| C++ 基础 | 67 | [按一次确认，怎么把背包外的宝箱也开了？](lessons/foundations/067-input-context.md) · [离线实验](demos/advanced/067-input-context.html) | 新编 · 2026-12-26 |
| C++ 基础 | 68 | [按住一秒，为什么喝掉了六瓶药？](lessons/foundations/068-input-trigger-events.md) · [离线实验](demos/advanced/068-input-trigger-events.html) | 新编 · 2026-12-26 |
| C++ 基础 | 69 | [背包开关三次，为什么刷新回调来了三遍？](lessons/foundations/069-widget-lifetime.md) · [离线实验](demos/advanced/069-widget-lifetime.html) | 新编 · 2026-12-26 |
| C++ 基础 | 70 | [鼠标能点，为什么手柄确认键没反应？](lessons/foundations/070-ui-input-focus.md) · [离线实验](demos/advanced/070-ui-input-focus.html) | 新编 · 2026-12-26 |
| C++ 基础 | 71 | [三千件物品，要创建三千个背包控件吗？](lessons/foundations/071-list-view-items.md) · [离线实验](demos/advanced/071-list-view-items.html) | 新编 · 2026-12-26 |
| C++ 基础 | 72 | [滚动背包后，药水怎么戴上了头盔的红点？](lessons/foundations/072-list-entry-reuse.md) · [离线实验](demos/advanced/072-list-entry-reuse.html) | 新编 · 2026-12-26 |
| C++ 基础 | 73 | [数量从 7 变成 6，为什么 RequestRefresh 没改文字？](lessons/foundations/073-list-item-notify.md) · [离线实验](demos/advanced/073-list-item-notify.html) | 新编 · 2026-12-26 |
| C++ 基础 | 74 | [只改一个数字，为什么旁边的图标也动了？](lessons/foundations/074-slate-invalidation.md) · [离线实验](demos/advanced/074-slate-invalidation.html) | 新编 · 2026-12-26 |
| C++ 基础 | 75 | [换一张高清图标，为什么整行突然变高？](lessons/foundations/075-image-brush-size.md) · [离线实验](demos/advanced/075-image-brush-size.html) | 新编 · 2026-12-26 |
| C++ 基础 | 76 | [明明只要一瓶药，为什么显示了整张图集？](lessons/foundations/076-atlas-region.md) · [离线实验](demos/advanced/076-atlas-region.html) | 新编 · 2026-12-26 |
| C++ 基础 | 77 | [背包首开卡了 42 毫秒，先查谁？](lessons/foundations/077-frame-budget.md) · [离线实验](demos/advanced/077-frame-budget.html) | 新编 · 2026-12-26 |
| C++ 基础 | 78 | [平均帧率很高，怎么还看得见卡顿？](lessons/foundations/078-frame-percentiles.md) · [离线实验](demos/advanced/078-frame-percentiles.html) | 新编 · 2026-12-26 |
| C++ 基础 | 79 | [同样是 45 帧，为什么换块屏幕就顺了？](lessons/foundations/079-mobile-frame-pacing.md) · [离线实验](demos/advanced/079-mobile-frame-pacing.html) | 新编 · 2026-12-26 |
| C++ 基础 | 80 | [关掉背包，内存为什么没回到原点？](lessons/foundations/080-llm-memory-tags.md) · [离线实验](demos/advanced/080-llm-memory-tags.html) | 新编 · 2026-12-26 |
| C++ 基础 | 81 | [净增长只有 3 MiB，为什么能查到 11 MiB 新分配？](lessons/foundations/081-memory-insights.md) · [离线实验](demos/advanced/081-memory-insights.html) | 新编 · 2026-12-26 |
| C++ 基础 | 82 | [明明配了低档，为什么手机还在用高档参数？](lessons/foundations/082-android-device-profile.md) · [离线实验](demos/advanced/082-android-device-profile.html) | 新编 · 2026-12-26 |
| C++ 基础 | 83 | [打包显示成功，手机上为什么还是昨天的背包？](lessons/foundations/083-uat-build-cook-run.md) · [离线实验](demos/advanced/083-uat-build-cook-run.html) | 新编 · 2026-12-26 |
| C++ 基础 | 84 | [Android Studio 能编译，为什么 UE 说 SDK 不可用？](lessons/foundations/084-turnkey-toolchain.md) · [离线实验](demos/advanced/084-turnkey-toolchain.html) | 新编 · 2026-12-26 |
| C++ 基础 | 85 | [提高 targetSdk，老手机就一定装不上了吗？](lessons/foundations/085-android-api-levels.md) · [离线实验](demos/advanced/085-android-api-levels.html) | 新编 · 2026-12-26 |
| C++ 基础 | 86 | [我没加过这个 AAR，它怎么进了安装包？](lessons/foundations/086-gradle-dependency.md) · [离线实验](demos/advanced/086-gradle-dependency.html) | 新编 · 2026-12-26 |
| C++ 基础 | 87 | [插件写进了 XML，为什么最终清单里没有？](lessons/foundations/087-android-upl-manifest.md) · [离线实验](demos/advanced/087-android-upl-manifest.html) | 新编 · 2026-12-26 |
| C++ 基础 | 88 | [base.apk 里没有游戏 so，手机怎么还能运行？](lessons/foundations/088-android-bundle-splits.md) · [离线实验](demos/advanced/088-android-bundle-splits.html) | 新编 · 2026-12-26 |
| C++ 基础 | 89 | [点下桌面图标，第一段游戏代码在哪里？](lessons/foundations/089-android-launch-activity.md) · [离线实验](demos/advanced/089-android-launch-activity.html) | 新编 · 2026-12-26 |
| C++ 基础 | 90 | [已经进了 JNI_OnLoad，为什么游戏还没开始？](lessons/foundations/090-android-native-entry.md) · [离线实验](demos/advanced/090-android-native-entry.html) | 新编 · 2026-12-26 |
| C++ 基础 | 91 | [Java 方法明明存在，JNI 为什么找不到？](lessons/foundations/091-jni-method-signature.md) · [离线实验](demos/advanced/091-jni-method-signature.html) | 新编 · 2026-12-26 |
| C++ 基础 | 92 | [Android 回调到了，为什么不能直接改背包？](lessons/foundations/092-jni-thread-handoff.md) · [离线实验](demos/advanced/092-jni-thread-handoff.html) | 新编 · 2026-12-26 |
| C++ 基础 | 93 | [弹窗一出现就停渲染，焦点能代表前后台吗？](lessons/foundations/093-android-surface-focus.md) · [离线实验](demos/advanced/093-android-surface-focus.html) | 新编 · 2026-12-26 |
| C++ 基础 | 94 | [回到游戏后，为什么背包动画有时不动，有时跑两倍？](lessons/foundations/094-application-lifecycle.md) · [离线实验](demos/advanced/094-application-lifecycle.html) | 新编 · 2026-12-26 |
| C++ 基础 | 95 | [手机里找不到存档，游戏怎么还能读到？](lessons/foundations/095-android-save-path.md) · [离线实验](demos/advanced/095-android-save-path.html) | 新编 · 2026-12-26 |
| C++ 基础 | 96 | [没有看到那条 UE_LOG，就能判定函数没执行吗？](lessons/foundations/096-android-logcat.md) · [离线实验](demos/advanced/096-android-logcat.html) | 新编 · 2026-12-26 |
| C++ 基础 | 97 | [崩溃栈只有 so 名和 pc，怎么回到自己的 C++？](lessons/foundations/097-android-native-symbols.md) · [离线实验](demos/advanced/097-android-native-symbols.html) | 新编 · 2026-12-26 |
| C++ 基础 | 98 | [游戏没崩，系统为什么说应用无响应？](lessons/foundations/098-android-anr.md) · [离线实验](demos/advanced/098-android-anr.html) | 新编 · 2026-12-26 |
| C++ 基础 | 99 | [刚进游戏很流畅，十分钟后为什么开始掉帧？](lessons/foundations/099-android-thermal.md) · [离线实验](demos/advanced/099-android-thermal.html) | 新编 · 2026-12-26 |
| C++ 基础 | 100 | [优化了三周，怎么证明这版背包真的更顺？](lessons/foundations/100-mobile-performance-review.md) · [离线实验](demos/advanced/100-mobile-performance-review.html) | 新编 · 2026-12-26 |
| C++ 基础 | 101 | [一瓶药能不能堆到 99，为什么要等打包后才发现？](lessons/foundations/101-automation-rule-test.md) · [离线实验](demos/advanced/101-automation-rule-test.html) | 新编 · 2026-12-26 |
| C++ 基础 | 102 | [策划把上限填成 0，能不能在提交前指出具体资产？](lessons/foundations/102-asset-data-validation.md) · [离线实验](demos/advanced/102-asset-data-validation.html) | 新编 · 2026-12-26 |
| C++ 基础 | 103 | [验证全绿，怎么证明它真的扫到了四份资产？](lessons/foundations/103-editor-python-inventory.md) · [离线实验](demos/advanced/103-editor-python-inventory.html) | 新编 · 2026-12-26 |
| C++ 基础 | 104 | [两份物品都合法，为什么组合起来就出错？](lessons/foundations/104-audit-commandlet.md) · [离线实验](demos/advanced/104-audit-commandlet.html) | 新编 · 2026-12-26 |
| C++ 基础 | 105 | [只检查这次 P4 改动，为什么还是漏了重复 ID？](lessons/foundations/105-perforce-change-scope.md) · [离线实验](demos/advanced/105-perforce-change-scope.html) | 新编 · 2026-12-26 |
| C++ 基础 | 106 | [流水线亮了绿灯，为什么一条测试都没跑？](lessons/foundations/106-ci-buildgraph.md) · [离线实验](demos/advanced/106-ci-buildgraph.html) | 新编 · 2026-12-26 |
| C++ 基础 | 107 | [宝箱已经移动，渲染线程为什么还要一份代理？](lessons/foundations/107-primitive-scene-proxy.md) · [离线实验](demos/advanced/107-primitive-scene-proxy.html) | 新编 · 2026-12-26 |
| C++ 基础 | 108 | [主相机看得到宝箱，小地图里为什么没有？](lessons/foundations/108-view-relevance.md) · [离线实验](demos/advanced/108-view-relevance.html) | 新编 · 2026-12-26 |
| C++ 基础 | 109 | [一个宝箱分两种材质，到底要画几次？](lessons/foundations/109-mesh-batch-elements.md) · [离线实验](demos/advanced/109-mesh-batch-elements.html) | 新编 · 2026-12-26 |
| C++ 基础 | 110 | [拿到顶点编号 4，GPU 怎么找到它的 UV？](lessons/foundations/110-vertex-factory.md) · [离线实验](demos/advanced/110-vertex-factory.html) | 新编 · 2026-12-26 |
| C++ 基础 | 111 | [同一块锁扣，为什么在不同 Pass 里画法不同？](lessons/foundations/111-mesh-pass-processor.md) · [离线实验](demos/advanced/111-mesh-pass-processor.html) | 新编 · 2026-12-26 |
| C++ 基础 | 112 | [命令已经缓存，为什么每帧还在画二十只箱子？](lessons/foundations/112-mesh-draw-cache.md) · [离线实验](demos/advanced/112-mesh-draw-cache.html) | 新编 · 2026-12-26 |
| C++ 基础 | 113 | [手机用的是 Vulkan，怎么还要问前向还是延迟？](lessons/foundations/113-mobile-shading-path.md) · [离线实验](demos/advanced/113-mobile-shading-path.html) | 新编 · 2026-12-26 |
| C++ 基础 | 114 | [多写了几张 GBuffer，为什么外存带宽没翻倍？](lessons/foundations/114-tile-memory.md) · [离线实验](demos/advanced/114-tile-memory.html) | 新编 · 2026-12-26 |
| C++ 基础 | 115 | [宝箱没多画几个，为什么开光晕就掉帧？](lessons/foundations/115-mobile-overdraw.md) · [离线实验](demos/advanced/115-mobile-overdraw.html) | 新编 · 2026-12-26 |
| C++ 基础 | 116 | [分辨率降到 80%，为什么帧时间只省了两毫秒？](lessons/foundations/116-resolution-budget.md) · [离线实验](demos/advanced/116-resolution-budget.html) | 新编 · 2026-12-26 |
| C++ 基础 | 117 | [只加三个开关，为什么着色器编译量突然变大？](lessons/foundations/117-shader-permutations.md) · [离线实验](demos/advanced/117-shader-permutations.html) | 新编 · 2026-12-26 |
| C++ 基础 | 118 | [编辑器秒开材质，为什么 Android 包还会缺 Shader？](lessons/foundations/118-shader-map-cook.md) · [离线实验](demos/advanced/118-shader-map-cook.html) | 新编 · 2026-12-26 |
| C++ 基础 | 119 | [顶点和像素着色器都一样，为什么还要第二条管线？](lessons/foundations/119-graphics-pso.md) · [离线实验](demos/advanced/119-graphics-pso.html) | 新编 · 2026-12-26 |
| C++ 基础 | 120 | [预缓存开了，第一次打开宝箱为什么还会卡？](lessons/foundations/120-pso-precache-validation.md) · [离线实验](demos/advanced/120-pso-precache-validation.html) | 新编 · 2026-12-26 |
| C++ 基础 | 121 | [着色器已经打进包，怎样把第一次绘制的等待提前？](lessons/foundations/121-shader-compilation-pso.md) · [离线实验](demos/advanced/121-shader-compilation-pso.html) | 新编 · 2026-12-26 |
| 渲染 | 122 | [RHI 与 Vulkan：为什么同一个 UE 渲染器能运行在不同图形 API 上？](lessons/rendering/122-rhi-vulkan.md) | 已发布 · 2026-12-09 |
| 渲染 | 123 | [GPU Resource Lifetime 与 Fence：为什么 UObject 已销毁，GPU Buffer 却不能立即释放？](lessons/rendering/123-gpu-resource-lifetime-fence.md) | 已发布 · 2026-12-12 |
| 渲染 | 124 | [GPU Upload 与动态缓冲：为什么每帧更新顶点数据需要 Ring Buffer 和资源重命名？](lessons/rendering/124-gpu-upload-dynamic-buffer.md) | 已发布 · 2026-12-14 |
| Pak 专项 | 125 | [假如让你从零发明 Pak](lessons/packaging/125-platform-file.md) | 已发布 · 2026-12-14 · 源码推演版 |
| Pak 专项 | 126 | [30 万个文件，怎么找到那 9 个字节？](lessons/packaging/126-pak-format-index.md) | 已发布 · 2026-12-15 · 源码推演版 |
| Pak 专项 | 127 | [游戏没重启，新下载的文件怎么就能读了？](lessons/packaging/127-pak-platform-file-mount.md) | 已发布 · 2026-12-15 · 源码推演版 |
| Pak 专项 | 128 | [两个包里有同名文件，游戏读哪份？](lessons/packaging/128-mount-point-path-pak-order.md) | 已发布 · 2026-12-15 · 源码推演版 |
| Pak 专项 | 129 | [补丁变小了，进地图怎么反而更卡了？](lessons/packaging/129-pak-file-read-compression.md) | 已发布 · 2026-12-16 · 源码推演版 |
| Pak 专项 | 130 | [加密了，为什么还要签名？](lessons/packaging/130-pak-encryption-signing.md) | 已发布 · 2026-12-17 · 源码推演版 |
| Pak 专项 | 131 | [从零写一个自己的 Pak 分析工具](lessons/packaging/131-pak-list-audit.md) · [Python 工具](lessons/packaging/131-tool/pak_audit.py) | 已发布 · 2026-12-18 · 源码推演版 |
| Pak 专项 | 132 | [有了 Pak，为什么还要引入 IoStore？](lessons/packaging/132-pak-iostore-zen-loader.md) | 已发布 · 2026-12-18 · 源码推演版 |
| Pak 专项 | 133 | [给手游设计一套能回退的热更新系统](lessons/packaging/133-android-patch-rollback.md) | 已发布 · 2026-12-19 · 源码推演版 |
| Pak 专项 | 134 | [玩家还在游戏里，怎么安全地换掉旧资源？](lessons/packaging/134-pak-unmount-lifecycle.md) | 已发布 · 2026-12-20 · 源码推演版 |
| 材质专项 | 135 | [M01：假如让你从零发明材质系统](lessons/materials/135-material-slots-component-override.md) | 已发布 · 2026-12-21 |
| 材质专项 | 136 | [M02：同样是黄色，为什么一个像黄铜，另一个像塑料？](lessons/materials/136-pbr-metallic-roughness.md) | 已发布 · 2026-12-22 |
| 材质专项 | 137 | [M03：把金属立方体搬到阴影里，颜色去哪儿了？](lessons/materials/137-material-lighting-and-reflections.md) | 已发布 · 2026-12-23 |
| 材质专项 | 138 | [M04：一根材质连线，怎样变成 Shader 里的计算？](lessons/materials/138-material-graph-to-shader.md) | 已发布 · 2026-12-24 |
| 材质专项 | 139 | [M05：每种表面复制一份材质，改一次磨损效果要改几处？](lessons/materials/139-material-instance-inheritance.md) | 已发布 · 2026-12-25 |
| 材质专项 | 140 | [M06：展灯持续变色，是否需要每帧创建新实例？](lessons/materials/140-mid-lifetime-and-animation.md) | 已发布 · 2026-12-26 |
| 材质专项 | 141 | [M07：游戏线程已经写入金色，屏幕什么时候才能看见？](lessons/materials/141-material-parameter-render-thread.md) | 已发布 · 2026-12-27 |
| 材质专项 | 142 | [M08：调颜色很快，换个开关怎么开始编译了？](lessons/materials/142-static-switch.md) | 已发布 · 2026-12-27 |
| 材质专项 | 143 | [M09：一千个立方体共用材质，绘制次数会是多少？](lessons/materials/143-material-instancing-draw-calls.md) | 已发布 · 2026-12-28 |
| 材质专项 | 144 | [M10：电脑上流畅，手机进入展厅却掉帧，先查哪一层？](lessons/materials/144-mobile-material-performance.md) | 已发布 · 2026-12-29 |
| 材质专项 | 145 | [M11：怎样把展厅调光旋钮画成一圈会变化的刻度？](lessons/materials/145-ui-material-radial-progress.md) | 已发布 · 2026-12-30 |
| 材质专项 | 146 | [M12：展厅打包后，怎样验证每种表面都正确显示？](lessons/materials/146-material-cook-and-runtime-validation.md) | 已发布 · 2026-12-31 |
| 性能分析 | 147 | [玩家第一次打开背包卡了200ms，这200ms究竟花在哪里？](lessons/foundations/147-insights-first-use-hitch.md) | 已发布 · 2027-01-01 |
| 性能分析 | 148 | [背包还没加载完，玩家就关闭了界面，异步回调应该交给谁？](lessons/foundations/148-async-load-cancel-lifetime.md) | 已发布 · 2027-01-02 |
| 关卡专题 | W01 | [UWorld、ULevel 与关卡加载架构：为什么打开地图不等于游戏已经开始？](lessons/world/001-world-level-loading-architecture.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W02 | [OpenLevel 与 LoadMap：为什么切关要重建游戏世界？](lessons/world/002-openlevel-loadmap-lifecycle.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W03 | [Seamless Travel：多人切关如何保留连接与状态？](lessons/world/003-seamless-travel-network-lifecycle.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W04 | [Level Streaming：为什么加载完成不等于关卡可以进入？](lessons/world/004-level-streaming-state-lifecycle.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W05 | [World Partition：开放世界怎样自动决定加载哪些内容？](lessons/world/005-world-partition-runtime-streaming.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W06 | [Cook、Pak、IoStore 与 Android：为什么手机上加载不了地图？](lessons/world/006-map-cook-pak-iostore-android.md) | 已发布 · 2026-12-15 |

文章发布后，表中的主题会链接到正文。按技术模块浏览，请打开[完整课程目录](lessons/README.md)。

[学习进度与知识体系](PROGRESS.md)


---

## 归档调整说明（2026-12-18）

第 11–12 课属于根据已核实历史主题的重建版，原稿未找回；第 13–16 课为新编过渡课，原历史主题/正文未核实。第 130–134 课为已发表的 Pak 主线课程，第 135 课（材质 M01）已发布，第 136 课（M02）已发布，第 137 课（M03）已发布，第 138 课（M04）已发布，第 139 课（M05）已发布，第 140 课（M06）已发布，第 141 课（M07）已发布，第 142 课（M08）已发布，第 143 课（M09）已发布，第 144 课（M10）已发布，第 145 课（M11）已发布，第 146 课（M12）已发布，第 147 课已发布（Insights 首次使用卡顿归因），第 148 课已发布（异步加载与会话生命周期），下一课第 149 课（开放式主线）。所有课程是否经过本地 UE/Android 实测及用户是否真正掌握，仍按正文独立说明。后续只向本仓库提交。
