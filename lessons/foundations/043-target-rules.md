# 第 43 课 · Development Editor 能编，为什么 Development Game 报错？

[目录](../README.md) · [上一课](042-build-cs-dependencies.md) · [离线实验](../../demos/advanced/043-target-rules.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

你给背包加了一个检查装备配置的按钮。编辑器里点击一次就能列出缺失的图标。打 Android Development 包时，UBT 却开始追问 UnrealEd 为什么出现在游戏的依赖链里。

两次都叫 Development。真正改变的还有一项，编出来的程序要扮演什么角色？

![目标角色决定可用模块范围](../../assets/advanced/043-target-rules.svg)

## 一、先拆开三个经常混写的词 · 10 分钟

| 维度 | 示例 | 这次决定什么 |
| --- | --- | --- |
| Target | BagGameEditor 或 BagGame | 选择哪份目标规则，构建编辑器还是游戏 |
| Platform | Win64 或 Android | 平台实现、工具链和产物形式 |
| Configuration | Development 或 Shipping | 优化、诊断与构建策略 |

每个目标有自己的 Target.cs。Development Editor 通常指编辑器目标配 Development 配置。游戏 Development 仍然是游戏。PIE 跑起来很像手机游戏，进程却仍可能是带编辑器支持的程序。

如果只比较 Win64 Editor 和 Android Game，同时改了两个变量。先在 Win64 编一次 Game。若此时已出现同一条 UnrealEd 引用链，先处理目标边界，暂时不必更换 NDK。

## 二、给检查按钮找一个家 · 15 分钟

沿用前两课。BagRules 负责纯评分，BagGame 负责运行时数据，新增 BagAuditEditor 放校验工具。依赖应从工具指向运行时。手机需要的是校验后的数据，不必携带编辑器操作。

~~~mermaid
flowchart TD
    E["BagGameEditor 目标"] --> T["BagAuditEditor"]
    T --> U["UnrealEd"]
    T --> G["BagGame"]
    P["BagGame 游戏目标"] --> G
    G --> R["BagRules"]
~~~

先观察现有 Target.cs。下例分两段，分别对应两个已有目标的构造函数内部。保留项目生成的构建版本、包含顺序和其他选项。已经加入的模块不重复添加。若还在做第 42 课的 BagHud 实验，保留原有测试条目。

~~~csharp
// BagGame.Target.cs，类名 BagGameTarget
Type = TargetType.Game;
ExtraModuleNames.Add("BagGame");
~~~

~~~csharp
// BagGameEditor.Target.cs，类名 BagGameEditorTarget
Type = TargetType.Editor;
ExtraModuleNames.AddRange(new string[] { "BagGame", "BagAuditEditor" });
~~~

ExtraModuleNames 给出入口模块，后续还要展开模块依赖。游戏目标没直接写 UnrealEd，也可能通过某个插件或 BagGame 间接拉入它。

## 三、接出一个可验证的空模块 · 15 分钟

在 .uproject 的 Modules 数组追加对象。现有其他模块不要删除。

~~~json
{ "Name": "BagAuditEditor", "Type": "Editor", "LoadingPhase": "Default" }
~~~

新建 Source/BagAuditEditor/BagAuditEditor.Build.cs。这里特意让编辑器依赖停留在工具内部。先用最小入口验证构建，不实现工具菜单。

~~~csharp
using UnrealBuildTool;

public class BagAuditEditor : ModuleRules
{
    public BagAuditEditor(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.AddRange(
            new string[] { "Core", "BagGame", "UnrealEd" });
    }
}
~~~

在 Private/BagAuditEditorModule.cpp 加上以下入口。关闭编辑器后构建，再启动一次观察日志。

~~~cpp
#include "Modules/ModuleManager.h"
#include "Logging/LogMacros.h"

class FBagAuditEditorModule final : public IModuleInterface
{
public:
    virtual void StartupModule() override
    {
        UE_LOG(LogTemp, Display, TEXT("BagAuditEditor started"));
    }
};

IMPLEMENT_MODULE(FBagAuditEditorModule, BagAuditEditor)
~~~

启动日志只能证明这一进程执行了入口。Game 日志里没看见它也不能单独证明完全未编入。还要查目标的模块清单、构建记录和链接输入。

## 四、为什么包住一行 C++ 仍然失败 · 15 分钟

假设 BagGame.Build.cs 无条件添加 UnrealEd，而调用代码已经包进 WITH_EDITOR。UBT 先根据规则构造依赖，C++ 预处理器还没来得及裁剪源码，就可能因目标不允许该模块而失败。

| 位置 | 作用 |
| --- | --- |
| Target.cs 的 Type | 决定目标角色 |
| Build.cs 对 Target.Type 的判断 | 控制符合条件时才加入哪些构建依赖 |
| C++ 的 WITH_EDITOR | 编译时是否包含相关编辑器代码 |
| WITH_EDITORONLY_DATA | 与仅编辑器数据相关的编译条件，不能代替编辑器模块依赖判断 |
| UE_BUILD_SHIPPING | 标识 Shipping 配置，用来回答另一个问题 |

在 Engine/Source/Programs/UnrealBuildTool 中从 TargetRules.cs 追踪 Type，再在 UEBuildTarget.cs 搜 ExtraModuleNames 进入模块展开。查 ModuleRules.cs，沿错误信息中的 referenced via 链定位最早从运行时跨入编辑器的那一条边。最后在 Runtime/Core/Public/Misc/Build.h 与目标编译定义中核对宏值。不要自行重新定义引擎宏去掩盖依赖错误。

## 五、三次构建锁定范围 · 10 分钟

在 Windows 上使用匹配工程版本的 Engine/Build/BatchFiles/Build.bat。示例需要换成实际路径与目标名。构建等待时间另计。

~~~powershell
$build = "D:\UE\Engine\Build\BatchFiles\Build.bat"
$project = "D:\Lab\BagGame\BagGame.uproject"
& $build BagGameEditor Win64 Development "-Project=$project" -WaitMutex
& $build BagGame Win64 Development "-Project=$project" -WaitMutex
& $build BagGame Android Development "-Project=$project" -WaitMutex
~~~

每轮分别保存命令、退出码和第一条有效错误。最后一条需要已安装匹配版本的 Android 工具链，原生目标编译成功也不等于 Cook、签名和安装已经通过。

打开[交互实验](../../demos/advanced/043-target-rules.html)。保留错误的运行时依赖，将目标从 Editor 切换到 Game，再切换 Development 与 Shipping。观察为什么改配置无法纠正依赖方向。模型只包含两个目标和一条越界边。

**复盘**　如果第一条错误变成找不到 generated.h，说明已经碰到了另一层构建工作。下一课跟踪谁生成这个头文件。

## 资料与验证范围

[UBT Target 规则](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-build-tool-target-reference) · [UE 模块](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-modules) · [构建配置](https://dev.epicgames.com/documentation/unreal-engine/build-configurations-reference-for-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 找不到 generated.h，是谁忘了提交文件？](044-uht-generated-headers.md) · [返回目录](../README.md)
