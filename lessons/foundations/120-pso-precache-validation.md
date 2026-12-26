# 第 120 课 · 预缓存开了，第一次打开宝箱为什么还会卡？

[目录](../README.md) · [上一课](119-graphics-pso.md) · [离线实验](../../demos/advanced/120-pso-precache-validation.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

大厅里同一只宝箱显示一百次都正常，第一次点开预览却停了一下。你已经启用了 PSO Precaching。先在时间线上画三根线，什么时候提出了这份管线请求，什么时候准备完成，什么时候第一次需要它？其中一根线可能根本不存在。

![先检查请求，再计算就绪缺口](../../assets/advanced/120-pso-precache-validation.svg)

## 一、把“没有命中”拆开 · 15 分钟

在支持验证的 Development 测试构建里检查目标 RHI 和项目是否实际启用了 PSO 预缓存。按 Epic 的验证说明，可在启动前配置以下变量，再用 stat PSOPrecache 观察。详细记录有额外开销，性能基线另行采集。

~~~ini
[ConsoleVariables]
r.PSOPrecache.Validation=2
~~~

| 统计 | 先问的问题 | 下一步 |
|---|---|---|
| Missed | 需要的可跟踪组合没有被预先覆盖吗 | 比较预收集与实际绘制状态 |
| Too late | 已排队，但首次需要时还未完成吗 | 查请求时机、排队和完成时间 |
| Untracked | 这一路径是否参与了相应跟踪 | 查支持范围、验证设置与调试信息 |

这些统计不能直接换算成停顿次数。某个组件可能推迟显示或采用替代策略。既要看 CPU 等待，也要测可见内容何时完整，不能让卡顿变成缺物体还当作优化成功。

## 二、让同一个请求跑两遍 · 15 分钟

第一轮在 20 ms 发起，排队 30 ms，创建耗时 40 ms，完成于 90 ms。若预览在 70 ms 就需要它，差 20 ms。第二轮让请求提前到 0 ms，其他条件不变，恰好在 70 ms 完成。现实中还要留出波动余量。

~~~mermaid
flowchart TD
 A[首次需要一份完整 PSO] --> B{验证覆盖该路径吗}
 B -->|否| C[检查跟踪范围]
 B -->|是| D{匹配的请求已排队吗}
 D -->|否| E[核对遗漏的状态组合]
 D -->|是| F{需要前已完成吗}
 F -->|否| G[查排队和创建时间]
 F -->|是| H[查其他卡顿来源]
~~~

## 三、沿组件收集到实际绘制 · 20 分钟

在 Runtime/Engine 下从 UPrimitiveComponent::PrecachePSOs、CollectPSOPrecacheData 等符号寻找项目分支的入口。记录组件材质、顶点工厂、Pass 与启动时间。再到 Renderer 的具体 Mesh Pass Processor，比较预收集路径与第 111 课实际 AddMeshBatch 路径。最后在 PipelineStateCache 的请求与完成点对齐时间。

当验证提供 Shader-only、Minimal 和 Full 等不同层次时，先比较同一绘制对应的信息。若着色器层已覆盖、完整状态遗漏，优先核对第 119 课的目标格式、采样数和其他状态，不要第一反应就重新 Cook 所有材质。

用 Insights 查 PSOPrecache 相关事件和预览首次使用的帧。以下伪代码用于整理单个请求，时间单位必须一致。

~~~text
ready = request + queue + creation
gap = max(0, ready - first_use)
~~~

gap 是就绪缺口，并不等于游戏线程必然阻塞的时长。若根本没找到匹配请求，别把 request 填成 0 来算。

## 四、用反例选择修改方向 · 15 分钟

打开[交互实验](../../demos/advanced/120-pso-precache-validation.html)，分别切换未跟踪、未请求和已请求。只移动首次使用时间，观察 Missing 类问题能否靠多等一秒解决。若请求存在却晚到，再分别减排队时间和提前请求。

在同一测试路线比较原方案与提前准备版本。记录预览首帧、完整显示时点、编译并发开销和峰值内存。若有一组稳定复现的组合始终没有被自动收集，下一课用实际游戏路径采集补充证据。

## 资料与验证范围

[PSO 预缓存与验证](https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine?application_version=5.8) · [Timing Insights](https://dev.epicgames.com/documentation/unreal-engine/timing-insights-in-unreal-engine) · [绘制管线](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 着色器已经打进包，怎样把第一次绘制的等待提前？](121-shader-compilation-pso.md) · [返回目录](../README.md)
