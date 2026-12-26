# 第 114 课 · 多写了几张 GBuffer，为什么外存带宽没翻倍？

[目录](../README.md) · [上一课](113-mobile-shading-path.md) · [离线实验](../../demos/advanced/114-tile-memory.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 113 课切到移动延迟路径。图形捕获里多了几张附件，但外存写入没有按附件大小同比增长。难道这些纹理免费？把问题换成“谁在什么时候还需要这些像素”，就更容易看懂这笔账。

![一组临时附件的理想往返数据量](../../assets/advanced/114-tile-memory.svg)

## 一、先算最朴素的情况 · 15 分钟

假设分辨率为 1920×1080，单采样，某组临时颜色附件合计每像素 16 字节。整屏一次逻辑写入需要 33177600 字节，约 31.64 MiB。如果先写到外存，再完整读回一次，理论数据量约 63.28 MiB。以每秒 60 帧计，约 3.71 GiB/s。

这个数字故意忽略压缩、缓存、局部覆盖、深度和最终颜色。它不是 GPU 计数器，也不是 UE 在任一设备上固定采用的 GBuffer 布局。用它估计一次额外往返可能贵到什么程度。

## 二、让生产者和消费者在同一块区域工作 · 15 分钟

支持相应机制的分块式 GPU 可以按小块处理屏幕。若几何阶段刚写下的法线只供紧随其后的光照阶段读取当前像素，数据有机会留在片上。Epic 的移动延迟说明中介绍了 Android Vulkan 子通道等实现。

~~~mermaid
flowchart TD
 A[处理当前屏幕块] --> B[写表面属性]
 B --> C{后续只需局部读取吗}
 C -->|是且设备支持| D[尝试片上消费]
 C -->|需要跨块采样| E[准备可供后续读取的资源]
 D --> F[得到最终颜色]
 E --> G[后续阶段采样]
 F --> H[按需要保留输出]
 G --> H
~~~

局部输入附件读取不同于任意 UV 纹理采样。要在后续独立效果里读取远处邻居的法线，就要重新检查资源可见性和保留策略。即使代码结构允许局部读取，实际片上容量、附件格式和驱动也会影响实现。

## 三、从最后一个读者倒查源码 · 20 分钟

在 Runtime/Renderer/Private/MobileShadingRenderer.cpp 找目标设备使用的渲染分支。搜 SubpassHint、NextSubpass 和移动光照调用，比较是否分成多个渲染阶段。在 SceneTextures.cpp 或实际纹理配置位置追 GBuffer 的格式与创建标志，再到 RHI 层查 ERenderTargetLoadAction 与 ERenderTargetStoreAction。

| 时点 | 问题 | 错误推断 |
|---|---|---|
| 开始 | 旧数据是否仍需要、是否必须清屏 | 不加载就一定全为零 |
| 中间 | 哪个像素、哪个阶段读取 | 有依赖就一定写回外存 |
| 结束 | 还有谁读当前内容 | 所有临时附件都必须保留 |

以下算式可放进独立调试函数，先扩大整数类型再乘。这里的 2 明确表示一次写回加一次读取。

~~~cpp
const uint64 Bytes = uint64(1920) * 1080 * 16 * 2;
const double MiB = double(Bytes) / (1024.0 * 1024.0);
UE_LOG(LogTemp, Display, TEXT("Round trip %.2f MiB"), MiB);
~~~

不要通过强制丢弃仍被读取的附件来做优化。先标出最后一个消费者，再验证捕获中的实际载入、存储及后续采样。

## 四、给模型加一个外部读者 · 15 分钟

打开[交互实验](../../demos/advanced/114-tile-memory.html)，把必须往返外存的比例从 100% 降到 25%。比较同一分辨率下逻辑容量和假设流量。再把分辨率换成 1280×720，说明为何两项都会下降。

项目中保留一组未添加额外读取的基线，对照一组确实需要在后续阶段读取该数据的测试版本。记录附件生命周期、硬件读写计数和 GPU 时间。拿不到计数器时只报告逻辑估算。若瓶颈来自宝箱周围叠了多层透明特效，单看附件存取又会漏掉什么？

## 资料与验证范围

[移动延迟实现](https://dev.epicgames.com/documentation/unreal-engine/using-the-mobile-deferred-shading-mode-in-unreal-engine) · [移动渲染方式](https://dev.epicgames.com/documentation/unreal-engine/mobile-rendering-and-shading-modes-for-unreal-engine) · [Android 分析工具](https://dev.epicgames.com/documentation/unreal-engine/profile-android-projects-with-platformnative-tools)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 宝箱没多画几个，为什么开光晕就掉帧？](115-mobile-overdraw.md) · [返回目录](../README.md)
