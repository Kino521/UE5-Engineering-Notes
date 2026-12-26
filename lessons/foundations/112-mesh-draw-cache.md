# 第 112 课 · 命令已经缓存，为什么每帧还在画二十只箱子？

[目录](../README.md) · [上一课](111-mesh-pass-processor.md) · [离线实验](../../demos/advanced/112-mesh-draw-cache.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

场景里有二十只一模一样的宝箱。第 111 课的处理器断点只在开始时集中命中，图形捕获里每一帧却仍然有宝箱。随后你把每只箱子的材质换成独立的动态实例，CPU 构建次数变化不大，绘制次数却上去了。

![把构建次数和提交次数分开](../../assets/advanced/112-mesh-draw-cache.svg)

## 一、把两个节省目标分开算 · 15 分钟

假设同一个 Pass 里有 20 份稳定描述，连续可见 60 帧。每一份恰好有一个有效元素。以下只计算理想化的构建和提交次数，包含首次建立命令的成本。

| 策略 | 60 帧累计构建 | 60 帧累计提交 |
|---|---:|---:|
| 每帧构建，独立提交 | 1200 | 1200 |
| 只构建一次，独立提交 | 20 | 1200 |
| 只构建一次，合为一组 | 20 | 60 |
| 只构建一次，分为四组 | 20 | 240 |

缓存让下一帧不用从头计算稳定的绘制描述。实例合并把兼容的可见绘制组合起来。即便最后只有一组，二十只箱子仍要参与几何处理，像素开销也不会自动变成原来的二十分之一。

## 二、为什么还要有可见命令 · 15 分钟

查看 Runtime/Renderer 下的 MeshPassProcessor.h，分别查 FMeshDrawCommand 和 FVisibleMeshDrawCommand。前者记录绘制需要的状态与参数，后者用于组织当前可见命令及相关排序等信息。镜头转向墙壁时，原来缓存的描述可能仍在，但它不必继续进入这台相机的有效绘制集合。

~~~mermaid
flowchart TD
 A[场景加入或状态失效] --> B[为支持缓存的 Pass 建立命令]
 B --> C[稳定命令缓存]
 D[当前视图可见性] --> E[筛选可见命令]
 C --> E
 F[按帧生成的命令] --> G[排序和提交准备]
 E --> G
 G --> H{满足实例合并条件吗}
 H -->|是| I[分组提交]
 H -->|否| J[独立提交]
~~~

不是所有静态批次都可缓存最终命令。处理器在构建阶段读取的数据都是潜在依赖。如果绑定的是稳定缓冲的引用，更新缓冲内容和换掉缓冲对象需要区别对待。若缓存仍引用旧资源，必须保证其寿命并正确失效。

## 三、从一次没能合并的绘制倒查 · 20 分钟

在 Renderer 源码搜 CacheMeshDrawCommands、FMeshDrawCommand::MatchesForDynamicInstancing 和 SubmitMeshDrawCommands。按目标分支检查 GPU Scene、平台能力、具体 Pass 和命令来源是否支持该优化。对两份候选比较着色器绑定、顶点流、索引范围和管线状态，不能仅比较材质资源名。

在支持该命令的调试构建中先查询控制台帮助，再按本分支支持方式打开动态实例统计。下面是常见的开关形式。

~~~text
r.MeshDrawCommands.LogDynamicInstancingStats 1
~~~

统计只是方向，记录当前 Pass 的图形捕获再下结论。先测共享网格和同一个材质实例，再复制成不同的动态材质实例，最后尝试让允许的差异走逐实例或逐图元数据。独立材质绑定可能阻止合并，但结果仍由实际命令和平台路径决定。

## 四、用一个反例检查收益 · 15 分钟

打开[交互实验](../../demos/advanced/112-mesh-draw-cache.html)，先关闭合并，只切缓存；再固定缓存，只改变兼容分组数。最后把分组数提高到与对象数相同。若材质参数导致每个对象都独立，命令缓存依然能省去哪些工作？

真机对照固定视图、分辨率、网格 LOD、阴影与可见数量。分别记录 Render Thread 工作、选定 Pass 的提交数、GPU 时间。若提交数下降但 GPU 时间几乎没变，可能瓶颈在像素或带宽。下一课把同一场景带到移动端，先确认 Android 真正在走哪条渲染路径。

## 资料与验证范围

[绘制缓存与动态实例](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine) · [可见命令](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Renderer/FVisibleMeshDrawCommand) · [多线程渲染](https://dev.epicgames.com/documentation/unreal-engine/threaded-rendering-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 手机用的是 Vulkan，怎么还要问前向还是延迟？](113-mobile-shading-path.md) · [返回目录](../README.md)
