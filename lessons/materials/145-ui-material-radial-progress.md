# 第145课 · M11：怎样把展厅调光旋钮画成一圈会变化的刻度？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M10](144-mobile-material-performance.md) · [M06 动态实例](140-mid-lifetime-and-animation.md) · [M07 渲染线程](141-material-parameter-render-thread.md)

UE5.8 · 2026-12-30 · 85 分钟主动学习，编译及手机部署另计。

## 展厅的调光旋钮（10 分钟）

参观者把灯光调到 25%，屏幕上的圆环要亮四分之一；调到 50% 就亮半圈。美术问：要不要画 101 张图片？如果亮度可以精确到千分之一，是否要再画 1001 张？

像钟表一样，表盘可以固定，指针随时间变。我们只需保存一个表盘的绘制规则和一个数值。圆环也一样：每个像素根据它在控件内的位置，决定自己是否属于圆环以及是否应该亮起来。

**核心：UMG 管理控件与业务状态，UI Material 根据坐标和参数计算像素，Slate 组织绘制。** 进度数值变化不需要重新创建控件或编译新的 Shader。

![图1：圆环与 UI 绘制职责，自绘非真实截图](145-ui-radial-pipeline.svg)

## 从一张方纸发明圆环（15 分钟）

在一张正方形纸上画横纵坐标，左上角 UV=(0,0)，右下角=(1,1)。中心是 (0.5,0.5)。把 UV 减去中心得 p。距离 r=length(p)；若内半径 0.32、外半径 0.45，只有距离落在两者之间才属于环。中心 r=0，不显示；右边缘 (1,0.5) 的 r=0.5，也不显示。

但距离只能决定是否在环上，不能决定亮了几度。定义顺时针角度，以十二点为起点：
 
~~~text
p = UV - (0.5,0.5)
r = length(p)
t = frac(atan2(p.x,-p.y)/(2*pi) + 1)
~~~

这里使用屏幕 y 向下的约定；atan2 的参数次序故意写成 x、-y。十二点 t=0，三点 t=0.25，六点 t=0.5，九点 t=0.75。若 Progress=0.5，右半圈应亮，左半圈应暗。中心方向没有定义，但中心本就不在环内，代码要规避 atan2(0,0)。

先用纸笔预测 (0.9,0.5)、(0.1,0.5)、(0.5,0.1) 三点的 r 和 t。答案均 r=0.4，t 分别 0.25、0.75、0。0% 应全暗，100% 应全亮；选择严格小于而非小于等于，避免 0% 时十二点有亮线。注意 0% 是空的进度，不是整个控件透明：暗色底环仍在。

宽 300、高 150 的矩形会让等 UV 半径变成椭圆。第一版强制使用实际布局为正方形的 SizeBox；若父布局可能拉伸，需确认实际几何，或者传入实际宽高比并按像素尺度校正 p，例如 p *= float2(W/min(W,H),H/min(W,H))。半径仍以短边为单位；DPI 等比例变化不会改变长宽比，但会改变边缘软化覆盖的像素数。

## 在 UE 中亲手做出来（15 分钟）

新建 M_UIRing145，Material Domain = User Interface，Blend Mode = Translucent。此域不是 Surface 的 Default Lit；输出 Final Color 与 Opacity，不依赖展灯的 PBR 光照。创建 TextureCoordinate（Index 0），Scalar Parameter Progress=0.5，连接至 Custom 节点的两个输入 UV、Progress，Output Type = Float2。Custom 节点代码如下（可直接粘贴，尚未在 UE 编译）：

~~~hlsl
float2 p = UV - float2(0.5, 0.5);
float r = length(p);
float ring = smoothstep(0.315, 0.325, r)
           * (1.0 - smoothstep(0.445, 0.455, r));
float2 safeP = r > 0.00001 ? p : float2(0.0, -1.0);
float t = frac(atan2(safeP.x, -safeP.y) / 6.28318530718 + 1.0);
float fill = (t < saturate(Progress)) ? 1.0 : 0.0;
return float2(ring, fill);
~~~

