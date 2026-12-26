# 第 70 课 · 鼠标能点，为什么手柄确认键没反应？

[目录](../README.md) · [上一课](069-widget-lifetime.md) · [离线实验](../../demos/advanced/070-ui-input-focus.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

背包已经显示，鼠标能喝药。拔掉鼠标，按手柄确认却打开了角色身旁的宝箱。面板明明盖住了整个画面，为什么输入还能到游戏里？先把“显示在哪儿”“谁有焦点”“谁处理这个键”分别查一遍。

![同一枚确认键由哪一层接住？](../../assets/advanced/070-ui-input-focus.svg)

## 一、还原一次按键的去向 · 15 分钟

鼠标点击依赖指针所在位置和命中测试。手柄导航和键盘操作通常从对应用户的焦点路径开始。画面上最靠前的控件未必拥有焦点。本课以常规 Slate/UMG 的 GameAndUI 模式为例，不额外接入 CommonUI 或自定义输入预处理器。

~~~mermaid
flowchart TD
 A[用户按确认] --> B{焦点在预期控件吗}
 B -->|否| C[检查实际焦点路径]
 B -->|是| D[沿 UI 路由处理]
 C --> D
 D --> E{UI 已处理吗}
 E -->|是| F[该路径结束]
 E -->|否| G[玩家输入有机会处理]
 G --> H{探索映射仍有效吗}
 H -->|是| I[可能开箱]
 H -->|否| J[检查其他映射]
~~~

GameAndUI 给 UI 先处理的机会。UIOnly 适合完全交给界面的场景，但此时若关闭操作只绑在游戏输入组件上，玩家可能打不开返回通道。GameOnly 则偏向游戏输入。先决定关闭键归谁，再挑模式。

## 二、把入口焦点给一个真实按钮 · 20 分钟

沿用第 69 课的 CloseButton。确认按钮启用、可见、支持焦点。创建面板时指定实际本地 PlayerController，分屏可用 AddToPlayerScreen。面板加入层级后执行下列成员函数。包含 Components/Button.h 与 GameFramework/PlayerController.h。若项目直接使用 Slate 类型，按头文件暴露情况添加 Slate、SlateCore 模块依赖。

~~~cpp
void UBagPanel::EnterPanel()
{
    APlayerController* PC = GetOwningPlayer();
    if (!PC || !PC->IsLocalController() || !CloseButton) return;

    FInputModeGameAndUI Mode;
    Mode.SetWidgetToFocus(CloseButton->TakeWidget());
    PC->SetInputMode(Mode);
    PC->bShowMouseCursor = true;
}
~~~

为了单独验证焦点，也可以在层级就绪后调用 CloseButton->SetUserFocus(PC)，再在下一帧用 HasUserFocus(PC) 记录实际结果。若焦点被另一个弹窗拿走，追最后一次设置者。不要每帧强制把焦点抢回来，否则方向键永远离不开第一个按钮。

关闭时先解绑模型、撤销背包的输入映射，再移除面板。若它是唯一菜单且原本是无光标游戏模式，可用 PC->SetInputMode(FInputModeGameOnly()) 并将 bShowMouseCursor 恢复为 false。若背后还有暂停菜单，应恢复上一层的模式、光标和有效焦点。项目可以在打开每层时自己记录这些意图。

## 三、从回调往前追 · 15 分钟

在 Runtime/Engine 下查 FInputModeGameAndUI::ApplyInputMode 和 APlayerController::SetInputMode，看看给哪个视口应用了焦点请求。在 Runtime/UMG 中追 UWidget::SetUserFocus，再到 Slate 的 FSlateApplication::SetUserFocus、RouteKeyDownEvent。记录用户、当前焦点控件和处理结果。

在 UUserWidget::NativeOnKeyDown 打断点。如果子按钮已经处理了按键，父面板的冒泡处理函数可能收不到它。检查预览阶段和子控件的 FReply。只对自己真正接管的按键返回 Handled，未处理的键保持原有路由。不要让父面板和按钮分别执行一次相同的消费逻辑。

## 四、三组实验定位故障 · 15 分钟

打开[交互实验](../../demos/advanced/070-ui-input-focus.html)，先让按钮获得焦点但不处理按键，再关闭探索映射。比较“游戏没开箱”和“按钮确实执行了”的区别。最后切到 UIOnly，检查关闭入口是否仍由 UI 提供。

在 PIE 分别测试鼠标、键盘、手柄。记录打开时、移动焦点后、弹窗关闭后和背包关闭后的用户与控件路径。分屏时让 P2 打开背包，检查 P1 的导航和视口行为。若项目使用共享视口，还需核实光标和输入模式对另一位玩家的影响。

接下来把三个按钮换成三千个物品。焦点落在第 200 行时，那个控件会一直代表同一件物品吗？

## 资料与验证范围

[混合输入模式](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FInputModeGameAndUI) · [指定用户焦点](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Widget/SetUserFocus) · [控件接口](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/UMG/UUserWidget)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 三千件物品，要创建三千个背包控件吗？](071-list-view-items.md) · [返回目录](../README.md)
