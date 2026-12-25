# 第140课 · M06：展灯持续变色，是否需要每帧创建新实例？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M05](139-material-instance-inheritance.md) · [先修实验 EX01](EX01-two-cubes-one-material.md)

UE5.8 · 2026-12-26 · 85 分钟主动学习（构建等待另计）

## 展厅的灯亮起来了（10分钟）

昨天我们让同一个母材质提供许多固定外观。现在展厅有100盏灯，左区50盏同步从红色变蓝，右区50盏晚一秒才变化。这里的灯是发光网格，不是实际 Light Component；Unlit 自发光也不保证照亮周围。请先预测：需要100份母材质吗？需要100个MID吗？如果游戏以60次更新/秒运行10秒，每次重新创建两份MID，创建次数是多少？如果复用呢？

核心概念：**MID 是一份可变的运行时状态，按独立控制组创建并持有，动画只更新值，不重复创建对象。** 这是 UObject 身份与状态所有权的问题，不是每帧重新编译 Shader 的问题。

![图1：两个控制组共享父材质，各自持有一个 MID；自绘示意](140-mid-ownership.svg)

看图1，左区和右区的第一根箭头分别指向两个不同对象。改变 A 的 Tint 只影响引用 A 的组件。假如让 B 也指向 A，晚一秒的写入会覆盖同一个值；最后一次有效写入决定该对象的状态，两个区域无法独立。共享与否是需求决定的，不是越少越好。

## 数清楚对象，而不是猜内存（15分钟）

假定每组共用兼容的同一预设材质，组内所有参数都同步。两个控制组只需两个 MID。若100盏灯各自独立变化，本课这种方案可能需要100个；也可以考虑每实例数据等替代设计，M09 再展开。若只修改一盏灯的颜色，其他灯不变，则只给该灯独立 MID。

假定10秒恰好600次更新，每次明确以同一个非 MID 父材质创建新对象，然后绑定，两个组累计创建1200次（若另有初始创建则加2），复用方案只创建2次。两组每次各调用一次 setter，则两种方案都是1200次 setter 调用。创建次数不等于同时存活对象数、GC 耗时、渲染命令数或 draw call；不编造每个对象的字节数。Timeline 的实际 Update 次数随帧率和播放方式变化，需实测。

每帧创建的额外工作可能包括 UObject 分配、初始化父材质与参数资源、重新绑定组件和渲染状态更新、旧对象的 GC 与延迟资源回收。即使画面一样，CPU 与内存压力可能不同。若直接调用组件 helper 且源材质为空，行为可能因当前材质与版本而不同；不要把每次 helper 调用都计为新分配。反例实验应显式使用固定非 MID 父材质并验证身份。

## 先把两盏灯做出来（25分钟）

在独立 MaterialLab 工程复用 EX01 或创建 M_Lamp140：Surface、Opaque、Unlit，Vector Parameter Tint 默认红 (1,0,0,1)，RGB 接 Emissive Color，Apply/Save。固定曝光与相机。新建 Actor Blueprint BP_Lamp140，根下添加两个 Cube Static Mesh Component，分别命名 Left、Right，位置沿 Y 分开，各槽0设 M_Lamp140。把 Actor 放进关卡。

BeginPlay：从 Left 组件拖出带 Element Index 的 Create Dynamic Material Instance，Index=0、Source Material=M_Lamp140；返回值 Promote to Variable 为 LeftMID。Right 同样创建并保存 RightMID。两个返回值均 Is Valid 后再启动 Timeline。不要选择 Material Parameter Collection 的同名 setter。组件版本负责绑定；若用通用 Create 节点，应另行 Set Material。

创建 Timeline LampWave：Length=4 秒，Looping 打开；Float Track Alpha 在 0 秒=0、2 秒=1、4 秒=0，三点选 Linear。另一 Float Track Beta：0秒=0.5、1秒=0、3秒=1、4秒=0.5，Linear；这是相同周期、延后1秒的三角波。BeginPlay 的初始化完成后接 Play from Start。Update 上顺序调用 LeftMID、RightMID 的 Set Vector Parameter Value，Parameter Name=Tint；各自用 Lerp (Linear Color) 将红(1,0,0,1)到蓝(0,0,1,1)，Alpha/Beta 分别接两个 Lerp。Finished 对循环播放不作为每轮结束事件依赖。停止时 Stop Timeline；切换材质时先停止或暂停旧写入，重绑后按需恢复。

