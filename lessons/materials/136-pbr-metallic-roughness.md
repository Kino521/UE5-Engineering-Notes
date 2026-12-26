# 第136课 · M02：同样是黄色，为什么一个像黄铜，另一个像塑料？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M01：材质槽与组件覆盖](135-material-slots-component-override.md)

UE5.8 · 2026-12-22 · 85 分钟主动学习（编译与打包等待另计）

## 给两个展品涂上相同的黄色（10分钟）

昨天我们知道了一个网格可以有多种表面。今天，美术说左边要黄塑料，右边要黄铜。你把两个立方体的 Base Color 都设成线性 RGB (0.8, 0.5, 0.1)，却发现两者毫无区别。

如果只允许你再增加一个 float，你会用它控制亮度，还是控制颜色如何参与反射？假设灯从白色变成蓝色，把黄色直接当成最终像素颜色，还能正确表现光照吗？

我们不再把颜色定义为屏幕上的结果，而将它视作表面的属性。**本课核心：PBR 将材质属性与入射光分离；Metallic 决定反射的性质，Roughness 决定反射的方向分布，而不是再提供两个亮度旋钮。**

先预测：两块都很光滑，哪一块会有接近白色的镜面高光？把粗糙度从 0.15 改成 0.75，哪一个会彻底失去反射？

## 亲手做出四块样品（15分钟）

在 M01 的独立 MaterialLab 工程中继续，或新建 Blank 工程。不修改任何现有商业工程。先用四个相同的球体便于观察高光，再把材质赋给展厅的两个 Cube。球体有连续法线，普通 Cube 平面很容易错过镜面方向。

1. 新建 M_PBRLab：Surface、Opaque、Default Lit，使用传统材质输入（如果启用了 Substrate，另建支持传统模型的教学工程，不把下文当成 Substrate 的精确实现）。
2. Vector Parameter 命名 Tint，线性默认值 R=0.8、G=0.5、B=0.1，接 Base Color。两个 Scalar Parameter 分别命名 Metal 和 Rough，接 Metallic、Roughness，默认 0 和 0.15。Specular 保持 0.5；Emissive=0；Normal 不连接。
3. Apply 并保存。右键创建四个 Material Instance，分别赋值如下。用实例编辑器勾选对应参数覆盖。M05 再深入实例机制。
4. 实例预览球都选同一个预览场景、固定环境光与曝光，比较截图。关卡中复测时设置有可见反射内容的环境（桌面可用适配当前渲染路径的 Skylight 和反射设置），使用白色光源并锁定曝光；不同时调整灯光、背景和材质。若反射不可见先修复环境，再做实验。

| 样品 | Metal | Rough | 预测 |
| --- | ---: | ---: | --- |
| A 光滑塑料 | 0 | 0.15 | 黄漫反射，较窄的近白色高光 |
| B 光滑金属 | 1 | 0.15 | 主要表现带颜色的镜面反射 |
| C 粗糙塑料 | 0 | 0.75 | 高光更宽、更不集中 |
| D 粗糙金属 | 1 | 0.75 | 带颜色的反射变模糊，仍然是金属 |

A/B 只改变 Metal，A/C 与 B/D 只改变 Rough。这里的黄色是故意选的教学常量，不是实测黄铜光谱或精确材料标定。不同曝光、灯光及渲染路径会影响实际视觉效果。

![图1：同一底色，不同反射成分与粗糙度](136-pbr-reflection-model.svg)

