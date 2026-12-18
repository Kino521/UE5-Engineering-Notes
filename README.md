# UE5 引擎工程笔记

这是一套面向 Unreal Engine 5 开发者的中文进阶课程。每课从一个工程问题出发，结合架构图、源码阅读和 C++ 实验讲清原理，再用排错步骤和复盘题检验理解。随文附上对应引擎版本和已核实的官方资料。

第一次接触 UE5，可以从第 1 课的蓝图实验开始，观察网格和灯光如何跟随根组件移动。每日进阶连载从第 122 课接续，沿一次绘制调用追踪 RHI 与 Vulkan 后端的分工。

## 课程索引

[Pak 专项十课路线与实验记录](lessons/packaging/PAK_SERIES.md)

[材质第一课 · 追踪一个像素](lessons/materials/trace-a-pixel/README.md)　从红车上的一道高光追到贴图采样、光照与着色器编译，附互动实验、PDF 和源码。

[材质加课 EX01 · 我只改了左边的颜色，为什么右边也变了？](lessons/materials/EX01-two-cubes-one-material.md)（已发布，约 30 分钟）。

Pak 第 134 课后接续[材质专项 M01–M12 · 从两个立方体到一座材质展厅](lessons/materials/MATERIAL_SERIES.md)（课程计划）。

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
| 渲染 | 122 | [RHI 与 Vulkan：为什么同一个 UE 渲染器能运行在不同图形 API 上？](lessons/rendering/122-rhi-vulkan.md) | 已发布 · 2026-12-09 |
| 渲染 | 123 | [GPU Resource Lifetime 与 Fence：为什么 UObject 已销毁，GPU Buffer 却不能立即释放？](lessons/rendering/123-gpu-resource-lifetime-fence.md) | 已发布 · 2026-12-12 |
| 渲染 | 124 | [GPU Upload 与动态缓冲：为什么每帧更新顶点数据需要 Ring Buffer 和资源重命名？](lessons/rendering/124-gpu-upload-dynamic-buffer.md) | 已发布 · 2026-12-14 |
| Pak 专项 | 125 | [假如让你从零发明 Pak](lessons/packaging/125-platform-file.md) | 已发布 · 2026-12-14 · 连续案例版 |
| Pak 专项 | 126 | [30 万个文件，怎么找到那 9 个字节？](lessons/packaging/126-pak-format-index.md) | 已发布 · 2026-12-15 · 连续案例版 |
| Pak 专项 | 127 | [游戏没重启，新下载的文件怎么就能读了？](lessons/packaging/127-pak-platform-file-mount.md) | 已发布 · 2026-12-15 · 连续案例版 |
| Pak 专项 | 128 | [两个 Version.txt，谁说了算？](lessons/packaging/128-mount-point-path-pak-order.md) | 已发布 · 2026-12-15 · 连续案例版 |
| Pak 专项 | 129 | [补丁变小了，进地图怎么反而更卡了？](lessons/packaging/129-pak-file-read-compression.md) | 已发布 · 2026-12-16 · 连续案例版 |
| Pak 专项 | 130 | [加密了，为什么还要签名？](lessons/packaging/130-pak-encryption-signing.md) | 已发布 · 2026-12-17 · 连续案例版 |
| Pak 专项 | 131 | [从零写一个自己的 Pak 分析工具](lessons/packaging/131-pak-list-audit.md) | 已发布 · 2026-12-18 · 连续案例版 |
| 关卡专题 | W01 | [UWorld、ULevel 与关卡加载架构：为什么打开地图不等于游戏已经开始？](lessons/world/001-world-level-loading-architecture.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W02 | [OpenLevel 与 LoadMap：为什么切关要重建游戏世界？](lessons/world/002-openlevel-loadmap-lifecycle.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W03 | [Seamless Travel：多人切关如何保留连接与状态？](lessons/world/003-seamless-travel-network-lifecycle.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W04 | [Level Streaming：为什么加载完成不等于关卡可以进入？](lessons/world/004-level-streaming-state-lifecycle.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W05 | [World Partition：开放世界怎样自动决定加载哪些内容？](lessons/world/005-world-partition-runtime-streaming.md) | 已发布 · 2026-12-15 |
| 关卡专题 | W06 | [Cook、Pak、IoStore 与 Android：为什么手机上加载不了地图？](lessons/world/006-map-cook-pak-iostore-android.md) | 已发布 · 2026-12-15 |

文章发布后，表中的主题会链接到正文。按技术模块浏览，请打开[完整课程目录](lessons/README.md)。

[学习进度与知识体系](PROGRESS.md)
