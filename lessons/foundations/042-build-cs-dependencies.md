# 第 42 课 · 依赖明明加了，为什么另一个模块仍然编不过？

[目录](../README.md) · [上一课](041-module-boundary.md) · [离线实验](../../demos/advanced/042-build-cs-dependencies.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

BagGame 已经能算出 50。现在第三个模块 BagHud 只包含 BagGame 的公开头文件。在 BagGame 里编译正常，到了 BagHud 却报 BagScore.h 找不到。奇怪的是，BagHud 自己一行评分代码都没写。

先沿着 include 展开。编译器读到 BagGame 的头文件以后，还必须读到谁？

![BagHud 只包含门面头文件](../../assets/advanced/042-build-cs-dependencies.svg)

## 一、同一个 Public，两个不同的问题 · 10 分钟

在纸上写下三列：模块拥有的文件、它自己的编译环境、别人使用它时需要的编译环境。

| 选择 | 回答的问题 |
| --- | --- |
| BagRules/Public/BagScore.h | 哪个头文件打算给模块外部使用 |
| BagGame 的 PrivateDependencyModuleNames | BagGame 自己实现时要用哪些模块 |
| BagGame 的 PublicDependencyModuleNames | 使用 BagGame 公共接口的编译环境还必须获得哪些依赖 |

即使是私有依赖，BagGame 也可以包含 BagRules 的公共头。它并不因此拥有 BagRules 私有目录的访问承诺。反过来，把依赖改成公共也不会自动把所有 Private 文件发布给别人。

## 二、两份几乎一样的门面 · 15 分钟

沿用第 41 课的 BagRules。BagGame 已经对 Core 声明公共依赖。先看方案 A，写入 BagGame/Public/BagFacade.h。

~~~cpp
#pragma once
#include "CoreTypes.h"
#include "BagScore.h"

inline int32 PreviewScore(int32 Base)
{
    return BagLab::Score(Base, 8);
}
~~~

BagHud 只要包含 BagFacade.h，预处理器就会继续打开 BagScore.h。即便从来没有调用 PreviewScore，也要先找到那个文件。此时 BagGame 可以把 BagRules 移到公共依赖列表，避免在两份列表重复添加。

方案 B 把实现移走。将上面的头文件整体替换为以下内容。

~~~cpp
#pragma once
#include "CoreTypes.h"

BAGGAME_API int32 PreviewScore(int32 Base);
~~~

在 BagGame/Private/BagFacade.cpp 写入实现。

~~~cpp
#include "BagFacade.h"
#include "BagScore.h"

int32 PreviewScore(int32 Base)
{
    return BagLab::Score(Base, 8);
}
~~~

现在公共声明只用 int32，BagRules 可以恢复私有依赖。BAGGAME_API 来自示例模块名，真实工程换成对应模块的宏。两版都是求基础分加 8，区别在于调用者编译时要理解多少实现细节。

## 三、构造一个不会“碰巧可用”的消费者 · 15 分钟

在独立练习工程中，参照上一课创建一个额外的 Runtime 模块 BagHud。把它加入练习项目目标的 ExtraModuleNames 或通过既有依赖入口纳入构建。不要让 BagGame 为了测试反向依赖 BagHud，否则会形成循环。BagHud.Build.cs 的 ModuleRules 构造函数只需要以下直接依赖。

~~~csharp
PrivateDependencyModuleNames.AddRange(new string[] { "Core", "BagGame" });
~~~

在 BagHud 的 Private 目录放一个独立的 BagConsumer.cpp。保留该模块自己的入口文件。

~~~cpp
#include "BagFacade.h"

int32 CheckPreviewFromHud()
{
    return PreviewScore(42);
}
~~~

先断开任何额外的 BagHud 到 BagRules 的边，关闭隐式的共享头影响，逐轮重新编译。把每轮响应文件中与 BagRules/Public 相关的路径记下来。

| 公共头暴露 BagScore.h | BagGame 对 BagRules 的依赖 | 预期 |
| --- | --- | --- |
| 是 | 私有 | 独立消费者缺少头文件路径 |
| 是 | 公共 | 可以通过该依赖取得路径 |
| 否 | 私有 | 消费者不需要查看 BagScore.h |

若第一轮也编过，先检查其他依赖链有没有公开带入 BagRules、工程是否额外添加全局 include 路径。这个现象值得记录，不能用它证明接口自包含。

## 四、能不能用前置声明解决 · 10 分钟

如果公共头只需要声明一个普通类型指针，可以考虑在正确命名空间里前置声明。下面只有声明，不要求知道对象大小。

~~~cpp
struct FScoreConfigLab;
int32 EstimateScore(const FScoreConfigLab* Config);
~~~

若在头文件中按值存放 FScoreConfigLab 成员、访问其字段或继承该类型，通常需要完整定义。模板实例化、析构函数以及 UHT 反射还可能额外要求完整类型。前置声明省掉了一次文本包含，不能保证消除所有链接和模块依赖。

**设计取舍**　把复杂实现移出公开头，可以缩小改动时的重编译范围。若公共 API 的核心就是对方的类型，明确声明公共依赖更直接。别为了减少一行规则而复制一份结构。

## 五、在 UBT 里复核 · 15 分钟

在 Engine/Source/Programs/UnrealBuildTool 中查 ModuleRules.cs、UEBuildModule.cs 和 UEBuildModuleCPP.cs。先从 PublicDependencyModuleNames 与 PrivateDependencyModuleNames 找到依赖图的形成位置，再查 SetupPublicCompileEnvironment 及当前版本创建模块编译环境的调用方。区分头文件搜索路径、预处理定义和链接输入。

打开[交互实验](../../demos/advanced/042-build-cs-dependencies.html)。保持公开头包含 BagScore.h、BagGame 使用私有依赖，再打开 BagHud 直接依赖。错误会消失，但这个变化掩盖了门面泄漏。关闭直接依赖，改用方案 B。两次结果都能通过，却有不同的维护成本。

**验收**　不依赖额外的私有目录、碰巧的 include 顺序或 IDE 缓存，最小消费者能独立编译。下一课再解释为什么同一组规则在 Editor 目标里可用，在 Game 目标里却失败。

## 资料与验证范围

[模块依赖](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-modules) · [ModuleRules 属性](https://dev.epicgames.com/documentation/unreal-engine/module-properties-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · Development Editor 能编，为什么 Development Game 报错？](043-target-rules.md) · [返回目录](../README.md)
