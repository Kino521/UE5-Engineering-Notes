# 第 53 课 · 策划改了预览数量，为什么游戏还在读 2？

[目录](../README.md) · [上一课](052-config-hierarchy.md) · [离线实验](../../demos/advanced/053-developer-settings.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 52 课给背包配了一个预览窗口。策划希望在 Project Settings 里直接填数量。你加了设置类，删掉手写的 GetInt，启动后却发现原来的 Android 限制失效了。先把两个读取点的完整地址写在纸上，问题往往就出来了。

![给两个读取者分别寻址](../../assets/advanced/053-developer-settings.svg)

## 一、同名字段的两封信 · 10 分钟

以前由调用者指定文件、节名、键名。现在让反射系统根据类和属性找配置。两边都叫 WindowSize，只说明最后一段相同。

| 地址组成 | 第 52 课 | 本课 |
|---|---|---|
| 类别 | GGameIni | Config=Game |
| 节 | BagLab.Preview | /Script/BagGame.BagPreviewSettings |
| 键 | WindowSize | WindowSize |
| 缺值时 | 业务代码提供 2 | 类中初始化为 2 |

假如只迁移 DefaultGame.ini，AndroidGame.ini 中旧节的 1 仍能被旧代码读到。新类却只看到项目层的 4。两份日志都可信，它们在问不同的问题。

## 二、让引擎替我们发现设置页 · 20 分钟

在 BagGame 模块的 Private 中放 BagPreviewSettings.h，Build.cs 的 PrivateDependencyModuleNames 加入 DeveloperSettings。如果把这个继承关系暴露到公共头，再检查使用者所需的公共依赖。

~~~cpp
#pragma once
#include "Engine/DeveloperSettings.h"
#include "BagPreviewSettings.generated.h"

UCLASS(Config=Game, DefaultConfig, meta=(DisplayName="Bag Preview"))
class UBagPreviewSettings : public UDeveloperSettings
{
    GENERATED_BODY()
public:
    UPROPERTY(Config, EditAnywhere, Category="Preview",
              meta=(ClampMin="0", ClampMax="8"))
    int32 WindowSize = 2;
};
~~~

将下面两行放进 Config/DefaultGame.ini。在 Config/Android/AndroidGame.ini 用相同的节名、值改为 1。类去掉 U 前缀，模块用实际编译的模块名。

~~~ini
[/Script/BagGame.BagPreviewSettings]
WindowSize=4
~~~

在消费处包含该头，读取类默认对象（CDO）。

~~~cpp
const auto* Settings = GetDefault<UBagPreviewSettings>();
const int32 Count = FMath::Clamp(Settings->WindowSize, 0, 8);
UE_LOG(LogTemp, Display, TEXT("%s raw=%d use=%d"),
    *Settings->GetClass()->GetPathName(), Settings->WindowSize, Count);
~~~

Config 属性参与配置加载，EditAnywhere 让属性可编辑，DefaultConfig 影响默认配置的写入位置。编辑器元数据能减少填错的机会，手工合并的 ini 仍需业务校验。0 表示关闭预览，别用布尔判断把它还原成 2。

## 三、沿源码分两趟读 · 15 分钟

1. 在 Runtime/DeveloperSettings/Public/Engine/DeveloperSettings.h 查 GetContainerName、GetCategoryName、GetSectionName。追踪编辑器注册设置的调用者，记录页面归属。改 DisplayName 后查看类路径是否变化。
2. 在 Runtime/CoreUObject/Private/UObject/Obj.cpp 搜 UObject::LoadConfig，条件限定到目标类。在创建默认对象时观察配置节、属性标记和读取后的数值。加载可能早于按钮点击，启动调试时就设好断点。
3. 再在背包入口停下，连续调用两次 GetDefault 比较地址。读共享默认值的好处是不同面板遵循同一契约。代价是把它当作单个玩家的临时草稿会污染其他读者。

## 四、用一次失败证明迁移完整 · 20 分钟

打开[交互实验](../../demos/advanced/053-developer-settings.html)，先关掉新平台节，再关新项目节。旧节从 1 调到 8，观察右边读数是否跟着变。随后按表在测试分支做冷启动，每次只动一个位置，排除本地生成配置干扰。

| 操作 | 应观察到的证据 |
|---|---|
| 只留旧节 | 旧 GetInt 命中，新 CDO 取 2 |
| 增加新项目节 | 新 CDO 取 4 |
| 增加新 Android 节并重新打包 | Android 取 1，桌面仍取 4 |
| 手改有效层为 12 | 对比 raw 和 use，消费值最多 8 |

在设置页再改一次值，检查版本控制差异。确认所有读取点已迁移后再清理旧节。若老版本仍由同一条配置流水线供给，保留兼容输出直到老版本退役。

**留给下一课**　玩家在自己手机上选了 30 帧，为什么不能直接把这个选择写进项目默认配置？

## 资料与验证范围

[设置基类](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/DeveloperSettings/UDeveloperSettings) · [配置层级](https://dev.epicgames.com/documentation/unreal-engine/configuration-files-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 点了取消，为什么重开游戏还是 30 帧？](054-game-user-settings.md) · [返回目录](../README.md)