Custom 输出 R（ComponentMask R）接 Opacity；G 接 Lerp 的 Alpha；Lerp A 是暗色 (0.05,0.07,0.10)，B 是亮金色 (0.85,0.55,0.10)，均用 Constant3Vector，输出到 Final Color。环外 Opacity=0。这里只平滑径向边缘，角度切边仍硬；后续可以研究导数抗锯齿与接缝处理。不要把此代码描述为 Epic 内部实现；生产中优先普通表达式节点，Custom 可能限制材质编译器的优化，且 atan2 的真实代价需测量。UV 约定只针对本实验 Draw As Image、无平铺和无特殊 UV 区域。

创建 WBP_LightDial145，Canvas/VerticalBox 内放一个 SizeBox，宽高均 256，内部 Image 命名 RingImage，勾选 Is Variable，Brush Image 指定 M_UIRing145，Draw As Image，Tint 白色、Alpha=1。另加 Slider，Min=0、Max=1、Value=0.5。确认实际显示区域为方形。

Blueprint：Event Construct → RingImage.Get Dynamic Material（Target 是 Image，不是 Widget Blueprint Library 的 Brush 版本）→ Promote to Variable RingMID → Is Valid → Set Scalar Parameter Value，Parameter Name=Progress，Value=Slider.GetValue。Slider.OnValueChanged → Is Valid(RingMID) → Set Scalar Parameter Value(Progress, Clamp(Value,0,1))。在测试关卡 BeginPlay 用 Create Widget（Owning Player 为本地玩家控制器）→ Add to Viewport → Set Input Mode Game And UI，PC 显示鼠标，手机用触控。若 Construct 再次执行，要重新确认当前 Brush 与缓存实例一致，不盲目再创建。没有 Tick，没有每次滑动都 SetBrushFromMaterial。

先看默认 50%，拖到 0%、25%、100%。再把同一个母材质放到第二个 Image，分别获取自己的 MID，移动第一个 Slider，第二个不应改变。故意把第一个的 MID 通过 Set Brush From Material 绑定给第二个，两者应同步。恢复独立实例。这个反例连接第139、140课的参数覆盖与对象身份。

## 从 UImage 到 Slate：为什么需要 Brush？（25 分钟）

如果 UImage 直接把每个像素画出来，布局、裁剪、窗口层级、资源绑定和 GPU 提交就会散落到各类控件中。Slate 把绘制描述统一为元素，再集中组织顶点、索引、资源与批次。UImage 是 UObject/UMG 侧的控件接口；SImage 是 Slate 的叶控件；FSlateBrush 是绘制描述（资源、DrawAs、Tint、尺寸、UV 等），不是 GPU 纹理，也不是一张已经生成的图片。资源可以是 Texture 或 MaterialInterface。换 Brush 资源与修改已有 MID 的参数属于不同操作。

~~~mermaid
flowchart TD
    A["Slider 业务事件"] --> B["缓存 MID: Progress"]
    B --> C["材质渲染侧参数"]
    D["UImage: Brush"] --> E["SImage: 布局与绘制"]
    E --> F["Slate Draw Elements"]
    F --> G["Slate 批次与资源绑定"]
    C --> G
    G --> H["RHI / UI Shader"]
    H --> I["与背景混合并呈现"]
~~~

图2：两条职责线在渲染侧汇合，不是 setter 每次都会触发 OnPaint 的固定调用链。缓存、失效、Retainer Box 与线程调度会改变实际工作。第141课的游戏侧写入、渲染侧消费、呈现仍是三个边界。

源码阅读顺序（路径相对 Engine/Source/Runtime/；公开 API 核实类型和接口，私有源码由你在本地 5.8 分支打开验证）：

