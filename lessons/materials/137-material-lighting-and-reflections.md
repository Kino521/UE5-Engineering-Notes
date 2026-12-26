# 第137课 · M03：把金属立方体搬到阴影里，颜色去哪儿了？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M02：金属度与粗糙度](136-pbr-metallic-roughness.md)

UE5.8 · 2026-12-23 · 85 分钟主动学习（编译与打包等待另计）

## 展厅停电了，黄铜还是黄铜吗？（10分钟）

昨天我们做了黄塑料和黄铜。今天展厅有了灯光开关。玩家按下开关，黄铜变黑，旁边的黄色塑料也暗了，美术却坚持 Base Color 没改。假设你负责引擎，难道应该让每个材质监听灯光事件，重新计算自己的颜色参数？

先预测三个问题：关掉主灯但保留天空光，黄铜一定全黑吗？同一块黄铜在不同相机角度下会不会变色？如果 Base Color 调试视图还是黄色，能不能据此证明最终画面一定正确？

**本课唯一核心：材质描述表面的光学响应，光照系统提供入射能量，视图与后处理决定怎样呈现。三者不是同一个状态。** 这是第135课组件绑定、第136课反射模型的下一层，也是第134课讲过的“对象状态不等于屏幕状态”的具体例子。

![图1：属性、光照、视图三条独立输入汇合；自绘示意](137-lighting-boundaries.svg)

图1 左侧的金属属性并未修改，右侧两种照明条件却得到不同结果。颜色块仅用于说明，不是实测 PBR 图片。

## 为什么引擎不让材质直接决定最终像素？（15分钟）

如果每个材质都把一个灯的方向、颜色、阴影写进图里，那么增加第二个灯就要修改所有材质。更麻烦的是同一个材质在一千个不同位置需要各自不同的阴影、环境和视线。将照明与材质分离，材质可复用，渲染器可按空间组织灯、阴影和反射查询。代价是需要跨阶段传递表面数据，前向与延迟路径还会有不同的带宽、算力和平台限制。

对传统不透明 Default Lit 教学模型，出射辐亮度可写成：

$$ L_o(v)=L_e(v)+\int_{\Omega} f_r(l,v) L_i(l)\max(0,n\cdot l)d\omega $$

其中 Le 是自发光，Li 是入射光（含直接光及环境/间接光），fr 是 BRDF；遮挡可体现在有效入射光或相应可见性项中。上一课算出的 F0 是 BRDF 的一个输入，不是最终像素。这里是反射方程的概念模型，不是 UE5.8 shader 的逐行表达，不把光源和所有间接光都当成同一实现。

为了手算，固定同一观察方向，设某块金属的有效响应为 (0.8,0.5,0.1)，假设白色直接光贡献系数 1，白色环境贡献系数 0.25，不考虑自发光。乘加只是线性示意，不是完整 BRDF 积分：

| 条件 | 直接 | 环境 | 示意线性结果 |
| --- | ---: | ---: | --- |
| A 明亮 | 1 | 0.25 | (1.0,0.625,0.125) |
| B 主灯关闭 | 0 | 0.25 | (0.2,0.125,0.025) |
| C 所有入射贡献为零 | 0 | 0 | (0,0,0) |

真实反射方向、遮挡、粗糙度与光源大小会改变有效系数。不要将这些数字拿去与 UE 截图逐像素比较。想象蓝色环境光，金属也不一定呈现原来的黄色。金属不等于自发光，粗糙也不等于不反光。

### 影子、反射与间接光不是一个开关

遮挡主光只会去掉相应方向的直接贡献，环境镜面光和间接漫反射仍可能存在。Sky Light 可以从天空或指定 Cubemap 提供环境照明；Reflection Capture 是局部环境近似；SSR 受屏幕可见信息限制；Lumen 使用不同的动态 GI/反射路径，并非任意平台都支持。它们会有组合、替代及回退规则，不应无条件全部相加。在使用 Lumen GI 的配置中，传统 Reflection Capture 可能不贡献间接镜面光，见官方反射文档。

## 先做一组真正控制变量的关灯实验（20分钟）

继续独立 MaterialLab 工程。用第136课的 M_PBRLab，固定 Tint=(0.8,0.5,0.1)（线性教学颜色）、Metal=1、Rough=0.25、Emissive=0；旁边放一个同色 Metal=0 的对照球。两个 Cube 可用于看阴影，球更适合看连续高光。仅在教学项目调整渲染设置，不改商业项目。若启用 Substrate，另选传统材质教学配置，本文不解释 Substrate 内部公式。

