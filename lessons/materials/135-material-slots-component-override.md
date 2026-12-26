# 第135课 · M01：假如让你从零发明材质系统

[材质十二课](MATERIAL_SERIES.md) · [上一课：Pak 与资源生命周期](../packaging/134-pak-unmount-lifecycle.md) · UE5.8 · 2026-12-21 · 85 分钟主动学习（编译等待另计）

## 展厅只有一个网格（10分钟）

第134课里，两块展品分别引用旧材质和新材质，卸载容器不会替它们改引用。今天把它们搬进展厅：美术交付一份 Cube，策划希望左边是黄色塑料，右边是黄铜。先不考虑金属感，假设一个红、一个蓝。你准备复制两份网格吗？如果明天展出一千种颜色呢？如果美术修改了 Cube 的倒角，所有副本都得同步？

如果每份网格占 G 字节几何数据，N 种外观复制几何的教学模型就是 N×G；共享几何则是 G 加各外观的绑定成本。真实显存并不一定按这个公式分配（存在资源共享、LOD、缓冲与缓存），这里仅用来发现职责重复。

**本课只学一个概念：将几何、着色规则、组件上的材质绑定分离。** 材质不是贴图的别名：贴图是输入数据，材质规定怎样使用输入参与着色，网格提供形状与 UV，组件负责在场景里选择哪份几何、哪份表面规则。

## 先做一个不会被灯光干扰的实验（15分钟）

新建自己的 Blank C++ 或 Blueprint 工程。创建文件夹 /Game/MaterialLab。将 Engine Content 中的基础 Cube 复制到该文件夹，命名 SM_Exhibit（先在内容浏览器设置显示 Engine Content，不修改引擎资产）。若基础 Cube 开启 Nanite，关闭它并保存，以便之后观察传统静态网格路径。

新建两个独立的 Surface/Opaque/Unlit 材质 M_Blue、M_Red，各把 Constant3Vector 接 Emissive Color，分别设为蓝、红，Apply 并保存。此处用 Unlit 只为了隔离绑定问题，不用于模拟黄铜或 PBR。双击 SM_Exhibit，在 Static Mesh Editor 的 Details → Material Slots，把 Slot 0 的默认材质指定为 M_Blue 并保存。把同一个 SM_Exhibit 拖到关卡两次，确认两者用同一资产且没有组件材质覆盖，命名 A、B。

![图1：几何、默认槽与组件覆盖，自绘非真实界面](135-material-binding.svg)

图1先看中间的 Slot 0：它的蓝色只是资产的默认选择。右侧 A 的红色是组件级覆盖，而 B 回退到蓝色默认。不要把两块色块当作实际 UE 渲染截图。

