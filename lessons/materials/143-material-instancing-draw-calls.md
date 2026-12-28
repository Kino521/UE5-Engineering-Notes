# 第143课 · M09：一千个立方体共用材质，绘制次数会是多少？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M08](142-static-switch.md) · [第135课 Section 与 Slot](135-material-slots-component-override.md) · [第141课渲染侧更新](141-material-parameter-render-thread.md)

UE5.8 · 2026-12-28 · 85 分钟主动学习，编译及打包等待另计。

## 展厅里突然多了一千块展牌（10 分钟）

昨天两块展牌共用母材质，但静态开关选择可能不同。今天策划要铺一整面展墙：40 列、25 行，1000 个相同的 Cube。每块都使用 M_Sign142 的简化白色版本。请先写下你的预测：1000 个 Actor 是不是 1000 次绘制？都用一个材质，是不是只有一次？如果其中 500 个变蓝，另外 500 个变红，是否必须复制网格？

先限定一个视图、一个普通光栅化 Pass、同一 LOD、每个网格一个 Section、全部可见。假想没有任何合并，一块牌提交一条绘制，则有 1000 条。现在让 GPU 在一条理想的实例化绘制中重复使用同一份索引和顶点数据，只需输入 1000 份变换。这里变换不同，几何与着色程序却相同。

**本课核心：Draw Call 的合并依据是某个 Pass 内的绘制状态与资源绑定是否兼容，而不是材质名相同或 Actor 数量相同。**

![图1：三种理想的提交方式，中文自绘示意](143-draw-command-groups.svg)

图1 的方块代表实例，数字仅为单 Pass 简化模型，不能拿来预测整帧 RHI 统计。三个方案都仍需处理可见几何及其覆盖的像素；合并不会自动减少像素着色工作。

## 如果你来设计 DrawIndexed 的参数（15 分钟）

第135课把几何、材质槽与组件分开；第139课复用程序而区分参数；第141课解释了材质 uniform 缓存。现在把三个结论合在一起：GPU 既需要几何的 IndexBuffer、Vertex Streams、索引范围，也需要 Pass 的 Shader、PSO、纹理、Uniform Buffer 等绑定。即使 Shader 字节码相同，两个不同的材质实例也可能绑定不同的参数资源。PSO 相同只是条件之一，不是所有资源都相同的证明。

~~~text
教学伪代码（非 UE/RHI API）：
DrawIndexed(mesh, materialBindings, transformA)
DrawIndexed(mesh, materialBindings, transformB)

InstancedDrawIndexed(mesh, materialBindings, transforms[A, B])
~~~

为什么不同的变换能放进同一条实例化绘制？Shader 可以利用实例索引找到各自的变换或实例数据，不必为每个物体换一套绑定。UE 的传统网格绘制也在支持 GPU Scene 的平台上利用 primitive 索引访问对应数据。只在支持的路径下成立，不假设所有 Android GPU 使用相同实现。

反例：两个 Actor 都用同一母材质，却各自创建一个 MID 并改 Tint，即使值相同也不能保证参数资源身份相同。对普通网格可研究 Custom Primitive Data；对 ISM 中独立实例则研究 Per Instance Custom Data，把需要变化的数据放在与实例索引关联的数据中，而不是创建一千份 MID。ISM 的材质、碰撞设置等多为组件级属性，不能把它直接当成一千个具有独立 Gameplay 生命周期的 Actor。选中、移除实例的索引管理也需要自己的业务协议。

## 源码：从一块展牌走到一条提交（25 分钟）

UE5.8 Epic 的 Mesh Drawing Pipeline 文档明确把 FMeshBatch 与具体 Pass 解耦，再由 FMeshPassProcessor 生成 FMeshDrawCommand。后者靠近 RHI，记录绘制所需状态。缓存命令、可见性过滤、排序、实例合并属于渲染器组织工作；不是 UMaterial::Draw。

~~~mermaid
flowchart TD
    A["UStaticMeshComponent 或 ISM"] --> B["FPrimitiveSceneProxy"]
    B --> C["FMeshBatch：网格与材质引用"]
    C --> D["FMeshPassProcessor：按 Pass 筛选与选择 Shader"]
    D --> E["FMeshDrawCommand：绘制参数和绑定"]
    E --> F{"本路径支持合并且状态兼容？"}
    F -->|是| G["实例化提交候选"]
    F -->|否| H["保留独立绘制"]
    G --> I["RHI 命令"]
    H --> I
    I --> J["GPU 执行"]
