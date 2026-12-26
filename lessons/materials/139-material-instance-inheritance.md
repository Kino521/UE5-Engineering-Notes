# 第139课 · M05：每种表面复制一份材质，改一次磨损效果要改几处？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M04：材质图到 Shader](138-material-graph-to-shader.md)

UE5.8 · 2026-12-25 · 85 分钟主动学习（编译与 Cook 等待另计）

## 展厅里突然多了一千块样品（10分钟）

昨天我们把颜色乘亮度翻译成着色程序。今天展厅需要 1000 种表面配色，且每种表面可以选择自己的磨损程度。假如美术复制 1000 份完整材质，后来发现磨损公式需要修正，最坏需要修改 1000 个图。用一个公共函数能减少重复逻辑，但仍需要管理大量调用者、材质资产与编译配置。假如只有一个材质并修改全局默认值，又无法让左边金属与右边塑料保持独立设置。

今天只解决一个核心问题：**共享着色程序的定义，独立保存局部参数覆盖，未覆盖的参数沿父级获得有效值。** 这是资产组合与参数继承，不是 C++ 虚函数继承，更不是网格实例化。

先预测：母材质 Wear=0.2，MI_A 勾选 Wear=0.8，MI_B 不勾选。把母材质默认值改成0.5，A、B 各是多少？如果 A 取消勾选呢？先写在纸上，再看图1。

![图1：母材质默认值与局部覆盖，自绘示意](139-material-inheritance.svg)

图1 左右两个实例均引用母材质；红色线表示 A 自己提供 Wear，蓝色线表示 B 从父级获得值。修改母材质默认值时，只有未覆盖该参数的 B 跟随。这里的色块并非 UE 实测截图。

## 把程序与数据分开（15分钟）

用上课的颜色乘法再增加一项：Output = Tint × (1 − 0.6 × Wear)。这是方便手算的 Unlit 教学磨损，不是物理磨损模型。设 Tint=(0.8,0.5,0.1)，A Wear=0.8，输出 (0.416,0.26,0.052)；B Wear=0.2，输出 (0.704,0.44,0.088)。父级默认值变成0.5 后，A 不变，B 输出 (0.56,0.35,0.07)。A 取消覆盖后也得到后者。注意线性输出不是屏幕 RGB；固定曝光再观察。

现在可以将每种外观理解为同一函数的不同实参。程序本身仍有平台、Pass、Vertex Factory 等编译上下文；同一母材质且静态配置兼容时，普通 scalar/vector/texture 参数差异通常不要求新增静态 shader 变体。不能因此承诺只有一份 GPU 程序、一个 PSO、一次 Draw Call，或者所有纹理均只占一份内存。实例本身及其渲染代理、参数数据、引用的纹理也消耗资源。若实例修改静态开关或编译相关 Base Property，就可能形成额外的 permutation。M08 专门量化这类组合。

举例：1000 个不同 Tint 值、静态配置相同，不意味着 1000 个静态颜色变体；若允许 3 个独立布尔静态开关，最多有 8 种开关组合（不计其他编译维度，实际只看使用与编译策略），这和 1000 个对象是两个不同的数量。

## C++ 类型树不是资产 Parent 链（25分钟）

~~~mermaid
classDiagram
    UObject <|-- UMaterialInterface
    UMaterialInterface <|-- UMaterial
    UMaterialInterface <|-- UMaterialInstance
    UMaterialInstance <|-- UMaterialInstanceConstant
    UMaterialInstance <|-- UMaterialInstanceDynamic
~~~

图2：C++ 类型关系，箭头指向基类。UMaterialInstance 并不继承 UMaterial；两者是 UMaterialInterface 的不同分支。UMaterialInterface 虽然名字含 Interface，却是 UObject 派生的抽象类，而不是 UE 的 UINTERFACE 声明。组件材质槽使用统一的接口类型，所以第135课的 SetMaterial 可以接受 M、MIC、MID，而不要求调用方知道内部是何种资产。

~~~mermaid
flowchart TD
    A["组件槽引用 MI_A"] --> B["查询参数 Wear"]
    B --> C{"当前实例有匹配覆盖？"}
    C -->|有| D["返回当前值"]
    C -->|无| E{"Parent 也是实例？"}
    E -->|是| F["沿父级继续查询"]
    F --> C
    E -->|否| G["基材质的参数默认值"]
    D --> H["有效参数供运行时使用"]
    G --> H
~~~

图3：普通全局参数解析的教学模型，不是逐行调用栈；省略缓存、参数元数据、循环检查、错误和 layer association。覆盖值为0也是有效覆盖，不能写成 if(Value) 决定回退。多级 Parent 中最近的有效覆盖优先；不要构造循环或无限层级。现实实现会缓存数据，不应想象每个像素在 CPU 递归查询 UObject。

