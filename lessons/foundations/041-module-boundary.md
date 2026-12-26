# 第 41 课 · 只搬了一个评分函数，为什么工程就编不过了？

[目录](../README.md) · [上一课](040-asset-delivery-audit.md) · [离线实验](../../demos/advanced/041-module-boundary.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包和商店都要显示“基础攻击 + 强化加成”。你把函数从界面里搬到一个名叫 BagRules 的目录。Rider 能跳到定义，构建机却说找不到 BagScore.h。

先把 UE 放在一边。假如你是编译器，拿到商店的 .cpp，至少要知道去哪里读声明。等到生成程序，链接器还得找到对应实现。

![从模块规则走到可执行程序](../../assets/advanced/041-module-boundary.svg)

## 一、从一个函数出发 · 10 分钟

假设只有背包使用评分，私有 .cpp 里的普通函数已经够用。现在游戏、商店和一个批量校验工具都要计算相同分数，三份代码可能在下次改公式时分叉。把稳定规则移到一个只依赖 Core 的模块，可以让没有界面的调用方也使用它。代价是需要维护公共接口和构建依赖。

~~~mermaid
flowchart TD
    A["游戏 UI"] --> C["BagRules 公共接口"]
    B["校验工具"] --> C
    C --> D["私有评分实现"]
    D --> E["Core"]
~~~

图只表达设计意图。本课先接入游戏模块，不创建校验工具。尤其不要让 BagRules 反向读取 UMG 控件，调用方应先把输入提取成普通数值。

## 二、搭出最小模块 · 20 分钟

沿用独立 C++ 练习工程，下面把现有游戏模块叫 BagGame。实际名称不同时，修改自己的游戏模块规则。新模块的四个文件都放在项目 Source/BagRules 下。

**BagRules.Build.cs**

~~~csharp
using UnrealBuildTool;

public class BagRules : ModuleRules
{
    public BagRules(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.Add("Core");
    }
}
~~~

**Public/BagScore.h**

~~~cpp
#pragma once
#include "CoreTypes.h"

namespace BagLab
{
    BAGRULES_API int32 Score(int32 Base, int32 Extra);
}
~~~

**Private/BagScore.cpp**

~~~cpp
#include "BagScore.h"

int32 BagLab::Score(int32 Base, int32 Extra)
{
    return Base + Extra;
}
~~~

**Private/BagRulesModule.cpp**

~~~cpp
#include "Modules/ModuleManager.h"
IMPLEMENT_MODULE(FDefaultModuleImpl, BagRules)
~~~

练习只使用 42 和 8。正式项目要单独规定数值范围和溢出处理。这里不需要再创建一个主游戏模块，原项目已有主入口。

在 .uproject 现有 Modules 数组内追加下列对象，保留其他模块，按 JSON 规则添加分隔逗号。

~~~json
{ "Name": "BagRules", "Type": "Runtime", "LoadingPhase": "Default" }
~~~

在 BagGame.Build.cs 的构造函数内加入 `PrivateDependencyModuleNames.Add("BagRules");`。关闭运行中的编辑器，重新生成项目文件供 IDE 索引，使用已有的 Editor 目标完整构建。修改描述文件和规则后，单靠 Live Coding 不能验证全新的构建关系。

## 三、沿一次调用分辨三种故障 · 10 分钟

在现有 Actor 的 .cpp 直接包含 BagScore.h，在 BeginPlay 中使用下面两行。不要在函数内部写 include。

~~~cpp
const int32 Value = BagLab::Score(42, 8);
UE_LOG(LogTemp, Display, TEXT("Bag score = %d"), Value);
~~~

| 第一条有效错误 | 当时谁还缺信息 | 先看哪里 |
| --- | --- | --- |
| 找不到模块规则类 | UBT | 目录、Build.cs 文件名、类名、构造函数 |
| 找不到 BagScore.h | C++ 预处理阶段 | 使用方依赖、Public 位置和大小写 |
| 找不到 Score 的外部符号 | 链接阶段 | 定义签名、提供方是否被链接、API 导出 |

打开[交互实验](../../demos/advanced/041-module-boundary.html)逐个拨动三个条件。模型中，先失败的阶段会遮住后面的错误。恢复头文件可见以后再遇到链接错误，说明构建走得更远了。

## 四、在源码里找到分工 · 15 分钟

1. 在 Engine/Source/Programs/UnrealBuildTool 内搜索 ModuleRules。查 PublicDependencyModuleNames 和 PrivateDependencyModuleNames，观察它们是构建规则的输入。它们不会替 .cpp 写出函数声明。
2. 查 UEBuildModule 与 UEBuildModuleCPP。跟踪 BagGame 的编译环境如何取得依赖模块的公共目录。先看编译响应文件中是否出现 BagRules/Public，再考虑是否是 IDE 索引问题。
3. 在 Engine/Source/Runtime/Core/Public/Modules/ModuleManager.h 搜 IMPLEMENT_MODULE，观察模块化和单体构建对应的宏分支。运行时的模块入口和 C++ 函数声明解决不同的问题。普通评分函数断点只能证明函数被调用，不能用来统计 StartupModule 次数。

## 五、不装 UE 也能做的对照 · 10 分钟

下载 [build_probe.py](../../demos/advanced/build_probe.py)，在安装了 g++ 或 clang++ 的 Linux 环境运行 `python3 build_probe.py`。脚本在临时目录生成小型标准 C++ 工程，逐次改变头文件搜索路径、参与链接的目标文件和函数签名。输出中的 expected rejection 表示故障如预期出现。

先只看标号 41 的两行。比较有无 -IPublic 的两条编译命令。再看 46 的第一行。即使 Game.o 已经生成，只有它仍不能完成链接。脚本只模拟标准 C++ 工具链，不模拟 UBT 或模块加载。

**复盘**　目前只有 BagGame 的 .cpp 在用 BagRules。若明天把调用挪进 BagGame 的公共头文件，谁也需要看见 BagScore.h？

## 资料与验证范围

[UE 模块](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-modules) · [模块规则](https://dev.epicgames.com/documentation/unreal-engine/module-properties-in-unreal-engine) · [模块导出宏](https://dev.epicgames.com/documentation/unreal-engine/module-api-specifiers-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 依赖明明加了，为什么另一个模块仍然编不过？](042-build-cs-dependencies.md) · [返回目录](../README.md)
