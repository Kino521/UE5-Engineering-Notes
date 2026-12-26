# 第 75 课 · 换一张高清图标，为什么整行突然变高？

[目录](../README.md) · [上一课](074-slate-invalidation.md) · [离线实验](../../demos/advanced/075-image-brush-size.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包格子原来高 48。占位图换成 256×256 的正式图标时，下面几行突然向下跳。美术把源图缩到 48 后问题消失了，放到详情页又糊了。我们先保留高清源图，观察到底是谁把资源像素数带进了布局。

![切换两张不同的方形纹理](../../assets/advanced/075-image-brush-size.svg)

## 一、把三把尺子放在一起 · 10 分钟

| 尺子 | 例子 | 去哪里看 |
|---|---|---|
| 纹理尺寸 | 256×256 像素 | UTexture2D 的尺寸接口 |
| Brush 图像尺寸 | 48×48 布局单位 | FSlateBrush::GetImageSize |
| 实际分配尺寸 | 父级留给控件的局部区域 | 布局后的 Geometry |

DPI 缩放还会改变布局单位到屏幕像素的关系。贴图像素数、控件的期望尺寸和最终覆盖的屏幕像素可能是三个不同值。即便都写成 48，也要在目标设备上检查。

## 二、同一张图做两次实验 · 20 分钟

在第 72 课条目里准备两份起始 Brush 均为 48 的 UImage。放进各自独立的自动尺寸槽，不要让其中一个撑大另一个。包含 Components/Image.h 和 Engine/Texture2D.h。

~~~cpp
static void InspectIcon(UImage* Image, UTexture2D* Texture, bool bMatch)
{
    if (!IsValid(Image) || !IsValid(Texture)) return;
    const auto Before = Image->GetBrush().GetImageSize();
    Image->SetBrushFromTexture(Texture, bMatch);
    const auto After = Image->GetBrush().GetImageSize();
    UE_LOG(LogTemp, Display,
        TEXT("tex=%dx%d match=%d brushX=%.1f -> %.1f resource=%s"),
        Texture->GetSizeX(), Texture->GetSizeY(), bMatch,
        Before.X, After.X,
        *GetNameSafe(Image->GetBrush().GetResourceObject()));
}
~~~

让两个控件从不同于正式图的占位资源开始。A 传 true，B 传 false。前者要求按纹理尺寸匹配，后者不要求按新纹理重设尺寸。待布局完成后再记录实际 Geometry，别直接把 After 当作屏幕宽度。

最容易漏掉的是第三组。让 A 先用 true 装上 256 图，再用 false 切到另一张 64 图。false 没有提供“恢复到 48”的信息。复用控件时需要主动恢复基准 Brush，或由外层 SizeBox 统一规定格子尺寸。若新图比例为 2 比 1，还要决定留白、裁切还是拉伸。

## 三、顺着设置函数找最后一次写入 · 15 分钟

在 Runtime/UMG/Private/Components/Image.cpp 打开 UImage::SetBrushFromTexture。依次找资源比较、bMatchSize 分支和 Slate 控件同步。给同一张纹理连续传不同参数，核对当前引擎分支是否因为资源相同跳过更新。不要把重复设置同一资源当成可靠的尺寸复位方案。

再看 UImage::SynchronizeProperties 和 SImage::ComputeDesiredSize。观察是否有尺寸覆盖、绑定属性或蓝图逻辑在稍后改写结果。若 Brush 是材质，GetResourceObject 可能返回材质对象，直接设置普通纹理会改变资源类型，原来的材质参数不会自然跟过去。

## 四、在两个分辨率下验收 · 20 分钟

打开[交互实验](../../demos/advanced/075-image-brush-size.html)。第一次尺寸匹配设为开启，第二次关闭，再加上 48 的父级约束。比较 Brush 数值和格子宽度。模型把父级约束简化为强制分配固定正方形，实际 Slot 的填充和对齐也会影响结果。

项目里分别测试自动尺寸、固定 SizeBox 和带缩放容器三组。换一次窗口分辨率，记录纹理、Brush、局部 Geometry 与视口 DPI。滚动触发行复用，检查重新显示后格子尺寸和宽高比。若看到整张图集缩进 48 格子，继续改尺寸也找不回丢失的子区域。下一课追踪 UV。

## 资料与验证范围

[设置纹理](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UImage/SetBrushFromTexture) · [Slate 画刷](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/SlateCore/FSlateBrush) · [DPI 缩放](https://dev.epicgames.com/documentation/unreal-engine/dpi-scaling-in-unreal-engine) · [缓存几何](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UWidget/GetCachedGeometry)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 明明只要一瓶药，为什么显示了整张图集？](076-atlas-region.md) · [返回目录](../README.md)