在本地 5.8 源码中沿以下位置阅读，路径相对于 Engine/：

| 文件 | 入口与观察目标 |
| --- | --- |
| Source/Runtime/Engine/Public/Materials/MaterialInterface.h | UMaterialInterface、GetScalarParameterValue；查有效值与仅覆盖值的区别，留意参数身份 |
| Source/Runtime/Engine/Public/Materials/MaterialInstance.h | Parent（TObjectPtr）、ScalarParameterValues、VectorParameterValues、Resource、bHasStaticPermutationResource；注意 UPROPERTY 与对象引用 |
| Source/Runtime/Engine/Private/Materials/MaterialInstance.cpp | GetParameterValue、GetMaterial、GetMaterialResource；跟踪有效参数和资源选择，比较 A/B 的资源地址与实际 Shader Map |
| Source/Runtime/Engine/Public/Materials/MaterialInstanceConstant.h；Private/Materials/MaterialInstanceConstant.cpp（同 Engine 模块） | K2_GetScalarParameterValue、ClearParameterValuesEditorOnly：读取有效值与编辑器清除覆盖 |
| Source/Runtime/Engine/Public/MaterialShared.h；Private/Materials/MaterialShared.cpp（同 Engine 模块） | FMaterialResource、FMaterialShaderMap，跟踪到实际平台和质量级别的资源；私有实现以本地版本为准 |

5.8 API 公开了 Parent 指针、参数数组、FMaterialInstanceRenderProxy、GetParameterValue 的参数元数据与 flags、GetMaterialResource 的平台/质量参数，以及静态 permutation 资源字段。GetMaterialResource 与 MIC 清除覆盖的 .cpp 路径已通过 API 核对；其余私有实现没有读取。单独 GetParameterValue 页面不可访问，签名取自类 API。不要擅自修改 Parent、数组或渲染代理内存：资源与 GC、渲染线程的所有权并不等价。父级依赖会影响资产引用与 Cook，实例也不能代替纹理流送或资源释放策略。下一课处理 MID，M07 处理线程边界。

这里有三个不同问题：GetMaterial 返回哪个基材质？GetParameterValue 得到哪个有效参数？GetMaterialResource 在指定平台和质量下选择哪个资源？即使两个实例 GetMaterial 返回同一个 UMaterial，也不能证明它们的静态变体一致；必须观察具体资源与 Shader Map。对普通参数实验，可在 GetParameterValue 下断点，通过 MIC Blueprint getter 触发调用，观察参数身份、flags、Parent 与结果。若未命中先检查缓存、优化、符号与真实调用路径。图中递归只是语义，不是断点必然经过的顺序。

## 在 UE 里验证，而不是背术语（25分钟）

独立测试工程 MaterialLab，两个使用同一 Cube 的 StaticMeshActor，固定相机、曝光、后处理。不使用任何业务项目。新建 M_Surface139，Surface/Opaque/Unlit（传统路径；Substrate 工程按实际支持记录差异）。Vector Parameter Tint 默认线性 (0.8,0.5,0.1,1)，Scalar Parameter Wear 默认0.2。Wear 乘 Constant 0.6，经 OneMinus，再与 Tint 的 RGB 相乘，连接 Emissive。Apply 保存。这里刻意使用 Unlit，排除前两课光照变量。

在 Content Browser 右键 M_Surface139，Create Material Instance 两次，分别命名 MI_A139、MI_B139。在两个实例的 Details 参数列表找到 Wear：勾选 A 并输入0.8；B 保持不勾。将二者分别赋给两个 Cube 的 Element 0。保存所有资产。可参照官方 [创建与使用材质实例](https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.8) 的参数复选框实际截图。

运行时读数 Blueprint（每轮编辑后重新 PIE）：Level Blueprint 分别取两个 Actor 的 Static Mesh Component，Get Material（Element Index=0），Cast To MaterialInstanceConstant，成功后调用该 MIC 的 Get Scalar Parameter Value（Wear），用 Print String 打印 A/B 值；失败时打印实际对象名称。注意不要选择 Material Parameter Collection 的同名节点。这个 getter 的返回数值不表示 GPU 已完成绘制；截图作为独立证据。

| 轮次 | 唯一主动修改 | A/B Wear 预期 |
| --- | --- | --- |
| A | 基线 | 0.8 / 0.2 |
| B | 退出 PIE，母材质 Wear 默认改0.5，Apply 保存 | 0.8 / 0.5 |
| C | 取消 A 的 Wear 覆盖 | 0.5 / 0.5 |
| D | A 勾选 Wear=0 | 0 / 0.5（0 不是缺失） |
| E | 创建 MI_C，Parent 选 MI_A，C 不覆盖；将 B 暂时赋 MI_C | 0 / 0（从最近父实例继承） |
| F | 恢复 B 为 MI_B；把 A 的 Wear 参数值改回0.8，不改静态设置 | 0.8 / 0.5，通常可复用兼容 shader 程序 |