1. 选择空白测试关卡，放两个样品、一个 Movable Directional Light 和一个 Movable Sky Light。记录主灯非零初始 Intensity（以实际单位为准），天空光使用一张明确非黑的指定 HDR Cubemap，记录其初始强度，关闭 Real Time Capture。先确认确实能看见环境反射。
2. 桌面教学基线选择传统渲染路径，关闭动态 GI 和动态反射方法（不使用 Lumen、SSR 或额外 Reflection Capture 干扰本轮），确保没有旧烘焙光照、其他灯、发光几何或环境贡献。若无法建立此基线，记录实际方法并把“全黑”结论降级为待验证。
3. 放置 Unbound Post Process Volume，Exposure 使用 Manual，固定 Exposure Compensation、相机和 Apply Physical Camera Exposure 状态，避免自动曝光掩盖差异。关闭其他可能改变亮度的非必要效果，记录实际配置。保存基线截图。
4. Level Blueprint 选中主灯 Actor，创建引用，取 Light Component，按键 1 调 Set Intensity(0)，按键 2 恢复原强度；Sky Light Actor 取 Sky Light Component，按键 3 调 Set Intensity(0)，按键 4 恢复原强度。PIE 中使用未占用的键，确保视口获得输入焦点。只变光源，不 Set Material，不改 MID 参数。每次等待画面稳定。
5. 可选：恢复两盏灯，将遮挡板移入主灯与样品之间；固定相机、样品和环境，观察几何阴影并与“关整盏灯”比较（移动遮挡板可能同时改变间接光或反射，不能假定严格相同）。
6. 在支持的桌面延迟路径中，使用视口 Buffer Visualization 的 Base Color、Metallic、Roughness 检查同一像素所在表面。若当前路径不提供对应视图，记录不可用，不将 Lit 或 Unlit 视图当成等价数据。不要把调试视图显示 RGB 当成原始线性数值。

| 轮次 | 主灯 | Sky Light | 预期证据 |
| --- | --- | --- | --- |
| A | 初始 | 初始 | 两样品可见，高光和反射可辨 |
| B | 0 | 初始 | 主灯贡献消失，环境仍可能让金属可见 |
| C | 0 | 0 | 无其他有效光、无自发光时趋黑；非黑须查残余贡献 |
| D | 初始 | 初始 | 恢复到 A 附近；稳定后比较 |
| E | 0 | 0 | 单独的 Unlit 对照（将同一颜色接 Emissive）仍可显示；不是把 Lit 样品的材质改掉 |

记录每轮 Lit 图与可用属性视图、光源强度、渲染路径和曝光。A/B/C/D 中材质属性应保持一致；若发生变化，控制变量不成立，先确认组件绑定及调试视图。若 B 全黑，不能据此否定环境光原理，应先检查 Cubemap 是否有效、反射方向是否采样到亮区、实际支持的间接镜面路径与曝光。若 D 不恢复，检查历史缓冲、光源更新和时间累积。

## 站在设计者角度追踪两条数据路线（25分钟）

~~~mermaid
flowchart TD
    A["材质图：Base Color / Metallic / Roughness / Normal"] --> B["像素阶段求值"]
    C["Light Component：光色和强度"] --> D["渲染场景的灯光与阴影数据"]
    E["Sky Light / 反射来源"] --> F["环境与间接光数据"]
    B --> G{"实际渲染路径"}
    G -->|传统桌面延迟| H["Base Pass 与 GBuffer"]
    G -->|前向路径| I["相应着色阶段"]
    H --> J["光照与反射计算"]
    D --> J
    F --> J
    D --> I
    F --> I
    J --> K["HDR 场景颜色"]
    I --> K
    K --> L["曝光、色调映射、输出转换"]
    L --> M["屏幕像素"]
~~~

图2：职责级流程，不是固定的逐函数栈；间接光可在多个 Pass 实现，移动延迟也不等于桌面延迟。

假设屏幕有一百万个可见像素，十盏灯。如果让所有材质图每次都遍历所有灯，工作量与灯和覆盖率有关。传统延迟思路是先记录表面信息，再根据灯影响范围处理照明，避免把所有灯硬编码进材质图；它需要 GBuffer 内存/读写，透明材质等路径又有额外约束。前向可在对应着色阶段结合灯光列表，避免部分中间数据，但也不是对所有场景都更便宜。移动 GPU 的 tile 存储、带宽和光源约束要按后端测量，不能仅按“几次 Pass”推算帧耗时。

### 在本地 IDE / GPU 捕获中寻找证据

