# 学习进度与知识体系

[主线课程目录](lessons/README.md) · 第 23–121 课共 99 篇新编讲义已逐课归档，含 SVG 图示和离线交互实验。[第 121 课](lessons/foundations/121-shader-compilation-pso.md) 接续至 [第 122 课](lessons/rendering/122-rhi-vulkan.md)。模型验证与 UE 项目验收分开记录。

2026-12-29 · [雪山集市 · Pak 构建、分包与补丁 EX02–EX11](lessons/packaging/README.md) 已发布。新增[互动练习](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html)，用大厅缩略图、进场领奖和活动返场讲解。Win64 UnrealPak 实测四个 SVG 素材包的构建、清单和解包，22 项离线测试通过。UE 工程构建、插件联网、IoStore 实包和 Android 设备[验收](lessons/packaging/build-lab/RECORD.md)待做。加课不占每日主线课号。

2026-12-22 · [Pak 第 125–134 课及分包 EX01](lessons/packaging/PAK_SERIES.md) 已按设计推演、源码定位、反例实验重整。新增 11 张图，Python 教学模型 6 项、清单工具 4 项测试通过。UE/Android 实验待验证，掌握状态未确认。

更新：2027-01-02。课程发布不等于学习完成或掌握；未收到用户验收结果的课程统一标记「未确认」。