选中 A，在关卡 Details 的 Static Mesh Component → Materials → Element 0 指定 M_Red；B 不变。观察两边颜色。再将 SM_Exhibit 资产的默认材质改成第三个 M_Green（同样 Unlit），预期 A 保持红、B 跟随绿色。如果 B 实际仍蓝，检查是否曾为它显式赋值 M_Blue；显示蓝并不证明它没有 override。通过属性重置或新建未覆盖的组件作对照。官方 [Using Materials With Static Meshes](https://dev.epicgames.com/documentation/unreal-engine/using-materials-with-static-meshes-in-unreal-engine?lang=de)（5.8 德文页面，含操作图）展示了资产默认与关卡实例赋值的区别；图1是自主绘制的关系图，不是伪造编辑器截图。

## 一辆汽车迫使我们增加一个间接层（15分钟）

Cube 只有一个槽。汽车却可能有车身、玻璃、轮胎三种表面。若网格只允许一份材质，就得拆成多个网格或在着色逻辑中另行编码区域；前者增加对象及管理复杂性，后者可能使不同混合模式、着色规则难以表达。引擎选择把几何按 Section 组织，再让 Section 指向材质槽。

例如一个非 Nanite 教学 LOD 的 Section0（车身前部）→ Slot0；Section1（玻璃）→ Slot1；Section2（车身后部）→ Slot0。若要让车身前后一起换红色，覆盖 Slot0 即可，而不是覆盖 Section2。真实 LOD 的 Section 顺序、数量及槽映射可以变化，不能把 SectionIndex 当作 MaterialIndex。槽名称也可能因重导入变化；在工具里按约定的名称解析、校验 INDEX_NONE 并记录实际映射，不盲写固定数字。

FStaticMeshSection 包含 FirstIndex、NumTriangles、MaterialIndex 等字段；FStaticMaterial 保存默认 UMaterialInterface 引用、槽名称等。前者描述一组几何的绘制范围及材质选择索引，后者是网格资产上的材料绑定元数据。多个 Section 可能使用同一槽，不代表它们一定合并成一次绘制。LOD、Pass、可见性、实例化、渲染路径都可能改变提交次数；M09 再实测。

```mermaid
flowchart LR
    S0["LOD Section 0"] --> I0["Slot 0"]
    S2["LOD Section 2"] --> I0
    S1["LOD Section 1"] --> I1["Slot 1"]
    I0 --> Q{"当前组件有有效覆盖?"}
    Q -->|有| O["组件覆盖材质"]
    Q -->|无| D["网格默认材质"]
    O --> M["UMaterialInterface"]
    D --> M
    I1 --> E["按同样规则独立解析"]
```

图2：普通主材质槽的概念映射，不含 Overlay Material、Nanite 审核、特殊 fallback 和具体实现细节。若 Asset 默认也无有效材质，渲染侧还可能选默认替代材质，不要把 GetMaterial 的返回值必定非空当契约。

## 为什么 SetMaterial 是一个函数，而不只是改数组？（25分钟）

对 C++ 程序员而言最简单的模型，是一个共享资产持有默认表，每个组件拥有稀疏覆盖表。查询某槽：如果存在有效覆盖，采用覆盖；否则查资产默认表。它是引用选择，不是复制材质图或修改参数。两个组件即使有独立覆盖数组，也可能指向同一个 MID，改变该 MID 会影响所有引用者；这正是独立加课 [EX01](EX01-two-cubes-one-material.md) 的反例，M05–M06 再研究实例继承与运行时参数。

但游戏线程的 UObject 不直接等于渲染线程的几何提交状态。假如直接写数组，渲染方仍持有之前的材质信息，GC 和渲染状态更新也可能失去必要的协调。公开旧版本 OverrideMaterials 文档明确有竞态警告。使用 SetMaterial，在本地源码中观察更新引用、材质相关缓存和渲染状态失效/重建的条件，不自行写 OverrideMaterials，也不要为了看到颜色每次 FlushRenderingCommands。区分第123课的 GPU 完成边界：CPU 端 SetMaterial 返回，不等于 GPU 已完成绘制。

源码导航（路径相对 Engine/Source/Runtime/，普通非 Nanite 路径，非实测调用栈）：

| 入口 | 路径 | 断点问题 |
| --- | --- | --- |
| FStaticMaterial、UStaticMesh | Engine/Classes/Engine/StaticMesh.h；Engine/Private/StaticMesh.cpp | 默认绑定从哪里读取？槽名怎样映射？ |
| FStaticMeshSection | Engine/Public/StaticMeshResources.h | 当前 LOD 的 MaterialIndex、FirstIndex、NumTriangles 是多少？ |
| UMeshComponent::SetMaterial | Engine/Classes/Components/MeshComponent.h；Engine/Private/Components/MeshComponent.cpp | 相同指针与不同指针分别走哪些分支？何时标记渲染状态更新？ |
| UStaticMeshComponent::GetMaterial | Engine/Classes/Components/StaticMeshComponent.h；Engine/Private/Components/StaticMeshComponent.cpp | 覆盖存在、不存在、空值与索引越界的区别？ |
| FStaticMeshSceneProxy 构造、DrawStaticElements | Engine/Public/StaticMeshSceneProxy.h；Engine/Private/StaticMeshSceneProxy.cpp | 怎样获得每个 Section 的材质；渲染线程接收什么？ |
| UMaterialInterface、FMaterialRenderProxy | Engine/Classes/Materials/MaterialInterface.h；Engine/Public/Materials/MaterialRenderProxy.h（本地搜索确认） | UObject 侧接口与渲染侧代理如何衔接？ |

```mermaid
flowchart TD
    G["Game Thread: SetMaterial"] --> U["组件的有效材质引用"]
    U --> R["渲染状态更新机制（条件以源码为准）"]
    R --> P["SceneProxy：传统静态网格路径"]
    P --> B["MeshBatch 与材质渲染代理"]
    B --> V["渲染 Pass / RHI / GPU"]
```

图3：职责链，不是 SetMaterial 在同一栈同步调用 DrawStaticElements。5.8 公开 API 确认 GetMaterial 与 SceneProxy 构造、DrawStaticElements 的源码位置；SetMaterial 专页此次只取得 5.5 参考，5.8 内部更新细节需要本地断点。Nanite 有不同代理与材质审核，不用此图推断其精确路径。

## 把猜测变成日志（15分钟）

重新将 SM_Exhibit 默认设蓝，A 与 B 都清除覆盖。Level Blueprint 中引用两个放置的 StaticMeshActor，BeginPlay 获取各自 StaticMeshComponent，使用 Get Material(0) 和 Equal(Object) → Print String，预期开始相同。调用 A 的 Set Material，Element Index=0，Material=M_Red，再比较两个 Get Material；预期不同。Get Static Mesh → Equal(Object) 仍为 true。停止 PIE，不把运行时变更误当成保存资产。第二轮让 B 也使用同一个 M_Red；预期材质对象相同，网格仍相同。

<details>
<summary>C++ 对照探针：放在自建 Actor 的 .cpp，从 BeginPlay 或测试按钮调用</summary>

```cpp
#include "CoreMinimal.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInterface.h"

static void Probe135(UStaticMeshComponent* A,
                     UStaticMeshComponent* B,
                     UMaterialInterface* Red)
{
    if (!IsValid(A) || !IsValid(B) || A == B || !IsValid(Red)
        || !A->GetStaticMesh() || A->GetStaticMesh() != B->GetStaticMesh()
        || A->GetNumMaterials() < 1 || B->GetNumMaterials() < 1)
    {
        UE_LOG(LogTemp, Warning, TEXT("M01 invalid setup"));
        return;
    }
    UMaterialInterface* BeforeB = B->GetMaterial(0);
    if (!IsValid(BeforeB) || BeforeB == Red || A->GetMaterial(0) != BeforeB)
    {
        UE_LOG(LogTemp, Warning, TEXT("M01 reset both to blue first"));
        return;
    }
    A->SetMaterial(0, Red);
    UE_LOG(LogTemp, Display,
        TEXT("M01 SameMesh=%d AChanged=%d BUnchanged=%d SameMaterial=%d"),
        int32(A->GetStaticMesh() == B->GetStaticMesh()),
        int32(A->GetMaterial(0) == Red),
        int32(B->GetMaterial(0) == BeforeB),
        int32(A->GetMaterial(0) == B->GetMaterial(0)));
}
```

调用者通过 UPROPERTY 或 Blueprint 持有三个合法对象；只在 Game Thread 执行。代码预期输出 1,1,1,0，不是编译/运行记录。不要缓存裸指针跨帧用于 GC 后访问。

</details>

| 对照 | A | B | 可证伪证据 |
| --- | --- | --- | --- |
| 资产默认蓝，无覆盖 | 蓝 | 蓝 | 初始 GetMaterial 不同则先查覆盖 |
| 仅 A 覆盖红 | 红 | 蓝 | B 的对象身份变化则检查是否改错资产或存在其它赋值 |
| 默认改绿，A 覆盖红 | 红 | 绿 | B 仍蓝则查其实际覆盖及刷新 |
| B 也绑定红 | 红 | 红 | 颜色一致但对象不同并不证明引用一致 |
| 传统网格多槽实验 | 只换目标槽 | 对照不变 | 按 LOD/Section 验证映射，不只看元素序号 |

Android Development 打包复测：让两个材质通过测试关卡或显式资产引用参与 Cook，确保平台支持所用材质。若 GetMaterial 仍返回红色对象但画面不红，先检查材质输出、实际组件/LOD/Section、渲染路径与 Cook/Shader 日志，不能凭颜色就断定 Pak 故障。若资产加载失败再回到第132课的容器/Package 路径。用 Insights CPU trace 或自有 TRACE_CPUPROFILER_EVENT_SCOPE 对照一次绑定与重复绑定的开销；先完成 shader 编译、固定镜头，分别记录首次与稳定帧，不虚构性能数字；不要每帧替换材质来实现颜色动画。

## 结课（5分钟）

1. 一千种外观需要一千份网格吗？独立的是哪种状态？
2. Section 2 指向 Slot 0 时，SetMaterial(2) 为什么不一定有效？
3. 两组件独立覆盖但同指一个 MID，修改其参数会影响谁？
4. GetMaterial 返回正确，为什么仍不能宣称画面正确或 GPU 已完成？
5. 如果 A 红而 B 蓝，如何通过对象身份与槽映射证伪“复制了几何”的解释？

验收：保留三张前后截图、一次日志、一个 LOD/Section/Slot 对照表，以及 Android 待测项。下一课 M02：同样是黄色，为什么一个像黄铜，另一个像塑料？我们将打开 Default Lit，在固定环境下控制 Metallic 与 Roughness。

<details>
<summary>官方资料和核实边界（2026-12-21）</summary>

- [Static Mesh Editor UI（5.8）](https://dev.epicgames.com/documentation/unreal-engine/static-mesh-editor-ui-in-unreal-engine?lang=en-US)；[Using Materials With Static Meshes（5.8 德文，含官方图）](https://dev.epicgames.com/documentation/unreal-engine/using-materials-with-static-meshes-in-unreal-engine?lang=de)。
- [GetMaterial 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UStaticMeshComponent/GetMaterial?application_version=5.8)、[FStaticMaterial 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStaticMaterial?application_version=5.8)、[FStaticMeshSection 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStaticMeshSection?application_version=5.8)。
- [FStaticMeshSceneProxy 构造（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStaticMeshSceneProxy/__ctor)、[DrawStaticElements（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStaticMeshSceneProxy/DrawStaticElements?lang=en-US)。
- [SetMaterial 5.5](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Components/UMeshComponent/SetMaterial?application_version=5.5)、[OverrideMaterials 5.5](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Engine/Components/UMeshComponent/OverrideMaterials?application_version=5.5)：5.8 专页无法访问，仅作为旧版导航，不冒充5.8实现。
- [Intro to Materials: Overview | Unreal Engine](https://www.youtube.com/watch?v=lngF4VVNER4)（官方频道，2014-03-19，UE4）：材质职责与物理表面概念，下一课亦可参考。未找到高度相关的 5.8 槽位绑定源码官方视频；已核实视频标题、频道、日期和简介，未完整观看，界面勿照搬。

无完整授权引擎源码或设备；调用关系是公开接口支持的架构推导，具体私有实现待本地验证。C++ 未编译，Blueprint、Android 和 Insights 未实测；所有结果为预期，学习掌握未确认。图为自绘，未冒充真实编辑器。

</details>

[课程目录](../README.md) · [下一课 · 第 136 课](136-pbr-metallic-roughness.md)
