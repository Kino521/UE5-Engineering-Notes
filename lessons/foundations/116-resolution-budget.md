# 第 116 课 · 分辨率降到 80%，为什么帧时间只省了两毫秒？

[目录](../README.md) · [上一课](115-mobile-overdraw.md) · [离线实验](../../demos/advanced/116-resolution-budget.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

把屏幕百分比从 100 改成 80，有人预计节省 20%，有人说应该节省 36%。两人争论时，手机从 16 ms 降到了 14 ms 左右。先问清楚，大家口中的百分比究竟指边长、像素数量，还是每帧总时间？

![只缩放随像素变化的那部分](../../assets/advanced/116-resolution-budget.svg)

## 一、先拆掉三个百分比 · 15 分钟

假设场景原始尺寸 1920×1080，两边等比例变成 80%，内部尺寸就是 1536×864。像素从 2073600 变成 1327104，比例 0.8²=0.64。第 115 课的两整屏透明覆盖，若仍在这个内部分辨率绘制，相当于原分辨率的 1.28 屏。

但若每帧有 10 ms 不随这次缩放变化，只有 6 ms 近似按面积变化，新的串行估算为 10 + 6 × 0.64 = 13.84 ms。省下 2.16 ms，约占原来 13.5%。这是一条 GPU 时间线的粗略分解，不能把游戏线程和 GPU 耗时简单相加。

## 二、到底是哪张图变小了 · 15 分钟

~~~mermaid
flowchart TD
 A[设备显示区域] --> B[选择场景渲染比例]
 B --> C[内部场景颜色]
 C --> D[部分后处理]
 D --> E[放大到后续目标]
 E --> F[输出合成]
 G[独立分辨率的界面] --> F
~~~

图表示一种常见布局。具体透明阶段、后处理和 UI 在放大前还是放大后，取决于项目与渲染路径。设备内容缩放、场景屏幕百分比、UMG DPI 是不同入口。调小一项，另两项不一定跟着改变。时域放大还可能使用前帧历史，移动时的清晰度要单独测试。

## 三、从实际矩形查配置是否生效 · 20 分钟

搜 Runtime/Engine 下的 FSceneView、UnscaledViewRect 和屏幕比例接口。到 Runtime/Renderer/Private 查 ViewRect 如何随视图族设置确定，再追 MobileShadingRenderer 和实际的后处理放大路径。查看图形捕获里对应 Pass 的 viewport、附件分配尺寸和最后呈现尺寸。

在已有 FViewInfo 的渲染器调试位置，用下面的片段只取一帧。避免把 Renderer 私有类型直接暴露给业务模块。

~~~cpp
const FIntPoint A = View.ViewRect.Size();
const FIntPoint B = View.UnscaledViewRect.Size();
const int64 Pixels = int64(A.X) * A.Y;
UE_LOG(LogTemp, Display, TEXT("view=%dx%d unscaled=%dx%d pixels=%lld"),
    A.X, A.Y, B.X, B.Y, static_cast<long long>(Pixels));
~~~

UnscaledViewRect 是用于对照的视图矩形，不能直接当成物理屏幕尺寸。分屏、黑边、动态分辨率和分配对齐都可能影响结果。若配置改了但 ViewRect 没变，先查当前路径的实际控制来源，再分析帧时间。

## 四、用第三个样本检查模型 · 15 分钟

打开[交互实验](../../demos/advanced/116-resolution-budget.html)，固定 10 ms 和 6 ms，先测 80%，再加 1 ms 的额外放大开销。用 70% 作为第三个点。如果实际结果偏差很大，检查是否发生了 GPU 频率变化、限帧或成本转移。

项目里记录三个实际分辨率下的 GPU 时间、同一透明区域和 UI 截图。不要只截静止相机，还要让箱子边缘连续移动。若一套效果在低档只换参数，在高档却要启用额外材质分支，这个开关应该在运行时判断还是编译时决定？

## 资料与验证范围

[抗锯齿和放大](https://dev.epicgames.com/documentation/unreal-engine/anti-aliasing-and-upscaling-in-unreal-engine) · [时域放大](https://dev.epicgames.com/documentation/unreal-engine/temporal-upscalers-in-unreal-engine) · [移动优化](https://dev.epicgames.com/documentation/unreal-engine/optimization-and-development-best-practices-for-mobile-projects-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 只加三个开关，为什么着色器编译量突然变大？](117-shader-permutations.md) · [返回目录](../README.md)