| 文件 | 入口与问题 |
| --- | --- |
| UMG/Public/Components/Image.h；UMG/Private/Components/Image.cpp | UImage::GetDynamicMaterial、SetBrushFromMaterial、GetBrush、RebuildWidget、SynchronizeProperties（类 API）。现有资源是 MID 时是否直接返回？普通材质时如何转换和重新绑定？ |
| SlateCore/Public/Styling/SlateBrush.h | FSlateBrush::GetResourceObject、DrawAs、TintColor，查看资源引用及绘制描述 |
| SlateCore/Private/Widgets/Images/SImage.cpp | SImage::OnPaint（API 确认文件），查实际 Brush、AllottedGeometry、LayerId、Tint 及向 OutDrawElements 写入的位置 |
| SlateCore/Private/Rendering/ElementBatcher.cpp | FSlateElementBatcher::GenerateIndexedVertexBatches（API 确认文件），如何生成顶点、索引和批次，哪些条件限制复用 |
| SlateRHIRenderer/Private/SlateRHIRenderingPolicy.cpp | 本地导航：搜索材质资源绑定与绘制提交，具体函数和路径以分支为准 |
| Engine/Private/Materials/MaterialInstanceDynamic.cpp | SetScalarParameterValue（类 API），连接第141课的渲染侧参数更新 |

先在 GetDynamicMaterial 断点观察资源类型及返回对象地址；第二次获取是否为同一个地址？在 SetScalarParameterValue 观察参数名和值；在 SImage::OnPaint 检查实际几何、Brush 和图层；再看 ElementBatcher。若 OnPaint 没命中但画面变化，可能是缓存 DrawElement 仍引用更新后的资源；不要把未命中解释为渲染没有发生。若编译优化或符号缺失，先用 Development Editor 带符号环境。

<details><summary>等价最小 C++ 验证（放入测试 Widget 的 .cpp）</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Components/Image.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Styling/SlateBrush.h"

static UMaterialInstanceDynamic* InitRing145(UImage* Image)
{
    check(IsInGameThread());
    return IsValid(Image) ? Image->GetDynamicMaterial() : nullptr;
}

static bool UpdateRing145(
    UImage* Image, UMaterialInstanceDynamic* MID, float Value)
{
    check(IsInGameThread());
    if (!IsValid(Image) || !IsValid(MID) ||
        Image->GetBrush().GetResourceObject() != MID ||
        !FMath::IsFinite(Value))
    {
        return false;
    }
    MID->SetScalarParameterValue(
        FName(TEXT("Progress")), FMath::Clamp(Value, 0.f, 1.f));
    return true;
}
~~~

测试 Widget 的头文件中用 UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> RingMID; 保存引用（前向声明 UMaterialInstanceDynamic），绑定 Image 后调用 InitRing145 一次，后续 Slider 事件调用 UpdateRing145。Build.cs 的依赖加入 UMG，直接使用 SlateCore 类型时加入 SlateCore，已有依赖不重复加。返回 true 只证明通过本函数的检查并调用 setter，不证明参数存在或 GPU 已呈现；用 Material Editor 确认参数名并对照 Getter 和画面。替换 Brush 后重新获取或绑定当前 MID，不持有失效的旧状态。第140课 Outer 不等于 GC 强引用的原则仍适用。

</details>

## Android 上出现圆环不动或卡顿，如何证伪？（15 分钟）

| 实验 | 预期（非实测） | 不符合时检查 |
| --- | --- | --- |
| 0/0.25/0.5/1 | 全暗/右上四分之一/右半/全亮 | UV 方向、atan2 参数、严格比较、参数名称 |
| 256×256 vs 300×150 | 未校正时后者椭圆 | 实际控件几何、DPI、父布局、Aspect |
| 两个独立 MID vs 共用 | 独立/同步 | GetBrush 资源、缓存 MID 地址 |
| 替换 Brush 后改旧 MID | Getter 可变化但画面不变 | 当前 Brush 资源身份，重新初始化 |
| 1 个环 vs 100 个环 | CPU 批次及 GPU 可能增加 | 相同实际覆盖、层级、裁剪、纹理绑定、不同 MID |
| Retainer 前后 | 子控件参数改变可能受重绘节奏影响 | Render Phase、Request Render、实际更新帧；不是线程同步问题 |