~~~

图2：传统非 Nanite 网格的职责关系，不是逐帧固定调用栈；缓存路径可在加入场景时准备命令，动态路径按视图生成批次。现代间接绘制、实例剔除和移动路径细节依本地分支。

在 Rider 里按表顺序查找符号，路径以 Engine/Source/Runtime/ 为根。优先从可验证的公开头文件跳转实现，而不是背函数名。

| 文件 | 入口与观察目标 |
| --- | --- |
| Engine/Classes/Components/InstancedStaticMeshComponent.h | UInstancedStaticMeshComponent::AddInstance、SetNumCustomDataFloats、SetCustomDataValue：一份组件持有多个实例的数据 |
| Engine/Private/InstancedStaticMesh.cpp | AddInstance：局部/世界变换、实例索引、数据变更及通知；实现细节本地确认 |
| Engine/Classes/Engine/InstancedStaticMesh.h | FInstancedStaticMeshRenderData：渲染代理相关顶点工厂资源 |
| Renderer/Public/MeshPassProcessor.h | FMeshDrawCommand::MatchesForDynamicInstancing、GetDynamicInstancingHash、FMeshDrawShaderBindings::MatchesForDynamicInstancing：记录比较对象的 ShaderBindings、CachedPipelineId、IndexBuffer、FirstIndex、NumInstances |
| Renderer/Private/MeshPassProcessor.cpp | 搜索上述匹配与 SubmitDraw：观察状态检查与最终提交，私有实现本地确认 |
| Engine/Private/StaticMeshSceneProxy.cpp | 搜索 DrawStaticElements / GetDynamicMeshElements，观察当前 LOD、Section 与材质绑定，私有实现本地确认 |

做三次断点观察。先在 AddInstance 确认第1000个实例是否属于同一个组件，而不是第1000个 UObject。再在匹配入口观察相同网格、不同 MID 的两个命令：比较资源绑定而不是只比较 Shader 名。最后定位 SubmitDraw，看 NumInstances 与相关间接参数。若优化构建中断点不可用，用带符号编辑器或图形捕获；若该路径没有经过此匹配函数，不得反推“没有合并”。日志可辅助确认实际命令组织。GPU Scene 与缓存路径支持情况是条件；不要为追求合并关闭正确的材质功能。

## 让预测接受实测（25 分钟）

独立测试工程，复制相同布局到几个测试关卡，避免同时保留四组网格。用非 Nanite Cube（确认 LOD0 一个 Section，单槽）、Surface/Opaque/Unlit 材质 M_Wall143：Vector Parameter Tint 的 RGB 接 Emissive。关闭测试组件碰撞，先关闭 Cast Shadow，不生成静态光照；固定相机、曝光、分辨率、渲染路径、质量级别、可见布局和 LOD，避免遮挡差异。相机对着 40×25 展墙，确认全部位于视锥中。每次启动等编译与资源流送稳定再采样。用同一个独立相机和地图背景。

**Blueprint 实验 B 与 C**：新建 BP_Wall143，添加 Instanced Static Mesh Component，选择同一个 Cube 和 M_Wall143，关闭碰撞及阴影。BeginPlay 连接 For Loop（0–999），每次 Make Transform：Location X = (Index % 40) × 120，Y = (Index / 40 的整数商) × 120，Z = 0，Rotation = 0，Scale = 1；调用组件的 Add Instance，World Space 关闭。仅在 BeginPlay 执行一次，记录 Get Instance Count，预期1000。相机从上方观察 XY 平面。B 使用两组 ISM 时按行奇偶分配（每组500）；把第二组材质设为不同 MIC。C 则只用一组 ISM，共享一个材质。

<details><summary>等价最小 C++ 与独立颜色扩展</summary>

~~~cpp
#include "CoreMinimal.h"
#include "Components/InstancedStaticMeshComponent.h"

