# 第 15 课（新编衔接）· Texture Streaming：为什么转过镜头，贴图会先模糊后清晰？

> 开放式 UE5 源码进阶 · UE5.8 · 约 85 分钟。
>
> **历史边界：** 没有查到历史第 15 课的原始标题、原始主题或全文。这是连接第 14 课 GPU Readback、第 6 课 Asset Reference 和第 7 课绘制架构的**新编讲义，不是历史课程的原文恢复**；也不是 UE_DAY 原有50天 Day015。图、数据和模拟器并未在真实 UE5.8/Android Vulkan 环境实测。

[上一课](014-gpu-readback-sync-async.md) · [交互实验：Mip 与纹理池](../../demos/advanced/015-texture-streaming-budget-lab.html) · [课程目录](../README.md)

**今天的核心概念：**一张 Texture 不止一种分辨率。UE 可以为它生成 Mip（不同精细程度的纹理层），再通过 Texture Streamer 管理哪些层当前应该在 GPU 内存中。

![图 15-1：同一张贴图的不同 Mip 层](../../assets/advanced/015-mip-pyramid.svg)

*图 15-1：教学自绘示意。图中几何面积代表分辨率，不能由此推断 Android ASTC 压缩后的字节量。*

## 一、先做一个预测：200 面墙，为什么不把所有贴图都以 4K 驻留？

设想一个 Android 游戏有 200 面墙，每面墙都使用一张精细贴图。你站在地图中央，一次只能看到其中一小部分，有些墙只占屏幕上几个像素。

如果由你从零设计引擎，最简单的实现是：一旦 Map 引用了纹理，就把整张最高分辨率贴图放进显存，直到地图结束。

这样的好处是代码少、画质稳定，不容易出现临近时的加载等待。

但代价很大：看不见的贴图、远处只显示几十个像素的贴图，同样占用大块显存。移动端可用内存和带宽有限，你给不重要的纹理留的空间，恰好可能挤掉了真正需要清晰显示的角色贴图。

所以 UE 需要引入一个新问题：**这张贴图是否存在，不等于此刻需要它的最高分辨率。**

第 6 课的 Hard/Soft Reference 影响资产何时成为加载依赖；Texture Streaming 则继续决定**已经参与渲染的纹理需要多少 Mip 细节**。这是两套不同的决策。

## 二、为什么叫 Mip？它不是“另一张材质”

将一张 4096×4096 的图逐级缩小：

| Mip 层（教学编号） | 分辨率 | 相对于最高分辨率的像素数 |
| --- | --- | ---: |
| 0 | 4096×4096 | 100% |
| 1 | 2048×2048 | 25% |
| 2 | 1024×1024 | 6.25% |
| 3 | 512×512 | 1.56% |
| 4 | 256×256 | 0.39% |

请先回答：如果墙在屏幕中只占 200×200 个像素，需要始终用 4096×4096 采样吗？通常没有必要。

Mip 是为同一张图提供不同的采样精度，除了减少显存需求，还可以减轻远处采样混叠。若每层宽高减半，全部 Mip 链的像素数趋近最高一层的 4/3；**但 Streaming 不要求全部层级每时每刻同时驻留**。

要特别注意另一个细节：引擎计算合适分辨率时，不仅看摄像机距离，还要结合屏幕投影尺寸、Mesh 的 UV 密度、Material UV Scale 和可见性。相同距离、大小的物体，UV 重复次数不同，需要的纹理精度也可能不同。

因此，“贴图模糊＝相机太远”与“贴图模糊＝资源损坏”都只是未经验证的猜测。

## 三、假如我们从零设计一个 Texture Streamer

你现在有一个显存预算，但 50 张纹理都希望加载更清晰的层级。如何处理冲突？

**第一步，知道谁正在被看见。** Streamer 需要摄像机和组件的可见性、尺寸、关联纹理等数据。

**第二步，计算 Wanted Mip。** 根据当前场景估算每张纹理理想的清晰程度。Wanted 是需求，不意味着 I/O 和 GPU 资源更新已经完成。

**第三步，检查 Pool。** 如果全部 Wanted Mip 超过内存预算，决定哪些纹理的目标精度需要暂时降低。