每轮记录两组件实际绑定对象、Parent、复选框、数值日志和固定视角截图；F 可配合第138课同目标同 Pass Platform Stats 和源码资源观察。不要把编译任务数量、Shader Map 指针、材质 UObject 指针和 draw call 数混用。修改母材质图/默认值时编辑器可能重新编译或刷新；本实验不承诺零编辑器编译任务。

<details>
<summary>最小 C++ 读取验证（未编译）</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceConstant.h"

static void Probe139(UStaticMeshComponent* C)
{
    check(IsInGameThread());
    if (!IsValid(C) || C->GetNumMaterials() < 1) return;
    auto* MI = Cast<UMaterialInstanceConstant>(C->GetMaterial(0));
    if (!IsValid(MI)) {
        UE_LOG(LogTemp, Warning, TEXT("M05: slot is not MIC"));
        return;
    }
    const float Wear = MI->K2_GetScalarParameterValue(FName(TEXT("Wear")));
    UE_LOG(LogTemp, Display, TEXT("M05 instance=%s wear=%g"),
        *MI->GetPathName(), Wear);
}
~~~

在测试 Actor 的 BeginPlay 或自建按钮调用两次，分别传 A/B 组件。K2 getter 返回 float，没有单独成功标志；本实验预先确认参数存在。通用诊断应使用带 bool 返回的 GetScalarParameterValue 并核实 FHashedMaterialParameterInfo（包含关联与索引）及查询 flags，不能把0当作失败。API 已核对，代码未编译。

</details>

## 手机和 UI 工程里怎么用（5分钟）

如果 Android 显示错误颜色：第一步打印实际材质槽与参数，不先改 Shader 或 Pak。第二步确认实例 Parent 和贴图依赖在 Cook 中存在，静态配置、Shader Format、质量级别与目标一致。第三步检查光照、曝光、纹理采样和 fallback。若实例数量很多，用 Reference Viewer 查依赖、Size Map 查资产体量（不是实时 GPU 内存），用目标设备 GPU 工具与 Insights 分别测量 CPU 更新、加载与 GPU 时间。不能把复用 shader 当成自动合批。UI 中共享母材质同样能表达多种颜色，但 Material Domain=User Interface 的输出语义不同；M11 再验证。常量实例是预制外观，运行时需要变化的值用 MID，别对 MIC 调 EditorOnly API；在同一实例上变色会影响所有引用它的使用者。

## 复盘（5分钟）

为什么 C++ 类型继承与资产 Parent 是两条关系？为什么 A 的 Wear=0 不应回退？母材质换公式与修改实例普通参数有什么区别？相同母材质是否必然同一个 Shader Map？如果 Android 的 B 不跟随父级，你先打印什么？

验收：至少完成 A–E 的日志与截图；本地源码可用时记录两项断点观察；目标平台和性能实验单独记为已测或待测。用户掌握未确认。下一课 M06：展灯持续变色，是否需要每帧创建新实例？

<details>
<summary>官方资料与核实边界（2026-12-25）</summary>

- [UE5.8 Instanced Materials](https://dev.epicgames.com/documentation/unreal-engine/instanced-materials-in-unreal-engine?lang=en-US)：普通参数、MIC/MID、静态参数的边界。
- [UE5.8 Creating and Using Material Instances](https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.8)：参数节点、实例编辑与覆盖。
- [UMaterialInterface 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInterface?application_version=5.8)、[UMaterialInstance 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstance?application_version=5.8)、[UMaterialInstanceConstant 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceConstant?application_version=5.8)：类关系、参数与 getter。
- [GetMaterialResource 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstance/GetMaterialResource?application_version=5.8)：资源入口、平台/质量级别与源码位置。
- [Master Materials, Material Instances, and Parameters](https://dev.epicgames.com/community/learning/courses/pm/unreal-engine-material-editor-fundamentals-for-game-development/b6Z/unreal-engine-master-materials-material-instances-and-parameters)：Epic Education and Training Staff，2021-04-01，UE4.25 官方课程模块，直接对应母材质与参数工作流；核实页面与作者，未完整播放，未找到高度相关的 5.8 实例内部源码专项官方视频。旧版界面不能当成 5.8 界面。
- GetParameterValue 与 GetScalarParameterValue 的独立 API 页面未能访问；以 5.8 类 API 列出的签名为准。

图为自绘，公式和解析图为教学推导。未读取授权私有源码、未编译 C++、未运行 Blueprint、UE/Android/iOS 或 GPU/Insights 实验。未测性能数字，用户掌握未确认。

</details>

[课程目录](../README.md) · [下一课 · 第 140 课](140-mid-lifetime-and-animation.md)
