# UE5 材质第一课 · 追踪一个像素

[材质专项](../MATERIAL_SERIES.md) · [下载离线互动版](pixel-lab.html?raw=true) · [阅读 PDF](trace-a-pixel.pdf) · [下载讲义与实验源码](pixel-lab.zip?raw=true) · [复现实验](experiments.md)

互动版下载后用浏览器打开。想先动手的话，试试第 1 节的关灯实验。

先看一盏灯怎样改变屏幕上的数值，再去编译一小段着色器。正文约 20 分钟，编辑器实验另需约 15 分钟。

## 01　红漆没变，这个点怎么白了？

假设你来写一个游戏引擎。展厅里的车停着不动，玩家能开关头顶的长灯。美术画好了白底的 07，也画了一道漂亮的白色反光。两块白色，放在同一张图里行吗？

看**图 1**，车头的 P 和车门的 Q 都很亮。只关掉这一盏灯，其他灯继续亮着。先猜哪一点会变化更大。

![图 1　黄圈 P 标出车头高光，Q 标出号码的米白底。](images/fig1.webp)

*图 1　实验用同一辆车、同一个机位。P 和 Q 在原图的坐标分别是 (345, 320) 和 (724, 356)。*

| 原始成片 | P 车头 RGB | Q 白底 RGB |
| --- | --- | --- |
| 长灯亮着 | 254, 253, 254 | 200, 197, 188 |
| 长灯关闭 | 223, 69, 65 | 200, 196, 187 |

P 从近白变成了红色，Q 的白底保留下来。你知道 P 的屏幕颜色变了。**你有证据说它的材质变了吗？**

## 02　把光照拿掉，白色会留下吗？

我们换个办法观察车。沿着材质里那根接到 **Base Color（基础颜色）** 的线，把它传的值直接显示出来，跳过照明。假设亮带真的画在底色上，图 2 中间一行应该能看到它。

![图 2　车头成片、正常的基础颜色、故意画入白斑后的基础颜色。](images/fig2.webp)

*图 2　中间一行只有红色。最后一行故意加了一张[白斑贴图](images/T_WhiteMark.png)，同样跳过光照，白斑依然可见。*

正常车漆，开灯和关灯各导出一次底色。两张 1152 × 691 的图逐像素比较，一共 796,032 个位置，**差异为零**。P 处都是 (205, 18, 27)。Q 处则是 (255, 246, 219)，和最终画面读数也不一样。

> 做引擎时，你要把“这个表面是什么样”与“这个表面现在看起来怎样”分开处理。这样一盏灯改变时，整间展厅的东西都能跟着变，不用给每个物体另画一套图。

图 2 里的数值有各自的含义。底色图是线性颜色转成 sRGB 后的 8 位读数，成片经过曝光和 AgX 显示变换。可以比较同一视图开灯前后的变化。直接拿成片 RGB 减底色 RGB，得不到那盏灯的物理贡献。