图1 左列比较漫反射颜色和法线入射镜面反射颜色，右列用箭头的分布说明粗糙度。色块及箭头是自绘概念示意，不是 UE 渲染截图，也不是 BRDF 的数值积分图。真实示例请看 [Epic 5.8 PBR 文档的 Roughness 和 Metallic 图组](https://dev.epicgames.com/documentation/unreal-engine/physically-based-materials-in-unreal-engine?application_version=5.8)。

## 为什么不能把 Metallic 当成反射强度？（20分钟）

光照在介质表面，例如塑料，一部分光在界面反射，另一部分进入材料，经过吸收与散射后有些重新出射。黄色塑料的内部散射让它显黄，而普通无色介质界面的镜面反射在白光下大致无色。导体的光学响应不同：可见光进入表面后迅速衰减，经典不透明金属工作流不保留普通漫反射项，镜面反射则可以是有色的。

为了用少量参数表达这些情况，传统 metallic-roughness 工作流将颜色的用途随金属度变化。下列是常用的 UE 传统 Default Lit 教学近似（不是从 5.8 私有 shader 逐行抄出的实现）：

~~~text
C = BaseColor（线性 RGB）
m = Metallic
s = Specular

DiffuseColor = C * (1 - m)
F0 = lerp((0.08*s).xxx, C, m)
~~~

F0 是法线方向入射时的镜面反射率，默认 Specular=0.5 对应非金属 F0≈0.04。它不是屏幕亮度，也不是任意角度下固定反射比例。此处用简化的漫反射颜色因子表示分解，不声称已经处理完整能量守恒、多次散射、Fresnel 或渲染后处理。

算一次：C=(0.8,0.5,0.1)，s=0.5。

| m | DiffuseColor | F0 |
| ---: | --- | --- |
| 0 | (0.8,0.5,0.1) | (0.04,0.04,0.04) |
| 0.5 | (0.4,0.25,0.05) | (0.42,0.27,0.07) |
| 1 | (0,0,0) | (0.8,0.5,0.1) |

中间值是插值示例，纯金属和纯塑料应优先采用 1 或 0；金属上的油漆/氧化层可通过材质遮罩表达覆盖区域，过滤后的边界可以有中间值。不要为了让黄铜更亮就把 Metallic 随意调成 0.5。

再问：为什么照片里的高光不能直接画进 Base Color？因为灯光或视角一变，烘死的高光不会按物理条件移动。对于 Base Color 贴图要按其实际编码处理 sRGB 到线性空间转换；Roughness、Metallic 等数据贴图通常关闭 sRGB。不要把 UI 中的显示 RGB 与线性 RGB 数字直接混用。比如 sRGB 编码值 0.5 解码后约 0.214，而不是 0.5；如果把粗糙度数据误作颜色解码，材质可能比预期更光滑。具体纹理采样、压缩、通道和平台格式仍要核对。

### 一面镜子与一块磨砂金属

微表面模型把看似平整的表面想象为许多微小反射面。粗糙度变大，微表面法线的分布更宽，反射更分散。不能简单用 (1-Roughness) 乘颜色来模拟它，否则会把粗糙金属误写成不反光的黑色物体。

常见的 Cook-Torrance 微表面镜面项写成：

$$ f_s = \frac{D(h)G(l,v)F(v,h)}{4(n\cdot l)(n\cdot v)} $$

D 描述微表面法线分布（例如 GGX），G 处理微表面遮挡与掩蔽，F 是 Fresnel 反射因子；n、l、v、h 分别为表面法线、光向、视向和半角向量。实际求值需处理可见半球、分母边界和数值稳定性。粗糙度通常经映射后进入 D/G，F0 进入 Fresnel。例如 Schlick 近似 F = F0 + (1-F0)(1-V·H)^5，说明普通塑料在掠射角也可能有明显反射。不要把这一公式当作所有 UE5.8 平台、间接光或 Substrate 的精确源码；引擎存在多种近似与能量补偿。

## 从材质节点走到光照 Shader（25分钟）

在第135课中，组件选择了 UMaterialInterface。今天向下追踪：材质图提供输入属性，着色模型和光照代码决定如何用这些属性。编译期的节点对象不是每像素执行的 UObject 实例。

~~~mermaid
flowchart TD
    A["编辑器：Tint / Metal / Rough 参数"] --> B["材质图表达式与输入连接"]
    B --> C["材质编译与目标平台 Shader"]
    C --> D["像素阶段求值材质属性"]
    D --> E{"渲染路径"}
    E -->|传统桌面延迟| F["Base Pass 写入 GBuffer 等数据"]
    F --> G["光照阶段使用表面属性"]
    E -->|前向路径| H["在对应着色阶段结合光照"]
    G --> I["直接光、间接光与后处理"]
    H --> I
    I --> J["最终呈现"]
~~~

图2：职责级流程。实际 GBuffer 编码、Pass 划分、光照合并及移动端实现取决于配置。不是一条固定同步调用栈；第137课再追灯光条件。

### 在本地 IDE 中寻找证据

| 路径（相对 Engine/） | 搜索入口 | 观察点 |
| --- | --- | --- |
| Source/Runtime/Engine/Public/Materials/MaterialExpressionScalarParameter.h | UMaterialExpressionScalarParameter::Build | float 参数如何成为材质 IR 表达式 |
| Source/Runtime/Engine/Private/Materials/MaterialExpressionsToMIR.cpp | 同上 | 5.8 API 明确标注此实现路径；检查本地启用的编译路径，不能认为所有平台必经 Build |
| Source/Runtime/Engine/Public/MaterialExpressionIO.h | FExpressionInput | 输入如何连接表达式，而非保存最终像素 |
| Source/Runtime/Engine/Public/Materials/MaterialInstanceDynamic.h | UMaterialInstanceDynamic::SetScalarParameterValue / K2_GetScalarParameterValue | 运行时改数值的接口与回读 |
| Source/Runtime/Engine/Private/Materials/MaterialInstance.cpp | 搜 SetScalarParameterValue 及调用者 | 本地检索入口，具体函数所在文件和路径需 IDE 确认；M07 再追线程 |
| Shaders/Private/MaterialTemplate.ush | 搜 GetMaterialBaseColor、GetMaterialMetallic、GetMaterialRoughness | 材质输出在哪里被消费？生成代码及宏随编译路径变化 |
| Shaders/Private/DeferredShadingCommon.ush、BasePassPixelShader.usf | 搜 DiffuseColor、SpecularColor、Metallic、Roughness | 观察传统延迟路径的数据编码和属性分解，具体符号以本地源码为准 |
| Shaders/Private/ShadingModels.ush、BRDF.ush | 搜 DefaultLitBxDF、GGX、Fresnel、ComputeF0 | 查粗糙度映射、法线/视向和反射率怎样参与光照 |

前三行的公开 API 与文档路径已核对，后四行涉及私有实现或 shader 的导航是待本地验证的搜索起点，不冒充已取得完整授权源码。

先从材质编辑器可用的 Shader Code/HLSL 查看功能或目标平台 shader 调试输出定位属性求值，具体菜单随 5.8 配置变化。再打开对应 shader 源码，寻找属性使用方。GPU shader 不能用普通 C++ 断点直接证明逐像素调用；在支持的桌面开发环境可用 GPU 捕获或 Buffer Visualization（Base Color、Metallic、Roughness，视配置可用），验证数据通道而非凭最终画面猜测。不要把一个 GBuffer 截图的 sRGB 显示值当成未经编码的浮点数。

## 把猜测变成可复现的实验（10分钟）

在 Level Blueprint 的 BeginPlay，为同一个球的 StaticMeshComponent 创建一次 Dynamic Material Instance（Element 0，源材质 M_PBRLab），将返回值保存在变量 MID_Lab 中。按键 1/2 分别设置 Metal=0/1，保持 Rough=0.15；按键 3/4 分别设置 Rough=0.15/0.75，保持 Metal=1。每次从同一基线恢复，打印 Get Scalar Parameter Value 的返回值；注意选择 MID 上的节点，不是 Material Parameter Collection 的同名节点。

<details>
<summary>最小 C++ 验证（在已创建的 MID 上运行，不每帧创建实例）</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Materials/MaterialInstanceDynamic.h"

static void ProbePBR136(UMaterialInstanceDynamic* MID,
                        float Metal, float Rough)
{
    if (!IsValid(MID)) return;
    const FName MetalName(TEXT("Metal"));
    const FName RoughName(TEXT("Rough"));
    MID->SetScalarParameterValue(MetalName, FMath::Clamp(Metal, 0.f, 1.f));
    MID->SetScalarParameterValue(RoughName, FMath::Clamp(Rough, 0.f, 1.f));
    UE_LOG(LogTemp, Display, TEXT("M02 Metal=%.2f Rough=%.2f"),
        MID->K2_GetScalarParameterValue(MetalName),
        MID->K2_GetScalarParameterValue(RoughName));
}
~~~

调用者在 Game Thread 使用已绑定到组件的合法 MID，并通过组件或 UPROPERTY 保持其生命周期。参数名必须和自建图一致；回读只证明该 MID 的参数查询结果，不能证明材质图确实连接该参数、目标组件正在使用它或 GPU 已完成。上述 API 已核对 5.8 类文档；代码未编译。

</details>

| 观察 | 下一步证据 |
| --- | --- |
| 改 Metal 后值仍未变 | 查 MID 身份、参数拼写和图中定义 |
| 值变了但画面没变 | 查当前组件绑定、连接端口、Shading Model、目标 shader |
| Metallic 正确但金属很黑 | 查是否有有效直接/间接镜面光、反射环境、法线与曝光 |
| 只有粗糙度贴图版本不对 | 查 sRGB、通道打包、采样器与平台压缩 |
| Android 与 PC 画面差异大 | 查实际渲染路径、材质质量级别、反射支持、光照和 Cook shader 日志 |

移动端对照：以相同资产和固定视角分别做 Windows 与 Android ASTC Development 包。iOS 可在 Metal 支持的真机复测。不要预设移动路径有桌面 Lumen 或完全相同的 GBuffer；先用 Default Lit、简单直接光和本平台支持的反射环境。若移动材质配置启用 Fully Rough 等简化，先核对实际编译选项再排查。用 Unreal Insights 的 CPU/GPU 可用轨迹区分首次 PSO/加载和稳定帧；固定分辨率、画面覆盖、光源与设备温度，重复采样。改变一个普通标量不代表减少了 shader 指令或 draw call；没有采样不报性能收益。所有 UE/移动端实验待验收。

## 复盘（5分钟）

1. 为什么同一 Tint 在金属与塑料中含义不同？
2. Metal=1、Rough=0.75 时反射是否消失？用什么环境能反驳错误猜想？
3. 默认 Specular=0.5 是否意味着反射 50%？
4. 为什么粗糙度贴图通常不用 sRGB？
5. 如果 MID 回读正确但手机上金属很暗，列出三条独立证据，而非先改 PakOrder。

本课验收：四组同环境截图、两组参数日志、一次本地 shader 搜索记录和移动端待测项。第137课 M03：把金属立方体搬进阴影里，颜色去哪儿了？我们会固定材质，只改变光照，继续区分 Base Color、直接光、间接光与最终像素。

<details>
<summary>官方资料与核实边界（2026-12-22）</summary>

- [UE5.8 Physically Based Materials](https://dev.epicgames.com/documentation/unreal-engine/physically-based-materials-in-unreal-engine?application_version=5.8)：四个 PBR 输入、金属与粗糙度图示。
- [UE5.8 Material Inputs](https://dev.epicgames.com/documentation/unreal-engine/material-inputs-in-unreal-engine?application_version=5.8)；[Shading Models](https://dev.epicgames.com/documentation/unreal-engine/shading-models-in-unreal-engine?application_version=5.8)：输入激活条件与 Default Lit。
- [UE5.8 UMaterialInstanceDynamic](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic?application_version=5.8)：标量读写；独立 SetScalarParameterValue 页面访问失败，使用已读类页面。
- [UE5.8 ScalarParameter::Build](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionScalarParamet-/Build?lang=en-US)；[FExpressionInput](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FExpressionInput?application_version=5.8)。
- [Real Time Material Concepts — Epic Education and Training Staff](https://dev.epicgames.com/community/learning/courses/VRo/unreal-engine-introduction-to-materials/8GM8/unreal-engine-real-time-material-concepts)：2026-05-29，UE5.5，检索核实课程作者及 PBR 视频简介，正文动态页面未完整取得。另有 [Intro to Materials: Overview](https://www.youtube.com/watch?v=lngF4VVNER4)（Unreal Engine 官方频道，2014-03-19，UE4），可复习材质和物理表面概念；已核实视频标题、频道与简介，未播放。不把旧版界面或公式当作 5.8 实现。
- 移动渲染特性 5.8 固定版页面本次无法读取，移动端建议仅为验证路线，非已验证的平台支持清单。5.9 文档不用于证明 5.8 具体实现。

图为原创示意；公开文档已核对，未访问完整 UE5.8 授权源代码，未运行 UE、Blueprint、C++、Android、iOS 或 Insights。公式为传统模型教学近似，非测量值；实际掌握未确认。

</details>

[课程目录](../README.md) · [下一课 · 第 137 课](137-material-lighting-and-reflections.md)
