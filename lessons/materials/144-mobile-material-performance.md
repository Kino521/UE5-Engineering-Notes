# 第144课 · M10：电脑上流畅，手机进入展厅却掉帧，先查哪一层？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M09](143-material-instancing-draw-calls.md) · [第142课静态开关](142-static-switch.md) · [第141课渲染侧更新](141-material-parameter-render-thread.md)

UE5.8 · 2026-12-29 · 85 分钟主动学习，编译、部署与设备冷却另计。

## 展厅终于装进了手机（10 分钟）

昨天的展墙已用 ISM 组织成较少的兼容绘制组。今天给每个展品加上玻璃保护罩、透明铭牌和高光细节，PC 上看起来很漂亮，Android 手机却出现两种不同的现象：首次走入展厅卡一下；站在里面，即使不动也持续掉帧。这里是虚构的教学需求，不是实测事故。

请先预测：如果 Draw Call 不变，把透明玻璃全部隐藏会怎样？如果把分辨率宽高都减半，像素数会变成多少？如果第二次进入很顺畅，能否直接宣布是 PSO 问题？

**本课核心：先定位每帧工作量与一次性准备工作的完成边界，再优化真正限制帧时间的那一层。** 同一个材质在不同硬件、渲染路径、可见覆盖面积下，实际成本不同。

## 为什么少量透明面也可能很贵（15 分钟）

想象 GPU 在一张 1920×1080 的画布上绘制全屏物体。单层覆盖有 2,073,600 个目标像素；假设四层透明面完全重叠、全部通过深度测试、每像素每层执行一次片元着色，就有 8,294,400 个片元着色机会。宽高各减半，像素数为 518,400，四层则为 2,073,600。这里忽略 MSAA、quad/helper invocation、VRS、剔除与其他 Pass。它不是 GPU 实际调用次数。

![图1：覆盖面积、重叠与帧时间归因，中文自绘非真实截图](144-mobile-pixel-cost.svg)

图1 左侧的四层需要按相应混合规则组合；右侧只保留一层。即使 Draw Call 数量非常低，四层覆盖依然可能消耗大量片元处理。Opaque 常可受深度剔除帮助；Masked 要计算遮罩且可能改变 early depth 行为；Translucent 通常不写普通深度，重叠区域往往要重复着色与混合。具体规则随 Pass、材质和硬件而异，不能承诺不透明永远只执行一次。

在 60 FPS 的目标下，每帧预算约 16.67 ms；30 FPS 为 33.33 ms。CPU 与 GPU 并行时，不要把 Game、Draw、GPU 的 stat unit 数值简单相加。假设 CPU 主线程 6 ms、渲染线程 9 ms、GPU 22 ms，GPU 可能是瓶颈；把渲染线程优化到 4 ms，GPU 仍可能决定吞吐。等待、同步、帧率限制、显示节奏会影响观察值。

成本模型仅用于方向判断：

~~~text
片元工作量代理 = 渲染宽 × 渲染高 × 覆盖比例 × 平均着色层数
像素成本代理 = 片元工作量代理 × 单片元相对成本
~~~

算术、纹理采样、缓存命中、寄存器压力、访存延迟与混合带宽不是一个单位，不能用指令数乘常量推断毫秒数。Shader Complexity 和 Platform Stats 是定位线索，不是 GPU 计时器。纹理读取的实际外部内存流量取决于压缩、mip、缓存与 GPU 架构。

## 如果你来设计移动渲染器（20 分钟）

Forward：绘制几何时结合材质与灯光求出颜色；有预计算光照时可能很合适。Deferred：把表面属性写入 GBuffer，再在光照阶段使用它们；多个光源可复用表面数据，但引入中间附件与读写。Tile-based GPU 可在支持的路径下将部分附件保留在片上 tile memory，减少外部流量；多 Pass、附件加载/存储、后端和设备会改变收益。并非所有中间数据都必然在片上。

重要版本差异：Epic UE5.8 Release Notes 明确说明移动端默认改为 multi-pass deferred，Forward 可显式选择，同时扩展 GBuffer/depth 使用及部分屏幕空间效果，并在特定材质与全局 Pass 使用 FP16。5.8 的 Rendering and Shading Modes 专页仍写 Forward 默认，两份官方资料存在文字冲突。以版本发布说明理解新默认，实际工程以配置和设备日志为准，尤其不要推断迁移项目自动切换。r.Mobile.ShadingPath=0 表示 Forward，1 表示 Deferred。独立配置并重新 Cook，不能把路径切换当成普通运行时 MID 参数。FP16 不是任意精度问题的万能方案，先查视觉误差与实际指令。