先保证正确性：手机 Development 包确认 UI Domain Shader 已 Cook，UMG 资产和材质均被包含；确认参数、可见性、Tint Alpha、实际布局、Brush 引用和日志。若打包才失败，对比同质量档、后端和相同内容；不能因为 Pak 有材质资产就断言 UI Shader 已就绪。对比 PC 与 Android 的四个进度截图。

性能分两部分：Slate CPU（布局、Paint、失效、批次）和 GPU（控件实际矩形覆盖、混合、atan2、纹理等）。透明的环外区域也可能已执行片元程序，不能只按亮环面积估计成本；100 个独立 MID 可能增加不同资源绑定，但不能直接宣称 100 Draw Call。比较事件驱动与 Tick 写入、同尺寸下程序环与预制遮罩、相同总覆盖下的独立实例与共享实例；用 Widget Reflector、Insights 的 Slate 相关记录及支持时的 GPU 捕获，检查 stat slate 是否在构建可用。保持设备/温度/分辨率/DPI/裁剪/背景一致，交替 A/B/A，记录 CPU/GPU 中位数及 p95；没有计时能力标 N/A。Retainer Box 可改变重绘节奏但增加离屏目标及合成工作，先测再用。若 Retainer 缓存的是子控件已绘制的图像，子 MID 参数变了也可能要等 Retainer 重绘；这与 Retainer 自己的 Effect Material 不同。

## 复盘（5 分钟）

1. 为什么进度变化不需要换贴图或重编 Shader？2. 为什么 50% 是右半圆？3. 为什么矩形 Image 会画出椭圆？4. MID 有效但不显示，应先检查哪个对象？5. 为什么透明圆环不意味着 GPU 只计算亮环像素？

验收：提交 0/25/50/100% 四张图，独立与共享实例的对象地址、矩形反例，以及手机可用时的 CPU/GPU 记录。下一课 M12：从 Cook、Shader Library 到运行时材质绑定，检查打包后的展品显示。

<details><summary>官方资料和核实边界（2026-12-30）</summary>

- [Material Properties 5.8](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-material-properties?application_version=5.8)：核实 UI Domain 用于 UMG/Slate。
- [Custom Material Expressions 5.8](https://dev.epicgames.com/documentation/unreal-engine/custom-material-expressions-in-unreal-engine?application_version=5.8)：Custom 输入输出与优化限制。
- [UImage 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UImage?application_version=5.8)：核实 Brush、GetBrush、GetDynamicMaterial、SetBrushFromMaterial 等类接口；两个独立函数页面未能打开。
- [FSlateBrush 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/SlateCore/FSlateBrush?application_version=5.8)、[SImage::OnPaint 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/SlateCore/SImage/OnPaint?lang=en-US)、[FSlateElementBatcher 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/SlateCore/FSlateElementBatcher?application_version=5.8)、[UMaterialInstanceDynamic 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic?application_version=5.8)。
- [Advanced UI Templating Techniques using Widget Blueprints and Materials | Unreal Fest 2022](https://www.youtube.com/watch?v=dSTdAToJ7Gg)：Unreal Engine 官方频道，2022-10-31，讲 UMG 模板及材质实例驱动；最接近的官方视频，非 5.8 圆环源码教程，已核实简介，未完整观看。
- [Circular Progress Bar for UMG](https://tomlooman.com/unreal-engine-umg-circular-progress-bar/)：非 Epic 官方，独立参考实现，与本课数学方法不必相同。

公开 API/文档已核实；未逐行读取授权引擎源码。CPU 数学模型验证通过（四方向、进度边界与环外），不等于 HLSL 编译或 UE 运行。SVG/Mermaid 未做实际渲染验收，Blueprint、C++、Slate 捕获和 Android/iOS 均待实测，用户掌握未确认。

</details>
