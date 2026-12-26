# 第 49 课 · 把背包工具拷到另一个项目，为什么插件能看到却用不了？

[目录](../README.md) · [上一课](048-module-loading-phase.md) · [离线实验](../../demos/advanced/049-plugin-descriptor.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第二个项目也想用背包校验工具。你把整个 BagAuditEditor 目录复制到了 Plugins，重启后并没有出现一个能启用的插件。补了描述文件，插件终于出现，新的游戏项目又说找不到 BagGame。

复制走的究竟是一个独立工具，还是一块还连着原项目的代码？

![BagAuditKit 在第二个项目中的构建选择](../../assets/advanced/049-plugin-descriptor.svg)

## 一、先找出代码里最贵的假设 · 10 分钟

第 43 课的 BagAuditEditor 直接依赖 BagGame。它知道背包怎么存数据，也知道具体 UI 类型。对单一项目这很方便，但另一个项目的游戏模块可能叫 ArenaGame，根本没有 BagGame。

先把校验问题缩小成“基础攻击是否落在允许范围内”。插件只接受普通整数，项目负责把自己的表格行转换成整数。以后要接入新的物品类型，只改转换层。

~~~mermaid
flowchart TD
    A["BagGame 项目适配"] --> B["BagAuditRuntime 提供校验"]
    C["另一个项目的适配"] --> B
    D["BagAuditTools 编辑器工具"] --> B
    D --> E["UnrealEd"]
~~~

这里画的是依赖方向。先搭空插件验证发现和装载，再按需接入真实业务。不要让通用运行时模块反向引用某个项目的 Game 模块。

## 二、把插件和模块取成不同名字 · 20 分钟

在 C++ 练习项目的 Plugins/BagAuditKit 下建立 BagAuditKit.uplugin。保留第 43 课原来的工程模块，下面两个模块使用不同名称，避免同名冲突。

~~~json
{
  "FileVersion": 3,
  "Version": 1,
  "VersionName": "0.1",
  "FriendlyName": "Bag Audit Kit",
  "Category": "Tools",
  "CanContainContent": true,
  "Modules": [
    { "Name": "BagAuditRuntime", "Type": "Runtime", "LoadingPhase": "Default" },
    { "Name": "BagAuditTools", "Type": "Editor", "LoadingPhase": "PostEngineInit" }
  ]
}
~~~

第一步在插件根目录的 Source/BagAuditRuntime 下创建 BagAuditRuntime.Build.cs。

~~~csharp
using UnrealBuildTool;

public class BagAuditRuntime : ModuleRules
{
    public BagAuditRuntime(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PrivateDependencyModuleNames.Add("Core");
    }
}
~~~

第二步在该模块的 Private/BagAuditRuntime.cpp 放入入口。这个最小模块先不对外发布头文件。

~~~cpp
#include "Modules/ModuleManager.h"
IMPLEMENT_MODULE(FDefaultModuleImpl, BagAuditRuntime)
~~~

第三步创建同级目录 Source/BagAuditTools。将前面的规则和入口各复制一份，文件名、规则类名、构造函数名和 IMPLEMENT_MODULE 的第二个参数全部改成 BagAuditTools。规则里把原来添加 Core 的一行替换成如下依赖。

~~~csharp
PrivateDependencyModuleNames.AddRange(
    new string[] { "Core", "BagAuditRuntime", "UnrealEd" });
~~~

最后，在项目 .uproject 的 Plugins 数组里合并这一项。若已有同名记录，修改原项，避免重复。

~~~json
{ "Name": "BagAuditKit", "Enabled": true }
~~~

重新生成项目文件并构建 Editor 目标。此处没有写菜单或按钮。插件管理页可见、两个模块按阶段加载就是第一轮验收。需要验证运行时使用时，再按第 41 课导出普通校验函数并声明消费模块依赖。

## 三、同一个功能为什么要写三处名字 · 10 分钟

| 位置 | 应填什么 | 管理的问题 |
| --- | --- | --- |
| .uproject 的 Plugins | BagAuditKit | 当前项目是否启用该插件 |
| .uplugin 的 Modules | BagAuditRuntime、BagAuditTools | 插件包含哪些模块、各自的宿主和阶段 |
| BagAuditTools.Build.cs | BagAuditRuntime | 编译工具模块时依赖哪一个代码模块 |

如果插件 A 使用插件 B 的公开函数，通常还要在 A 的 .uplugin 的 Plugins 中声明 B，并在 A 对应模块的 Build.cs 中加入 B 提供的模块名。把插件名当模块名恰好能用，往往因为作者给它们起了相同的名字。

如果游戏直接编译依赖 BagAuditRuntime 并调用其导出函数，关闭插件就不能指望依赖代码自动消失。想支持可选启用，先把强依赖限制在可选适配层，或者为缺少服务设计明确的降级路径。

## 四、从发现到加载读四处源码 · 15 分钟

在 Engine/Source/Runtime/Projects 搜 IPluginManager、FPluginDescriptor、FModuleDescriptor。用 BagAuditKit 作日志过滤条件。

1. 从 PluginManager.cpp 的描述文件搜索流程看候选路径。确认目录里有 .uplugin。引擎找到一个插件根后不会继续无限向其子目录发现嵌套插件。
2. 从 FPluginDescriptor 的读取入口查 Modules 和 CanContainContent。FriendlyName 是展示名称，查找时用插件标识 BagAuditKit。
3. 查 ConfigureEnabledPlugins 或当前分支等效流程，观察项目启用、平台与目标条件。先记录是否发现，再查是否启用。两个问题不能用一个布尔值替代。
4. 在 FModuleDescriptor::LoadModulesForPhase 观察两个模块。若在 Game 进程中没有加载 BagAuditTools，正符合本例对编辑器代码的隔离设计。

## 五、把插件装到第二个项目之前 · 10 分钟

打开[交互实验](../../demos/advanced/049-plugin-descriptor.html)，从工程启用、当前宿主、工具是否还引用旧项目三个维度检查。模型假设插件已被发现，目录和源码完整，工程没有额外强依赖。切到 Game 时，旧工具的错误可能暂时被隐藏。回到 Editor 才能完整验证工具。

实际迁移时，先在干净的第二个 C++ 测试工程放入描述文件、Source 和后续需要的 Content，针对目标引擎重建，避免沿用第一台机器的 Intermediate。记录首条错误中出现的旧项目名。若仍有 BagGame，先找头文件、模块规则或资产引用，别把旧项目一并复制过去。

**复盘**　CanContainContent 已经打开。插件里的默认图标应该用 /Game 访问，还是用另一条虚拟根路径？

## 资料与验证范围

[Epic 插件指南](https://dev.epicgames.com/documentation/unreal-engine/plugins-in-unreal-engine) · [模块描述](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Projects/FModuleDescriptor) · [模块规则](https://dev.epicgames.com/documentation/unreal-engine/module-properties-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 插件里的默认图标，为什么用 /Game 找不到？](050-plugin-content-paths.md) · [返回目录](../README.md)