~~~mermaid
flowchart TD
    A["材质图与静态参数"] --> B["目标平台和质量级别 Shader Map"]
    B --> C["Mesh Pass 选择 Shader"]
    C --> D{"移动渲染路径"}
    D -->|Forward| E["几何与光照在对应着色阶段结合"]
    D -->|Deferred| F["写入表面属性 GBuffer"]
    F --> G["光照阶段读取所需属性"]
    E --> H["其他适用 Pass / 混合 / 后处理"]
    G --> H
    H --> I["RHI / GPU 执行"]
    P["PSO 准备：程序与固定管线状态"] --> C
~~~

图2：职责关系，非逐帧固定调用栈；透明与特殊 Pass 并非都采用 Deferred 光照，PSO 准备可提前进行。

源码导航（路径相对 Engine/Source/Runtime/，公开 API 已核实的入口标记为 API；私有实现本地逐行验证）：

| 文件 | 读什么 |
| --- | --- |
| Engine/Private/Materials/Material.cpp | UMaterial::GetMaterialResource（API）：ShaderPlatform、QualityLevel 如何决定资源 |
| Engine/Private/Materials/MaterialInstance.cpp | UMaterialInstance::GetMaterialResource（API）：实例与静态变体资源 |
| Engine/Public/MaterialShared.h；Engine/Private/Materials/MaterialShared.cpp | FMaterial::GetShader（API）：VertexFactoryType、PermutationId 如何选择 Shader |
| Renderer/Private/MobileShadingRenderer.cpp | 搜索 FMobileSceneRenderer::Render，观察移动 Pass 组织、目标附件；本地分支核实 |
| Renderer/Private/MobileBasePassRendering.cpp | 搜索 Mobile Base Pass Processor 与 Shader 选择；本地分支核实 |
| RHI/Public/RHIResources.h | FGraphicsPipelineStateInitializer（API）：Shader、Blend、Rasterizer、Depth、RT formats、samples |
| RHI/Public/DynamicRHI.h | FDynamicRHI::RHICreateGraphicsPipelineState（API）：创建管线可能昂贵，不在业务代码直接调用 |
| Engine/Private/Components/PrimitiveComponent.cpp | UPrimitiveComponent::SetupPrecachePSOParams（API），搜索 PrecachePSOs，观察组件属性如何影响候选管线 |
| RenderCore/Public/ShaderPipelineCache.h | FShaderPipelineCache（API）：记录、加载和预编译缓存 |

另看 Engine/Shaders/Private/MobileBasePassPixelShader.usf（私有源码导航，实际存在及入口以本地版本为准）。建议在带符号编辑器先从 GetMaterialResource 的参数观察平台/质量，再观察 Mobile Base Pass 的 Shader 选择，最后找 PSO 创建路径；不要在手机的每个片元设置 CPU 断点。断点未命中可能因为缓存、优化、另一路径或符号缺失，不证明不存在该工作。

## 第一次卡一下，与持续卡，是两种问题（10 分钟）

第142课讲了 Shader Map 和 DDC；第143课讲了绘制绑定与 PSO。Cook 完成不代表驱动已为所有实际管线组合做好准备。Shader 字节码、PSO 初始化描述、驱动内部管线缓存是不同对象。第一次使用某个组合可能触发管线准备；也可能是 Pak/IoStore 读取、解压、UObject PostLoad、纹理上传、GC 或代理初始化。第二次变快只说明某些状态被复用，不能直接锁定 PSO。

Epic 5.8 PSO Precaching 说明：组件可收集材质、Vertex Factory、组件与 Pass 属性推导可能的 PSO 并异步准备，是否启用受 RHI 支持约束；也可研究 bundled cache 的记录和预编译机制。FShaderPipelineCache::NumPrecompilesRemaining 只反映其相关预编译工作，不可代替所有资源就绪检查。预编译占用 CPU、内存及加载时间，不能无条件等待所有可能组合。

从第134课联系回来：Mount 成功、UObject 已加载、Shader 资源存在、PSO 准备、GPU 执行与最终画面，是不同的完成边界。下节 UI 材质仍要区分画面覆盖成本，但 Slate 的组织不等于网格 Base Pass。

## 动手让假设接受检验（25 分钟）