// 放入自己的 Actor .cpp，在 BeginPlay 传入空的、已注册且已配置 Mesh 的 ISM。
// 只用于独立实验，不清空生产组件。
static void FillWall143(UInstancedStaticMeshComponent* Wall)
{
    check(IsInGameThread());
    if (!IsValid(Wall) || !Wall->GetStaticMesh() ||
        Wall->GetInstanceCount() != 0)
    {
        return;
    }
    Wall->SetNumCustomDataFloats(1);
    for (int32 I = 0; I < 1000; ++I)
    {
        const FVector P((I % 40) * 120.0, (I / 40) * 120.0, 0.0);
        const int32 Index = Wall->AddInstance(FTransform(P), false);
        if (Index == INDEX_NONE)
        {
            UE_LOG(LogTemp, Warning, TEXT("AddInstance failed at %d"), I);
            break;
        }
        // 教学初始化；避免每次都强制标记整组渲染状态。
        const bool bOK = Wall->SetCustomDataValue(
            Index, 0, (I / 40) % 2 ? 1.f : 0.f, I == 999);
        if (!bOK)
        {
            UE_LOG(LogTemp, Warning, TEXT("Custom data failed at %d"), I);
            break;
        }
    }
    // 即使中途退出也标记最终状态；批量接口及实际刷新成本需测量。
    Wall->MarkRenderStateDirty();
    UE_LOG(LogTemp, Display, TEXT("Wall143 instances=%d"),
        Wall->GetInstanceCount());
}
~~~

纯蓝图可以在循环前 Set Num Custom Data Floats=1，Add Instance 返回 Index 后接 Set Custom Data Value（Custom Data Index=0，值为行奇偶）；仅最后一次标记 dirty，出错时重新初始化独立测试组件。C 的扩展材质 M_Wall143_Data 使用 PerInstanceCustomData（索引0）作为 Lerp 红/蓝的 Alpha，输出 Emissive。若当前编译路径要求 VertexInterpolator，先将该值传递到像素阶段再连接 Lerp，并核对 Material Editor 的 Platform Stats。该值属于实例数据，不是每个实例各自的 MID。若目标不支持此方案，保留两组 ISM 对照。不要把每帧重建1000实例作为常规动画方案。

</details>

建立如下对照，A0 与 A1 只改变 MID 身份或绑定；B 与 C 改变实例组织；D 单独使用两 Section 的自制非 Nanite 网格，控制几何总量。可先用20个样品验证布置，之后再扩到1000。

| 组 | 操作 | 预期（不是测量值） | 证伪证据 |
| --- | --- | --- | --- |
| A0 | 1000 普通 StaticMeshActor，全部同一材质对象 | 支持动态合并时可能已明显少于1000 | 关闭动态合并仍出现同样的组数：需查其他提交路径 |
| A1 | A0 每组件初始化一个独立 MID，Tint 值相同 | 材质绑定差异可能降低 Base Pass 合并率 | 捕获仍能合并：记录实际绑定和优化路径，不把 MID 当绝对障碍 |
| B | 两个 ISM，每组500，同一几何、红蓝 MIC | 组件级绑定分组 | 不同 Pass、LOD、剔除或后端导致分裂 |
| C | 一个 ISM，1000 实例，共享一份材质；扩展时用实例数据显示红蓝 | 可减少对象及提交开销；需验证颜色 | 颜色错、实例数错或画面缺失，性能对照无效 |
| D | C 改为两个 Section，先同 Slot 再不同 Slot | Section 与材质槽是不同维度 | 捕获发现额外 Pass 或 Section 合并，记录真实几何及状态 |

第一步用 stat unit、stat RHI、stat SceneRendering、stat InitViews 看全帧统计。第二步在支持的测试路径记录 r.MeshDrawCommands.LogDynamicInstancingStats 1 的输出；记录 r.MeshDrawCommands.DynamicInstancing 当前值，仅在独立 Development 工程分别测试 0/1，之后恢复原值。此开关是动态合并诊断，不是关闭所有 ISM 绘制的开关。第三步在可用的 GPU 捕获工具里选取 Base Pass、Depth Prepass、Shadow Pass（若开启）分别核对实际 draw/indirect draw 事件、instance count、绑定资源；若移动后端统计或捕获不可用则注明未取得，不拿全局 RHI 计数当 Base Pass 次数。

