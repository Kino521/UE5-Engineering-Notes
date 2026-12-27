# 第142课 · M08：调颜色很快，换个开关怎么开始编译了？

[材质十二课](MATERIAL_SERIES.md) · [上一课 M07](141-material-parameter-render-thread.md) · [第121课 Shader 编译与 PSO](../foundations/121-shader-compilation-pso.md)

UE5.8 · 2026-12-27 · 80 分钟，编译等待另计

## 两块展牌看起来一样，能说明它们走了同一条路吗？（10 分钟）

展厅闭馆时，左右两块白色展牌都要变暗。左边要跟着倒计时逐渐熄灭，右边是出厂就固定亮度的低亮型号。你给左边加了一个颜色参数，给右边加了一个静态开关。美术问，既然两个操作最后都得到灰色，为什么右边有时会跳出编译提示？

先猜一个更难的问题。右边从关切到开，再切回关，第二次切换时没有看到编译提示。这能推翻“静态开关在编译时决定”吗？

![图 1 · 自绘示意，右侧以支持编译的编辑器为例](142-static-switch.svg)

沿图 1 右下角看。**决定需要哪一份程序**和**决定还要做多少编译工作**是两个问题。今天就用这两个问题读源码。

## 让两条路径算出同一个数（15 分钟）

复制一份实验材质，命名为 M_Sign142。选 Surface、Opaque、Unlit，固定相机与曝光，暂时去掉灯光和法线的影响。只接 Emissive Color。

| 节点 | 设置 | 连线 |
| --- | --- | --- |
| Vector Parameter | Tint，默认白色，RGB 均为 1 | RGB 接 Multiply 的 A，同时接开关 False |
| Multiply | B 接常数 0.25 | 输出接开关 True |
| Static Switch Parameter | Dim，默认 False | 输出接 Emissive Color |

从同一个父材质创建 MI_Left 和 MI_Right，分配到两个立方体的 0 号槽。先保存父材质，等后台任务结束。左边在 BeginPlay 从当前槽创建一次 MID，右边保留常量实例。为了把两组操作隔开，先做左侧 PIE 实验，停止 PIE 后再编辑右侧。

```cpp
// 放在 Actor 的 BeginPlay 中。Left 是已赋材质的 UStaticMeshComponent*。
// 包含 Components/StaticMeshComponent.h 和 Materials/MaterialInstanceDynamic.h。
if (Left)
{
    if (UMaterialInstanceDynamic* Sign = Left->CreateDynamicMaterialInstance(0))
    {
        Sign->SetVectorParameterValue(
            TEXT("Tint"), FLinearColor(0.25f, 0.25f, 0.25f, 1.0f));
    }
}
```

蓝图可用组件版 Create Dynamic Material Instance，Element Index 设为 0，把返回值接到 Set Vector Parameter Value 的 Target。需要连续调光时保留这个引用，时间轴只写 Tint。

右侧打开 MI_Right，搜索 Dim。先勾行首的覆盖框，再把布尔值设为 True。保持 Tint 为白色。**覆盖框决定听谁的，值框决定选哪条路。** 让父级默认 False，试着取消覆盖，观察实际继承值。

左边算的是 0.25，右边算的是 1 × 0.25。这里比较的是进入 Emissive 的线性 RGB。经过曝光与色调映射，截图里的 8 位通道值未必是 64。若误把左边也设成 Dim=True，就会得到 0.0625，先查继承和槽位。

## 顺着源码找出分岔口（25 分钟）

下面按 Epic API 给出的源码位置走读。以 Engine/Source/Runtime/Engine 为根目录，使用带符号的编辑器构建。表中是几个观察点，调用顺序、异步路径和重载要在自己的 5.8 分支核对。

| 想回答的问题 | 源码位置与搜索符号 | 停下时记录什么 |
| --- | --- | --- |
| 这次真的改到了左边吗？ | Private/Materials/MaterialInstanceDynamic.cpp · UMaterialInstanceDynamic::SetVectorParameterValue | this 的对象名、Parent、参数名和新值，沿内部写入路径回看 M07 |
| 哪些覆盖会要求重评估静态资源？ | Private/Materials/MaterialInstance.cpp · UMaterialInstance::UpdateStaticPermutation | 对照接收 FStaticParameterSet 的重载与当前实例，找覆盖标记、值和强制重编条件 |
| 引擎正在为哪个目标找资源？ | Private/Materials/MaterialShared.cpp · FMaterial::CacheShaders | 找带 ShaderMapId 的重载，记录平台、质量级别和材质身份。若没命中，检查该分支的异步缓存入口 |
| 已有结果能否补齐需求？ | Private/Materials/MaterialShader.cpp · FMaterialShaderMap::LoadFromDerivedDataCache | 观察已有 Map、请求标识和完成后的可用性。内存已满足时可能绕过此处 |

