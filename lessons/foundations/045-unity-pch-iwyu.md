# 第 45 课 · 没改过的 .cpp 为什么今天突然编不过？

[目录](../README.md) · [上一课](044-uht-generated-headers.md) · [离线实验](../../demos/advanced/045-unity-pch-iwyu.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

周一，Panel.cpp 调用 BagScore，构建成功。周二，同事只修改了另一个文件，Panel.cpp 却提示 BagScore 未声明。你看了版本差异，Panel.cpp 一个字符都没变。

有一个东西可能变了。送给编译器的那一整份输入，昨天和今天真的是同一份吗？

![Panel.cpp 里的声明从哪来？](../../assets/advanced/045-unity-pch-iwyu.svg)

## 一、把编译器眼中的代码摊开 · 10 分钟

假设 Other.cpp 包含 BagScore.h，Panel.cpp 忘了包含。先看两个文件各自编译时的输入。预处理器负责展开 include，编译器处理展开后的翻译单元。Other.cpp 的声明不会自然传播到另一个独立翻译单元。

为了减少重复解析公共头的时间，构建系统可以生成一份较大的源文件，把多份 .cpp 纳入同一翻译单元。若 Other.cpp 被放在前面，Panel.cpp 有可能看见前面引入的声明。调换顺序或重新分组后，错误才显露出来。

~~~cpp
// 仅模拟生成输入，请不要把这个文件加入 UE 项目
#include "Other.cpp"
#include "Panel.cpp"
~~~

这正是 Unity Build 的取舍。共享解析工作可以缩短一些构建，也改变了翻译单元的边界。文件作用域里的重名声明、未清理的宏以及偶然可见的定义，都可能因此改变编译结果。

## 二、先用真实编译器复现 · 15 分钟

下载第 41 课的 [build_probe.py](../../demos/advanced/build_probe.py)。Linux 环境安装 Python 3 和 g++ 或 clang++ 后执行 `python3 build_probe.py`。只观察标号 45 的三次尝试。

| 尝试 | 输入 | 预期 |
| --- | --- | --- |
| combined | Other.cpp 先包含 BagScore.h，再合入 Panel.cpp | 编译通过 |
| isolated | 只有缺 include 的 Panel.cpp | 找不到 BagScore 声明 |
| fixed | 给 Panel.cpp 补上直接 include 后单独编译 | 编译通过 |

脚本里的 -IPublic 在三次编译中都存在。为什么第二次仍然失败？搜索路径只回答“如果要求打开这个文件，去哪儿找”。没有 include 触发查找，编译器不会主动扫描 Public 目录并猜测函数来源。

扩展实验只修改本地脚本副本，把 Combined.cpp 内两个 include 互换。原脚本期待成功，因此会停止并报告编译器诊断。保留诊断后恢复原顺序。这个反例能区分“合并本身有用”与“合并时恰好借到前面的声明”。

## 三、再加一个容易混淆的变量 · 10 分钟

PCH 是预编译头，用来复用一组公共头的解析结果。Unity 决定哪些源文件合并，PCH 决定哪些头的编译状态可以复用。即使关闭 Unity，项目的共享或强制包含头也可能让漏写的声明继续可见。

打开[交互实验](../../demos/advanced/045-unity-pch-iwyu.html)，让 Panel 不直接包含评分头。先只开前置合并，再只开“PCH 恰好提供声明”，最后同时关掉。模拟的是 PCH 中恰好含有目标声明的特例，真实项目默认共享头未必包含你的业务接口。

| 观察 | 更合适的下一步 |
| --- | --- |
| 仅合并时通过 | 展开实际合并输入，检查前面的 include |
| 独立编译也通过，去掉预编译头才失败 | 查预编译头或其他强制包含文件 |
| 直接 include 后提示文件不存在 | 回到第 42 课查模块依赖与大小写 |
| 只在合并时失败 | 搜文件内同名符号、宏污染与包含顺序 |

## 四、在 UE 工程里找到编译器实际收到的文件 · 20 分钟

选一个独立练习模块。保留完整构建日志。先建立默认配置的基线，再在该模块 Build.cs 的构造函数内做单变量对照。以下是两轮设置，第二轮才用最后一行替换原来的 PCHUsage。

~~~csharp
// 第一轮，仅关本模块的 Unity
bUseUnity = false;

// 第二轮，保留上一行，再用以下设置替换原 PCHUsage
PCHUsage = PCHUsageMode.NoPCHs;
~~~

对照项目所用 ModuleRules.cs 确认这些选项。共享构建环境、工具链和版本可能额外限制设置，最终检查编译命令与生成输入。不要长期改动引擎模块来验证一个游戏文件。

从 Engine/Source/Programs/UnrealBuildTool 追三个问题。

1. 在 ModuleRules.cs 看 bUseUnity 与 PCHUsage，在 TargetRules.cs 查 bUseUnityBuild 和 bUseAdaptiveUnityBuild。看本地目标怎样把项目级决定传到模块级。
2. 在 UEBuildModuleCPP.cs 及 Unity 相关实现中搜索 GenerateUnityCPPs 或日志中出现的合并文件名。观察本次 Panel.cpp 是否单独被编，是否被自适应分组移出。工作集检测随版本和源码管理方式变化。
3. 在 Intermediate 下按本轮日志定位 .rsp 和合并源文件。查 Panel.cpp 前一份文件，查工具链的强制包含和 PCH 参数。Windows 与 Clang 参数写法不同，比较实际命令，不照搬另一平台开关。

## 五、把“恰好通过”变成稳定通过 · 10 分钟

有配套头时，通常先在 .cpp 包含自己的对应头，再显式包含直接使用的依赖。若公共头按值包含一个类型，就让它自己具备所需定义。只用指针或引用时按第 42 课判断能否前置声明。不要把一切塞进巨大的公共头。

验收按“独立且无 PCH → 恢复 PCH → 恢复默认 Unity”执行，每次保留首条错误和编译输入。修复后若三个阶段都能产生目标文件，仍需进行最终链接。下一课解决的正是“编译都绿了，为什么还没有可执行文件”。

## 资料与验证范围

[模块规则](https://dev.epicgames.com/documentation/unreal-engine/module-properties-in-unreal-engine) · [UBT 目标选项](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-build-tool-target-reference) · [IWYU 原则（4.27 版背景阅读）](https://dev.epicgames.com/documentation/unreal-engine/iwyu?application_version=4.27)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 声明和实现都有，链接器为什么还说找不到？](046-linker-module-api.md) · [返回目录](../README.md)