延伸阅读　[缓冲区视图](https://dev.epicgames.com/documentation/unreal-engine/viewport-modes-in-unreal-engine?application_version=5.8)　·　[像素检查器](https://dev.epicgames.com/documentation/unreal-engine/pixel-inspector-in-unreal-engine)

## 03　从 Q 追到号码图的第几个点

Q 在画面里有个地址 (724, 356)，号码图只有 512 × 512。拿 724 去查，已经超出图片宽度了。就算两张图一样大，玩家绕着车走时，屏幕坐标也会变。

![图 3　从屏幕的金圈追到贴图中对应的米白位置。](images/fig3.webp)

*图 3　左边是车门局部，右边是这辆车实际使用的 [T_07.png](images/T_07.png)。两边都用左上角为原点。*

得先找到附着在车身上的位置。模型常常为顶点带上两项数据，叫 **UV**。它们表示一张图里的横纵位置。光栅化时，三角形内部的位置可以从顶点的 UV 插值得到。这辆示例车用车身局部坐标做平面投影，也能得到稳定的 UV。

在 Q 的像素中心，沿相机方向找到车门上的点。换算到本课的贴图坐标，约为 (0.52845, 0.16581)。

- 横向走 0.52845 × 512，约 270.57。取整得到 270。
- 纵向走 0.16581 × 512，约 84.89。取整得到 84。

打开原始号码图，在 (270, 84) 读到 RGBA 为 **(255, 246, 219, 255)**。前三个数是米白色。最后一个 255 该交给谁？

这次用单个纹素解释地址。真正的采样器还会考虑寻址方式、周围纹素和贴图层级。选取 Q 时特意避开了黑字和圆圈的边缘。

延伸阅读　[纹理坐标](https://dev.epicgames.com/documentation/unreal-engine/material-parameter-expressions-in-unreal-engine?application_version=5.8)　·　[取样节点](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionTextureSample/Build?application_version=5.8)

## 04　为什么号码图有透明通道，车门却没破洞？

一个数起什么作用，得顺着它的线看。看**图 4** 最下面那根线，它接到 Lerp 的权重。Lerp 是线性插值，用来决定两种颜色各占多少。

![图 4　红漆接 A，图案 RGB 接 B，Alpha 接混合权重，输出接基础颜色。](images/fig4.png)

*图 4　车门使用不透明材质。图案的 Alpha 只控制底色混合。*

```hlsl
float4 t = Badge.Sample(S, uv);
float w = t.a * ShowNumber;
float3 base = lerp(Paint, t.rgb, w);
```

这里的 `t.a` 是图片的 Alpha，255 归一化以后就是 1。`ShowNumber` 是我们给车漆加的显示参数。先让它等于 1。走到圆圈外面时，透明区的 Alpha 等于 0，露出红漆。Q 的 Alpha 等于 1，显示图案的米白色。

**现在只看红通道。** 车漆给的线性值是 0.61，米白图案的红通道为 1。让显示参数从 1 降到 0.5，Q 的结果就成了 0.61 × 0.5 + 1 × 0.5 = **0.805**。

| 混合权重 | 线性 RGB（约） | 转回 sRGB 显示 |
| --- | --- | --- |
| 0 | 0.610, 0.006, 0.011 | 205, 18, 27 |
| 0.5 | 0.805, 0.464, 0.360 | 232, 181, 162 |
| 1 | 1.000, 0.922, 0.708 | 255, 246, 219 |

这个结果可以反过来检验你的代码。把两端绿色的屏幕值 18 和 246 直接平均，得到 132。在线性空间混合、再转回 sRGB 得到 181。中间色发暗时，先核对颜色空间和权重。

延伸阅读　[线性插值](https://dev.epicgames.com/documentation/unreal-engine/math-material-expressions-in-unreal-engine?application_version=5.8)　·　[贴图遮罩](https://dev.epicgames.com/documentation/unreal-engine/using-texture-masks-in-unreal-engine?application_version=5.8)

## 05　底色是红的，为什么有白色高光？

图 4 算出了底色。回到 P，看**图 5**。保持底色、相机和光源不变，只把粗糙度从 0.10 改成 0.70。亮带散开了。

![图 5　左边亮带集中，右边的反射分散。](images/fig5.webp)

*图 5　两次开着同一盏长灯。P 的成片 RGB 从 (254, 253, 254) 变到 (230, 146, 144)。*

这辆车用的是非金属表面。部分光进入涂层，受到颜料影响，散射出来时偏红。另一部分在表面直接反射，更多地保留灯光本身的颜色。白灯在某个方向反射得特别强，P 就会看起来接近白色。

想象表面由很多小镜片组成。车漆光滑时，镜片朝向接近，灯的轮廓就清楚。车漆粗糙时，它们朝向更分散，亮带就模糊了。你走两步，能把灯映进眼睛的那一批小镜片也会变。

<details>
<summary>再深一层。怎么用向量描述“刚好能映进眼睛”？</summary>

把从表面指向光源的单位方向叫 L，指向相机的单位方向叫 V。对于光源上的一个点，两者的角平分方向 `H = normalize(L + V)` 就是理想镜片应有的朝向。假定 L 与 V 没有正好反向。

表面平均朝向叫法线 N。常用的微表面模型会估计有多少微小镜片朝向 H。粗糙度改变这个朝向分布。光滑表面会在 N 与 H 接近时产生很集中的峰值。实际亮度还跟可见性、入射角、菲涅耳反射等有关。长条灯有面积，还要考虑灯上许多点的贡献。

这也解释了为什么两张图底色和粗糙度相同，移动相机或改变法线仍可能让高光消失。

</details>

延伸阅读　[材质与粗糙度](https://dev.epicgames.com/documentation/unreal-engine/physically-based-materials-in-unreal-engine?application_version=5.8)　·　[微表面模型](https://google.github.io/filament/main/filament.html)

## 06　十盏灯照到 Q，要读十次号码图吗？

每盏灯都有自己的方向和强度，但它们都想知道 Q 的底色、粗糙度和朝向。何必重复做十遍图 4？

![图 6　常规桌面延迟渲染中，表面属性、动态光照与显示处理分阶段完成。](images/fig6.webp)

*图 6　左边依次是底色、粗糙度和成片的教学示意。讨论范围是 UE 桌面延迟渲染、不透明受光材质和动态直接光。*

1. **先找出可见的表面。** 在这条路径中，Base Pass 算出表面属性，把颜色、粗糙度、法线等写进一组可以按屏幕位置查询的缓冲区，叫 GBuffer。
2. **各盏灯共用这一帧的结果。** 处理动态直接光时，用已有的表面属性结合各盏灯的方向、强度、阴影等计算贡献。新增一盏灯通常无需为它重做一次号码贴图和底色的混合。
3. **再得到显示颜色。** 光照的结果还要经历曝光、色调映射等处理，最后才得到你从成片上读到的颜色。

为什么没有直接说“每个像素只采一次”？重叠绘制、不同渲染阶段、不同采样方式都可能增加实际工作量。这里说的是同一帧直接光照对表面数据的复用。下一帧即使材质没有重编，GPU 仍可能重新执行材质计算。

**这笔账怎么算？** 假想多存一张 1920 × 1080、每像素 4 字节的缓冲图，光容量就要 7.91 MiB。按每帧完整写一次再读一次、每秒 60 帧算，约 0.93 GiB/s。这只是算术示例，缓存、压缩、分块渲染都会改变实际外部带宽。切到前向渲染，别照搬这套缓冲区假设。

**想顺着源码读。** 可从 `FDeferredShadingSceneRenderer::Render` 搜起，找到 `RenderBasePass`，再结合 `BasePassPixelShader.usf` 看表面属性怎样写出。只跟踪 Q 的数据去向，先不用展开所有阴影和后处理分支。

延伸阅读　[渲染流程](https://dev.epicgames.com/documentation/unreal-engine/graphics-programming-overview-for-unreal-engine?application_version=5.8)　·　[前向渲染](https://dev.epicgames.com/documentation/unreal-engine/forward-shading-renderer-in-unreal-engine?application_version=5.8)　·　[着色器开发](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine?application_version=5.8)

## 07　GPU 会逐个调用 C++ 材质节点吗？

想象为每个像素都创建一个 C++ 对象，顺着连线找上游节点，再调用一次成员函数。材质图明明早就接好了，为什么不把这套关系先翻译成程序？

![图 7　构建材质中间表示、发出采样操作、准备 HLSL 翻译的三个源码入口。](images/fig7.png)

*图 7　UE 5.8 材质中间表示路径的三个阅读位置。中间省略多步处理，实际调用栈取决于引擎版本和编译路径。*

| 想追的问题 | 打开对应的源码入口 |
| --- | --- |
| 哪些设置参与构建？ | [FMaterialIRModuleBuilder](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterialIRModuleBuilder?application_version=5.8) 持有目标平台、质量级别、静态参数等信息。 |
| 一张图里的方块怎么变成运算？ | 在 `MaterialExpressionsToMIR.cpp` 里对照 [TextureSample 的 Build](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionTextureSample/Build?application_version=5.8) 与 [LinearInterpolate 的 Build](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialExpressionLinearInterpo-/Build?application_version=5.8)，看它们怎样利用 [FEmitter](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FEmitter?application_version=5.8) 表达取样和混合。 |
| 能不能省掉已知结果的计算？ | 构建中间表示时有机会做常量折叠。再看 [FMaterialIRToHLSLTranslation::Run](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterialIRToHLSLTranslation?application_version=5.8) 怎样为着色器模板和编译环境准备数据。 |
| 为什么一份材质对应多份程序？ | [FMaterialShaderMap](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterialShaderMap?application_version=5.8) 管理一组材质着色器。绘制阶段、顶点工厂等条件不同，所需的程序也可能不同。 |

**把这两个时间分开。** 构建时，C++ 处理图的含义并参与生成着色器。画车时，GPU 执行编译好的着色器，用这一帧的坐标和输入算颜色。上一节的 GBuffer 又在同一帧内让多盏灯复用结果。这是两种不同的复用。

## 08　把号码藏起来，真的省掉一次采样了吗？

最容易踩坑的地方就在这儿。图 4 的权重为零，数学结果必然是红漆。但编译器什么时候知道这个零？

![图 8　三种方法的目标都是同一扇纯红车门。](images/fig8.webp)

*图 8　用同一扇红车门示意三种目标外观。下表来自独立 HLSL 编译实验。*

我把取样和混合单独写成一个片元着色器，用 Shaderc 开启性能优化，编译成 SPIR-V，再数其中的 `OpImageSample` 类操作。

| 实验写法 | 编译时能否确定没有号码 | 采样操作 |
| --- | --- | --- |
| `stamp.a * ShowNumber`，运行时准备传入 0 | 不能，下一帧也许是 1 | 1 条 |
| `stamp.a * 0.0`，写死为 0 | 能 | 0 条 |
| 编译时排除整段号码代码 | 能 | 0 条 |
| 始终显示号码，作为对照 | 不能删掉图案 | 1 条 |

展开动态版的输出，顺着编号就能读回图 4 的线。这里摘出本次输出里的四行，中间省略了若干行。

```text
%77 = OpImageSampleImplicitLod %v4float %75 %63
%79 = OpCompositeExtract %float %77 3
%82 = OpFMul %float %79 %81
%87 = OpExtInst %v3float %1 FMix %47 %84 %86
```

`%77` 拿到 RGBA。`%79` 取下标 3 的 Alpha。`%82` 乘以从参数读出的 `%81`。最后一行的 FMix 使用扩展为三通道的权重做颜色混合。**运行时传 0 可以藏掉号码。这份编译产物依然保留了取样操作。**

实验只编译了四个小程序。没有测 UE 目标平台的最终指令，也没有跑 GPU 计时。SPIR-V 的一条取样操作不能直接折算成一次显存访问。

延伸阅读　[Shaderc](https://github.com/google/shaderc/blob/main/libshaderc/include/shaderc/shaderc.h)　·　[SPIR-V](https://registry.khronos.org/SPIR-V/specs/1.0/SPIRV.html)　·　[静态开关](https://dev.epicgames.com/documentation/unreal-engine/material-parameter-expressions-in-unreal-engine?application_version=5.8)

## 09　哪些变化值得付出编译代价？

车身已经绑定独立的动态材质实例 `MID`。在它的父材质里，`PaintR` 接入粗糙度，`ShowNumber` 乘上号码的 Alpha。`Lamp` 指向有效、可移动的灯光组件。下面三行是三个独立实验，每次都先回到原样。

```cpp
Lamp->SetIntensity(0.0f);
MID->SetScalarParameterValue(TEXT("PaintR"), 0.70f);
MID->SetScalarParameterValue(TEXT("ShowNumber"), 0.0f);
```

第一行改灯的输入。第二行改车漆的表面属性。第三行改图案的混合权重。三种操作通常都可以复用已经编译好的车漆程序。下一次绘制，输入变了，输出也就可能变。

**需要在比赛开始时切换号码？** 用动态参数，随时可以改回来。**某款车型出厂就永远没有号码？** 可以考虑静态开关，把号码采样整条分支放在开关内，检查有没有其他输出还引用这张图。

静态方案的代价在组合数。假设“有无号码”“有无泥点”“有无划痕”是三个互相独立的布尔开关，最多有 2³ = 8 种取值组合。最终编译数量还受真实使用组合、渲染阶段和平台等因素影响。先看变体数量和目标平台成本，再决定为一张图多留几种程序是否划算。

延伸阅读　[动态实例](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic?application_version=5.8)　·　[灯光组件](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULightComponent?application_version=5.8)　·　[静态开关](https://dev.epicgames.com/documentation/unreal-engine/material-parameter-expressions-in-unreal-engine?application_version=5.8)　·　[材质实例](https://dev.epicgames.com/documentation/unreal-engine/instanced-materials-in-unreal-engine?application_version=5.8)

## 10　只给一张截图，能断定材质坏了吗？

遮住**图 9** 右边两列。A 是起点。B 和 C 的亮带都消失了，D 却有一块白斑。你先查哪里？想好一个判断，再露出右侧两列。

![图 9　四个状态，横向依次是成片、基础颜色和粗糙度。](images/fig9.webp)

*图 9　先在同一行里横着找线索，再跟 A 对照。粗糙度图越亮，表示数值越高。*

<details>
<summary>展开排查过程</summary>

- **B** 的底色和粗糙度都没变。本次只关了灯。换成陌生场景，还要核对机位、法线、曝光和阴影等，仅凭两张属性图无法唯一确定原因。
- **C** 的底色没动，粗糙度灰度从 26 变成 178。灯仍然开着。沿粗糙度输入追到实例参数，看是否被覆盖。
- **D** 的底色里已经有白斑。先追基础颜色的来源，再看哪张纹理或哪条混合分支写入了白色。本次它来自故意添加的白斑贴图，长灯也已关闭。

</details>

## 11　在 UE 里亲手验证

1. 用一个有正常 UV 的平面代替车门。选桌面延迟渲染场景，放一盏可移动的灯，留些环境光。固定相机和曝光。先调灯的位置，让平面能映出高光。
2. 新建不透明、默认受光的表面材质。把 [T_07.png](images/T_07.png) 作为颜色贴图导入，保留 Alpha，按图 4 接线。加入标量参数 `PaintR`，默认 0.10，接到 Roughness。建一个材质实例并赋给平面。
3. 回到视口。先只关灯，再开灯并把实例的 `PaintR` 调到 0.70。分别在 `Buffer Visualization` 里看 `Base Color` 和 `Roughness`。在 `Tools` 的 `Debug` 分组找到 `Pixel Inspector`，点放大镜后在同一位置取样。避开轮廓和号码边缘。
4. 保持平台和质量级别一致。在材质编辑器的 `Window` 里打开 `Shader Code` 和 `Platform Stats`。比较权重乘以标量参数、乘以常量 0、用静态开关裁掉号码分支三个版本。关注这一张纹理的使用位置。生成的 HLSL 还可能继续优化，最终以目标平台编译结果为准。

**做完应该能说清两句话。** 关灯时，屏幕颜色变了，为什么材质程序可以不变？隐藏 07 时，结果一样，为什么编译产物却可能不同？

延伸阅读　[材质编辑器](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-material-editor-ui?application_version=5.8)　·　[缓冲区视图](https://dev.epicgames.com/documentation/unreal-engine/viewport-modes-in-unreal-engine?application_version=5.8)　·　[像素检查器](https://dev.epicgames.com/documentation/unreal-engine/pixel-inspector-in-unreal-engine)

---

图 1 至图 5、图 8 和图 9 的车由 Blender 4.3.2 渲染。图 6 是教学示意，图 7 根据 Epic UE 5.8 公开接口整理。独立着色器已在本地编译，UE 编辑器和引擎 C++ 未运行。实验图不代表 UE 实机截图。