**第四步，安排工作。** 哪些高 Mip 先加载、哪些旧 Mip 先释放、如何限制同时在途的请求，以及临时资源占用。

**第五步，持续重新计算。** 玩家移动、切换地图、Actor 消失或出现都会影响 Wanted。

![图 15-2：Texture Streamer 的预算与加载链路](../../assets/advanced/015-streamer-decision-flow.svg)

*图 15-2：教学自绘职责链。它不是全部在 GameThread 上依次执行的真实调用栈。*

~~~mermaid
flowchart TD
    A["相机 / 可见组件 / UV 信息"] --> B["估计理想 Wanted Mip"]
    B --> C{"预算是否足够？"}
    C -->|"足够"| D["安排所需 Mip 加载"]
    C -->|"不足"| E["降低部分纹理的目标精度"]
    E --> D
    D --> F["文件 I/O 和 GPU 资源更新"]
    F --> G["GPU 使用当前 Resident Mips"]
    G -. "视角变化后的更新" .-> A
~~~

这个架构必须支付额外的代价：依赖信息维护、CPU 决策、I/O 请求、资源上传、在途缓存和临时内存。

当玩家突然转向一个新区域，高 Mip 可能还没到位。因此短暂模糊不一定是 Bug；持续不清晰或者清晰度反复跳动，才需要判断究竟是预算、加载还是估计规则出了问题。

## 四、Pool Over Budget 不等于“把数值调大就好”

把以下词严格分开：

- **Texture Pool：**纹理流送的预算；在某些平台上还可能涉及其它不参加流送的纹理/图形资源。它不是所有显存字节的无条件精确求和。
- **Required / Wanted：**当前希望达到的精度。
- **Resident：**已经在相应 GPU 资源中驻留的分辨率层。
- **Inflight Requests：**尚未完成的流送工作。

可能出现的不同场景：

1. Wanted 高，Pool 不够，所以只能给较低分辨率；
2. Wanted 高，Pool 足够，但 I/O 尚未完成；
3. Pool 足够、请求完成，然而源贴图本身分辨率低；
4. Material UV Scale 的 Streaming 数据不准确，导致 Wanted 被错误估计；
5. 其它高优先级资产同时加载，资源更新出现竞争。

所以工程排错不是“把 r.Streaming.PoolSize 加到 5000”，而是先看**系统要多少、实际上给了多少、两者为什么有差距**。

## 五、UE5.8 动手实验：亲眼观察 Mip 的取舍

请在独立空白 UE5.8 测试工程完成，先不要动生产项目：

1. 导入一张自己制作的精细纹理，确保生成不同 Mip。用它做一个 M_StreamLab 不透明材质并应用到 Plane/Cube。
2. 在固定画质、固定视口分辨率下从远处接近 Plane，观察材质的细节；记录贴图原始尺寸、Maximum Texture Size、Mip Gen Settings。
3. 控制台开启 Streaming 统计：

~~~text
stat streaming
~~~

4. 记录 Pool、Wanted、加载请求以及当前画面。若纹理始终模糊，查看 Texture Group 与 UV Scale，而不是先改 PoolSize。
5. 在编辑器视图中使用 Required Texture Resolution 或 Material Texture Scales 的可视化工具；必要时选择 Build → Build Texture Streaming，重测需求数据。
6. 在独立测试工程做一个单变量对照：

~~~text
r.Streaming.PoolSize 500
r.Streaming.PoolSize 1000
~~~

以上两组示例值单位为 MB，只用于测试，不是对任何 Android 设备的默认推荐；最终仍需看真机资源预算与项目配置。对照完成应恢复原值。

**一个能推翻猜测的结果：**如果提高 PoolSize 后画面仍不清晰，同时 GPU 没有在等待纹理更新，就该检查资源自身的最高 Mip、材料 UV 和 Streaming 构建数据。继续扩大 Pool 很难解释这些证据。

[打开离线 Mip / Pool 可操作实验](../../demos/advanced/015-texture-streaming-budget-lab.html)。调整三张纹理的 Wanted、Pool 预算和 Streaming 开关，观察 Resident 的取舍。演示假设 RGBA8、简化按优先级分配；**不是 UE 实际算法，也不是 ASTC 显存统计**。

