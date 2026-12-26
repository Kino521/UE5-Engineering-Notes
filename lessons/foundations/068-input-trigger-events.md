# 第 68 课 · 按住一秒，为什么喝掉了六瓶药？

[目录](../README.md) · [上一课](067-input-context.md) · [离线实验](../../demos/advanced/068-input-trigger-events.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 67 课已经排除了开箱动作。日志里只剩 IA_UseItem，可一次长按还是扣了多瓶。这里有两种完全不同的故障，同一帧进了六个重复绑定的回调，或者六帧各进了一个回调。先让日志告诉我们是哪一种。

![一次手势经过两层计数](../../assets/advanced/068-input-trigger-events.svg)

## 一、把手势拆成三个决定 · 15 分钟

本课设定，按下时显示进度，持续 0.5 秒才使用一瓶，提前松开不扣，继续按住也不能再扣。给 IA_UseItem 的 Triggers 加 Hold，Hold Time Threshold 设为 0.5，先关闭 Is One Shot。映射层不再加第二个触发器。

| 事件 | 怎么理解 | 本例用途 |
|---|---|---|
| Started | 本轮开始求值 | 开始显示提示 |
| Ongoing | 仍在求值、尚未满足条件 | 更新进度 |
| Triggered | 达到了动作条件 | 尝试提交 |
| Canceled | 求值被取消 | 清理未完成提示 |
| Completed | 从 Triggered 转到 None | 清理完成后的提示 |

Started 和 Triggered 可以发生在同一帧。Completed 描述状态变化，不能普遍等同于物理松键。尤其是单次触发器，达到条件后继续按住也要观察后续状态，别在 Completed 再扣一次。

## 二、先观察，再改资产 · 20 分钟

在第 67 课控制器里覆盖 SetupInputComponent，先调用 Super::SetupInputComponent()。包含 EnhancedInputComponent.h 和 InputAction.h，UseItem 是在默认值中配置好的 UInputAction 引用。下列代码放在该函数内。

~~~cpp
auto* E = Cast<UEnhancedInputComponent>(InputComponent);
if (!E || !UseItem) return;
E->BindAction(UseItem, ETriggerEvent::Started,
    this, &ABagController::BeginUse);
E->BindAction(UseItem, ETriggerEvent::Triggered,
    this, &ABagController::TryUse);
E->BindAction(UseItem, ETriggerEvent::Canceled,
    this, &ABagController::EndUse);
E->BindAction(UseItem, ETriggerEvent::Completed,
    this, &ABagController::EndUse);
~~~

四处绑定使用无参数成员函数。先只打印，不执行真实扣除。调试时可把后两项暂时拆成不同函数，记录事件名、GFrameCounter、控制器路径、当前数量。不要把整段绑定放在每次打开面板的函数里。

确认连续多帧 Triggered 后，开启 Hold 的 Is One Shot。再次长按，目标为一次 Triggered。业务端仍需校验目标、库存和当前操作是否已经提交。网络请求若可能重发，给同一操作稳定的请求标识，并在权威端处理重复请求。

## 三、沿源码确认是哪一层在重复 · 15 分钟

到 EnhancedInput 模块 Public/InputTriggers.h 找 UInputTriggerHold 的 HoldTimeThreshold、bIsOneShot，再搜索 UpdateState_Implementation，看持续时间、首次达标和继续保持分别返回什么。然后到 UEnhancedPlayerInput 的动作求值路径，观察状态怎样转换为 ETriggerEvent。

~~~mermaid
flowchart TD
 A[接到重复使用报告] --> B{相同帧号吗}
 B -->|跨帧| C[检查 Hold 和连续触发]
 B -->|同帧| D[检查绑定次数和输入来源]
 C --> E[逐次记录业务请求 ID]
 D --> E
 E --> F{一个请求是否扣了两次}
 F -->|是| G[检查重复提交和响应处理]
 F -->|否| H[核对实际手势次数]
~~~

## 四、故意把两类错误叠加 · 15 分钟

打开[交互实验](../../demos/advanced/068-input-trigger-events.html)，每格 100 ms。按住十格，从第五格起每格达标，连续模式共有六次。单次模式下把绑定数改成 2，解释为什么动作只触发一次，业务回调仍有两次。时间格仅用于推演，实际采样受帧间隔影响。

在 PIE 分别短按、长按、长按后继续保持、松开再按、蓄力途中关闭背包。退出面板时主动复位进度，别依赖映射移除必定产生某个事件。若只有反复打开背包后才出现重复回调，下一课需要检查 UMG 控件的构建次数。

## 资料与验证范围

[触发事件](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/EnhancedInput/ETriggerEvent?application_version=5.8) · [Hold 触发器](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/EnhancedInput/UInputTriggerHold) · [增强输入](https://dev.epicgames.com/documentation/unreal-engine/enhanced-input-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 背包开关三次，为什么刷新回调来了三遍？](069-widget-lifetime.md) · [返回目录](../README.md)
