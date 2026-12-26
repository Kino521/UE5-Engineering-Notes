# 第 113 课 · 手机用的是 Vulkan，怎么还要问前向还是延迟？

[目录](../README.md) · [上一课](112-mesh-draw-cache.md) · [离线实验](../../demos/advanced/113-mobile-shading-path.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 112 课把二十只宝箱的绘制合并了。现在把它们搬进一间有四盏动态灯的地牢，Android 日志写着 Vulkan。有人据此判断一定在走延迟渲染。先想想，图形接口能告诉我们材质和光照是在同一阶段计算的吗？

![同一受光区域的假设成本](../../assets/advanced/113-mobile-shading-path.svg)

## 一、沿着锁扣上一点高光往回推 · 15 分钟

假设锁扣使用不透明材质。要得到亮度，需要表面朝向、材质参数、灯的位置和观察方向。移动前向可以在绘制表面时直接把灯光贡献算进颜色。移动延迟先把需要的表面信息写入一组缓冲，再让光照阶段读取它们。

~~~mermaid
flowchart TD
 A[不透明锁扣] --> B{移动着色路径}
 B -->|前向| C[材质与光照一起求值]
 B -->|延迟| D[记录表面属性]
 D --> E[光照读取局部信息]
 C --> F[场景颜色]
 E --> F
 G[半透明光晕] --> H[单独的透明绘制]
 F --> H
~~~

分工改变了带宽需求、灯光处理方式和材质着色器负担。即便用了移动延迟，也不能假定所有半透明表面都进入同一套 GBuffer。Vulkan 提供表达这些工作的接口，两条路径都有可能用它。

## 二、确认跑起来的版本 · 15 分钟

在实验分支检查项目渲染设置，在 DefaultEngine.ini 查下面这一项。先记录原值，0 对应移动前向，1 对应移动延迟。用独立构建验证，不在运行中强行改动依赖着色器编译的路径。

~~~ini
[/Script/Engine.RendererSettings]
r.Mobile.ShadingPath=1
~~~

在游戏线程读取配置，包含 HAL/IConsoleManager.h。

~~~cpp
if (const auto* Path = IConsoleManager::Get().FindConsoleVariable(
        TEXT("r.Mobile.ShadingPath")))
{
    UE_LOG(LogTemp, Display, TEXT("Requested mobile path=%d"),
        Path->GetInt());
}
~~~

这行日志只证明变量值。还要检查设备 Profile、实际 RHI、Shader Platform、Feature Level 和启动时的能力检查。若设备使用桌面渲染器，那就已经离开本课的对照条件。

## 三、沿源码确认工作落在哪里 · 20 分钟

在 Runtime/Renderer/Private/MobileShadingRenderer.cpp 找 FMobileSceneRenderer::Render，跟踪 IsMobileDeferredShadingEnabled 或本分支等价判断。到 MobileBasePassRendering.cpp 查材质路径，再搜 MobileDeferredShadingPass。把同一只宝箱的材质、灯数和目标附件记在一行。

| 对照 | 固定项 | 观察项 |
|---|---|---|
| 一盏灯 | 视角与分辨率 | Base Pass 和光照阶段 |
| 四盏检查范围内的灯 | 几何与材质 | 灯光实际覆盖、GPU 时间 |
| 加半透明光晕 | 不透明部分 | 哪些事件仍单独绘制 |

灯数增加不代表每个像素都受到全部灯影响。确认移动路径实际支持并启用了这些灯。还需核对抗锯齿和画面等价性，否则一方少画了效果就无法公平比较。

## 四、算一笔可以被实测推翻的账 · 15 分钟

打开[交互实验](../../demos/advanced/113-mobile-shading-path.html)，把前向每灯成本设为 3、延迟每灯成本设为 1、记录表面固定成本设为 5。一个受光区域只有一盏灯时，哪个成本低？换成四盏再算。这里的单位是人为设定的工作量，不是着色器指令或设备耗时。

实际捕获若发现延迟路径没有明显的额外外存写入，下一课就要追问 GBuffer 究竟在片上保留了多久。

## 资料与验证范围

[移动着色路径](https://dev.epicgames.com/documentation/unreal-engine/mobile-rendering-and-shading-modes-for-unreal-engine) · [移动延迟渲染](https://dev.epicgames.com/documentation/unreal-engine/using-the-mobile-deferred-shading-mode-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 多写了几张 GBuffer，为什么外存带宽没翻倍？](114-tile-memory.md) · [返回目录](../README.md)