## 六、少量关键源码阅读

| 对象 | 入口 | 读什么 |
| --- | --- | --- |
| UTexture2D | Engine/Classes/Engine/Texture2D.h | 资产中的 Mip 与当前平台数据有什么联系？ |
| UTexture2D::GetNumResidentMips | UE5.8 UTexture2D API | 总 Mip 数和驻留 Mip 数为什么不同？ |
| IRenderAssetStreamingManager | Engine/Public/ContentStreaming.h | 为什么需要纹理与 Mesh 流送管理接口？ |
| IStreamingManager | Engine/Public/ContentStreaming.h | 纹理状态的注册与调度职责放在哪一层？ |

先用 Rider 查看声明，再追真实实现。当前只需理解 **资产的类与平台派生数据、Streamer 的决策、GPU 的驻留状态**是三个不同层次。不要根据本节概念图推断 UE5.8 全部工作固定在某一条线程上运行。

## 七、真实 Android Vulkan 工程型排错

假设同一个 Android ASTC 包在一台设备贴图很清楚，在另一台设备进入地图时长时间糊。不要立刻归咎于 ASTC 编码。ASTC 是纹理压缩格式，而 Streaming 负责哪些 Mip 驻留。

应记录目标机型/GPU、渲染分辨率、纹理质量级别、贴图组与实际目标格式；查看 stat streaming 中的需求、Pool 与加载情况；核对 Material UV 和 Texture Streaming Build 数据；再对照是否有其它 Level、特效或纹理加载与其争抢显存和 I/O。

如果先降低测试场景总体纹理需求，问题改善，说明预算或流送优先级值得调查；如果无改善，应该换假设，不应仅凭“手机渲染慢”反复调 GPU Shader 复杂度。

## 八、复盘

1. Hard Reference 已经加载 UTexture2D 对象，是否意味着最大 Mip 都在 GPU？
2. UV Scale 为什么能让同距离物体需要不同分辨率？
3. Wanted、Resident、Pool 分别测的是什么？
4. 为什么视觉模糊不一定意味着内存不够？
5. Build Texture Streaming 数据可能影响哪个环节？
6. 为什么 Android ASTC 与 Mip Streaming 是两个不同问题？
7. 和第 14 课 GPU Readback 相比，本课的主要数据移动是哪个方向？

<details><summary>提示</summary>

将“对象加载”“理想 Mip”“预算允许的 Mip”“GPU 已完成的驻留”分别看作独立状态，逐层求证。

</details>

## 今日直接相关的 Epic 官方资料和视频

- [Texture Streaming Overview（UE5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/texture-streaming-overview-for-unreal-engine?application_version=5.8)
- [Texture Streaming Configuration（UE5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/texture-streaming-configuration-in-unreal-engine?application_version=5.8)
- [Texture Streaming Metrics（UE5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/texture-streaming-metrics-in-unreal-engine?application_version=5.8)
- [Building Texture Streaming Data（UE5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/building-texture-streaming-data-in-unreal-engine?application_version=5.8)
- [IRenderAssetStreamingManager（UE5.8 C++ API）](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/IRenderAssetStreamingManager?application_version=5.8)

**Epic 官方视频（主题最接近）：** [Virtualize Everything: Polygons, Shadows, and Textures, Oh My! | Unreal Fest Gold Coast 2024](https://dev.epicgames.com/community/learning/talks-and-demos/R4mw/unreal-engine-virtualize-everything-polygons-shadows-and-textures-oh-my-unreal-fest-gold-coast-2024)。该演讲由 Epic 收录，涉及虚拟纹理和显存预算诊断，页面标注 UE5.4/5.5。**它不是传统 Mip Streamer 的 UE5.8 源码逐函数视频**，因此本课以对应 5.8 官方文档为准。

**下一课：** 从按整层 Mip 加载变成按局部 Tile 加载，需要哪些 GPU Page Table、Feedback 和 Physical Pool？

[下一课 · 第 16 课](016-streaming-virtual-texturing-tile-pool.md)
