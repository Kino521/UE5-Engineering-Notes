# 第 51 课 · 插件里有一份文本，为什么打包后找不到了？

[目录](../README.md) · [上一课](050-plugin-content-paths.md) · [离线实验](../../demos/advanced/051-runtime-dependencies.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

BagAuditKit 多了一份 Extras/BagRules.txt，里面只有一行 RuleVersion=7。编辑器里用 FFileHelper 能读到，打成独立包以后失败。同事把文件挪进 Content，再点一次打包，还是没读到。

先把上节课的纹理拿开。普通文本没有 UTexture2D，也没有对象路径。现在要解决的是“构建时谁负责带上它，运行时谁负责打开它”。

![普通文本如何到达读取者](../../assets/advanced/051-runtime-dependencies.svg)

## 一、把三个目录当成三份独立证据 · 10 分钟

工程目录里存在，说明开发机有源文件。运行时依赖出现在目标收据里，说明构建记录了交付意图。暂存目录、清单或容器中存在，才说明当前打包流程处理了它。最后还要用真正的读取接口验证内容。

先问使用者需要什么能力。只要 UE 能返回文本，选择 UFS 做第一轮。第三方库只接受操作系统路径时，要考虑 NonUFS 和平台实际部署位置。不能把 UE 虚拟文件名直接交给不了解容器的原生库。

| 使用者 | 练习选择 | 要验证的事情 |
| --- | --- | --- |
| UE 的 FFileHelper | UFS | UE 文件层能定位并返回内容，可能位于 Pak 中 |
| 桌面原生库的普通文件接口 | NonUFS | Stage 保留散文件，传给库的实际路径可打开 |
| 移动端第三方 SDK | 按 API 契约选择 | 最终安装布局、可读路径和所需访问方式都要验证 |

UFS 允许按打包策略纳入容器，不能推出所有平台一定单独生成某个 Pak。NonUFS 也不能保证安装后存在任意指定的绝对路径。先在 Win64 练习，再到 Android 重新验收。

## 二、第一轮只交付一份已知内容 · 15 分钟

在项目 Plugins/BagAuditKit/Extras 下新建 BagRules.txt，内容是 RuleVersion=7。用 UTF-8 保存。把下面语句加入第 49 课 BagAuditRuntime.Build.cs 的构造函数，使用完整的 C# 类型名避免漏掉 using。

~~~csharp
string RulePath = System.IO.Path.Combine(
    PluginDirectory, "Extras", "BagRules.txt");
RuntimeDependencies.Add(RulePath, StagedFileType.UFS);
~~~

这里使用已存在的源路径，未请求额外复制到二进制目录。PluginDirectory 指向当前插件，ModuleDirectory 指向模块目录。把文件交付放到只有 Editor 目标才编入的 BagAuditTools 中，游戏目标可能根本没有这条记录。

在练习工程中重新构建该 Game 目标并做一次完整 Stage，避免沿用改动前的收据。配置一个全新的输出位置。记录项目名、目标、平台、配置和打包时间。第二轮只把 UFS 改为 NonUFS，另用一个输出位置。两轮都保持文件名、正文和使用者代码不变。

## 三、读取探针必须给出正文 · 15 分钟

把函数放在上节课已添加 Projects 依赖的 BagGame .cpp 中。使用插件根目录，注意不是 Content 目录。仅打印本实验预设的版本字段，不把实际产品配置或密钥写进日志。

~~~cpp
#include "CoreMinimal.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

static void ReadRulesFileLab()
{
    auto Plugin = IPluginManager::Get().FindPlugin(TEXT("BagAuditKit"));
    if (!Plugin.IsValid() || !Plugin->IsEnabled())
    {
        UE_LOG(LogTemp, Warning, TEXT("BagAuditKit unavailable"));
        return;
    }
    const FString Path = FPaths::Combine(
        Plugin->GetBaseDir(), TEXT("Extras"), TEXT("BagRules.txt"));
    FString Body;
    const bool Loaded = FFileHelper::LoadFileToString(Body, *Path);
    Body.TrimStartAndEndInline();
    const bool Match = Loaded && Body == TEXT("RuleVersion=7");
    UE_LOG(LogTemp, Display, TEXT("Path=%s Loaded=%d Match=%d"),
        *Path, Loaded, Match);
}
~~~

若要求逐字符严格比较，用 Equals 配合 ESearchCase::CaseSensitive；若要求逐字节校验，不要先裁剪空白，改用字节数组。这里关注是否读到了期望版本。Loaded=1 且 Match=0 时，优先查旧副本、读取路径和当前发布批次。

**防止假阳性**　把整个独立输出目录放到无项目源目录依赖的测试环境里运行。即使名称相同，也不要让测试进程悄悄从开发目录读到那份文本。若项目打包流程会重映射插件路径，先比对最终清单与实际 Path。

## 四、带着文件名走一遍源码 · 15 分钟

1. 在 Engine/Source/Programs/UnrealBuildTool 搜 RuntimeDependencyList 和 StagedFileType。对照只有路径的 Add 重载与指定目标、来源两条路径的重载。确认调用的是哪一种。
2. 在同一工具中查 TargetReceipt 与 RuntimeDependencies 写入位置。在这次产出的目标 .target 文件中搜索 BagRules.txt。确认这是 Game 对应的当前收据。
3. 在 Engine/Source/Programs/AutomationTool 搜 StageRuntimeDependencies 或从读取收据的路径追到 DeploymentContext。查 UFS、NonUFS 的去向，核对是否有过滤、目录重映射或重复来源。
4. 从 Runtime/Core/Private/Misc/FileHelper.cpp 的 LoadFileToString 向下跟到实际读取。若是传统 Pak，接上第 125–128 课的文件链与候选路径。若使用平台专有部署，跟踪平台最终安装后的路径。

~~~mermaid
flowchart TD
    A["源文件和模块规则"] --> B{"Game 收据有条目？"}
    B -->|否| C["查插件启用、目标与构建批次"]
    B -->|是| D{"Stage 或容器中存在？"}
    D -->|否| E["查过滤与路径映射"]
    D -->|是| F["对照运行时接口与正文"]
~~~

## 五、用四次实验判断该改哪一层 · 10 分钟

打开[交互实验](../../demos/advanced/051-runtime-dependencies.html)。假设桌面环境中 UFS 文件已入容器，NonUFS 已按预期保留散文件，UE 文件层允许读取这份散文件。切换到原生读取后，观察为什么同一条路径会得到不同结果。再关掉规则或使用错误路径，确认错误属于哪一步。

上机时额外记一列“是否能由第三方库实际打开”。FFileHelper 成功不能代替 SDK 验证。若项目 SDK 支持传入内存，可以评估由 UE 读取后传入数据，先确认缓冲区寿命和所有权。

**复盘**　如果文件里只是一个按平台调整的默认值，非得自己发明文本覆盖顺序吗？下一课利用配置系统观察同一个键在不同目标上的有效值。

## 资料与验证范围

[运行时依赖与 Stage 文件类型](https://dev.epicgames.com/documentation/unreal-engine/integrating-thirdparty-libraries-into-unreal-engine) · [ModuleRules 属性](https://dev.epicgames.com/documentation/unreal-engine/module-properties-in-unreal-engine) · [插件接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Projects/IPlugin)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 改了 DefaultGame.ini，为什么手机还在用旧值？](052-config-hierarchy.md) · [返回目录](../README.md)