~~~mermaid
flowchart TD
    A["BeginPlay"] --> B["创建并绑定 LeftMID / RightMID"]
    B --> C{"两者有效？"}
    C -->|否| D["记录失败，不启动动画"]
    C -->|是| E["Play from Start"]
    E --> F["Timeline Update: Alpha, Beta"]
    F --> G["Lerp 红到蓝：Alpha"]
    G --> H["LeftMID.SetVectorParameterValue"]
    H --> I["Lerp 红到蓝：Beta"]
    I --> J["RightMID.SetVectorParameterValue"]
    J --> K["下一次 Update：继续使用原对象"]
    K --> F
~~~

图2：Blueprint 逻辑图，自绘非真实节点截图。两个 Lerp 的数据输出分别连对应 setter，执行线串联。预期 t=0/1/2/3/4 秒时 Alpha 为0/0.5/1/0.5/0，Beta 为0.5/0/0.5/1/0.5。屏幕像素受色调映射影响，数值通过 MID getter 验证；不要以截图 RGB 判定线性插值失败。

对照轮次（每次重开 PIE）：

| 轮次 | 唯一主动修改 | 预期证据 |
| --- | --- | --- |
| A | 两个独立 MID，两个波形 | GetMaterial(0) 两边不同，每边身份随时间不变 |
| B | Right.SetMaterial(0, LeftMID)，RightMID 变量也指向 LeftMID | 两个槽对象相同；两个 setter 写同一 Tint，后写 Beta 生效 |
| C | 保留 A，Right 改用固定母材质，停止 Right 的 setter | 左边变色、右边红色 |
| D | 独立小场景，Update 每次以 M_Lamp140 显式 Create 新 MID 并绑回槽再写值 | 对象身份每次变，累计创建计数随 Update 增加；只测试有限时间 |
| E | A 中途将 Left 槽换为固定母材质，仍持有 LeftMID | getter 变化，但画面不再使用 LeftMID；对象有效不等于绑定有效 |

给 A/D 加整数计数：每次实际创建成功才加 CreationCount，每次 setter 调用加 WriteCount；每隔1秒打印两个计数、当前槽位和缓存 MID 的对象比较，不要每帧打印以免污染性能结果。D 结束立即恢复 A；不在生产项目执行。

## 源码里有两条不同的路（25分钟）

路径相对于 Engine/。API 已核实的入口与本地待核对的私有路径分开看。

| 文件 | 入口与断点问题 |
| --- | --- |
| Source/Runtime/Engine/Classes/Components/PrimitiveComponent.h；Private/Components/PrimitiveComponent.cpp（同 Engine 模块） | UPrimitiveComponent::CreateDynamicMaterialInstance：Index、SourceMaterial、已有材质和绑定的关系，私有分支本地复核 |
| Source/Runtime/Engine/Public/Materials/MaterialInstanceDynamic.h；Private/Materials/MaterialInstanceDynamic.cpp（同模块） | UMaterialInstanceDynamic::Create、InitializeMID、SetVectorParameterValue、SetScalarParameterValue：创建与更新是否走不同路径 |
| Source/Runtime/Engine/Public/Materials/MaterialInstance.h；Private/Materials/MaterialInstance.cpp（同模块） | Parent、参数数组、Resource；查找参数身份及渲染侧更新入口，M07 继续 |
| Source/Runtime/Engine/Classes/Components/TimelineComponent.h；Private/Timeline.cpp（同模块，具体实现位置本地搜索） | UTimelineComponent / FTimeline：播放位置、曲线求值与 Update 回调 |
| Source/Runtime/CoreUObject/Private/UObject/GarbageCollection.cpp | GC 可达性，旧实例何时不再被引用；不要以单帧日志推断回收 |
| Source/Runtime/Engine/Private/Components/MeshComponent.cpp | UMeshComponent::SetMaterial：检查重新绑槽的成本和渲染状态变化 |

