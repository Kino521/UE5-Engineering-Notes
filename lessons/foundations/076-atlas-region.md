# 第 76 课 · 明明只要一瓶药，为什么显示了整张图集？

[目录](../README.md) · [上一课](075-image-brush-size.md) · [离线实验](../../demos/advanced/076-atlas-region.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

单张贴图换成图集后，背包里出现一整页缩小的图标。调试器里纹理名字正确，格子也确实是 48×48。缺的线索藏在另一个问题里，同一张大图既能画药水也能画头盔，渲染时靠什么分辨它们？

![局部坐标怎样进入大图？](../../assets/advanced/076-atlas-region.svg)

## 一、从像素矩形算到纹理坐标 · 15 分钟

准备一张 1024×512 的教学图集。以左上为原点，药水矩形起点在 (256,128)，宽高为 (128,64)。假设区域未旋转，坐标已经排除了外侧留白。用矩形边界计算，而非最后一个像素中心。

| 量 | 计算 | 结果 |
|---|---|---|
| StartUV | (256/1024, 128/512) | (0.25, 0.25) |
| SizeUV | (128/1024, 64/512) | (0.125, 0.125) |
| 右下边界 | StartUV + SizeUV | (0.375, 0.375) |
| 中心 | StartUV + 0.5 × SizeUV | (0.3125, 0.3125) |

局部坐标 LocalUV 从 0 到 1。最终采样坐标为 StartUV + LocalUV × SizeUV，其中乘法逐分量进行。两个方向的归一化跨度相同，像素矩形仍是 2 比 1。把它拉满正方形会变形，这是第 75 课的尺寸问题。

## 二、先看 Brush 到底装了谁 · 20 分钟

打开 Runtime/Engine/Public/Slate/SlateTextureAtlasInterface.h，读 ISlateTextureAtlasInterface::GetSlateAtlasData 和 FSlateAtlasData。一个区域同时提供整张纹理、起点和跨度。在 UImage 上做一次只读检查。包含 Components/Image.h、Slate/SlateTextureAtlasInterface.h 和 Engine/Texture.h。

~~~cpp
static void TraceRegion(const UImage* Icon)
{
    if (!IsValid(Icon)) return;
    UObject* Resource = Icon->GetBrush().GetResourceObject();
    const auto* Region = Cast<ISlateTextureAtlasInterface>(Resource);
    if (!Region)
    {
        UE_LOG(LogTemp, Display, TEXT("resource=%s no atlas interface"),
            *GetNameSafe(Resource));
        return;
    }
    const FSlateAtlasData Data = Region->GetSlateAtlasData();
    UE_LOG(LogTemp, Display,
        TEXT("atlas=%s start=(%.3f,%.3f) size=(%.3f,%.3f)"),
        *GetNameSafe(Data.AtlasTexture), Data.StartUV.X, Data.StartUV.Y,
        Data.SizeUV.X, Data.SizeUV.Y);
}
~~~

接口未命中只能说明这个资源对象没有提供该接口。普通贴图、Brush 自身记录的 UV 区域、自定义 UI 材质都有各自的数据路径，需要继续查实际绘制方式。

## 三、在哪一行丢了区域 · 15 分钟

在 Runtime/UMG/Private/Components/Image.cpp 对照 SetBrushFromAtlasInterface 和 SetBrushFromTexture。若已有有效的 TScriptInterface<ISlateTextureAtlasInterface> Region，可以调用 Icon->SetBrushFromAtlasInterface(Region, false)。若先提取整张图再只传纹理，且没有其他 UV 设置，原先的区域信息就丢了。

~~~mermaid
flowchart TD
 A[区域资源] --> B{交给谁绘制}
 B -->|标准区域画刷| C[保留图集接口]
 B -->|自定义 UI 材质| D[传纹理和区域参数]
 B -->|只传整图| E[缺少子区域]
 C --> F[采样药水矩形]
 D --> G[局部 UV 缩放再平移]
 G --> F
 E --> H[可能显示整个图集]
~~~

若业务必须在 UI 材质里加灰度，先检查材质图实际使用的纹理参数与 UV 参数名。设想源坐标已被上游转换过，再套一次公式就会二次缩放。用局部四角和中心的数值检查只转换一次。复用共享材质实例还要当心不同格子互相覆盖参数。

## 四、把整图、错格和串色分开验收 · 15 分钟

打开[交互实验](../../demos/advanced/076-atlas-region.html)，把横纵位置设为 50%，比较正常、漏掉映射、重复映射的采样位置。再测 0% 和 100% 的边界。教学模型计算几何边界，真实双线性过滤可能在边界采到相邻像素。

做一张邻格颜色反差很大的测试图。固定格子尺寸，分别显示正常区域、只传整图和自定义材质三组。若内容正确但缩小后边缘串色，检查源图留白、边缘扩展和 mip 级别。若所有格子一起换图，检查资源和材质实例是否共用。最后记录首次打开、快速滚动和静止时的帧时间，下一课判断这套优化到底省在哪一帧。

## 资料与验证范围

[图集接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ISlateTextureAtlasInterface) · [区域数据](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FSlateAtlasData) · [设置区域](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UImage/SetBrushFromAtlasInterface)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 背包首开卡了 42 毫秒，先查谁？](077-frame-budget.md) · [返回目录](../README.md)
