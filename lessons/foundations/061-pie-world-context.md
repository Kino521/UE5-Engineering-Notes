# 第 61 课 · 点的是第二个窗口，怎么改了第一个背包？

[目录](../README.md) · [上一课](060-game-instance-subsystem.md) · [离线实验](../../demos/advanced/061-pie-world-context.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

单人测试通过，双窗口测试却发现 B 点保存，A 的计数加了一。你怀疑子系统是全局单例。先做个便宜的实验，拔掉磁盘写入，只在队列入口打印调用者和接收者。如果这时已经串了，问题根本没走到存档层。

![交换枚举顺序，调用者保持不变](../../assets/advanced/061-pie-world-context.svg)

## 一、全局函数缺了一个输入 · 15 分钟

假设工具函数只有 SaveBag(Counts)。两位玩家背包内容正好一样，函数凭什么知道是谁点了按钮？同一个编辑器进程里，可能有编辑器世界、客户端世界、服务器世界。遍历 GEngine->GetWorldContexts() 后拿第一个游戏世界，只能排除部分候选，无法恢复丢失的调用者信息。

| 概念 | 本例中的问题 |
|---|---|
| WorldContextObject | 谁发起操作，能否从它找到世界 |
| UWorld | 这次操作属于哪一份场景 |
| FWorldContext | 引擎跟踪世界切换等状态的上下文 |
| UGameInstance | 目标存档子系统属于哪次游戏实例 |

读 Engine/Engine.h 中 FWorldContext 的注释。切图时上下文跟踪的 World 可以改变。一般业务代码传递自己已有的对象或明确的服务引用，把引擎内部上下文留给引擎管理。

## 二、让调用者把上下文带进来 · 20 分钟

用一个 cpp 内的辅助函数。包含 Engine/Engine.h、Engine/World.h、Engine/GameInstance.h 和 BagSaveSubsystem.h。限定游戏线程调用。

~~~cpp
static UBagSaveSubsystem* ResolveBagSave(const UObject* Context)
{
    if (!GEngine || !IsValid(Context)) return nullptr;
    UWorld* W = GEngine->GetWorldFromContextObject(
        Context, EGetWorldErrorMode::ReturnNull);
    if (!W || !W->IsGameWorld()) return nullptr;

    UGameInstance* GI = W->GetGameInstance();
    auto* Save = GI ? GI->GetSubsystem<UBagSaveSubsystem>() : nullptr;
    UE_LOG(LogTemp, Display, TEXT("caller=%s world=%s net=%d gi=%s save=%s"),
        *GetPathNameSafe(Context), *GetPathNameSafe(W),
        int32(W->GetNetMode()), *GetPathNameSafe(GI),
        *GetPathNameSafe(Save));
    return Save;
}
~~~

在 ABagProbe 中传 this。若已有正确的 GI，可直接查子系统。在蓝图函数库中可以用 UFUNCTION 的 meta=(WorldContext="WorldContextObject") 标识同名参数。C++ 仍须提供参数，元数据无法给普通无世界对象凭空创建上下文。

IsGameWorld 能排除编辑器编辑场景，服务器同样可能是游戏世界。若业务只允许本地玩家写入，还要验证本地玩家和档案身份，不能只按 NetMode 判断。

## 三、拿两份调用栈找分叉点 · 15 分钟

在 Runtime/Engine/Private/UnrealEngine.cpp 搜 UEngine::GetWorldFromContextObject。先观察 Context 的真实类型，再单步到 GetWorld。对从 Actor 发起和从无世界的普通 UObject 发起分别记录返回值。定位到 GI 后与第 60 课的初始化路径比对。

~~~mermaid
flowchart TD
 A[按钮事件] --> B{调用者能解析世界吗}
 B -->|不能| C[返回失败并记录调用者]
 B -->|能| D{是否为游戏世界}
 D -->|否| C
 D -->|是| E[查当前 GI 和队列]
 E --> F{与发起方记录一致吗}
 F -->|否| G[回查缓存来源]
 F -->|是| H[继续查档案和槽名]
~~~

## 四、对照实验 · 15 分钟

在 PIE 的多人选项里设两个玩家，启用 Run Under One Process。使用两个窗口，分别触发本地按钮，不要让每份复制 Actor 的 BeginPlay 自动替你触发按钮。按窗口记录 caller、world、gi、save。使用监听服务器时记录主机和客户端的角色差异。

打开[交互实验](../../demos/advanced/061-pie-world-context.html)交换候选顺序。错误方案偶尔会通过，说明只跑一遍很难暴露它。再让来源失效，验证正确方案拒绝提交。最后用分进程运行作对照，若故障消失，进一步排查静态缓存，仍需实证定位。

即使每次都找对了游戏实例，也不宜把地牢宝箱的索引长期挂在它身上。下一课给每个世界一份独立的登记表。

## 资料与验证范围

[世界上下文](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FWorldContext) · [多人 PIE 选项](https://dev.epicgames.com/documentation/unreal-engine/play-in-editor-multiplayer-options-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 地牢卸载后，寻路提示怎么还指向旧宝箱？](062-world-subsystem.md) · [返回目录](../README.md)