在 Create、SetVectorParameterValue 与 SetMaterial 设断点，记录 this、父材质、组件槽、当前线程、调用栈。A 应只在初始化调用 Create，两组的 setter 分别命中稳定对象；D 应显示反复创建并绑定。断点改变时间，不能用断点状态测性能。若优化或缓存导致某入口未命中，检查符号及实际调用链。不要把上述导航当成已验证的5.8内部调用顺序。MID 普通参数改变一般复用已有兼容编译配置，不能以此承诺无渲染更新成本。

### Outer 是不是 GC 的保险箱？

Create 接收 ParentMaterial、InOuter、Name。Outer 用于对象归属/命名上下文，不是 Outer 自动强持有所有子对象的保证。只把返回值放在普通未跟踪的成员裸指针里也不够可靠。让可达 Actor 保存 UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic>，并由组件材质槽持有实际使用的对象；蓝图对象变量同样是明确的持有方式。Transient 不等于弱引用，不等于立即回收。父材质仍有自己的依赖关系。

~~~mermaid
flowchart LR
    A["可达 Actor"] --> B["UPROPERTY MID"]
    A --> C["MeshComponent"]
    C --> D["槽 0"]
    D --> E["MID 对象"]
    B --> E
    E --> F["Parent 材质"]
    W["TWeakObjectPtr 观察者"] -.-> E
~~~

图3：简化 GC 引用关系；不是完整对象图。弱引用不保证对象存活。若只清空变量而槽仍引用 MID，它仍可能可达；若只替换槽而变量仍在，亦然。真正退役时先停动画/解绑回调，把槽还给合适的预设材质，清空自己持有的强引用；其他组件或缓存仍可能持有。可用 TWeakObjectPtr 观察后续 GC，但不可强制 delete MID、每帧 CollectGarbage 或将 AddToRoot 当成默认解法。GC 回收 UObject 和渲染侧 GPU 资源完成并非同一时刻，回顾123与134课。跨线程事件应在 Game Thread 验证对象及当前绑定后再调用 setter；不要直接写参数数组。

<details>
<summary>最小 C++ 验证：把以下成员加入自建 Actor（未编译）</summary>

头文件（位于已有 UCLASS 内；前置声明或包含对应类型，generated.h 仍保持最后一个 include）：

~~~cpp
UPROPERTY(Transient)
TObjectPtr<UMaterialInstanceDynamic> LampMID;

void InitLamp(UStaticMeshComponent* Mesh, UMaterialInterface* Preset);
void UpdateLamp(UStaticMeshComponent* Mesh, float Alpha);
~~~

实现（将 AYourLampActor 替换成你的测试 Actor 类名；Preset 明确为 UMaterial 或 MIC）：

~~~cpp
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

void AYourLampActor::InitLamp(UStaticMeshComponent* Mesh,
                              UMaterialInterface* Preset)
{
    check(IsInGameThread());
    if (!IsValid(Mesh) || !IsValid(Preset) ||
        Preset->IsA<UMaterialInstanceDynamic>() ||
        Mesh->GetNumMaterials() < 1 || IsValid(LampMID)) return;
    LampMID = UMaterialInstanceDynamic::Create(Preset, this, NAME_None);
    if (IsValid(LampMID)) Mesh->SetMaterial(0, LampMID);
}

void AYourLampActor::UpdateLamp(UStaticMeshComponent* Mesh, float Alpha)
{
    check(IsInGameThread());
    if (!IsValid(Mesh) || !IsValid(LampMID) ||
        Mesh->GetMaterial(0) != LampMID.Get()) return;
    static const FName Tint(TEXT("Tint"));
    const FLinearColor Value = FMath::Lerp(FLinearColor::Red,
        FLinearColor::Blue, FMath::Clamp(Alpha, 0.f, 1.f));
    LampMID->SetVectorParameterValue(Tint, Value);
}
~~~

InitLamp 在 BeginPlay 调一次，UpdateLamp 从 Timeline 的浮点回调调用（或在测试按钮传0、0.5、1）。每个控制组保存自己的成员；本片段演示一个组而非完整 Actor。若需重新初始化，先停止更新、恢复槽并清理旧引用，然后显式创建。勿在构造函数/CDO上创建运行时 MID。普通参数名不存在时 setter 不保证报告失败，因此先核对材质图。命名参数和层关联要对应；复杂层参数使用 ByInfo API。5.8 API 还支持参数索引缓存，但只能用于原 MID 且参数布局改变可能失效；先测量再优化，不跨实例复用索引。