先在左边断一次。Tint 从白变灰，乘法、输入类型和连接关系都没动。想象把每一个滑杆值编成一种程序，光是每秒 60 次调色就会提出大量几乎相同的请求。把可变值作为参数交给已有程序，代价主要落在数据更新与后续使用上。材质编辑器还可能编译预览资源，断点命中时先认对象。

然后读右边。在纸上把 Dim 代入图，False 只剩 Tint，True 只剩 Tint × 0.25。这是表达式化简示意，最终指令还受编译器优化影响。若 True 独占一张细节贴图采样，False 路径就有机会整段丢掉它。若那张贴图还接到了别的输出，就不能凭这个开关推断整张贴图都会消失。

为什么还要区分静态参数集合和 Shader Map？前者表达材质要做哪些选择，后者组织目标所需的着色器。相同选择在不同平台上也可能需要不同结果。一次请求可能遇到内存已有、派生数据缓存（DDC）可用、只缺部分结果等情况。一个材质又可能涉及不同 Pass、Shader 类型和顶点工厂，编辑器任务计数还可能混入别的资源。

**工程决策**：这个例子只省了一个常数乘法。若需求只是调亮度，通常一个 Scalar Parameter 就够了。把静态开关留给确实能裁掉一段昂贵逻辑、组合数量也能控制的功能。用 Lerp 把权重设成零，也不能保证两个输入中的昂贵采样会被裁掉。

## 做一次能解释零任务的实验（20 分钟）

固定引擎版本、目标 Shader Platform、Feature Level、Material Quality 和预览网格。关闭无关的材质编辑窗口，记录是否启用共享 DDC。每步等任务稳定后再继续。打开 Output Log，关注 LogShaderCompilers 与 LogDerivedDataCache。仅凭日志沉默无法证明命中，找不到证据就写“未知”。无需清空团队缓存。

| 步骤 | 唯一改动 | 预期有效 Dim | 实际新增任务 / 缓存证据 / 截图 |
| --- | --- | --- | --- |
| A | MI_Right 覆盖 Dim，值为 False，建立基线 | 关 | 待测 |
| B | 左侧 PIE 中反复改 Tint | 右侧仍关 | 待测 |
| C | 退出 PIE 并等稳定后，右侧值改 True | 开 | 待测 |
| D | 保持覆盖，右侧值改回 False | 关 | 待测 |
| E | 保持覆盖，再次改 True | 开 | 待测 |

如果只能看到全局待处理数量，就记下峰值和时间窗，新增任务一栏写未知。峰值会随任务完成而下降，不能据此求出累计提交量。

C 和 E 都可能没有可见的新任务。先看画面是否切换、有效参数是否改变，再查对应资源是否已经可用。若 C 有几十个任务，A 到 E 仍然只观察到关、开两种 Dim 值。若想比较重启后的表现，保存后重开编辑器重做，注明磁盘和共享 DDC 可能仍然温热。

[离线实验 · 静态组合计数器](142-static-switch.html)（下载原文件后用浏览器打开）。再加一个独立开关 RedOnly。按页面提示提交四次，键序列应为 00、00、10、00。此时出现过两种组合。再提交 01 和 11，才覆盖四种。两个独立布尔量的理论上限为 2²，实际用到哪些取决于内容。这个计数器只统计输入组合。

## 展厅上线前怎么选？（10 分钟）

假设策划要求玩家在手机上切换“有划痕”和“无划痕”。先问能不能接受瞬间切换。能接受时，可以预建两份静态配置的 MIC，确保两份都被 Cook、加载并在目标设备验证，用组件 SetMaterial 切换。若还要保留用户颜色，提前从两个父实例分别创建 MID，并同步写入当前 Tint。换槽后旧 MID 上的修改不会自动转移。

若要平滑淡入，考虑用普通参数连续混合，并在目标设备测量两路纹理成本。首次切换卡顿时，即使 Shader 已烘焙，也要分开查资源加载和 PSO 创建。把两次切换的时间线带回第 121 课对照。

**交作业**：保留 A、C、E 的截图或日志、一份包含实际函数名的调用栈，以及一条你愿意删掉的静态开关和理由。最后回答开头的问题。切回旧值时程序可能早已可用，是否需要新工作取决于现有结果能否满足请求。

<details><summary>Epic 文档与复核范围</summary>

- [参数表达式 · StaticSwitchParameter](https://dev.epicgames.com/documentation/unreal-engine/material-parameter-expressions-in-unreal-engine?application_version=5.8)
- [SetVectorParameterValue](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic/SetVectorParameterValue?application_version=5.8)
- [UpdateStaticPermutation](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstance/UpdateStaticPermutation?application_version=5.8)
- [CacheShaders](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterial/CacheShaders?application_version=5.8)
- [LoadFromDerivedDataCache](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterialShaderMap/LoadFromDerivedDataCache?application_version=5.8)

本课按公开 API 和文档整理源码阅读路线，未在本地引擎分支逐行跟踪。编译量、缓存命中、UE 与 Android 运行结果均待实测。

</details>

下一课 M09 将把两块展牌扩到一千块。共用一个材质，究竟能合成几次绘制？
