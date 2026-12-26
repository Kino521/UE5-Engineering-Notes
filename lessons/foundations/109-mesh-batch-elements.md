# 第 109 课 · 一个宝箱分两种材质，到底要画几次？

[目录](../README.md) · [上一课](108-view-relevance.md) · [离线实验](../../demos/advanced/109-mesh-batch-elements.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

宝箱由木板和金属锁扣组成。美术说只有一个模型，性能面板却显示多次绘制。先别急着合材质。把镜头缩到一个 LOD、一个视图和一个普通三角形列表，弄清一段索引如何代表锁扣。

![索引槽位、字节地址与实例分开算](../../assets/advanced/109-mesh-batch-elements.svg)

## 一、纸上切一段索引 · 15 分钟

假设为了演示只保留四个三角形。木板用前两个，锁扣用后两个。顶点缓冲里有 8 个顶点，索引从零开始。每一组三个索引拼成一个三角形。

| 索引槽位 | 内容 | 部件 |
|---|---|---|
| 0 到 2 | 0、1、2 | 木板 |
| 3 到 5 | 2、1、3 | 木板 |
| 6 到 8 | 4、5、6 | 锁扣 |
| 9 到 11 | 6、5、7 | 锁扣 |

锁扣 FirstIndex=6，NumPrimitives=2。读取区间是 [6,12)。若索引宽度为 16 位，第一个索引距缓冲开头 12 字节。不要把 12 填回 FirstIndex。索引槽位 6 里存的是顶点编号 4，这又是第三种数字。

## 二、从 Section 追到描述对象 · 20 分钟

在 Runtime/Engine/Public/MeshBatch.h 并排读 FMeshBatch 和 FMeshBatchElement。从 FStaticMeshSceneProxy::GetMeshElement 或当前分支对应构造函数切入，记录选中的 LOD、SectionIndex、材质代理和索引缓冲。

- FMeshBatch 提供 VertexFactory、MaterialRenderProxy、图元拓扑和参与某些绘制的标记。
- Elements 中的元素描述具体的几何范围、实例和其他逐元素信息。一个批次可以有多个元素，不要只看 Elements[0]。
- FStaticMeshSection 是资源里的分段信息。渲染时不同路径可以选择不同索引缓冲，不能永远靠 Section 数量推断批次数量。

~~~mermaid
flowchart TD
 A[当前 LOD 的几何] --> B[木板 Section]
 A --> C[金属 Section]
 B --> D[材质代理与木板范围]
 C --> E[材质代理与锁扣范围]
 D --> F[按目标 Pass 筛选]
 E --> F
 F --> G[生成合适的绘制命令]
~~~

## 三、只检验明确的直接绘制 · 15 分钟

下面是给调试器对照的范围检查，包含 MeshBatch.h。只适用于已知为 PT_TriangleList、直接索引绘制、无特殊路径的样本。IndexCount 是这份缓冲的索引总数。

~~~cpp
static bool IsLabRangeValid(const FMeshBatchElement& E, uint64 IndexCount)
{
    if (!E.IndexBuffer || E.NumPrimitives == 0) return false;
    const uint64 End = uint64(E.FirstIndex) + 3ull * E.NumPrimitives;
    return End <= IndexCount;
}
~~~

本例把非目标情况排除。真实引擎里 NumPrimitives 为零可能改用间接参数，不能据此判定网格坏了。即使区间未越界，仍需核对拓扑、索引内容、基顶点、有效顶点范围和资源是否仍可用。例如误填 FirstIndex=3，读取两组三角形仍然合法，却会混入木板。

## 四、从几何量回到绘制量 · 15 分钟

打开[交互实验](../../demos/advanced/109-mesh-batch-elements.html)，先让 FirstIndex 为 6，切换索引宽度。再把实例数从 1 调到 10。每个实例的索引范围没变，十个实例理论上要处理二十个三角形。若使用实例化，一次绘制可以覆盖多份实例。

在项目中固定一个普通 LOD 和主视图，记录两段几何在 Base Pass 的实际事件。再查看深度或阴影阶段，比较材质覆盖和筛选。没有进入某个 Pass 也要记下原因。下一课从索引槽位里的顶点 4 出发，找它的位置和 UV 究竟存在哪里。

## 资料与验证范围

[批次描述](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMeshBatch) · [元素字段](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMeshBatchElement?application_version=5.8) · [网格绘制流程](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 拿到顶点编号 4，GPU 怎么找到它的 UV？](110-vertex-factory.md) · [返回目录](../README.md)
