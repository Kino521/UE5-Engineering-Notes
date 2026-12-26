# 第 107 课 · 宝箱已经移动，渲染线程为什么还要一份代理？

[目录](../README.md) · [上一课](106-ci-buildgraph.md) · [离线实验](../../demos/advanced/107-primitive-scene-proxy.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

前面的背包课都在看屏幕上的小图标。现在关掉 UI，往关卡里放一个普通的非 Nanite 宝箱模型。你在游戏线程把它挪到右边，渲染侧却可能还在处理较早的一帧。如果渲染代码直接问 Actor 当前坐标，读到更新的值就是好事吗？

![包围盒与绘制位置来自同一版吗？](../../assets/advanced/107-primitive-scene-proxy.svg)

## 一、让两个线程同时读写一只宝箱 · 15 分钟

假设游戏逻辑在第 8 帧把宝箱从 X=0 挪到 X=100，并替换了网格。渲染任务已经依据旧包围盒判断过可见性，接着又直接去组件上读新网格。现在它混用了两个时刻的数据。更糟的是，游戏线程还可以在此时注销组件。

| 对象 | 本课重点观察 | 不应承担的职责 |
|---|---|---|
| UStaticMeshComponent | 游戏侧资源选择、变换和注册 | 供任意渲染任务无同步地读取 |
| FPrimitiveSceneProxy 的具体实现 | 渲染侧描述和对渲染资源的引用 | 每次绘制都去 Actor 取业务状态 |
| FPrimitiveSceneInfo | 渲染场景维护的索引、缓存等关联信息 | 充当可随意修改的游戏对象 |

代理让两边按各自的进度工作。代价是需要明确传什么、何时传、旧资源何时可释放。它也不等于把整张网格和所有纹理复制一次，重型资源可以由符合生命周期约束的渲染对象提供。

## 二、追踪一个组件怎样进入场景 · 20 分钟

在 Development Editor 的空关卡放一个有有效网格、可见且可移动的普通 StaticMeshComponent。关闭该测试资产的 Nanite 路径，使用单一不透明材质。先从注册阶段打断点，等画面已经稳定才开始查，可能错过创建时机。

~~~mermaid
flowchart TD
 A[游戏线程注册组件] --> B[创建渲染状态]
 B --> C{能生成有效代理吗}
 C -->|否| D[检查网格和注册条件]
 C -->|能| E[构造场景代理]
 E --> F[向渲染场景交接]
 F --> G[建立场景关联]
 H[后续变换变化] --> I[更新渲染侧变换]
 I --> G
~~~

在 Runtime/Engine/Private/Components 搜 UPrimitiveComponent::CreateRenderState_Concurrent 和 UStaticMeshComponent::CreateSceneProxy。再去 Runtime/Renderer/Private 搜 FScene::AddPrimitive、FPrimitiveSceneInfo。观察创建代理时复制了哪些值，哪些成员引用已有资源，以及哪里开始排入渲染侧工作。新分支可能使用批处理入口，按调用栈追到实际实现。

函数名里的 Concurrent 不能作为“现在就在渲染线程”的判断依据。记录调用线程、组件完整路径和实际代理类型。若没走到预期的 FStaticMeshSceneProxy，先核对所用渲染路径。

## 三、只改变一个量 · 15 分钟

在测试 Actor 的一次性输入响应里调用以下代码。ChestMesh 是已注册的可移动 UStaticMeshComponent，包含 Components/StaticMeshComponent.h。

~~~cpp
if (IsValid(ChestMesh) && ChestMesh->IsRegistered())
{
    const FVector Before = ChestMesh->GetComponentLocation();
    ChestMesh->AddWorldOffset(FVector(100, 0, 0));
    UE_LOG(LogTemp, Display, TEXT("frame=%llu X %.1f -> %.1f"),
        static_cast<unsigned long long>(GFrameCounter),
        Before.X, ChestMesh->GetComponentLocation().X);
}
~~~

在 MarkRenderTransformDirty、SendRenderTransform_Concurrent 和场景更新变换的位置观察。再单独换一份不同的静态网格，对比 MarkRenderStateDirty 与代理重建。普通变换更新通常可以沿用代理，而结构变化可能要求重新创建。不要为了消除一帧差异就每帧强制同步或重建全部状态。

## 四、让延迟成为可解释的数据 · 15 分钟

打开[交互实验](../../demos/advanced/107-primitive-scene-proxy.html)，先把游戏侧改为 100，渲染侧保留上一版。再切换成直接偷读新位置，观察旧包围盒与新位置何时不一致。模型只演示先后关系，真实渲染流水线的延迟并非固定一帧。

记录“组件已更新、代理收到更新、相机看到了它”三个事实。前两个都成立，为什么屏幕仍然可能没有这只箱子？下一课看每个视图如何决定它是否参与绘制。

## 资料与验证范围

[多线程渲染](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine) · [创建场景代理](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UStaticMeshComponent/CreateSceneProxy) · [组件渲染状态](https://dev.epicgames.com/documentation/unreal-engine/components-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 主相机看得到宝箱，小地图里为什么没有？](108-view-relevance.md) · [返回目录](../README.md)
