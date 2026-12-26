# 第 67 课 · 按一次确认，怎么把背包外的宝箱也开了？

[目录](../README.md) · [上一课](066-gameplay-timers.md) · [离线实验](../../demos/advanced/067-input-context.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

站在宝箱前，按 E 是开箱。背包打开后，按 E 是使用药水。第一版代码给两个动作各绑了一个回调，然后在十几个入口里补上“如果背包打开就返回”。换成手柄以后，另一个按钮又漏了。先把按键和它此刻代表的意图拆开。

![同一枚按键落到哪些动作？](../../assets/advanced/067-input-context.svg)

## 一、用两张映射表表达规则 · 15 分钟

启用 Enhanced Input 插件，确认项目使用 EnhancedPlayerInput 和 EnhancedInputComponent。建两个 Digital 类型 Input Action，先不加 Hold 等额外触发器。再建两份 Input Mapping Context（IMC）。

| 上下文 | 实验优先级 | 键盘 E 与手柄底部面键 | 生效时机 |
|---|---:|---|---|
| IMC_Explore | 0 | IA_OpenChest | 探索期间 |
| IMC_Bag | 50 | IA_UseItem | 背包显示期间 |

先用不接管键盘焦点的测试面板，保留游戏输入。给 IA_UseItem 启用消费低优先级增强输入映射的选项。高优先级影响处理顺序，低层是否还能收到按键还要看消费设置等条件。若探索操作在背包中应全部停用，也可以明确移除探索映射，关闭后恢复。

## 二、映射属于哪个玩家 · 20 分钟

沿用第 63 课的本地玩家归属。在 Build.cs 里加入 EnhancedInput 依赖。控制器持有 UPROPERTY(EditDefaultsOnly) TObjectPtr<UInputMappingContext> BagContext，在默认值中指定 IMC_Bag。包含 EnhancedInputSubsystems.h、InputMappingContext.h 和 Engine/LocalPlayer.h。

~~~cpp
void ABagController::SetBagInput(bool bOpen)
{
    ULocalPlayer* LP = GetLocalPlayer();
    if (!LP || !BagContext) return;
    auto* Input = LP->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>();
    if (!Input) return;

    if (bOpen)
    {
        FModifyContextOptions Options;
        Options.bIgnoreAllPressedKeysUntilRelease = true;
        Input->AddMappingContext(BagContext, 50, Options);
    }
    else
    {
        Input->RemoveMappingContext(BagContext);
    }
}
~~~

在真正打开和关闭时各调用一次。假设只有这个控制器管理 IMC_Bag。若弹窗和背包都需要同一张表，先协调使用者，最后一个退出时再移除。不要靠 ClearAllMappings 清场，其他系统可能还在使用移动、聊天或调试映射。

打开背包时若 E 仍按住，重建映射可能把这次持续输入交给新动作。上例为数字按键要求先松开再按，避免刚进背包就喝药。关闭方向也要测试。映射表提供输入来源，动作回调仍需在输入组件中绑定。

## 三、源码追踪一枚按键 · 15 分钟

在 Engine/Plugins/EnhancedInput/Source/EnhancedInput 下打开 Public/EnhancedInputSubsystemInterface.h，搜索 AddMappingContext、RemoveMappingContext 和 RequestRebuildControlMappings 的实现。记录调用时的本地玩家、上下文集合和优先级。接着跟踪实际重建的位置，区别“代码提出重建”和“新映射参与本次计算”。

打开 Public/InputAction.h 看 bConsumeInput，再到 UEnhancedPlayerInput 处理映射的位置观察 E 对应哪些 Action。测试时给两个动作分别打日志，先保持两个上下文都在，再只改消费选项。若两个动作都没收到，下一步检查焦点和输入模式。

## 四、验证互斥和恢复 · 15 分钟

打开[交互实验](../../demos/advanced/067-input-context.html)，依次尝试只探索、双表且消费、双表且不消费、移除探索表。模型假定同一个键已重新按下，两项动作都符合触发条件，没有保留映射和其他输入层干扰。

在 PIE 运行“开包、按 E、关包、按 E”十次。统计两类动作各自触发的轮次，再用手柄重复。最后让 P2 开包，检查 P1 的映射集合不变。若动作选择正确，但按住一秒喝了几十瓶药，下一课要检查的就是动作触发阶段。

## 资料与验证范围

[增强输入](https://dev.epicgames.com/documentation/unreal-engine/enhanced-input-in-unreal-engine?application_version=5.8) · [动作消费规则](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/EnhancedInput/UInputAction?application_version=5.8) · [重建参数](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/EnhancedInput/FModifyContextOptions)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 按住一秒，为什么喝掉了六瓶药？](068-input-trigger-events.md) · [返回目录](../README.md)