| 模块 | 已归档课程 | 知识点 | 学习完成 |
| --- | --- | --- | --- |
| 基础架构 | [001](lessons/foundations/001-actor-and-component.md) · [002](lessons/foundations/002-uobject-actor-pawn-character.md) · [003](lessons/foundations/003-enhanced-input-character-movement.md) · [004](lessons/foundations/004-gamemode-default-pawn-player-start.md) · [005](lessons/foundations/005-blueprint-class-object-reference.md) · [006](lessons/foundations/006-hard-soft-references-reference-viewer.md) · [007](lessons/foundations/007-static-mesh-to-screen.md) · [008](lessons/foundations/008-vertex-pixel-shader-draw-call-pso.md) · [009](lessons/foundations/009-game-render-rhi-gpu-threads.md) · [010](lessons/foundations/010-debugging-tools.md) | Actor/Component、继承、输入、GameMode、引用与资源、静态网格至屏幕像素、Vertex/Pixel Shader、Draw Call 与 PSO、Game/Render/RHI/GPU 分工、调试体系设计、日志分发、断言求值与 Insights 对照实验（第 7–10 课历史重整理） | 未确认 |
| 渲染基础 | [011](lessons/rendering/011-rhi-render-hardware-interface.md) · [012](lessons/rendering/012-rdg-render-dependency-graph.md) · [013](lessons/rendering/013-global-shader-compute-rdg.md) · [014](lessons/rendering/014-gpu-readback-sync-async.md) · [015](lessons/rendering/015-texture-streaming-mip-budget.md) · [016](lessons/rendering/016-streaming-virtual-texturing-tile-pool.md) | RHI、RDG、Compute、GPU 回读与纹理驻留。第 11–12 课按历史主题重建，第 13–16 课为新编衔接稿 | 未确认 |
| C++ 基础续课 | [017](lessons/foundations/017-uobject-gc.md) · [018](lessons/foundations/018-async-icon.md) | UObject 可达性、弱引用、异步加载、列表复用。离线模型逻辑已测，UE 编译与真机待验收 | 未确认 |
| C++ 基础续课 | [019](lessons/foundations/019-smart-pointer-ownership.md) · [020](lessons/foundations/020-delegate-lambda-lifetime.md) | 共享所有权、弱引用、循环引用、原生多播委托、Lambda 捕获和退订。离线模型逻辑已测，UE 编译与真机待验收 | 未确认 |
| C++ 基础续课 | [021](lessons/foundations/021-thread-safety.md) · [022](lessons/foundations/022-task-dependencies.md) | 数据竞争、原子读改写、作用域锁、快照、UE Tasks 依赖与游戏线程提交。[独立 C++17 实验](demos/advanced/bag_lab.cpp)和网页逻辑已测，UE 编译与真机待验收 | 未确认 |
| C++ 基础续课 | [023](lessons/foundations/023-thread-pool.md) | 线程复用、排队延迟、任务寿命与背压。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [024](lessons/foundations/024-taskgraph-and-tasks.md) | 任务依赖、命名线程、任务结果与业务完成信号。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [025](lessons/foundations/025-parallel-for.md) | ParallelFor、分批、写入隔离与串行基线。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [026](lessons/foundations/026-insights-task-timing.md) | Unreal Insights、CPU 事件、依赖与回调等待。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [027](lessons/foundations/027-tarray-storage.md) | TArray 容量、搬迁、索引与稳定身份。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [028](lessons/foundations/028-tmap-instance-index.md) | TMap 的键、哈希冲突、Find 与二级索引维护。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [029](lessons/foundations/029-tset-selection.md) | TSet 去重、实例身份、稳定展示与选择失效。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [030](lessons/foundations/030-fname-fstring.md) | FString 显式比较、FName 的语义与导入冲突。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [031](lessons/foundations/031-ftext-localization.md) | FText 本地化身份、命名参数、文本历史与打包验证。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [032](lessons/foundations/032-data-table-rows.md) | UDataTable、行结构、导入、查表与缓存失效。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [033](lessons/foundations/033-table-icon-loading.md) | 数据表内资产引用、按需加载与冷启动对照。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [034](lessons/foundations/034-data-asset-boundary.md) | UDataAsset、配置粒度、资产边界与共享编辑。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [035](lessons/foundations/035-primary-asset-id.md) | 主资产身份、类型扫描、注册与路径解析。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [036](lessons/foundations/036-asset-registry-tags.md) | AssetRegistrySearchable、FAssetData 标签与缺失值诊断。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [037](lessons/foundations/037-asset-bundles.md) | Asset Bundles、软引用分组、加载回调与 Chunk 区别。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [038](lessons/foundations/038-shared-bundle-state.md) | 共享主资产的使用者集合、Bundle 差量与异步状态收敛。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [039](lessons/foundations/039-preload-handle.md) | PreloadPrimaryAssets、句柄保活、预取窗口和命中率。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [040](lessons/foundations/040-asset-delivery-audit.md) | 主资产发现、Cook 规则、分片交付、运行时加载与界面排查。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [041](lessons/foundations/041-module-boundary.md) | 模块入口、接口与编译链接的分界。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [042](lessons/foundations/042-build-cs-dependencies.md) | Public 与 Private 依赖传播、独立头文件验证和前置声明。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [043](lessons/foundations/043-target-rules.md) | TargetRules、目标类型与构建配置、编辑器依赖隔离。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [044](lessons/foundations/044-uht-generated-headers.md) | UBT 与 UHT、反射生成、清单和首次失败定位。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [045](lessons/foundations/045-unity-pch-iwyu.md) | Unity Build、PCH、IWYU 与独立翻译单元。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [046](lessons/foundations/046-linker-module-api.md) | 链接输入、重载签名、模块 API 与符号检查。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [047](lessons/foundations/047-startup-module-count.md) | 模块实例、进程、PIE 与重复初始化取证。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [048](lessons/foundations/048-module-loading-phase.md) | LoadingPhase、一次性事件与模块初始化约束。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [049](lessons/foundations/049-plugin-descriptor.md) | 插件描述、项目启用、模块依赖与目标边界。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [050](lessons/foundations/050-plugin-content-paths.md) | 插件内容根、包名、对象路径和文件路径转换。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [051](lessons/foundations/051-runtime-dependencies.md) | RuntimeDependencies、UFS 与 NonUFS、构建收据及 Stage 排查。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [052](lessons/foundations/052-config-hierarchy.md) | 配置层级、GConfig、平台覆盖与业务缓存。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [053](lessons/foundations/053-developer-settings.md) | UDeveloperSettings、配置节和类默认对象。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [054](lessons/foundations/054-game-user-settings.md) | UGameUserSettings 的草稿、应用与持久化。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [055](lessons/foundations/055-save-game-slot.md) | USaveGame、槽位隔离和往返验证。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [056](lessons/foundations/056-async-save-load.md) | 异步存取的线程边界与过期回调。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [057](lessons/foundations/057-save-migration.md) | 存档版本、稳定物品 ID 与无损迁移。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [058](lessons/foundations/058-save-queue.md) | 快照合并、单槽串行写入与失败恢复。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [059](lessons/foundations/059-game-instance.md) | GameInstance、普通切图与会话边界。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [060](lessons/foundations/060-game-instance-subsystem.md) | 子系统集合、初始化依赖与业务就绪。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [061](lessons/foundations/061-pie-world-context.md) | PIE 多世界、WorldContextObject 与实例定位。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [062](lessons/foundations/062-world-subsystem.md) | UWorldSubsystem、世界筛选与动态登记。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [063](lessons/foundations/063-local-player-subsystem.md) | ULocalPlayerSubsystem 与控制器切换。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [064](lessons/foundations/064-actor-end-play.md) | EndPlay、流送重入和异步代次。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [065](lessons/foundations/065-tick-prerequisites.md) | Tick 分组、前置依赖与数据新鲜度。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [066](lessons/foundations/066-gameplay-timers.md) | FTimerManager、采样间隔与过期候选。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [067](lessons/foundations/067-input-context.md) | Enhanced Input、本地玩家与映射上下文。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [068](lessons/foundations/068-input-trigger-events.md) | Hold 触发器、事件转换与一次性提交。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [069](lessons/foundations/069-widget-lifetime.md) | UUserWidget 初始化、Slate 重建与订阅配对。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [070](lessons/foundations/070-ui-input-focus.md) | UMG 用户焦点、输入模式与事件处理。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [071](lessons/foundations/071-list-view-items.md) | UListView、Item 与 Entry 的身份边界。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [072](lessons/foundations/072-list-entry-reuse.md) | 条目复用、状态复位与异步回填。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [073](lessons/foundations/073-list-item-notify.md) | 结构刷新、条目通知和可见行订阅。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [074](lessons/foundations/074-slate-invalidation.md) | Slate 期望尺寸、布局与绘制失效。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [075](lessons/foundations/075-image-brush-size.md) | UImage、FSlateBrush 与 bMatchSize。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [076](lessons/foundations/076-atlas-region.md) | ISlateTextureAtlasInterface、子区域与 UV 映射。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [077](lessons/foundations/077-frame-budget.md) | 帧预算、stat unit 与线程等待。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [078](lessons/foundations/078-frame-percentiles.md) | 帧时间分布、最近秩分位数与连续慢帧。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [079](lessons/foundations/079-mobile-frame-pacing.md) | Android Frame Pacing、刷新周期与呈现间隔。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [080](lessons/foundations/080-llm-memory-tags.md) | LLM 标签、分配层次与重复开关实验。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [081](lessons/foundations/081-memory-insights.md) | Memory Insights 查询规则、调用栈与归因。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [082](lessons/foundations/082-android-device-profile.md) | Android 设备规则、Profile 继承与 CVar 来源。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [083](lessons/foundations/083-uat-build-cook-run.md) | UAT BuildCookRun、阶段产物与安装边界。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [084](lessons/foundations/084-turnkey-toolchain.md) | Turnkey 验证、路径选择与构建进程环境。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [085](lessons/foundations/085-android-api-levels.md) | compileSdk、minSdk、targetSdk 与原生 API 基线。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [086](lessons/foundations/086-gradle-dependency.md) | Gradle 变体、传递依赖与版本选择。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [087](lessons/foundations/087-android-upl-manifest.md) | AndroidPlugin 收据、UPL 处理与清单合并。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [088](lessons/foundations/088-android-bundle-splits.md) | AAB、APK Set、ABI 分包与设备验收。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [089](lessons/foundations/089-android-launch-activity.md) | Launcher、Application 与 Activity 实例。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [090](lessons/foundations/090-android-native-entry.md) | NativeActivity、原生入口和引擎启动断点。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [091](lessons/foundations/091-jni-method-signature.md) | JNI 描述符、静态方法和异常检查。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [092](lessons/foundations/092-jni-thread-handoff.md) | JNI 线程归属、按值交接与请求过期。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [093](lessons/foundations/093-android-surface-focus.md) | 窗口焦点、Activity 可见性与 Surface 代次。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [094](lessons/foundations/094-application-lifecycle.md) | 应用生命周期委托、幂等恢复与退出边界。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [095](lessons/foundations/095-android-save-path.md) | Android 应用目录、平台文件与存档槽位。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [096](lessons/foundations/096-android-logcat.md) | 日志类别、Logcat 过滤与跨进程时间线。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [097](lessons/foundations/097-android-native-symbols.md) | Android 原生崩溃、Build ID 与 ndk-stack。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [098](lessons/foundations/098-android-anr.md) | 输入分发 ANR、线程状态与循环等待。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [099](lessons/foundations/099-android-thermal.md) | Android 热状态、持续性能与恢复滞回。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [100](lessons/foundations/100-mobile-performance-review.md) | 移动端性能验收、对照实验与脚本回归。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [101](lessons/foundations/101-automation-rule-test.md) | UE Automation Test、边界值和失败对照。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [102](lessons/foundations/102-asset-data-validation.md) | IsDataValid、验证上下文与失败样本。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [103](lessons/foundations/103-editor-python-inventory.md) | 编辑器 Python、资产注册表与集合差异。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [104](lessons/foundations/104-audit-commandlet.md) | 自定义 Commandlet、跨资产唯一性与退出码。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [105](lessons/foundations/105-perforce-change-scope.md) | Perforce 变更范围、构建快照与全局规则。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [106](lessons/foundations/106-ci-buildgraph.md) | 自动化报告、执行依赖和可验证的构建结论。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [107](lessons/foundations/107-primitive-scene-proxy.md) | UPrimitiveComponent、场景代理与跨线程状态。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [108](lessons/foundations/108-view-relevance.md) | 每视图可见性、View Relevance 与静动态收集。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [109](lessons/foundations/109-mesh-batch-elements.md) | FMeshBatch、索引范围与实例计数。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [110](lessons/foundations/110-vertex-factory.md) | Vertex Factory、顶点流与属性解释。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [111](lessons/foundations/111-mesh-pass-processor.md) | Mesh Pass Processor、元素掩码与着色器绑定。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [112](lessons/foundations/112-mesh-draw-cache.md) | FMeshDrawCommand 缓存、可见命令与动态实例合并。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [113](lessons/foundations/113-mobile-shading-path.md) | 移动渲染路径、材质求值与光照分工。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [114](lessons/foundations/114-tile-memory.md) | 移动 GPU 分块、附件生命周期和存取成本。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [115](lessons/foundations/115-mobile-overdraw.md) | 透明叠加、像素覆盖与过度绘制。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [116](lessons/foundations/116-resolution-budget.md) | 内部渲染尺寸、放大与固定成本。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [117](lessons/foundations/117-shader-permutations.md) | 静态开关、Permutation 与无效组合裁剪。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [118](lessons/foundations/118-shader-map-cook.md) | Shader Map、DDC、编译任务与 Cook 交付。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [119](lessons/foundations/119-graphics-pso.md) | 图形 PSO、固定功能状态与兼容性。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [120](lessons/foundations/120-pso-precache-validation.md) | PSO Precaching、遗漏与就绪时间。离线模型已测，UE 待验收 | 未确认 |
| C++ 基础续课 | [121](lessons/foundations/121-shader-compilation-pso.md) | Shader Compilation、PSO 采集与随包缓存验证。离线模型已测，UE 待验收 | 未确认 |
| 渲染 | [122](lessons/rendering/122-rhi-vulkan.md) | RHI、Vulkan、提交与同步 | 未确认 |
| 渲染 | [123](lessons/rendering/123-gpu-resource-lifetime-fence.md) | Render Fence、GPU Fence、资源回收 | 未确认 |
| 渲染 | [124](lessons/rendering/124-gpu-upload-dynamic-buffer.md) | Upload、动态分配、数据版本与安全复用 | 未确认 |
| Pak 加课 | [Pak EX01 · 雪山集市分包八课](lessons/packaging/EX01-shared-asset-chunk-rules.md) | EX01-01 至 08 已发布 · 标签、管理关系、分组源码与打包对照，UE 工程验收待实测 | 未确认 |
| Pak 构建加课 | [EX02](lessons/packaging/EX02-uat-to-unrealpak.md) | 把大厅缩略图和活动大图分开，再跟 UAT 看海报怎么写进 Pak | 未确认 |
| Pak 构建加课 | [EX03](lessons/packaging/EX03-cook-roots-and-dependencies.md) | 查出哪条引用让海报进入 Cook，补上服务器才知道的图 | 未确认 |
| Pak 构建加课 | [EX04](lessons/packaging/EX04-asset-manager-chunk-ids.md) | 用两条独立玩法追踪同一枚印章的 Chunk ID | 未确认 |
| Pak 构建加课 | [EX05](lessons/packaging/EX05-primary-asset-label-rules.md) | 分清标签按目录、手动选择和沿引用找资源的区别 | 未确认 |
| Pak 构建加课 | [EX06](lessons/packaging/EX06-chunk-manifests.md) | 查清单与分卷，区分下了两遍和还缺一卷 | 未确认 |
| Pak 构建加课 | [EX07](lessons/packaging/EX07-delivery-layout.md) | 算四类玩家的下载量，检查公共包由谁先下载 | 未确认 |
| Pak 构建加课 | [EX08](lessons/packaging/EX08-generate-patch.md) | 用 UnrealPak 做出开幕、返场两份补丁，核对海报和删除记录 | 未确认 |
| Pak 构建加课 | [EX09](lessons/packaging/EX09-chunkdownloader.md) | 在下载中断、编号填错、未挂载时保住大厅 | 未确认 |
| Pak 构建加课 | [EX10](lessons/packaging/EX10-iostore-patch.md) | 打开 IoStore 清单，核对哪些数据块变了 | 未确认 |
| Pak 构建加课 | [EX11](lessons/packaging/EX11-android-release-lab.md) | 对照新装、老玩家更新和试用中断，检查海报与奖励 | 未确认 |
| Pak 专项 | [125](lessons/packaging/125-platform-file.md) | PlatformFile、文件系统链与 Pak 边界 | 未确认 |
| Pak 专项 | [126](lessons/packaging/126-pak-format-index.md) | FPakInfo、FPakEntry、路径索引、压缩块、目录裁剪 | 未确认 |
| Pak 专项 | [127](lessons/packaging/127-pak-platform-file-mount.md) | FPakPlatformFile、MountPak 委托、挂载生命周期、查找与实读验证 | 未确认 |
| Pak 专项 | [128](lessons/packaging/128-mount-point-path-pak-order.md) | MountPoint、Package 根映射、PakOrder/ReadOrder、覆盖与删除记录 | 未确认 |
| Pak 专项 | [129](lessons/packaging/129-pak-file-read-compression.md) | 逻辑读取、压缩块映射、ReaderPolicy、同步/异步、Oodle、编辑器 A/B 与 Android 性能 | 未确认 |
| Pak 专项 | [130](lessons/packaging/130-pak-encryption-signing.md) | 摘要、AES、Pak 签名表、密钥 GUID、验证边界与版本授权 | 未确认 |
| Pak 专项 | [131](lessons/packaging/131-pak-list-audit.md) | UnrealPak 清单、MountPoint、路径差集、退出码、证据边界、只读工具 | 未确认 |
| Pak 专项 | [132](lessons/packaging/132-pak-iostore-zen-loader.md) | PackageId、FIoChunkId、Package Store、UTOC/UCAS、Zen Loader、IoDispatcher、双路径验证 | 未确认 |
| Pak 专项 | [133](lessons/packaging/133-android-patch-rollback.md) | 下载隔离、可信清单、候选启动、持久化提交、健康检查与回退 | 未确认 |
| Pak 专项 | [134](lessons/packaging/134-pak-unmount-lifecycle.md) | Unmount、在途 I/O、UObject 引用、渲染资源退役与冷启动 | 未确认 |
| 关卡专题 | [W01](lessons/world/001-world-level-loading-architecture.md) | UWorld、ULevel、FWorldContext、地图加载与流送状态边界 | 未确认 |
| 关卡专题 | [W02](lessons/world/002-openlevel-loadmap-lifecycle.md) | Travel 请求、World 清理、LoadMap、Actor 与 Gameplay Framework 初始化、加载屏 | 未确认 |
| 关卡专题 | [W03](lessons/world/003-seamless-travel-network-lifecycle.md) | ServerTravel、TransitionMap、FSeamlessTravelHandler、Actor 保留约束、玩家重新初始化 | 未确认 |
| 关卡专题 | [W04](lessons/world/004-level-streaming-state-lifecycle.md) | ULevelStreaming 状态、异步加载、AddToWorld、可见性、内存与卡顿 | 未确认 |
| 关卡专题 | [W05](lessons/world/005-world-partition-runtime-streaming.md) | OFPA、Actor Descriptor、Runtime Hash/Cell、Streaming Source、Runtime Data Layer、HLOD | 未确认 |
| 关卡专题 | [W06](lessons/world/006-map-cook-pak-iostore-android.md) | Cook 地图及依赖、Pak/IoStore 包访问边界、Mount 与 Package 可用性、Android 真机诊断 | 未确认 |
| 材质专项 | [135](lessons/materials/135-material-slots-component-override.md) | M01：几何共享、Section/Slot、组件材质覆盖 | 未确认 |
| 材质专项 | [136](lessons/materials/136-pbr-metallic-roughness.md) | M02：PBR、Metallic、Roughness、F0 与材质光照边界 | 未确认 |
| 材质专项 | [137](lessons/materials/137-material-lighting-and-reflections.md) | M03：表面属性、直接与间接光、环境反射和曝光 | 未确认 |
| 材质专项 | [138](lessons/materials/138-material-graph-to-shader.md) | M04：表达式、MIR、HLSL、目标编译与运行时参数 | 未确认 |
| 材质专项 | [139](lessons/materials/139-material-instance-inheritance.md) | M05：母材质、参数继承、局部覆盖与 Shader 复用 | 未确认 |
| 材质专项 | [140](lessons/materials/140-mid-lifetime-and-animation.md) | M06：MID 身份、动画更新、引用与 GC 生命周期 | 未确认 |
| 材质专项 | [141](lessons/materials/141-material-parameter-render-thread.md) | M07：MID 参数、渲染代理、uniform 缓存、线程与呈现边界 | 未确认 |
| 材质专项 | [142](lessons/materials/142-static-switch.md) | M08：静态开关、Shader Map、DDC 与编译任务 | 未确认 |
| 材质专项 | [143](lessons/materials/143-material-instancing-draw-calls.md) | M09：Mesh Draw Command、绑定兼容性、ISM 与逐 Pass 测量 | 未确认 |
| 材质专项 | [144](lessons/materials/144-mobile-material-performance.md) | M10：移动材质覆盖成本、首次进入与稳定帧、PSO 归因 | 未确认 |
| 材质专项 | [145](lessons/materials/145-ui-material-radial-progress.md) | M11：UI Domain、圆环 UV/角度、Brush、MID 与 Slate 绘制 | 未确认 |
| 材质专项 | [146](lessons/materials/146-material-cook-and-runtime-validation.md) | M12：Cook、Shader Library、PSO 与 Android 材质交付验收 | 未确认 |
| 性能分析 | [147](lessons/foundations/147-insights-first-use-hitch.md) | Insights：首次使用卡顿、关键路径、Trace 与同步/异步对照，UE 与设备待测 | 未确认 |
| 性能分析 | [148](lessons/foundations/148-async-load-cancel-lifetime.md) | 异步加载 Handle、取消与释放、会话代次、弱引用与 GC 交接；UE 与设备待测 | 未确认 |

