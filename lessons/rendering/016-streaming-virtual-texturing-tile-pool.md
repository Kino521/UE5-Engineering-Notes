# 第 16 课（新编衔接）· Streaming Virtual Texturing：为什么一张超大贴图，不必整张进入显存？

> **开放式 UE5 源码进阶 · 第 16 课新编过渡稿 · UE 5.8 · 约 85 分钟**
>
> **历史边界：** 原历史第 16 课真实标题、主题和原文尚未找到。本课沿第 15 课 Texture Streaming 新编，**不声称恢复历史旧课**，也不是 UE_DAY 50 天体系中讲 UMG 的 Day016。图、数字、实验均为教学模型，UE5.8 Android Vulkan 运行效果未在此环境实测。

[上一课：Texture Streaming 与 Mip](015-texture-streaming-mip-budget.md) · [离线交互：Virtual Texture Tile Cache](../../demos/advanced/016-virtual-texture-tile-cache-lab.html) · [课程目录](../README.md)

**本课核心概念：虚拟纹理把“需要哪一层精度”进一步细化成“需要哪一层里的哪些小块”。**

![图16-1：整层 Mip 与按 Tile 局部流送的对比](../../assets/advanced/016-mip-vs-tile.svg)

*图 16-1 · 自绘教学示意。黄色区域表示假设的当前屏幕访问范围；没有表示 UE5.8 实际 Tile 尺寸和 GPU 已驻留页面数。*

## 一、只露出 1% 的纹理，为什么还要关心另外 99%？

回忆上一课：传统 Texture Streamer 根据视角、UV 与内存预算选择需要驻留的 Mip。

现在换个情况。你有一幅巨大地面贴图，但摄像机只看到地面的左下角。这个局部需要很精细的像素。

如果以**整层 Mip**作为流送单位，那么想得到那一角的最高精度，就可能还需要加载这一层纹理其它完全看不到的区域。

这听起来像我们租一整层仓库，只为了拿其中一个小盒子。

可以不可以只搬运看得见的那一块？

于是得到一种新的设计：

**把不同 Mip 的纹理数据再划分为固定大小的 Tile，GPU 只缓存正在被访问的 Tile。**

这样即使贴图逻辑尺寸非常大，运行时也不一定需要完整高分辨率图像的全部数据同时驻留。

但也不能把它简单理解为“虚拟纹理一定更快、更省”。我们马上看它增加的代价。

## 二、从零发明一套 Tile Cache

我们假设纹理尺寸为 4096×4096，Tile 内部有效区域为 128×128（不计边界）。这只是用于手算的示例，不宣称任何项目强制使用该尺寸。

最高分辨率层可分成：

- 横向：4096 ÷ 128 = 32 个 Tile；
- 纵向：32 个 Tile；
- 总共：32 × 32 = 1024 个逻辑 Tile。

如果一帧只访问其中某个 4×4 区域，就只涉及 16 个局部 Tile（还没有计入跨 Mip、预取、缓存替换、边界等实际成本）。

这里千万不要说“显存一定节省了 1024/16 倍”。因为运行时还需要较低 Mip、Page Table、缓存页面、边界像素和其它数据，且实际访问范围不是我们手算的完美方块。

**核心优化不是某个固定节省倍数，而是把流送粒度从“整层”变成“按需的局部页面”。**

## 三、为什么 GPU 要维护 Page Table？

假设你在 Material 中采样纹理的 UV=(0.3, 0.7)。

普通贴图的采样可以由已知资源和 GPU 纹理布局完成。

但 VT 当前只存着这张超大纹理的少部分页面，这时 GPU 不能把虚拟纹理坐标直接当作实际 GPU 物理缓存地址。

因此需要一层**间接映射（Page Table）**：

1. GPU 根据 UV 与采样精度推导所需的虚拟 Tile；
2. Page Table 告诉它 Tile 目前对应哪一个 Physical Cache Page，或它不在当前缓存中；
3. 若需要更高精度的页面尚未驻留，系统通过 Feedback 获得哪些 Tile 正被访问；
4. 在后续更新中请求对应的 Tile、更新缓存与映射；
5. GPU 继续采样已可用的页面，必要时使用较低精度内容过渡。