| 文件（相对 Engine/） | 搜索入口 | 想验证的边界 |
| --- | --- | --- |
| Source/Runtime/Engine/Classes/Components/LightComponent.h；Private/Components/LightComponent.cpp（相对 Engine/Source/Runtime/Engine/） | ULightComponent::SetIntensity、SetLightColor | Game Thread 改光源，而非改 UMaterial |
| Source/Runtime/Engine/Classes/Components/SkyLightComponent.h；Private/Components/SkyLightComponent.cpp（同上） | USkyLightComponent::SetIntensity、SetCubemap、RecaptureSky | 环境来源、更新时机；不在每帧重捕获 |
| Source/Runtime/Renderer/Private/LightRendering.cpp；DeferredShadingRenderer.cpp | RenderLights、RenderLight | 延迟灯光的 CPU/RDG 编排；用本地调用者确认具体签名 |
| Shaders/Private/BasePassPixelShader.usf；DeferredShadingCommon.ush | GBuffer、BaseColor、ShadingModelID | 属性产生及编码，不是最终颜色 |
| Shaders/Private/DeferredLightPixelShaders.usf；DeferredLightingCommon.ush；ShadingModels.ush | GetDynamicLighting、DefaultLitBxDF | 追踪光色、阴影可见性与 BRDF；具体宏与调用分支以本地源码为准 |
| Source/Runtime/Renderer/Private/ReflectionEnvironment.cpp；Shaders/Private/ReflectionEnvironmentPixelShader.usf | ReflectionEnvironment、SkyLight | 检查当前配置的环境路径，Lumen 分支另查 |
| Source/Runtime/Engine/Public/SceneManagement.h；Shaders/Private/PostProcessTonemap.usf | FSceneViewStateInterface::GetPreExposure、GetLastEyeAdaptationExposure、Tonemap | 视图曝光历史与显示映射，GPU 中间量可能已预曝光 |

5.8 公开 API 已核对两个 Light Component 的头文件与 SetIntensity 签名、SkyLight 的 SetCubemap/RecaptureSky 和 FSceneViewStateInterface 的曝光查询。实现文件与 shader 是本地源码导航线索，不宣称本次读取过授权私有源码。先用 IDE 全局搜索、在 Game Thread 断点观察改变的 Light Component 身份，再查看渲染线程的场景更新入口；GPU shader 使用支持的捕获/调试功能验证，不把 CPU 断点当成逐像素调用证据。

FSceneViewStateInterface 的曝光接口提醒我们，场景颜色缓冲的数值不必等于最后显示的颜色。用 Pixel Inspector 或 GPU 捕获时先确认缓冲类型、PreExposure、色调映射和颜色空间。即使 Unlit 的 Emissive 不依赖普通光照，仍可能经过曝光、后处理和输出转换。需要恒定 UI 色值时，应检查 UI 材质域、Slate/UMG、渲染目标与色彩空间；M11 会具体讲。

<details>
<summary>最小 C++ 光照探针（可替代上面的按键 Blueprint）</summary>

在测试 Actor 的 .cpp 加入以下函数，BeginPlay 保存正的基准强度；将函数接到自己的测试按键事件。两盏灯均应为 Movable，传入的是已注册且有效的组件，Game Thread 调用。不必每帧执行。

~~~cpp
#include "CoreMinimal.h"
#include "Components/LightComponent.h"
#include "Components/SkyLightComponent.h"

static void SetLighting137(ULightComponent* Key,
                           USkyLightComponent* Sky,
                           float KeyIntensity,
                           float SkyIntensity)
{
    check(IsInGameThread());
    if (!IsValid(Key) || !IsValid(Sky)) return;
    if (Key->Mobility != EComponentMobility::Movable ||
        Sky->Mobility != EComponentMobility::Movable) return;

    Key->SetIntensity(FMath::Max(0.f, KeyIntensity));
    Sky->SetIntensity(FMath::Max(0.f, SkyIntensity));
    UE_LOG(LogTemp, Display,
        TEXT("M03 key=%s requested=%g sky=%s requested=%g"),
        *Key->GetName(), KeyIntensity, *Sky->GetName(), SkyIntensity);
}
~~~

调用 A、B、C、D 四组强度时使用真实保存的 KeyBaseline 和 SkyBaseline，不能将两个不同物理单位的数值直接比较。日志仅记录请求值，不证明渲染线程/GPU 已应用，也不证明间接光已收敛。以实际画面及属性视图作为独立证据；未编译。

</details>

## 手机展厅突然变黑，怎么排查？（10分钟）

