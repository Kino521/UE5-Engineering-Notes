# 第 47 课 · 点了三次 Play，StartupModule 应该执行几次？

[目录](../README.md) · [上一课](046-linker-module-api.md) · [离线实验](../../demos/advanced/047-startup-module-count.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

测试发来一份日志，里面三行都是 BagRules started。有人准备立刻加一个 static bool，防止重复初始化。先把这个改动放一放。三行日志来自同一个进程吗？是同一次模块装载吗？还是一次输出被收集了三遍？

先把 PIE 固定为同进程、单玩家，模块随编辑器启动装载，期间没有卸载或重新加载。下图只演示这些条件成立的情况。

![按三种寿命统计事件](../../assets/advanced/047-startup-module-count.svg)

## 一、先把三只时钟分开 · 10 分钟

启动编辑器，点击 Play、Stop 三轮，再关闭编辑器。在纸上把日志写到三条轨道。

| 观察对象 | 事件 | 本轮假设下的预期 |
| --- | --- | --- |
| 编辑器进程 | 启动和退出 | 一次 |
| BagRules 模块 | 装载后的 StartupModule | 一次 |
| 关卡中唯一的练习 Actor | 每轮进入游戏时 BeginPlay | 三次 |

这里的“一次”有前提。换成独立游戏进程、启动多个客户端、执行会加载该模块的命令行工具，汇总文件里可能出现多个进程的启动记录。一次 PIE 还可能创建多个世界。模块的寿命通常跨过很多次打开界面、开始游戏和切换地图。

如果要求“每次开背包重新计算分数”，把逻辑放在模块入口就选错了时钟。若要求“给整个模块登记一次服务”，每个关卡里都做一遍又会重复。

## 二、给每次证据一个身份 · 15 分钟

在练习工程找到第 41 课的 BagRulesModule.cpp。用下面的实现替换原有模块入口，保留且只保留一次 IMPLEMENT_MODULE。该模块只依赖 Core。以下计数仅用于假设入口串行执行的调试实验。

~~~cpp
#include "CoreMinimal.h"
#include "HAL/PlatformProcess.h"
#include "Modules/ModuleManager.h"

DEFINE_LOG_CATEGORY_STATIC(LogBagModuleLab, Log, All);

class FBagRulesModule final : public IModuleInterface
{
    FGuid Lifetime;
    int32 Calls = 0;
public:
    virtual void StartupModule() override
    {
        if (!Lifetime.IsValid()) Lifetime = FGuid::NewGuid();
        ++Calls;
        UE_LOG(LogBagModuleLab, Display,
            TEXT("Start PID=%u Life=%s Calls=%d"),
            FPlatformProcess::GetCurrentProcessId(),
            *Lifetime.ToString(), Calls);
    }

    virtual void ShutdownModule() override
    {
        UE_LOG(LogBagModuleLab, Display,
            TEXT("Stop PID=%u Life=%s Calls=%d"),
            FPlatformProcess::GetCurrentProcessId(),
            *Lifetime.ToString(), Calls);
    }
};

IMPLEMENT_MODULE(FBagRulesModule, BagRules)
~~~

为什么不靠 this 的地址？新实例可能复用旧地址。PID 也可能在旧进程退出后复用。保留会话起始时间、启动方式、PID 和本次实例生成的标识，才容易分组。不要把密钥、账号或完整业务配置打印出来。

在第 41 课的练习 Actor 的 BeginPlay 里额外打印以下内容。游戏模块要能访问 UWorld 的完整定义，可在 .cpp 包含 Engine/World.h 和 HAL/PlatformProcess.h。

~~~cpp
UE_LOG(LogTemp, Display, TEXT("Begin PID=%u World=%s Actor=%s"),
    FPlatformProcess::GetCurrentProcessId(),
    *GetNameSafe(GetWorld()), *GetName());
~~~

## 三、读日志时先尝试反驳自己 · 10 分钟

~~~text
Start PID=710 Life=A Calls=1
Begin PID=710 World=PIE_0 Actor=Probe
Begin PID=710 World=PIE_1 Actor=Probe
Start PID=948 Life=B Calls=1
~~~

这是一组缩写的教学记录，世界名不表示实际编号规则。按 PID 和 Life 分组能看到两个实例，无法证明一个实例启动两次。若同一 PID、同一 Life 出现 Calls=1 和 Calls=2，再去查第二次调用栈。若两条都是 Calls=1，要排除重复采集，尤其是把控制台、文件日志和平台日志合并的场景。

只有 Start 没有 Stop，也不能直接断言引擎漏调。崩溃、进程被系统终止、日志尚未落盘都可能造成尾部缺失。不要把必须保存的数据只交给关闭钩子处理。

## 四、源码里找实际调用者 · 15 分钟

在 Engine/Source/Runtime/Core/Public/Modules/ModuleInterface.h 查看启动和关闭契约，在 ModuleManager.h 看模块入口宏。再跳到 Private/Modules/ModuleManager.cpp，跟进当前版本的 LoadModule、LoadModuleWithFailureReason 和 IsModuleLoaded。

1. 在 FBagRulesModule::StartupModule 下断点，启动调试进程，不要等编辑器已经起来后才附加。记录从哪个描述文件或显式加载调用过来。
2. 初始化结束后，在游戏线程查询 FModuleManager::Get().IsModuleLoaded(TEXT("BagRules"))。查询只用于观察。调用会主动加载的接口会改变实验。
3. 在 ShutdownModule 下断点，正常关闭一次，观察注册的委托、定时操作或服务是否有对称清理。关闭期间避免新建依赖。
4. 若有 Live Coding 或热重载，单独记录实际是否重新装载，不要根据一次编译动作推断入口必然重跑。

## 五、验证脚本之前，先验证实验条件 · 15 分钟

打开[交互实验](../../demos/advanced/047-startup-module-count.html)，先调同进程的 Play 次数，再调额外独立游戏进程数。最后给编辑器加入一次完整卸载再装载。模型假设每个独立进程各装载一次、各运行一局，编辑器的重新装载只改变模块实例数。

在 Development 环境按同样顺序核对。先完成单进程三轮，再改启动方式。不要为了复现强制卸载有未完成工作的模块。重新装载场景可只在纸上推演。

**验收题**　如果启动只发生一次，业务回调却每局多一次，先查第 20 课的注册点和退订点。若模块入口比依赖服务更早执行，下一课再决定调整阶段还是延后具体业务。

## 资料与验证范围

[StartupModule](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IModuleInterface/StartupModule) · [ShutdownModule](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IModuleInterface/ShutdownModule) · [UE 模块](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-modules)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 把启动阶段调晚，为什么反而收不到通知？](048-module-loading-phase.md) · [返回目录](../README.md)