独立测试工程：建一个相机固定的空关卡。创建 BP_Overdraw144，添加 4 个平行 Plane 静态网格组件，沿视线错开，面朝相机，保持几何投影近似相同，禁用碰撞、阴影，初始全部隐藏。关闭动态分辨率或确认实际内部渲染尺寸，固定曝光、渲染路径、设备档位、AA、分辨率、背景、相机和帧率限制；不要在比较组同时改变多个变量。

材质 M_Overlay144 使用 Surface / Translucent / Unlit：Vector Parameter Tint 的 RGB 接 Emissive Color，Scalar Parameter Alpha=0.25 接 Opacity。创建一个 MIC 并赋给所有 Plane。测试前确认透明面实际可见、排序合理。覆盖区用相机截图检查，不依靠世界空间尺寸估计。全屏与约四分之一屏覆盖另用两套固定布局，面朝向与层间关系保持一致。

**Blueprint 可执行验证：** 在 BP_Overdraw144 的 BeginPlay 后把四个组件放入数组 Panels。自定义事件 SetLayerCount(int N)，ForEachLoop 遍历 Panels，调用各自 Set Visibility，New Visibility = Array Index < Clamp(N,0,4)，Propagate to Children=false。独立 Development 测试关卡的 Level Blueprint 将数字键 1、2、3、4 分别连到该 Actor 的 SetLayerCount(1..4)。手机上改用四个简单按钮调用同一事件，采样时隐藏测试按钮或保持其绘制一致。BeginPlay 只做一次初始化，不每帧创建 MID。分别选 1、4、再 1 层，确认可见覆盖，等待状态稳定后采样。

<details><summary>等价最小 C++ 与诊断记录</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"

// 只在独立测试 Actor 事件中调用；Panels 含四个已配置的平行 Plane。
static void SetLayerCount144(
    const TArray<UStaticMeshComponent*>& Panels, int32 Count)
{
    check(IsInGameThread());
    const int32 Visible = FMath::Clamp(Count, 0, Panels.Num());
    for (int32 I = 0; I < Panels.Num(); ++I)
    {
        if (IsValid(Panels[I]))
        {
            Panels[I]->SetVisibility(I < Visible, false);
        }
    }
    UE_LOG(LogTemp, Display, TEXT("M144 requested layers=%d"), Visible);
}
~~~

将函数放入自己的 Actor .cpp，在事件中传入现有组件。打印的是请求的可见层数，实际 GPU 片元数要通过捕获确认。独立记录首次切换的资源准备与稳定时间，不把一次日志当成耗时测量。

</details>

额外制作 M_Overlay144_Tex（同样的域、Blend、Unlit 与 Alpha）：将 2–4 个不同纹理样本通过不同 UV 读取并混合到 Emissive，确保结果真实依赖所有样本且颜色范围可控。用固定纹理、mip 驻留与采样设置对比基础材质。另建 Opaque 对照（不接 Opacity），它改变了混合与深度机制，不能称为纯 ALU 实验。Quality Switch 只在独立编译配置下测试，确认目标 Shader 真实裁掉高档分支。

| 组 | 唯一主要变量 | 预期（非实测） | 如何推翻或限定 |
| --- | --- | --- | --- |
| A/B | 1 层 vs 4 层，相同材质/覆盖 | 重叠越多 GPU 成本可能越高 | GPU 不变时检查深度、可见性、CPU 限制和计时粒度 |
| B/C | 4 层，覆盖面积约 100% vs 25% | 像素代理减少约 75% | 捕获实际内部尺寸、覆盖，检查瓶颈是否在其他 Pass |
| B/D | 相同 4 层，基础 vs 多采样材质 | 纹理/算术相关成本可能增加 | Platform Stats 未显示有效采样差异，则实验无效 |
| B/E | 同几何、Opaque vs Translucent | 混合与深度路径差异 | 画面含义不同，只比较机制，不作为等画质优化 |
| F/G | 同一测试包首次进入 vs 重复进入 | 首次可能有准备工作 | 对齐加载、PSO、GC、上传 trace；没有证据不归因 |
| H/I | Forward vs Deferred 独立 Cook | 成本分布变化 | 必须核对实际路径、光源与画面，不能预设胜者 |

工具：Material Editor 的 Platform Stats 选择实际 Android Shader Format；Shader Complexity 仅作相对热区。PC Mobile Preview 用来提前查兼容性，不代表设备 GPU 性能。在 Development 包用 stat unit、stat RHI、stat SceneRendering；GPU 计时支持时再用 stat GPU / ProfileGPU，若不可用则记 N/A，使用对应 GPU 工具捕获。用 Unreal Insights 对齐 CPU 时间线，观察加载、GC、渲染工作与 PSO 相关事件；必要时启用文档中的 PSO precache validation 并记录配置。验证计时能力和采样开销，捕获不等同无扰动基准。