![图16-2：反馈、页表与物理 Tile Pool 的职责分工](../../assets/advanced/016-vt-feedback-pagetable.svg)

*图 16-2 · 自绘职责图。反馈请求与实际上传在时间上可跨帧，图示不代表某个具体 Vulkan 函数或 UE5.8 固定线程分配。*

~~~mermaid
flowchart TD
    A["Material 使用虚拟 Texture Sample"] --> B["GPU 计算虚拟 UV / Mip / Tile"]
    B --> C["Page Table：虚拟页到物理缓存页"]
    C --> D{"对应 Tile 已驻留？"}
    D -->|"是"| E["从 Physical Tile Pool 采样"]
    D -->|"否"| F["Feedback 记录缺失请求"]
    F --> G["CPU 流送调度与存储 I/O"]
    G --> H["GPU Tile 上传与 Page Table 更新"]
    H --> E
~~~

这种架构类似虚拟内存：**可寻址空间**与**实际物理储存的内容**分离。但它并不是把操作系统的 CPU 页表原封不动搬进 GPU；UE 自己维护了虚拟纹理相关的页面映射和缓存管理。

为什么不让每个像素都直接触发磁盘请求？GPU 访问和存储 I/O 的延迟差距太大，必须批量反馈并由 CPU/任务系统在后续时间安排加载。这也解释了为什么 VT 有“反应式”特征：**第一次看到新区域时，高质量 Tile 可能还没来得及加载。**

## 四、SVT 与 RVT：不要以为两个 Virtual 都是一回事

UE5 有两种主要虚拟纹理技术：

| 对比 | Streaming Virtual Texturing（SVT） | Runtime Virtual Texturing（RVT） |
| --- | --- | --- |
| Tile 数据来源 | 经 Cook 处理的资产，从存储中加载 | 运行时 GPU 渲染/合成出来的数据 |
| 典型用途 | 超大美术贴图、UDIM、Virtual Texture Lightmap | 地形图层混合、运行时绘制合成 |
| 共通点 | 使用可复用的页缓存与间接映射 | 同样有对应虚拟页面与缓存管理 |
| 需要注意 | IO/反馈延迟、采样开销、材质采样器适配 | Producer 成本、更新频率、缓存预算 |

这门课只讲 SVT，避免把 Runtime Virtual Texture 的制作流程误当作普通贴图导入配置。

## 五、为什么 Virtual Texture 不等于免费显存？

新的系统让我们不用整张加载，但增加了三笔重要开销：

**第一笔：Page Table 内存。** 必须保存从虚拟页面到实际缓存页面的映射。

**第二笔：Physical Tile Pool。** 已经加载的 Tile 需要显存放置。UE 的 Virtual Texture Memory Pools 文档说明，不同格式等条件可能对应不同的 Pool；物理页管理类似 LRU 缓存，池满时会淘汰较旧页面。

**第三笔：Shader 采样与 Feedback 费用。** Virtual Texture 的采样需要附加查询与计算，通常比普通纹理采样更昂贵。多个样本如果 UV 与 Sampler 等条件相同，某些查询可以合并，但不能因此推断采样成本为零。

因此虚拟纹理的设计追求的是**用更复杂的映射、采样和调度，减少超大纹理的驻留浪费**。

如果你的贴图很小，整张经常都能被看到，显存预算也不紧张，普通 Mip Streaming 可能更简单、更便宜。

## 六、Pool 为什么会出现 100% Residency、闪烁与反复换页？

假设我们做一个缓存，共有 8 个页面，但这一帧需要同时显示 20 个不一样的 Tile。

单纯把“上次用得最久以前的 Tile”踢掉（LRU）也解决不了根本问题，因为**当前工作集已经超过了池容量**。

这种情况可能导致：页面不停淘汰又重新请求，GPU 被迫降低部分清晰度，甚至出现可见的画质跳变。

真正的调试目标是看：Pool 有多大、工作集需要多少、哪些纹理持续占据页面、有没有错误的 Mip Bias 或采样方式导致请求量过高。

Epic 官方给出这些统计与诊断命令：

~~~text
stat virtualtexturing
stat virtualtexturememory
r.VT.Borders 1
r.VT.Residency.Show 1
r.VT.DumpPoolUsage
~~~

