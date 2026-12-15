# 学习进度与知识体系

更新：2026-12-15。课程发布不等于学习完成或掌握；未收到用户验收结果的课程统一标记「未确认」。

| 模块 | 已归档课程 | 知识点 | 学习完成 |
| --- | --- | --- | --- |
| 基础架构 | [001–009](lessons/README.md#基础架构) | Actor/Component、继承、输入、GameMode、引用与资源、静态网格至屏幕像素、Vertex/Pixel Shader、Draw Call 与 PSO、Game/Render/RHI/GPU 分工（第 7–9 课历史重整理） | 未确认 |
| 渲染 | [122](lessons/rendering/122-rhi-vulkan.md) | RHI、Vulkan、提交与同步 | 未确认 |
| 渲染 | [123](lessons/rendering/123-gpu-resource-lifetime-fence.md) | Render Fence、GPU Fence、资源回收 | 未确认 |
| 渲染 | [124](lessons/rendering/124-gpu-upload-dynamic-buffer.md) | Upload、动态分配、数据版本与安全复用 | 未确认 |
| Pak 专项 | [125](lessons/packaging/125-platform-file.md) | PlatformFile、文件系统链与 Pak 边界 | 未确认 |
| Pak 专项 | [126](lessons/packaging/126-pak-format-index.md) | FPakInfo、FPakEntry、路径索引、压缩块、目录裁剪 | 未确认 |
| Pak 专项 | [127](lessons/packaging/127-pak-platform-file-mount.md) | FPakPlatformFile、MountPak 委托、挂载生命周期、查找与实读验证 | 未确认 |
| Pak 专项 | [128](lessons/packaging/128-mount-point-path-pak-order.md) | MountPoint、Package 根映射、PakOrder/ReadOrder、覆盖与删除记录 | 未确认 |
| 关卡专题 | [W01](lessons/world/001-world-level-loading-architecture.md) | UWorld、ULevel、FWorldContext、地图加载与流送状态边界 | 未确认 |

当前已发布进阶最新课号：128。下一课计划：129，文件读取、压缩与解压。渲染专题暂缓。

独立关卡专题：已发布 W01（UWorld、ULevel 与关卡加载架构）；下一课 W02，LoadMap / OpenLevel 生命周期。后续 W03 Seamless Travel、W04 Level Streaming、W05 World Partition、W06 Cook/Pak/IoStore 与 Android 地图加载。专题不占用进阶主线课号。

后续知识体系方向：引擎工具与 C++ 所有权 → 模块及构建 → Android JNI、打包和启动集成 → Insights 与内存分析。具体课号以实际发布顺序为准。