[Pak 十课主线与 EX01–EX11](lessons/packaging/PAK_SERIES.md) · 125–134 已发布连续案例，实际发布与学习验收分别记录。

[材质第一课 · 追踪一个像素](lessons/materials/trace-a-pixel/README.md) 已发布（2026-12-16）。先修实验涵盖 UV 采样、线性混合、延迟光照和着色器编译，学习状态未确认，不占主线课号。

[材质加课 EX01 · 我只改了左边的颜色，为什么右边也变了？](lessons/materials/EX01-two-cubes-one-material.md) 已发布，学习状态未确认，不占用主线课号。

当前已发布进阶最新课号：148。下一课计划：149，开放式主线（按实际状态）。第148课 C++、Blueprint、Trace、GC 及 Android/iOS 验收待测。第147课 C++、Blueprint、Trace 及 Android/iOS 验收待测。第146课 UE/C++/Blueprint、Cook、Shader Library、PSO 与 Android 验收待测。第145课 UE/Blueprint/C++、Slate 与 Android 实验待验收。第144课 UE/Blueprint/C++、Insights、GPU 捕获及 Android 实验待验收。第143课 UE/Blueprint/C++、逐 Pass 捕获、Insights 与 Android 实验待验收。第142课 UE/Shader 编译、DDC 与 Android 实验待验收。第141课 UE/Blueprint/C++、Insights、GPU 与 Android 实验待验收。第140课 UE/Blueprint/C++、GC、Insights 与 Android 实验待验收。第139课 UE/Blueprint/C++ 与 Android 实验待验收。第138课 UE/Blueprint/C++、Shader 统计与 Android 实验待验收。第137课 UE/Blueprint/C++、GPU 捕获及真机实验待验收。第136课 C++、Blueprint、shader 源码和真机实验待验收。第135课 C++、Blueprint、Android 和 Insights 实验待验收。第134课 C++、Blueprint、容器和真机实验待验收。第133课 C++ 与故障注入实验未验收。第132课引擎实验未验收。第131课 Python 合成日志单测通过，实际 UE 验收未确认。Pak 第 134 课后接续[材质专项 M01–M12 · 从两个立方体到一座材质展厅](lessons/materials/MATERIAL_SERIES.md)，预计主线 135–146，M01–M12 已发布，学习状态未确认。其余渲染专题暂缓。

