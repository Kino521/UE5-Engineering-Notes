# 第 119 课 · 顶点和像素着色器都一样，为什么还要第二条管线？

[目录](../README.md) · [上一课](118-shader-map-cook.md) · [离线实验](../../demos/advanced/119-graphics-pso.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

把宝箱放在大厅里，再把同一个模型渲染到一张预览纹理。假设捕获确认两次选择了完全相同的 VS 和 PS。第一次打开预览仍有管线创建事件。先查两次绘制往什么格式写、深度如何比较、样本数是否一致。

![一对 Shader 对应多少状态组合？](../../assets/advanced/119-graphics-pso.svg)

## 一、着色器回答不了的三个问题 · 15 分钟

顶点着色器可以算出位置，像素着色器可以产出颜色。输入顶点的属性如何装配、片元能否通过深度测试、输出如何写入目标，还需要一组与程序配合的状态。对显式图形接口，许多状态会在创建管线时一起确定，驱动有机会提前验证和准备。

| 对照项 | 大厅 | 预览 |
|---|---|---|
| VS 和 PS | S1、S2 | S1、S2 |
| 颜色附件格式 | 示例 RGBA8 | 示例 RGBA16F |
| 深度写入 | 开 | 开 |
| 采样数 | 1 | 1 |

即便只改变颜色格式，完整图形管线描述也可能不同。本表刻意保持着色器相同。真实项目改格式也可能连带改变着色器选择，必须实际比对。

## 二、把第 111 课的命令拆开 · 20 分钟

~~~mermaid
flowchart TD
 A[具体 Pass 的绘制命令] --> B[着色器和顶点输入]
 A --> C[光栅化与深度混合状态]
 D[当前渲染目标] --> E[格式与采样信息]
 B --> F[完整图形管线描述]
 C --> F
 E --> F
 F --> G{已有兼容管线吗}
 G -->|有| H[复用]
 G -->|无| I[请求准备]
~~~

在 Runtime/RHI/Public/RHIResources.h 读 FGraphicsPipelineStateInitializer。查 BoundShaderState、BlendState、RasterizerState、DepthStencilState、颜色和深度目标格式以及 NumSamples。再到 Renderer 下查 FGraphicsMinimalPipelineStateInitializer 和填入渲染目标信息的位置。

接着在 Runtime/RHI/Private 搜 PipelineStateCache、GetAndOrCreateGraphicsPipelineState 和 SetGraphicsPipelineState。观察首次使用时是已经有可用结果、等待先前任务，还是开始新的请求。不同 RHI 支持的动态状态不同，别把某个后端的字段表直接当成跨平台永久哈希规则。

## 三、做一个最小的状态对照 · 15 分钟

在调试器里同时记录实际使用的两份初始化参数。以下片段只对照两个字段，适用于已有 A、B 的断点附近。包含 RHIResources.h。完整判断仍交给引擎。

~~~cpp
const bool SameSamples = A.NumSamples == B.NumSamples;
const bool SameDepthState = A.DepthStencilState == B.DepthStencilState;
UE_LOG(LogTemp, Display, TEXT("samples=%d depthRef=%d"),
    SameSamples, SameDepthState);
~~~

深度状态引用相同只能说明本次观察的指针相同。日志里两项都是 1，不能证明整个 PSO 一致。只换用同类型纹理内容一般是资源绑定变化，也不能由此断言必然需要新的图形管线。

## 四、比较状态数量和创建时间 · 15 分钟

打开[交互实验](../../demos/advanced/119-graphics-pso.html)，先固定一对着色器，逐步增加颜色格式、采样组合与深度状态。再限制只使用其中一半组合。候选组合数与实际用过的唯一组合数为什么不同？

在支持的设备上固定一个材质，首次打开预览后关闭再开。记录绑定的 Shader、附件状态、PSO 创建或等待事件、首次可见时间。若只有首次出现等待，检查当时预缓存有没有请求相同的完整状态。下一课专门区分“没请求”和“已经请求但来不及”。

## 资料与验证范围

[图形管线初始化参数](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RHI/FGraphicsPipelineStateInitialize-) · [PSO 预缓存](https://dev.epicgames.com/documentation/unreal-engine/pso-precaching-for-unreal-engine) · [绘制命令](https://dev.epicgames.com/documentation/unreal-engine/mesh-drawing-pipeline-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 预缓存开了，第一次打开宝箱为什么还会卡？](120-pso-precache-validation.md) · [返回目录](../README.md)
