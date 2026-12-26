# 第 108 课 · 主相机看得到宝箱，小地图里为什么没有？

[目录](../README.md) · [上一课](107-primitive-scene-proxy.md) · [离线实验](../../demos/advanced/108-view-relevance.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 107 课的宝箱代理已经存在。主相机拍得到，正上方的 SceneCapture2D 却只拍到地面。有人怀疑代理没创建。假如真是同一场景里的同一个组件，更有价值的线索是两个视图到底在哪一步分开了。

![只观察捕获视图中的一个颜色目标](../../assets/advanced/108-view-relevance.svg)

## 一、把一个“可见”拆成三张检查单 · 15 分钟

| 问题 | 要看什么 |
|---|---|
| 这个视图考虑它吗 | 包围盒、视锥、距离、隐藏和仅显示列表 |
| 这个图元对当前视图有哪些贡献 | FPrimitiveViewRelevance 的位标记 |
| 它最终给这个目标写了颜色吗 | Pass 筛选、深度测试、捕获源和输出 |

先把捕获源设成能看清场景颜色的模式，把宝箱放在无遮挡处，确保捕获真的更新。若渲染目标还保存着昨天的图像，再仔细地检查可见性也不会改变它。

## 二、跟着视图参数走 · 20 分钟

在 Runtime/Renderer/Private/SceneVisibility.cpp 从 InitViews 相关代码开始，搜索 PrimitiveVisibilityMap、PrimitiveViewRelevanceMap，以及调用 GetViewRelevance 的地方。按实际分支的并行任务继续追。打开 Runtime/Engine/Public/PrimitiveViewRelevance.h，先挑下面几位观察。

- bDrawRelevance 表示图元对该视图的常规绘制相关性。
- bStaticRelevance 与 bDynamicRelevance 分别描述静态和动态元素的相关性，两者可以同时成立。
- bShadowRelevance 另行表达阴影相关性。仅检查主画面是否显示不足以推断所有阴影行为。

这些信息会被不同阶段消费。不要假定每次每个视图都必定运行一次相同的虚函数。某个图元若已被早期过滤，断点可能根本进不去。

~~~mermaid
flowchart TD
 A[同一场景代理] --> B[主相机的候选判断]
 A --> C[捕获视图的候选判断]
 B --> D[各自的相关性与可见数据]
 C -->|保留| D
 C -->|过滤| E[检查捕获列表与范围]
 D --> F[静态元素选择]
 D --> G[动态元素收集]
 F --> H[按目标 Pass 继续筛选]
 G --> H
~~~

## 三、移动物体一定走动态收集吗 · 15 分钟

在普通静态网格代理上分别找 DrawStaticElements 和 GetDynamicMeshElements。前者可在代理加入场景时登记可复用的批次；后者按需要为视图收集临时批次。网格组件能移动与每帧重新描述所有三角形是不同问题。观察游戏视图与编辑器选中、线框等显示模式的差别。

下面是阅读动态收集函数时可加入的调试片段，沿用该函数的 Views 和 VisibilityMap 参数。只在过滤到目标代理后使用，避免每个物体每帧刷屏。

~~~cpp
for (int32 I = 0; I < Views.Num() && I < 32; ++I)
{
    if ((VisibilityMap & (1u << I)) == 0) continue;
    UE_LOG(LogTemp, Display, TEXT("dynamic view index=%d"), I);
}
~~~

这里的位索引只对应本次传入的 Views。主相机和独立 SceneCapture 可能属于不同 ViewFamily，两次调用都可以是索引 0。不能把第二个窗口固定解释为 bit 1。静态路径未进入该函数也不代表没绘制。

## 四、用一次遮挡排除错误推断 · 15 分钟

打开[交互实验](../../demos/advanced/108-view-relevance.html)，先关闭捕获候选，再恢复候选并关闭动态路径。只要静态路径仍能提供批次，示例中仍有提交候选。最后打开深度遮挡，观察“有批次”和“有颜色”的差异。

实操依次修改捕获范围、Hidden Actors、显示设置，再放一块遮挡板。每次只做一个改变，记录第一个消失的证据。对比主相机与捕获输出。若已经拿到一个 FMeshBatch，为什么它仍不等于恰好一次 Draw Call？

## 资料与验证范围

[视图相关性](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimitiveViewRelevance) · [代理查询](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FPrimitiveSceneProxy/GetViewRelevance) · [网格绘制流程](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 一个宝箱分两种材质，到底要画几次？](109-mesh-batch-elements.md) · [返回目录](../README.md)
