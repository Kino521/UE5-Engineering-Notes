# 第 111 课 · 同一块锁扣，为什么在不同 Pass 里画法不同？

[目录](../README.md) · [上一课](110-vertex-factory.md) · [离线实验](../../demos/advanced/111-mesh-pass-processor.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 109 课有了锁扣的索引范围，第 110 课又找到了 UV。现在只差把它交给 GPU 吗？先问一句，这次要的是相机看到的颜色，还是光源视角下的深度？同一份几何能参与不同工作，原来的批次还没有回答这些问题。

![同一组元素在两个阶段分别筛选](../../assets/advanced/111-mesh-pass-processor.svg)

## 一、给每个阶段一张问题单 · 15 分钟

本课限定普通非 Nanite 网格和常规栅格化路径。挑选一个实际启用深度预处理的桌面测试场景。移动端、特殊阴影和不同渲染路径的 Pass 组织会变化。

| 目标 | 需要继续确认的条件 |
|---|---|
| 深度预处理 | 当前深度策略是否收录该几何，是否需要处理遮罩 |
| 不透明 Base Pass | 混合方式、材质着色路径和光照策略是否满足 |
| 阴影深度 | 是否投影、是否进入对应光源的阴影绘制范围 |

例如一块镂空金属板，如果深度阶段完全忽略遮罩，就会把洞也当成遮挡物。材质从 Opaque 换成 Masked，几何顶点没有变化，深度阶段却可能需要额外着色器逻辑。

## 二、沿 AddMeshBatch 看一次取舍 · 20 分钟

在 Runtime/Renderer/Private/BasePassRendering.cpp 搜 FBasePassMeshProcessor::AddMeshBatch，再到 DepthRendering.cpp 搜 FDepthPassMeshProcessor。若当前分支把逻辑拆成 TryAddMeshBatch、Process 等函数，继续跟进去。用同一个代理和 Section 比较两次处理。

~~~mermaid
flowchart TD
 A[网格批次] --> B[当前 Pass 的处理器]
 B --> C{材质和绘制条件允许吗}
 C -->|否| D[此路径不生成命令]
 C -->|是| E[选择着色器和固定状态]
 E --> F[按掩码处理元素]
 F --> G[记录着色器绑定和绘制参数]
 G --> H[进入命令列表或缓存]
~~~

断点里记录 MaterialRenderProxy、VertexFactory 类型、BatchElementMask、实际材质和选中的着色器。材质查找可能走回退路径。只看一个尝试返回失败还不够，应确认上层是否继续尝试其他材质代理。

## 三、掩码到底选中了什么 · 15 分钟

假设教学批次有三个元素，共用相同的材质代理。它们是三段几何，不是第 109 课中两种不同材质硬塞进一个批次。位 0 对应 Elements[0]，十进制 5 的二进制为 101，选中第 0、2 项。

~~~cpp
// 仅用于观察掩码，不代替引擎绘制逻辑。
static int32 CountLabElements(const FMeshBatch& Batch, uint64 Mask)
{
    int32 Selected = 0;
    for (int32 I = 0; I < Batch.Elements.Num() && I < 64; ++I)
        if ((Mask & (uint64(1) << I)) != 0)
            ++Selected;
    return Selected;
}
~~~

在 MeshPassProcessor.h 搜 FMeshPassProcessor::BuildMeshDrawCommands，看它怎样组织逐批次和逐元素数据，再查具体着色器的 GetShaderBindings。此处主要在记录绘制所需的信息。若在这里统计函数进入次数，就把处理器尝试次数错当成了最终硬件绘制次数。

## 四、三次捕获只变一项 · 15 分钟

打开[交互实验](../../demos/advanced/111-mesh-pass-processor.html)，先选掩码 5，再让深度条件失败。模型固定每个被接受的元素在每个启用阶段产生一个候选，忽略缓存和合并。

项目里先固定相机、LOD 和材质，再只切换阴影投射，最后换成有实际镂空的遮罩材质。逐组记录处理器进入、过滤结果、生成命令和图形捕获事件。若断点只在加入场景时命中，后续帧却仍在绘制，下一课就要看缓存里的命令怎样被反复利用。

## 资料与验证范围

[网格绘制管线](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine) · [网格批次](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMeshBatch) · [可见绘制命令](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Renderer/FVisibleMeshDrawCommand)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 命令已经缓存，为什么每帧还在画二十只箱子？](112-mesh-draw-cache.md) · [返回目录](../README.md)
