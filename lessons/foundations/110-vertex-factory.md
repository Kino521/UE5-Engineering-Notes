# 第 110 课 · 拿到顶点编号 4，GPU 怎么找到它的 UV？

[目录](../README.md) · [上一课](109-mesh-batch-elements.md) · [离线实验](../../demos/advanced/110-vertex-factory.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

上课锁扣的第一个索引值是 4。假设我把一个顶点缓冲地址交给你，再告诉你“画第 4 号顶点”，你知道该读哪几个字节吗？如果不知道每条记录有多长、UV 在什么位置、字节怎样解释，地址和编号仍然不够。

![相对于当前缓冲起点的 UV 地址](../../assets/advanced/110-vertex-factory.svg)

## 一、从一份故意简单的内存布局开始 · 15 分钟

假设位置是三个 32 位浮点数，UV 是两个 32 位浮点数。交错布局下，每条记录 20 字节，没有填充。位置偏移 0，UV 偏移 12。基顶点、流起点偏移都为 0。

| 属性 | 第 0 号 | 第 1 号 | 第 4 号 |
|---|---:|---:|---:|
| Position 起点 | 0 | 20 | 80 |
| UV 起点 | 12 | 32 | 92 |

把 UV 单独放进另一个紧密排列的缓冲，第 4 号 UV 起点就变成该缓冲内的 32。两个答案都可能正确。关键是地址相对哪块缓冲、使用多大的步长。

## 二、为什么 UE 要有 Vertex Factory · 15 分钟

材质可能同时用于普通静态网格和骨骼网格。它们得到当前位置、切线和纹理坐标的方法不同。若让每一份材质都自己处理所有顶点来源，增加一种几何类型就要改大量材质。Vertex Factory 提供顶点数据来源和配套着色器逻辑，让材质按约定使用这些输入。代价是需要维护不同实现，并考虑相关的着色器编译组合。

~~~mermaid
flowchart TD
 A[静态网格缓冲] --> B[Local Vertex Factory]
 C[蒙皮相关数据] --> D[对应的蒙皮顶点路径]
 B --> E[提供顶点属性与变换]
 D --> E
 E --> F[材质需要的位置和 UV]
~~~

图中共享的是输入语义。实际编译出的着色器和使用的缓冲绑定可以不同。

## 三、把公式对回源码 · 20 分钟

从 Runtime/RenderCore/Public/VertexStreamComponent.h 看 FVertexStreamComponent 的缓冲、Offset、Stride、Type 等字段。再读 Runtime/RenderCore/Public/VertexFactory.h 和 Runtime/Engine/Public/LocalVertexFactory.h 的 FDataType。按当前分支搜索 BindPositionVertexBuffer、BindPackedTexCoordVertexBuffer 和 FLocalVertexFactory::InitRHI。

在 Engine/Shaders/Private 下查 LocalVertexFactory.ush，找到实际取纹理坐标的位置。先判断当前平台和排列使用固定顶点输入还是着色器手动读取。后者要继续看 SRV、索引计算和相应宏。不能看到 C++ 声明就断言当前 GPU 一定按某个输入布局取值。

用下面的独立算式检查实验数据。真实项目的打包格式、流基址和顶点基址都需要另外核对。

~~~cpp
struct FLabVertex
{
    float Position[3];
    float UV[2];
};
static_assert(sizeof(FLabVertex) == 20);
static_assert(STRUCT_OFFSET(FLabVertex, UV) == 12);
const uint64 UVStart = 4ull * sizeof(FLabVertex)
                     + STRUCT_OFFSET(FLabVertex, UV);
~~~

这里故意没有用 FVector，避免把引擎中的双精度类型直接当成三个 float。真实 UV 还可能压成半精度，读对起点但解释错类型同样会花屏。

## 四、为什么第一个顶点看着正常 · 15 分钟

打开[交互实验](../../demos/advanced/110-vertex-factory.html)，交错布局下把错误步长开关打开，先选顶点 0，再选 4。因为 0 乘任何步长都是 0，第一项可能偶然正常。检查顶点 1 和较远位置更容易暴露步长问题。

在测试模型上固定一个 Section，对照图形捕获中的索引、输入格式和 UV 值。若位置正常而纹理拉花，依次验证通道、步长、格式和材质取用的 UV 索引。下一课把顶点来源、材质和索引范围交给一个具体 Pass，看它怎样决定要不要画。

## 资料与验证范围

[顶点工厂](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FVertexFactory) · [顶点流描述](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FVertexStreamComponent) · [本地顶点数据](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FLocalVertexFactory/FDataType)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 同一块锁扣，为什么在不同 Pass 里画法不同？](111-mesh-pass-processor.md) · [返回目录](../README.md)
