# 第 63 课 · 分屏时，为什么两个人的背包一起翻页？

[目录](../README.md) · [上一课](062-world-subsystem.md) · [离线实验](../../demos/advanced/063-local-player-subsystem.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

P1 在药水页，P2 在装备页。P2 按一次右键，P1 的光标也挪了。第 61 课的诊断显示 World 和 GI 完全相同。这次日志是正确的。两个人坐在同一台设备前，看的是同一间地牢，却不该共享同一个光标。

![同一个世界，两位本地玩家](../../assets/advanced/063-local-player-subsystem.svg)

## 一、先问该有几份 · 10 分钟

拿两张纸分别写下“同进程双窗口”和“同一窗口双人分屏”。两张纸上都画两个玩家，再分别圈出他们所在的世界和游戏实例。本课假设双窗口各一个独立游戏实例，每个窗口仅一个本地玩家。

| 场景 | 游戏实例 | 当前游戏世界 | 本地玩家 |
|---|---:|---:|---:|
| 两个独立客户端，忽略服务器 | 2 | 2 | 2 |
| 同一游戏双人分屏 | 1 | 1 | 2 |
| 专用服务器，两个远端连接 | 1 | 1 | 0 |

第 62 课的宝箱位置可以由同一个世界索引提供。物品页、焦点和个人输入偏好跟随本地玩家。单个面板里的滚动动画则可以留在控件本身。

## 二、只保存希望跨面板保留的内容 · 20 分钟

建立 BagFocusSubsystem.h。这里保留分类页签，控制器更换时清除依赖旧视角的候选目标。目标还应在离场时主动清理。

~~~cpp
#pragma once
#include "Subsystems/LocalPlayerSubsystem.h"
#include "GameFramework/Actor.h"
#include "BagFocusSubsystem.generated.h"

UCLASS()
class UBagFocusSubsystem : public ULocalPlayerSubsystem
{
    GENERATED_BODY()
public:
    int32 Tab = 0;
    TWeakObjectPtr<AActor> Candidate;

    virtual void PlayerControllerChanged(APlayerController* NewPC) override
    {
        Super::PlayerControllerChanged(NewPC);
        Candidate.Reset();
    }
};
~~~

在玩家控制器的输入处理函数内查询。包含 Engine/LocalPlayer.h 和上面的头文件。这里使用三个分类页。

~~~cpp
if (ULocalPlayer* LP = GetLocalPlayer())
{
    if (auto* Focus = LP->GetSubsystem<UBagFocusSubsystem>())
    {
        Focus->Tab = (Focus->Tab + 1) % 3;
        UE_LOG(LogTemp, Display, TEXT("LP=%s focus=%s tab=%d"),
            *LP->GetPathName(), *Focus->GetPathName(), Focus->Tab);
    }
}
~~~

如果入口是 UUserWidget，从它的 OwningPlayer 追到对应控制器。创建面板时就要传正确的玩家，若两张面板都归 P1，子系统按设计返回同一份数据。找不到本地玩家时不要回退到玩家 0，远程控制器也可能没有本地玩家。

## 三、哪个对象变了 · 15 分钟

从 Runtime/Engine/Public/Subsystems/LocalPlayerSubsystem.h 读 PlayerControllerChanged，再在 Runtime/Engine 中查它的调用点。在 APlayerController::GetLocalPlayer 和 ULocalPlayer::GetSubsystem 设置断点，记录 Controller、LocalPlayer、Focus 三个对象的路径。

做三次变化。先销毁再重建面板，验证页签还在。再让同一个控制器改为操纵另一只 Pawn，观察是否真的更换了控制器。最后在能替换控制器的测试流程里确认 LocalPlayer 是否沿用。Pawn 变化和 Controller 变化是两个事件，不能依赖后者覆盖前者。

如果要求“换角色也清除目标”，还要监听受控 Pawn 的变化。若要求“换账号清除页签”，必须接入登录状态。LocalPlayer 的生命周期没有承诺对应同一个在线账号。

## 四、用分屏把共享错误放大 · 20 分钟

打开[交互实验](../../demos/advanced/063-local-player-subsystem.html)，P1 从 0 开始，P2 从 1 开始，只有 P2 按一次。对比共用字段、固定取首位、按来源三种策略。再只更换 P2 的控制器，确认页签与世界目标的保留规则可以不同。

在独立游戏中使用第二个本地玩家进行验证，先确认两个面板打印的 LocalPlayer 路径不同、World 路径相同。再移除第二位玩家，检查其订阅是否释放，P1 页签是否保留。不要用两个独立网络客户端代替这个实验，它们各自拥有一份 GI，反而会掩盖共享字段的错误。

如果玩家一直没动，面前的宝箱却随流送离开，什么时候应该移除候选目标？下一课走进 EndPlay。

## 资料与验证范围

[本地玩家子系统](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULocalPlayerSubsystem) · [查询玩家子系统](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ULocalPlayer/GetSubsystem) · [玩家控制器](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/APlayerController/GetLocalPlayer)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 宝箱离场又回来，旧回调为什么还能点亮它？](064-actor-end-play.md) · [返回目录](../README.md)
