# 第 48 课 · 把启动阶段调晚，为什么反而收不到通知？

[目录](../README.md) · [上一课](047-startup-module-count.md) · [离线实验](../../demos/advanced/048-module-loading-phase.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

你希望引擎初始化结束时登记装备校验工具。第一次用 Default，订阅 OnPostEngineInit，一切正常。后来同事说“既然依赖引擎初始化，就改成 PostEngineInit 更稳”。重启后，StartupModule 日志还在，登记日志却消失了。

两个名字只差一个 On，直觉上像是同一件事。我们要分清谁负责发通知，谁负责按阶段装入模块。

![沿横轴从左向右读事件](../../assets/advanced/048-module-loading-phase.svg)

## 一、亲手演一次迟到的订阅 · 10 分钟

把自己想成一个一次性事件。9 点发车，9 点 01 分才来登记的乘客，不会因为登记成功就让已经开走的车再来一次。

在 Epic 对 OnPostEngineInit 的接口说明所描述的常规路径中，这个委托在 UEngine::Init 末尾广播，随后才加载 PostEngineInit 阶段的模块。于是同名阶段里的新订阅者可能已经错过这次通知。具体项目若主动提前装载模块，时序还会变化，必须用断点核实。

| 名字 | 它回答的问题 |
| --- | --- |
| 模块描述里的 Type | 该模块适用于什么宿主和配置 |
| LoadingPhase | 自动加载流程何时考虑它 |
| OnPostEngineInit | 一次引擎初始化事件何时发生 |
| BeginPlay | 某个世界中某个 Actor 什么时候进入游戏 |

引擎已初始化不保证特定玩家、地图或背包面板已经存在。如果依赖的是用户进入某张地图，就把那部分逻辑交给合适的世界或游戏对象。

## 二、让实验只改一个变量 · 15 分钟

使用第 43 课的 BagAuditEditor 空模块，避免改变游戏评分模块的启动行为。保留模块自己的 IMPLEMENT_MODULE，把下面成员放进模块类内，替换同名方法。在 .cpp 包含 CoreMinimal.h、Misc/CoreDelegates.h 和 Modules/ModuleManager.h。

~~~cpp
FDelegateHandle InitHook;

virtual void StartupModule() override
{
    UE_LOG(LogTemp, Display, TEXT("BagAudit: register listener"));
    InitHook = FCoreDelegates::OnPostEngineInit.AddRaw(
        this, &FBagAuditEditorModule::OnEngineReady);
}

void OnEngineReady()
{
    UE_LOG(LogTemp, Display, TEXT("BagAudit: observed init"));
}

virtual void ShutdownModule() override
{
    FCoreDelegates::OnPostEngineInit.Remove(InitHook);
    InitHook.Reset();
}
~~~

这里的 this 是普通模块实例。AddRaw 不替它保活，也不负责在实例销毁后自动跳过调用。实验限制在正常启动、关闭路径，在卸载前解除委托。若依赖发生在其他线程，还要单独处理正在执行的回调。

A 轮让模块描述使用 Default，B 轮只把 LoadingPhase 改成 PostEngineInit。每次完全退出编辑器再启动，别把 Live Coding 的结果混进冷启动。记录注册、广播、模块回调三个位置，按同一 PID 排序。

## 三、从日志追到引擎调用点 · 15 分钟

1. 在 Engine/Source/Runtime/Projects/Public/ModuleDescriptor.h 查 ELoadingPhase::Type。PreDefault、Default、PostDefault 描述相对阶段。None 不参加常规自动阶段装载，不能由此推断模块未编译。
2. 从 Runtime/Launch/Private/LaunchEngineLoop.cpp 搜 LoadModulesForProject 和 PostEngineInit。查当前版本如何调用项目及插件管理器。进入 FModuleDescriptor::LoadModulesForPhase，看阶段和运行条件怎样筛掉候选。
3. 全局搜索 OnPostEngineInit.Broadcast，给实际广播点下断。拿到调用栈后对照模块启动时间。若断点在启动完成后才生效，请重新从调试器启动。
4. 如果 B 轮仍收到通知，检查谁提前请求了该模块。若 A 轮连注册日志也没有，先检查目标类型、模块是否被纳入构建，以及描述文件是否生效。

~~~mermaid
flowchart TD
    A["模块入口有日志吗？"] -->|没有| B["查目标、描述与加载路径"]
    A -->|有| C{"订阅在广播之前吗？"}
    C -->|否| D["迟到的监听者"]
    C -->|是| E["查解绑时机和实际进程"]
~~~

## 四、想清楚需求再选修法 · 15 分钟

**只需在引擎初始化之后登记一次。** 如果模块可以稳定地推迟到引擎初始化之后，且没有更早的显式加载，可在相应阶段的 StartupModule 直接执行登记。已经在目标时刻，不必再等一次过去的事件。

**还需要在初始化之前拦截某个步骤。** 保持较早加载，仅登记回调，把依赖引擎的工作留给正确的后续事件。别为了“保险”把所有业务推到 EarliestPossible。此时一些系统尚未建立。

**还支持运行中手动加载。** 让被依赖的服务提供可信、可查询的就绪状态，登记和状态检查在同一串行上下文内进行，并使初始化操作可重复调用且不会重复注册。某个全局指针非空并不能证明服务初始化已完成。

## 五、验证边界 · 10 分钟

打开[交互实验](../../demos/advanced/048-module-loading-phase.html)。滑块切换订阅发生在广播前还是广播后，再切换为直接登记。观察过早直接执行和过晚订阅分别有什么问题。实验假定只有一次广播，且模块不提前装载。

在 A、B 两轮之外再做恢复 A，结果应能复现。保留一份含实际进程 ID 的对照表，区分“模块没有启动”“入口启动但回调错过”“回调来了但业务数据尚未准备完”。

**复盘**　如果把工具搬进可选插件，.uplugin、.uproject 和 Build.cs 各自需要表达哪些信息？

## 资料与验证范围

[加载阶段枚举](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Projects/ELoadingPhase__Type) · [模块描述](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Projects/FModuleDescriptor) · [OnPostEngineInit 顺序说明（5.5）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/Misc/FCoreDelegates/OnPostEngineInit?application_version=5.5)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 把背包工具拷到另一个项目，为什么插件能看到却用不了？](049-plugin-descriptor.md) · [返回目录](../README.md)