具体命令在目标构建中可能受平台/功能支持约束，不能将没有结果当作“系统正常”。

特别注意：**r.Streaming.PoolSize 不是所有 Virtual Texture Physical Pool 的统一容量开关。** 两套纹理流送路径的预算体系要分清，否则调很久也可能调错对象。

## 七、Blueprint / 编辑器实践：从普通 Texture 改成 SVT

使用独立 UE5.8 测试工程；不要直接批量转换正式项目中的材质。

1. 在 Edit → Project Settings → Engine → Rendering → Virtual Textures 中确认 **Enable virtual texture support**，修改后按编辑器提示重启。启用前先保存测试工程。
2. 准备一张自己导入的高分辨率纹理，配一个简单的 Unlit Material，使用 Texture Sample 展示颜色。先记录普通 Texture Sample 的材质设置与视觉结果。
3. 在 Content Browser 右键纹理，选择 **Convert to Virtual Texture**。通过转换工具让关联材质的 Texture Sample 适配 Virtual Sampler Type。
4. 重新打开材质，查看 Texture Sample 的 Sampler Type；如果手动只打开了纹理的 Virtual Texture Streaming 开关而没有调整材质采样器，可能出现类型不匹配的材质错误。
5. 在测试关卡应用材质，移动相机，比较转换前后。执行上面的 stat 与 r.VT.Borders 1，观察 Tile 边界、Physical Pool 和 Residency。
6. 若做 Android Vulkan 对照，先确认目标设备和目标 Shader Platform **实际启用了 VT 功能**，再与同一内容的普通纹理方案比较。平台支持不能只凭勾选项目设置推断。

**预期观察：** 在支持且正确配置的环境中，材质能正确采样 VT；相机变化可能引发新 Tile 的请求。若画面失效，优先检查 Virtual Sampler Type、平台 VT 启用状态和纹理的 Cook 数据。不能预先宣称 GPU FPS 或内存一定改善。

还有一个适合 C++ 阅读的细节：UE 5.8 的 UTexture::IsCurrentlyVirtualTextured() 用于查询**现在渲染时是否真的在使用 Virtual Texture**，官方明确指出它与“用户在资产里希望启用 VT”的属性不同。这个区别很适合验证 Android 上“编辑器打了勾，运行时却走了另一条路径”的问题。

## 八、可操作的离线 Tile 缓存实验

[打开 Tile Cache 交互实验](../../demos/advanced/016-virtual-texture-tile-cache-lab.html)。点击不同 Tile，可观察缓存命中/缺页、物理缓存页占用和 LRU 淘汰。把容量从 16 改为 4，重复访问远距离的 Tile，会看到同一个页面反复被淘汰。

**这个模拟器只能验证为什么会产生反馈和缓存抖动，不代表真正的 Page Table 结构、磁盘带宽、GPU 采样成本或真实 VT Residency。**

## 九、源码入口：把抽象与 UE 的对象联系起来

| 源码/API | 今天阅读什么 |
| --- | --- |
| UTexture::IsCurrentlyVirtualTextured() | 引擎如何区分用户期望设置与真实渲染状态 |
| UTexture2D | 平台纹理数据、虚拟纹理设置与实际资源有何关系 |
| IAllocatedVirtualTexture | GetPageTableTexture、GetPhysicalTexture 体现了哪两种不同的数据地址空间 |
| 具体 VT Producer / Tile 管理模块 | 通过 IDE 追踪实际页的生产、管理和释放；具体类型与线程需按源码核对 |

只需弄清：**一张逻辑上 4096×4096 的纹理与某个 128×128 Physical Tile 之间，为什么需要 Page Table。** 不要求读完引擎 Virtual Texture 实现。

## 十、Android Vulkan 工程排错案例

假设一张巨大的地形纹理在 PC 上正确，但 Android 设备上出现黑块、部分页面永远模糊或间歇闪烁。

先区分四种不同原因：