</details>

## 手机与 UI：不是所有颜色都值得 Tick（5分钟）

独立 Android Development 包复测 A/D：固定设备、分辨率、帧率上限、场景、光照和温度，重复相同10秒窗口，分别记录实际更新次数、创建次数、Game Thread 时间、GC 事件、内存趋势及 GPU 时间。CPU/内存使用 Unreal Insights 可用轨迹和自己的 TRACE_CPUPROFILER_EVENT_SCOPE，内存通道须在启动时按平台配置；GPU 计时依设备支持。先预热，关闭断点和高频日志；帧率下降会改变 Update 数量，须归一化比较或另做固定次数实验。不得把累积分配等同常驻内存。D 若未产生身份变化则不是有效的创建对照。

UI 里类似的原则：先给 Image 设置 User Interface 域材质，再获取其实际 Brush 使用的动态实例，保存并更新参数；列表项回收/重绑时停止旧动画，验证新的 Brush 与 MID 对应。不要直接搬用 Mesh 的 Surface 材质。纯粹同步的全局参数可考虑 Material Parameter Collection，固定周期动画也可让材质 Time 驱动，避免每帧 CPU 写入；需考虑每对象相位、暂停、同步、移动端成本以及 UI 域支持，M11 专门实验。

## 复盘（5分钟）

为什么两个组只需两份MID？为什么 IsValid 为真但物体不变色？Outer 与 UPROPERTY 的作用有什么区别？1200次创建是否等于1200个同时活着的对象？如果同一对象的两个 setter 都写 Tint，应该先查 GPU 还是对象身份？今天验收至少记录 A/B/E 的身份与数值；D 的计数和性能、GC 与真机数据单独记为待测或实测。下一课 M07：Game Thread 写入金色后，屏幕何时真正看到？

<details>
<summary>官方文档、API、视频及验证边界（2026-12-26）</summary>

- [UE5.8 Instanced Materials](https://dev.epicgames.com/documentation/unreal-engine/instanced-materials-in-unreal-engine?lang=en-US)、[Post Process Materials on the UI（5.8）](https://dev.epicgames.com/documentation/unreal-engine/artist-06-post-process-materials-on-the-ui-in-unreal-engine?lang=en-US)：运行时创建、保存变量与更新的官方示例（后处理不同于本课 UMG Image）。
- [UE5.8 Creating Timelines](https://dev.epicgames.com/documentation/unreal-engine/creating-timelines-in-unreal-engine?application_version=5.8)、[Object Pointers](https://dev.epicgames.com/documentation/unreal-engine/object-pointers-in-unreal-engine?application_version=5.8)：Timeline 与 GC 强/弱引用。
- [UMaterialInstanceDynamic 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic?application_version=5.8)、[UPrimitiveComponent 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimitiveComponent?application_version=5.8)：类与入口；组件 CreateDynamicMaterialInstance 独立页面未能打开，以类 API 和本地分支核实为准。
- [InitializeScalarParameterAndGetIndex](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic/InitializeScalarParameterAndGetI-?application_version=5.8)、[SetScalarParameterByIndex](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic/SetScalarParameterByIndex)：优化 API 的适用范围。
- [Intro to Materials: Dynamic Material Instances](https://www.youtube.com/watch?v=srUSDU1u0og) 与 [续集：运行时随机颜色](https://www.youtube.com/watch?v=i2XmTbfIJ3s)，Unreal Engine 官方频道，2014-03-19，UE4.0；直接相关的 Blueprint 思路，非5.8源码教程。核实标题、频道与简介，未完整播放。
- UImage::GetDynamicMaterial 独立5.8页面未能访问，UI仅作后续导航，不宣称验证了具体实现。

图为自绘；流程与计数为教学模型。公开 API 已查，授权私有源码、C++、Blueprint、UE/Android/iOS 和 Insights 均未实测。用户掌握未确认。

</details>