每组稳定后记录连续120帧或等长稳定窗口，至少重复3轮；报告中位数与较慢帧（如 p95），记录工具和口径，别把计数下降当作相同比例的 FPS 提升。先做 PC Development，后在同一 Android 机型固定渲染后端、温度和分辨率，检查 Vulkan/ES 目标支持。单独计量初始化、稳定帧、实例更新成本。Insights 可区分 Game/Render/RHI 的工作，GPU 时间不可用时不要填零。

| 组 / 平台 / 渲染路径 | 实例数 / 可见 Section | Base Pass draw（捕获） | Depth / Shadow | 全帧 RHI draw | Game / Draw / GPU ms | 证据链接 |
| --- | --- | --- | --- | --- | --- | --- |
| A0 | 待测 | 待测 | 待测 | 待测 | 待测 | |
| A1 | 待测 | 待测 | 待测 | 待测 | 待测 | |
| B | 待测 | 待测 | 待测 | 待测 | 待测 | |
| C | 待测 | 待测 | 待测 | 待测 | 待测 | |
| D | 待测 | 待测 | 待测 | 待测 | 待测 | |

## 回到手机：少一半 draw，为何帧率不变？（10 分钟）

假设 A0 比 C 有更多 CPU 提交工作，但二者覆盖同样多的屏幕像素、执行同样昂贵的 Shader。如果设备主要瓶颈在 GPU，减少 Draw Call 可能并不能显著缩短帧时间。另一个代价是实例数据更新、剔除和组件级管理。大量静态物件可考虑 HISM 的层级结构；频繁移动实例先量 ISM 更新开销。不能把普通非 Nanite 路径的经验机械推广到 Nanite、透明排序、阴影、立体视图或所有移动平台。

如果包内模型正确而颜色异常，先核对材质槽、目标 Shader 编译结果、每实例自定义数据数量和索引，再查 Cook 与容器；Pak 中有资产不等于 Shader 可用。不要误把 UMG 的 Slate batching 当作同一套 MeshDrawCommand 机制。

**复盘与作业**：画出“1000个对象→单 Pass 的兼容组→实例化绘制”的关系，并保留 A0/C 的截图、两组计数以及实际调用栈。回答：1）为什么同一母材质不保证合并？2）为什么同一个 Slot 能被多个 Section 使用？3）为什么关闭主 Pass 的合并不等于每帧只多1000次 draw？4）减少 CPU draw 提交但 GPU 时间不变时下一步测什么？下一课 M10 将单独区分首次进入与稳定帧、覆盖率和着色成本。

<details><summary>官方资料与验证边界（2026-12-28）</summary>

- [Mesh Drawing Pipeline UE5.8](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine?application_version=5.8)：命令生成、缓存、动态实例化、诊断 CVar。
- [Instanced Static Mesh Component UE5.8](https://dev.epicgames.com/documentation/unreal-engine/instanced-static-mesh-component-in-unreal-engine?application_version=5.8)：ISM/HISM、组件属性、实例数据。
- [UInstancedStaticMeshComponent UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UInstancedStaticMeshComponent?application_version=5.8) 与 [AddInstance UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UInstancedStaticMeshComponent/AddInstance?application_version=5.8)：公开函数签名与源码位置。
- [FMeshDrawCommand UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Renderer/FMeshDrawCommand?application_version=5.8) 与 [FMeshDrawShaderBindings UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Renderer/FMeshDrawShaderBindings?application_version=5.8)：绑定匹配和命令提交。独立 MatchesForDynamicInstancing 页面未取得，用类 API 核对。
- [Stat Commands UE5.8](https://dev.epicgames.com/documentation/unreal-engine/stat-commands-in-unreal-engine?application_version=5.8)。
- [Refactoring the Mesh Drawing Pipeline | Unreal Fest Europe 2019](https://www.youtube.com/watch?v=UJ6f1pm_sdU)：Unreal Engine 官方频道 2019-05-20，Nick Penwarden 讲 UE4.22 的网格管线重构与自动实例化。与本课设计历史直接相关，但不作为5.8实现证明；已核实视频标题、频道与简介，未完整播放。

公开文档/API 已核实；未逐行读取授权引擎源码，私有路径为导航入口。所有图、数值模型均为教学示意；未编译 C++、运行 Blueprint、捕获 GPU 或进行 Android 真机验收。用户掌握状态未确认。

</details>