- **没有正确启用 VT / 材质 Sample 不匹配。** 先看材质编译错误和 IsCurrentlyVirtualTextured 的有效结果。
- **Tile 还在加载中。** 第一次出现高分辨率细节有反应延迟，结合设备上的 I/O 和缓存统计检查。
- **Physical Pool 订阅过量。** Residency 接近或达到 100%，页面反复淘汰，检查 Pool 用量与具体纹理需求。
- **Shader/平台功能不匹配。** 同样的资产在 Windows 和 Android Vulkan 可能选择不同的 Feature、Shader Format 与采样实现，必须通过真机日志确认。

尤其不要把本课讲的 VT Page Cache 当成第 14 课的 GPU Readback Staging Buffer。前者服务 GPU 对纹理的**采样驻留**；后者服务 GPU 结果向 CPU 的**数据读回**。

## 十一、复盘

1. 为什么普通 Mip Streaming 在超大纹理局部可见时会浪费某些数据？
2. Virtual Texture 的“逻辑大小”和“实际驻留页面”为什么能不相等？
3. Page Table 和 Physical Pool 分别解决什么问题？
4. GPU Feedback 为什么不能等同于当帧从硬盘取到最新 Tile？
5. SVT 与 RVT 的数据生产来源有什么区别？
6. Physical Pool 不够时，为什么会出现反复换页和闪烁？
7. 为什么 r.Streaming.PoolSize 不等于全部 Virtual Texture 的预算？
8. 一个 Android 纹理打勾 VirtualTextureStreaming 就一定正在以 VT 方式渲染吗？

<details><summary>复盘提示</summary>

先区分：“我想寻址多大范围”“哪些页正在被访问”“哪些页真的在物理缓存”“由谁生产并上传这些页面”。再思考内存与延迟的取舍。

</details>

## 今日 UE 5.8 官方学习资料与视频

- [Virtual Texturing（Epic）](https://dev.epicgames.com/documentation/en-us/unreal-engine/virtual-texturing-in-unreal-engine?application_version=5.8)：SVT 和 RVT 的设计定位。
- [Streaming Virtual Texturing（Epic）](https://dev.epicgames.com/documentation/en-us/unreal-engine/streaming-virtual-texturing-in-unreal-engine?application_version=5.8)：Tile、Feedback、Material Sampler、采样开销与局限。
- [Virtual Texture Memory Pools（Epic）](https://dev.epicgames.com/documentation/en-us/unreal-engine/virtual-texture-memory-pools-in-unreal-engine?application_version=5.8)：Page Table、物理 Tile Pool、Residency 和过量订阅。
- [Virtual Texturing Settings and Properties（Epic）](https://dev.epicgames.com/documentation/en-us/unreal-engine/virtual-texturing-settings-and-properties-in-unreal-engine?application_version=5.8)：配置路径和 r.VT 系列命令。
- [UTexture::IsCurrentlyVirtualTextured — UE5.8 C++ API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/UTexture/IsCurrentlyVirtualTextured?application_version=5.8)：验证真正的平台运行状态。
- [IAllocatedVirtualTexture — UE5.8 C++ API](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/RenderCore/IAllocatedVirtualTexture?application_version=5.8)：Page Table / Physical Texture 公开接口。

**Epic / Unreal Engine 官方视频：** [Virtual Texturing | Live from HQ | Inside Unreal（Unreal Engine 官方 YouTube）](https://www.youtube.com/watch?v=fhoZ2qMAfa4)。Ben Ingram 和 Jeremy Moore 直接讲解 Virtual Texture 的导入、采样、UDIM、RVT 与性能取舍。**注意：视频发布于 2019-09-19，以 UE 4.23 为演示背景，不是 UE5.8 的最新菜单逐项教程**；涉及的设置和源码应以以上 UE5.8 文档为准。另有较新的 [Unreal Fest Gold Coast 2024 虚拟化与内存预算演讲](https://dev.epicgames.com/community/learning/talks-and-demos/R4mw/unreal-engine-virtualize-everything-polygons-shadows-and-textures-oh-my-unreal-fest-gold-coast-2024)。

**下节可以继续：** 当 VT 页缓存满、纹理清晰度不稳定时，怎样使用 Unreal Insights 的 Memory/Timing Tracks、GPU Profiler 与实际 Android 驱动指标，把“内存不够”和“加载太慢”分开查？

[下一课 · 第 17 课](../foundations/017-uobject-gc.md)
