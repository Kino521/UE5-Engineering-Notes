# 第 117 课 · 只加三个开关，为什么着色器编译量突然变大？

[目录](../README.md) · [上一课](116-resolution-budget.md) · [离线实验](../../demos/advanced/117-shader-permutations.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

给宝箱材质加三项功能，泥土、雨水、雨滴细节。低档设备只显示泥土，高档设备允许下雨时显示水滴。最容易写的实现是三个独立静态开关。先把八种组合都列出来，看看哪几种连策划都无法解释。

![先排除无法使用的状态](../../assets/advanced/117-shader-permutations.svg)

## 一、先数有意义的状态 · 15 分钟

假设雨滴细节必须以雨水功能为前提，泥土独立。雨水关闭且雨滴打开有两种泥土状态，都是无效组合。于是 2 × 2 × 2 = 8 个候选只剩 6 个合法状态。另一种表达是把雨水做成干燥、湿润、湿润带水滴三档，再乘泥土两档。

| 参数 | 改动频率 | 本例选择 |
|---|---|---|
| 泥土路径是否存在 | 素材制作时 | 可考虑静态开关 |
| 雨水的表现档位 | 有限的平台或质量配置 | 明确准备需要的合法版本 |
| 雨水强度 | 每秒变化 | 运行时标量 |
| 染色 | 每只宝箱不同 | 运行时参数或适合的逐实例数据 |

静态开关给编译器删掉未选路径的机会。动态标量方便插值，但把结果乘零并不保证之前的采样自动消失。先比较运行的实际代码和构建成本。

## 二、区分材质参数和着色器类型的排列 · 20 分钟

材质实例中的静态参数组合会参与材质着色器映射的身份。引擎着色器类型还可以声明自己的编译维度。在 Runtime/RenderCore/Public/ShaderPermutation.h 查布尔维度与 TShaderPermutationDomain。下面是自定义着色器类内部的示意片段，包含 ShaderPermutation.h，省略类型注册。

~~~cpp
class FUseRain : SHADER_PERMUTATION_BOOL("BAG_RAIN");
class FUseDrops : SHADER_PERMUTATION_BOOL("BAG_DROPS");
using FPermutationDomain = TShaderPermutationDomain<FUseRain, FUseDrops>;

static bool IsLabCombinationValid(int32 Id)
{
    FPermutationDomain P(Id);
    return !P.Get<FUseDrops>() || P.Get<FUseRain>();
}
~~~

在自定义类型的 ShouldCompilePermutation 中把规则与原有平台、功能支持条件一起判断。使用端也要把请求规范成合法组合。只在编译侧剔除、运行时仍查旧 ID，会把节省的编译时间换成缺失变体。此片段不会自动约束材质编辑器中的 Static Switch。

## 三、为什么八个开关状态不等于八个文件 · 15 分钟

~~~mermaid
flowchart TD
 A[材质静态参数] --> B[目标平台与质量条件]
 B --> C[适用的着色器类型]
 D[网格的顶点工厂] --> E[适用的网格着色器]
 C --> E
 E --> F[过滤排列和使用条件]
 F --> G[请求编译或读取缓存]
~~~

回到第 110 课，同一个材质用于不同顶点来源时，适用的网格着色器集合可能变化。再看 FMaterialShaderMapId 及实际 Shader Type 的 ShouldCompilePermutation。并非每一层都做完整笛卡尔积，未引用组合、平台筛选、缓存命中和代码去重都会改变统计。

## 四、用最小样本验证 · 15 分钟

打开[交互实验](../../demos/advanced/117-shader-permutations.html)，开启雨滴依赖，再增加两个独立布尔维度。分别记录候选和合法数。乘上两种假设的顶点路径只用于估计请求上界，不能直接当成真实编译作业数。

在测试工程创建同父材质的两个实例，先只改标量，再改静态参数并保存。记录目标平台、材质使用标记、编译队列和输出差异。若第二次打开没有新作业，如何区分没有产生新排列，还是已经从缓存取回？下一课沿 Shader Map 查这条链。

## 资料与验证范围

[实例材质与静态参数](https://dev.epicgames.com/documentation/unreal-engine/instanced-materials-in-unreal-engine) · [布尔排列维度](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FShaderPermutationBool) · [材质着色器映射标识](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FMaterialShaderMapId)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 编辑器秒开材质，为什么 Android 包还会缺 Shader？](118-shader-map-cook.md) · [返回目录](../README.md)
