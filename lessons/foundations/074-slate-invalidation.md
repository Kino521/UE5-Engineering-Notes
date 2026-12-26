# 第 74 课 · 只改一个数字，为什么旁边的图标也动了？

[目录](../README.md) · [上一课](073-list-item-notify.md) · [离线实验](../../demos/advanced/074-slate-invalidation.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

药水从 99 瓶变成 100 瓶。第 73 课的日志证明只给一个 TextBlock 写了一次值，但它旁边的图标向右挪了几个像素。你原本准备给整个背包加缓存。先停一下，如果第三位数字确实需要空间，旧位置还能继续用吗？

![从 99 改到新数量，图标移动多少？](../../assets/advanced/074-slate-invalidation.svg)

## 一、先算一遍布局 · 15 分钟

把数量文字和一个图标放进 Horizontal Box，两个槽都按内容决定宽度，间距 4。为便于手算，假设数字等宽，每个占 10 个布局单位，不计额外边距。

| 数量 | 文字期望宽度 | 图标起点 |
|---|---:|---:|
| 9 | 10 | 14 |
| 99 | 20 | 24 |
| 100 | 30 | 34 |

若产品规定最多三位，可以给数量区预留 30，文字右对齐，图标起点稳定在 34。真实字体未必等宽，本地化还可能出现分组符号、不同数字字形或缩写。最后一定用目标字体和语言验收。

## 二、哪些缓存变得不可信 · 15 分钟

在 Runtime/SlateCore/Public/Widgets/InvalidateWidgetReason.h 阅读 EInvalidateWidgetReason。一个有用的判断是，旧的几何尺寸还能不能继续用于这次绘制？

~~~mermaid
flowchart TD
 A[控件属性变化] --> B{子控件结构改变吗}
 B -->|是| C[检查 ChildOrder 和布局]
 B -->|否| D{期望尺寸可能改变吗}
 D -->|是| E[Layout]
 D -->|否| F{仅外观改变吗}
 F -->|是| G[Paint]
 F -->|否| H[检查变换和其他原因]
~~~

这个判断用于阅读代码。引擎可能采取更保守的失效策略，实际原因以 setter 和追踪记录为准。即使把文字包进固定尺寸容器，文字本身依然可能重新测量。外部位置稳定和内部完全不执行布局是两个不同结论。

## 三、不要拿上一次的尺寸当本次结果 · 15 分钟

在 UMG 面板里给数量文字和相邻图标命名 CountText、Icon。包含 Components/TextBlock.h 和 Components/Image.h。加一个调试函数，在写入前、写入后和下一次布局完成后分别调用。

~~~cpp
void UBagEntry::TraceLayout(const TCHAR* Stage) const
{
    const FVector2D Desired = CountText->GetDesiredSize();
    const auto& Geometry = Icon->GetCachedGeometry();
    const FVector2D Origin = Geometry.LocalToAbsolute(FVector2D::ZeroVector);
    UE_LOG(LogTemp, Display, TEXT("%s desired=%.1f iconAbs=%.1f"),
        Stage, Desired.X, Origin.X);
}
~~~

GetCachedGeometry 可能反映之前一次计算，未首次布局时结果也不可靠。保持窗口和滚动位置不变再比较绝对坐标。不要为让日志立刻变化，在每行每帧调用 ForceLayoutPrepass。预计算期望尺寸也不代表父级已经重新分配最终几何。

沿 UTextBlock::SetText 追到 STextBlock，再查 SWidget::Invalidate、SlatePrepass 和 SHorizontalBox 所用的排列逻辑。记录首次失效的控件、上层布局变化、最终几何三个证据。

## 四、用 Slate Insights 做对照 · 20 分钟

在[交互实验](../../demos/advanced/074-slate-invalidation.html)中先把 99 改成 100，再打开固定槽宽。试一次 1000，观察位置虽然稳定，内容却有超出预留空间的风险。

启用 Slate Insights，采集包含 Slate 事件的跟踪，打开 Slate Frame View。分别录制静止、只改颜色、99 变 100、固定宽度后再次变化。对比更新、失效和绘制记录，找出发起变化的控件。帧内事件数不能直接换算成 GPU Draw Call。

再把测试换成一张迟到的 256 像素图标。为什么给它设置贴图以后，原先 48 的格子也可能突然变大？下一课读 Brush。

## 资料与验证范围

[失效原因](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/SlateCore/EInvalidateWidgetReason) · [Slate Insights](https://dev.epicgames.com/documentation/unreal-engine/slate-insights-in-unreal-engine) · [UMG 优化指南](https://dev.epicgames.com/documentation/unreal-engine/optimization-guidelines-for-umg-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 换一张高清图标，为什么整行突然变高？](075-image-brush-size.md) · [返回目录](../README.md)