独立关卡专题：W01–W06 六课讲义均已发布，均附 UE 编辑器操作路径与验证练习；用户实际完成及掌握尚未确认。建议按 W01 → W06 依次完成实验，后续回到 Pak 专项主线，不占用进阶主线课号。

后续知识体系方向：引擎工具与 C++ 所有权 → 模块及构建 → Android JNI、打包和启动集成 → Insights 与内存分析。具体课号以实际发布顺序为准。


## 补课与归位记录（2026-12-18）

第 11–12 课：根据已核实的历史主题（RHI、RDG）重新讲授，原完整讲义未找回，不能称为原文恢复。

第 13–16 课：Global Shader / GPU Readback / Texture Streaming / Streaming Virtual Texturing 为新编衔接课程，**原历史主题与原稿未经确认**；配套中文 SVG 与离线交互 HTML 已同步归位。上述各课学习掌握状态均为**未确认**。

第 130–134 课为正式 Pak 连载，已发布；第 135 课（材质 M01）已发布；第 136 课（材质 M02）已发布；第 137 课（材质 M03）已发布；第 138 课（材质 M04）已发布；第 139 课（材质 M05）已发布；第 140 课（材质 M06）已发布；第 141 课（材质 M07）已发布；第 142 课（材质 M08）已发布；第 143 课（材质 M09）已发布；第 144 课（材质 M10）已发布；第 145 课（材质 M11）已发布；第 146 课（材质 M12）已发布；第 147 课已发布；第 148 课已发布；下一课第 149 课（开放式主线）。第 131 课的 Python 合成日志测试结果不能代替 UE5.8 真实 Pak/Android 验收。唯一日常上传仓库为此仓库的 main 分支，见[归位记录](MIGRATION_STATUS.md)。
