# 第 50 课 · 插件里的默认图标，为什么用 /Game 找不到？

[目录](../README.md) · [上一课](049-plugin-descriptor.md) · [离线实验](../../demos/advanced/050-plugin-content-paths.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

你在 BagAuditKit 的 Content/Icons 下创建了一张 T_Default。编辑器选中它可以预览，代码里却写成了 /Game/Icons/T_Default.T_Default。更糟的是，项目自己也有一张同名图，程序没有报错，却拿到了一张蓝色旧图。

先拿两张颜色不同的测试图做对照。插件图为绿色，项目图为蓝色。图中的根名称按本练习的默认挂载方式推导，实际以引擎报告为准。

![同名纹理属于不同的包](../../assets/advanced/050-plugin-content-paths.svg)

## 一、把四种地址写在一张纸上 · 10 分钟

| 要找的东西 | 示例 | 常用位置 |
| --- | --- | --- |
| 插件目录下的文件 | Plugins/BagAuditKit/Content/Icons/T_Default.uasset | 编辑器工程目录 |
| 长包名 | /BagAuditKit/Icons/T_Default | 资产包与注册表 |
| 对象路径 | /BagAuditKit/Icons/T_Default.T_Default | FSoftObjectPath |
| 引用文本 | 带类型前缀和引号的 Copy Reference 输出 | 编辑器复制与核对 |

插件的 Content 是物理目录名。一般不应再把 Content 拼到虚拟根后面。点号后面是包内对象名称，本例顶层纹理和包的短名碰巧相同。第 49 课的 BagAuditRuntime 则是模块名，不能从它推断插件内容根。

在内容浏览器显示插件内容，找到绿色图，右键 Copy Reference。先从复制结果中分辨类路径和对象路径，再逐个比较字符。新建对照资产时在两个目录各自创建，避免移动旧资产留下重定向器干扰。

## 二、先问插件管理器，别猜硬盘位置 · 15 分钟

为方便在游戏测试 Actor 中观察，把下面函数放进 BagGame 模块的 .cpp。使用方的 Build.cs 应具备 Core、CoreUObject、Engine 和 Projects 依赖。已有项不要重复添加。这里通过插件管理器按名字查询，不直接调用插件导出函数。

~~~cpp
#include "CoreMinimal.h"
#include "Interfaces/IPluginManager.h"
#include "Misc/PackageName.h"

static void DumpIconRootLab()
{
    auto Plugin = IPluginManager::Get().FindPlugin(TEXT("BagAuditKit"));
    if (!Plugin.IsValid())
    {
        UE_LOG(LogTemp, Warning, TEXT("BagAuditKit not discovered"));
        return;
    }
    UE_LOG(LogTemp, Display, TEXT("Enabled=%d Content=%d Dir=%s"),
        Plugin->IsEnabled(), Plugin->CanContainContent(),
        *Plugin->GetContentDir());
    if (!Plugin->IsEnabled() || !Plugin->CanContainContent()) return;

    const FString Root = Plugin->GetMountedAssetPath();
    if (Root.IsEmpty()) return;
    const FString Package = Root / TEXT("Icons/T_Default");
    FString Candidate;
    const bool Mapped = FPackageName::TryConvertLongPackageNameToFilename(
        Package, Candidate, FPackageName::GetAssetPackageExtension());
    UE_LOG(LogTemp, Display, TEXT("Root=%s Package=%s Map=%d Candidate=%s"),
        *Root, *Package, Mapped, *Candidate);
}
~~~

在测试 Actor 的 BeginPlay 调用。先记录返回的根是否与 Copy Reference 的对象路径一致。路径转换成功只说明可以按规则算出一个候选文件名。它没有替你验证包是否存在、是否已经 Cook、对象是否可加载。

## 三、让程序自己暴露拿错图的问题 · 15 分钟

在同一个 .cpp 再加入 SoftObjectPath 和纹理头。下面的同步加载只用于隔离实验，在游戏线程手动触发，别放在滚动列表的每次绑定里。

~~~cpp
#include "UObject/SoftObjectPath.h"
#include "Engine/Texture2D.h"

static void ProbeIconLab(const FString& Text)
{
    const FSoftObjectPath Path(Text);
    UTexture2D* Texture = Cast<UTexture2D>(Path.TryLoad());
    UE_LOG(LogTemp, Display, TEXT("Requested=%s Actual=%s"),
        *Text, *GetPathNameSafe(Texture));
}
~~~

分别传入 /Game/Icons/T_Default.T_Default 和 /BagAuditKit/Icons/T_Default.T_Default。两条都成功时，实际对象路径仍应不同。若日志只打印 true，两次都绿，问题就藏起来了。再试目标根下不存在的 T_Missing.T_Missing，观察转换和真正加载之间的区别。

在打包实验中，字符串常量本身未必建立 Cook 依赖。用练习地图的可编辑纹理属性显式引用两份资产，确保用已知交付的对照组验证路径。此时只是验证身份，不能再拿这轮数据测首次加载开销。

## 四、沿源码找出三层职责 · 15 分钟

1. 在 Engine/Source/Runtime/Projects/Public/Interfaces/IPluginManager.h 查看 FindPlugin 与 IPlugin 的目录和内容根接口。到 Private/PluginManager.cpp 查当前实例如何得到挂载根及注册时机。
2. 在 Runtime/CoreUObject 的 PackageName.h 与 PackageName.cpp 搜 RegisterMountPoint、TryConvertLongPackageNameToFilename。观察输入的虚拟根如何换成文件系统前缀。只观察，不需要为已有插件再注册一份根。
3. 在 SoftObjectPath 相关实现中跟 TryLoad，比较对象路径与真实 UObject 的 GetPathName。若有旧引用，检查编辑器重定向与包名变更。

~~~mermaid
flowchart TD
    A["已发现插件"] --> B{"启用且允许内容？"}
    B -->|否| C["回到描述和启用规则"]
    B -->|是| D["读取实际虚拟根"]
    D --> E["核对完整对象路径"]
    E --> F{"实际对象路径匹配？"}
    F -->|否| G["检查重名、重定向和交付"]
    F -->|是| H["检查控件最终使用的对象"]
~~~

包名根与第 128 课的 Pak 文件挂载根各自解决不同层的问题。把 PakOrder 调得很高不会把 /Game 自动改写成 /BagAuditKit。

## 五、把默认图标故障拆成四个用例 · 10 分钟

打开[交互实验](../../demos/advanced/050-plugin-content-paths.html)，分别选项目根和插件根，再决定两个目录是否各有同名图。网页的目标始终是绿色图标。先让两份都存在，观察加载成功仍可能是错误结果。再只保留插件图，观察同一个错误请求为何从错图变成了空图。

**验收**　给出请求对象路径、实际对象路径和当前使用该对象的控件。若你想读的是插件 Extras 下的一份普通文本，它没有 UObject 和包内对象名。下一课从文件交付规则开始。

## 资料与验证范围

[IPlugin 接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Projects/IPlugin) · [查找插件](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Projects/IPluginManager/FindPlugin) · [插件内容](https://dev.epicgames.com/documentation/unreal-engine/plugins-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 插件里有一份文本，为什么打包后找不到了？](051-runtime-dependencies.md) · [返回目录](../README.md)