设备固定机型、SoC/GPU、Android 版本、Vulkan/GLES（若支持）、驱动、UE changelist、质量档、内部渲染分辨率、电量/充电状态、温度和帧率限制；先做画面正确性检查。每组至少 3 轮等长稳定窗口（例如120帧），记录中位数和 p95，交替 A/B/A 以发现热降频；冷启动、进程重启与同进程二次进入分开记，驱动缓存可能跨进程存在，不擅自删除用户数据。首次进入记录从触发事件到首个正确可见画面，并保留 trace 证据。

| 组/设备/路径 | 实际内部尺寸/覆盖/层数 | Game / Draw / GPU ms 中位数 | Frame p95 ms | 首次进入 ms | 温度/证据 |
| --- | --- | --- | --- | --- | --- |
| A | 待测 | 待测 | 待测 | 不适用 | 待测 |
| B | 待测 | 待测 | 待测 | 不适用 | 待测 |
| C/D/E | 待测 | 待测 | 待测 | 不适用 | 待测 |
| F/G | 待测 | 待测 | 待测 | 待测 | 待测 |
| H/I | 待测 | 待测 | 待测 | 待测 | 待测 |

## 复盘（5 分钟）

1. 同一个材质覆盖四倍面积，Shader 指令数会变吗？GPU 耗时一定四倍吗？
2. Draw Call 不变，降低分辨率后 GPU 时间明显下降，说明什么？仍需排除什么？
3. 第二次进入展厅不再卡顿，为什么不能直接判定 PSO？
4. 5.8 发布说明与移动路径专页默认值冲突，如何证明自己的包使用哪种路径？

作业：保留 A/B/A 三组截图、实际分辨率、设备温度和 CPU/GPU 采样结果；若没有 Android 真机，先保留 PC Preview 记录并标注不能代替真机。下一课 M11 将把展厅调光旋钮做成 UMG 圆环。

<details><summary>官方资料与验证边界（2026-12-29）</summary>

- [UE5.8 Release Notes](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-5-8-release-notes?application_version=5.8) 的 Platform / Mobile Renderer 与 [Rendering and Shading Modes 5.8](https://dev.epicgames.com/documentation/unreal-engine/mobile-rendering-and-shading-modes-for-unreal-engine?application_version=5.8)：核实默认值表述冲突。
- [Performance Guidelines for Mobile Devices 5.8](https://dev.epicgames.com/documentation/unreal-engine/performance-guidelines-for-mobile-devices-in-unreal-engine?application_version=5.8)：覆盖、透明、质量档。部分具体预算来自旧设备，不能作为现代设备通用指标。
- [PSO Precaching 5.8](https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine?application_version=5.8) 与 [FShaderPipelineCache 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FShaderPipelineCache?application_version=5.8)。
- [UMaterial::GetMaterialResource 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterial/GetMaterialResource?application_version=5.8)、[UMaterialInstance::GetMaterialResource 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstance/GetMaterialResource)、[FMaterial::GetShader 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterial/GetShader)。
- [FGraphicsPipelineStateInitializer 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FGraphicsPipelineStateInitialize-?application_version=5.8)、[FDynamicRHI::RHICreateGraphicsPipelineState 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FDynamicRHI/RHICreateGraphicsPipelineState?lang=en-US)、[UPrimitiveComponent::SetupPrecachePSOParams 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimitiveComponent/SetupPrecachePSOParams)。
- [Optimizing Next-Gen Mobile Features in Unreal Engine | Unreal Fest Chicago 2026](https://www.youtube.com/watch?v=TnRvkxf6tZY)：Unreal Engine 官方频道，2026-07-21，主题涉及移动 CPU 调度、GPU 绘制、内存和 multi-pass deferred。已核实标题、频道与简介，未完整播放。
- Android Insights 5.8 独立指南本次未能打开；不据此假定具体 trace channel 或设备 GPU 计时能力。

公开文档/API 已核实，未逐行读取授权引擎源码，私有文件为本地导航。图与数字为教学模型，非真实性能测试；未编译 C++、运行 Blueprint、捕获 GPU 或进行 Android/iOS 真机验收。用户实际掌握未确认。

</details>