先从第132、134课的资源链获得资产存在和首次加载的证据，但不要把一切黑色都归因于 Pak。确认 StaticMeshComponent 当前绑定、材质实例和参数，然后检查实际目标 shader、材质质量级别和设备渲染路径，再检查有效灯光/阴影/环境 Cubemap，最后核对曝光和输出转换。

| 现象 | 可验证的下一步 |
| --- | --- |
| Base Color 本身异常 | 查组件绑定、材质实例、贴图 sRGB、Cook 依赖及 shader |
| Base Color 正常但金属黑 | 查当前反射方法、Cubemap、有效光与法线，先用已知亮环境测试 |
| 关灯后画面几乎不变 | 锁曝光；排查烘焙光、其他灯和间接光历史；确认正确组件 |
| 反射随相机移动消失 | 查 SSR 屏幕边界或实际动态反射方法 |
| Android/iOS 才异常 | 记录设备、Vulkan/Metal、Mobile Forward/Deferred、Mobile HDR、质量级别及支持的光照/反射方案；用同一资产对照 |
| 开关灯有卡顿 | 分开记录 Game Thread、Render Thread 与可用 GPU 时间，检查捕获、阴影、首次 PSO 与资产加载 |

用 Development 包做固定相机、固定分辨率、固定灯光组对照；用 Unreal Insights 记录测试事件与可用 CPU/GPU 轨迹，分离首次加载与稳定帧、设备温度和帧率。不要为修复金属发黑直接开启每帧 RecaptureSky，官方文档提醒重捕获有明显成本。移动端不默认支持桌面 Lumen 或相同 GBuffer；平台能力以本地分支和目标设备为准。本课不提供虚构性能数字。

## 今天交卷（5分钟）

1. 为什么 Default Lit 的 Base Color 不是最终显示颜色？用 B/C 两轮证据解释。
2. 金属处于阴影是否一定全黑？哪些光照仍可能存在？
3. Unlit 为什么不是最终颜色不受任何处理的保证？
4. 修改 Light Component 与修改 Material Instance 分别影响什么？
5. 如果手机上金属很黑而参数正确，列出至少三个可独立验证的假设。

验收：A/B/C/D 的截图与强度日志、一张可用属性视图（不支持则注明）、一个本地 IDE 断点或 GPU 捕获记录、移动端待测项。第138课 M04：一根材质连线怎样变成 Shader 中的计算？从这里继续深入材质表达式与编译。

<details>
<summary>官方文档、API、视频与核实边界（2026-12-23）</summary>

- [UE5.8 Shading Models](https://dev.epicgames.com/documentation/unreal-engine/shading-models-in-unreal-engine?application_version=5.8)：Default Lit 与 Unlit。
- [UE5.8 Reflections Environment](https://dev.epicgames.com/documentation/unreal-engine/reflections-environment-in-unreal-engine?application_version=5.8)：Lumen、SSR、Reflection Capture 与平台选择。
- [UE5.8 Sky Lights](https://dev.epicgames.com/documentation/unreal-engine/sky-lights-in-unreal-engine)：环境捕获、Mobility、指定 Cubemap 与重捕获成本；检索页面标注 5.8。
- [UE5.8 Auto Exposure](https://dev.epicgames.com/documentation/unreal-engine/auto-exposure-in-unreal-engine?application_version=5.8)：Manual 曝光与场景亮度。
- [UE5.8 ULightComponent](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULightComponent?application_version=5.8)；[USkyLightComponent](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/USkyLightComponent?application_version=5.8)；[FSceneViewStateInterface](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FSceneViewStateInterface?application_version=5.8)：类文档已核对，单独 SetIntensity 页面不可访问。
- [Lighting with Unreal Engine Masterclass](https://www.youtube.com/watch?v=ihg4uirMcec) · Unreal Engine 官方频道，2017-10-09；推荐 04:24 前向/延迟，33:31 基于图像的光照，44:40 反射。已核实视频标题、频道及章节简介，未完整播放。属于 UE4 时代的架构概念课，不是 5.8 shader 源码教学；未找到高度相关的 5.8 官方源码专项视频。
- 5.8 View Modes 固定版页面本次不可访问，调试视图名称和可用性以本地编辑器为准。

图为原创职责示意；未读取完整授权引擎源码，未运行 UE、Blueprint、C++、Android、iOS 或 Insights，所有实验均待验收；用户实际掌握未确认。

</details>

[课程目录](../README.md) · [下一课 · 第 138 课](138-material-graph-to-shader.md)
