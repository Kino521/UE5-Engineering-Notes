# 第 3 课 · 输入系统——为什么按下 W，角色会向前走？

UE5 基础架构 · 历史讲义 · 2026-12-08 补录

今天把前两课串起来。前置阅读：[第 1 课 · Actor 和 Component](001-actor-and-component.md)、[第 2 课 · UObject → Actor → Pawn → Character](002-uobject-actor-pawn-character.md)。

```text
Actor / Component
        ↓
Pawn / Character
        ↓
PlayerController
        ↓
Input
```

核心目标只有一个：**真正理解“键盘输入是怎么一路变成 Character 移动的”。**

![图 1：按键 W 经增强输入转为 Character 移动](../../assets/advanced/003-enhanced-input-chain.svg)

*图 1 · W → IMC → IA_Move → 移动事件 → CharacterMovement。自绘教学示意图，非真实 UE5 截图。*

**配套离线互动：**[改键 / 禁用 IMC / 解除 Possess 模拟器](../../demos/advanced/003-enhanced-input-lab.html)。


当前 UE5 官方文档把 `PlayerController` 描述为玩家与 Pawn 之间的控制接口；Controller 可以通过 `Possess` 控制一个 Pawn，而 Enhanced Input 则负责把键鼠、手柄等硬件输入转换成游戏中的 Input Action。 [Epic 文档 · Gameplay Framework](https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-framework-quick-reference-in-unreal-engine) · [Epic 文档 · Enhanced Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine)

---

## 一、先建立整条链路

当你按下：

```text
W
```

不要简单理解成：

```text
W
↓
Character往前走
```

UE 中更接近：

```text
键盘 W
   ↓
Enhanced Input
   ↓
Input Mapping Context
   ↓
Input Action
   ↓
绑定函数 / Blueprint Event
   ↓
PlayerController / Pawn
   ↓
AddMovementInput
   ↓
CharacterMovementComponent
   ↓
角色移动
```

可以把它分成两段来观察。`IA_Move` 事件的值告诉你按键映射成了什么；`AddMovementInput` 收到的世界方向告诉你，角色把这个值解释成了哪个方向。

---

## 二、PlayerController 是什么？

上一课我们讲：

```text
APawn
=
可以被控制的 Actor
```

那：

**谁控制 Pawn？**

答案：

```text
Controller
```

UE 中主要有两种：

```text
AController
│
├─ APlayerController
│
└─ AAIController
```

简单理解：

```text
PlayerController
=
人的意志

AIController
=
AI 的意志
```

而：

```text
Pawn
=
这个意志控制的身体
```

官方文档也是这样划分的：PlayerController 用于人类玩家控制 Pawn，AIController 用于 AI；Controller 本身是非物理 Actor，可以通过 `Possess()` 接管 Pawn。 [Epic 文档 · Gameplay Framework](https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-framework-quick-reference-in-unreal-engine)

---

## 三、Possess：Controller 和 Pawn 的连接点

假设游戏里：

```text
PlayerController

Character
```

它们一开始可以理解成两个对象。

只有发生：

```text
Possess
```

才建立：

```text
PlayerController
       │
       │ Possess
       ↓
   Character
```

于是：

```text
键盘
 ↓
PlayerController
 ↓
Character
```

这样，玩家的 Controller 就有了它所控制的 Character。

`AController::Possess` 会让 Controller 接管指定的 Pawn；Pawn 在运行时生成后也并不一定自动被 Controller Possess。 [UE 5.8 API · AController](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AController?application_version=5.8)

---

## 四、为什么 UE 要把 Controller 和 Character 分开？

这是非常重要的架构思想。

假设你玩 GTA：

开始时：

```text
PlayerController
       ↓
   Character
```

上车：

```text
PlayerController
       ↓
     CarPawn
```

下车：

```text
PlayerController
       ↓
   Character
```

于是：

**玩家没有变。**

变的是：

```text
玩家正在控制哪个 Pawn
```

这就是：

```text
Possess
```

与：

```text
UnPossess
```

存在的意义。官方文档也明确区分了 `Possess` 和 `UnPossess`，用于取得和放弃 Pawn 的控制权。 [UE 5.8 API · AController](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AController?application_version=5.8)

---

## 五、那么键盘 W 是怎么被 UE 认识的？

这里进入今天的新系统：

**Enhanced Input**

UE5 当前的输入体系里，一个非常重要的概念是：

```text
Input Action
```

比如我们创建：

```text
IA_Move
```

它的含义不是：

```text
W键
```

而是：

```text
“移动”
```

这是非常关键的区别。

因为：

```text
移动
```

可能来自很多设备：

```text
WASD
手柄摇杆
手机虚拟摇杆
方向键
```

所以 UE 把：

```text
“游戏行为”
```

和：

```text
“具体按键”
```

分开了。Enhanced Input 官方文档也强调了这种 Asset-based 输入设计，并支持运行时切换 Mapping Context、组合输入、死区和上下文输入等能力。 [Epic 文档 · Enhanced Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine)

---

## 六、Input Action

比如：

```text
IA_Jump
```

表示：

```text
跳跃
```

然后：

```text
IA_Fire
```

表示：

```text
开枪
```

再比如：

```text
IA_Move
```

表示：

```text
移动
```

所以你以后看到：

```text
IA_
```

通常就是：

```text
Input Action
```

例如：

```text
IA_Move
IA_Look
IA_Jump
IA_Sprint
IA_Interact
```

---

## 七、Input Mapping Context

接下来还有一个东西：

```text
Input Mapping Context
```

经常命名：

```text
IMC_Default
```

要让这份映射生效，需要通过当前本地玩家的 `Enhanced Input Local Player Subsystem` 添加这个 Context（`Add Mapping Context`）。第三人称模板可能已经在初始化时完成了这一步。

它的作用可以理解为：

> **规定哪个物理输入触发哪个 Input Action。**

例如：

```text
IMC_Default
│
├─ W
│   └─ IA_Move
│
├─ S
│   └─ IA_Move
│
├─ Space
│   └─ IA_Jump
│
└─ Mouse
    └─ IA_Look
```

所以：

```text
Input Action
=
我要做什么

Input Mapping Context
=
哪个按键触发它
```

这是今天必须区分开的两个概念。Enhanced Input 允许一个 Mapping Context 同时把键盘、鼠标和手柄等输入映射到相同的 Action，也允许在运行时增加或移除 Mapping Context。 [Epic 文档 · Enhanced Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine)

---

## 八、为什么要设计这么麻烦？

假如你直接代码写：

```cpp
if (WPressed)
{
    MoveForward();
}
```

问题很快就来了。

玩家要改键：

```text
W
↓
↑
```

怎么办？

手柄：

```text
Left Stick
```

怎么办？

手机：

```text
Virtual Joystick
```

怎么办？

如果直接绑定硬件：

```text
W = MoveForward
```

你的游戏逻辑和设备绑死。

Enhanced Input 的思想是：

```text
硬件输入
   ↓
Mapping
   ↓
Action
   ↓
游戏逻辑
```

也就是把：

```text
Input Device

和

Gameplay Logic
```

解耦。

---

## 九、现在重新看 W 键

当你按 W：

```text
Keyboard
   │
   │ W
   ↓
IMC_Default
   │
   ↓
IA_Move
   │
   ↓
Move()
   │
   ↓
AddMovementInput()
```

这才是比较完整的理解。

---

## 十、AddMovementInput 是什么？

你会经常在 Character 蓝图中看到：

```text
Add Movement Input
```

它大致表达：

```text
我要往这个方向移动
```

例如：

```text
ForwardDirection
```

然后：

```text
ScaleValue = 1
```

相当于：

```text
向前移动
```

而：

```text
ScaleValue = -1
```

可以表示：

```text
向后移动
```

注意一个很重要的思想：

```text
AddMovementInput
```

本身不是“直接修改 Character 世界坐标”。

对于 `Character`，真正负责大量移动逻辑的是：

```text
CharacterMovementComponent
```

官方 Gameplay Framework 文档指出，Character 默认包含 CapsuleComponent 和 CharacterMovementComponent，后者提供典型人物移动能力。 [Epic 文档 · Gameplay Framework](https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-framework-quick-reference-in-unreal-engine) · [UE 5.8 API · APawn::AddMovementInput](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/APawn/AddMovementInput?application_version=5.8)

---

## 十一、现在你应该看到 Component 的价值了

第一课学过：

```text
Character Actor
│
├─ CapsuleComponent
├─ MeshComponent
└─ CharacterMovementComponent
```

现在：

```text
IA_Move
   ↓
Character
   ↓
CharacterMovementComponent
   ↓
移动
```

这就把第一课串起来了。

UE 并没有把：

```text
碰撞
模型
移动
```

全部塞进 Character。

而是拆成：

```text
Character
│
├─ Capsule
├─ Mesh
└─ Movement
```

---

![图 2：镜头朝向改变移动方向的示意](../../assets/advanced/003-camera-relative-movement.svg)

*图 2 · 镜头朝向与角色自身 Forward 是两种不同的运动参考系；自绘教学示意图。*

## 十二、Blueprint 实际结构

第三人称模板里，你通常可以找到类似逻辑：

```text
IA_Move
      ↓
Triggered
      ↓
Get Control Rotation
      ↓
计算 Forward / Right
      ↓
Add Movement Input
```

为什么要：

```text
Get Control Rotation
```

？

因为角色移动通常是相对于：

```text
玩家视角
```

而不是固定世界坐标。

比如摄像机朝：

```text
北
```

W：

```text
向北
```

摄像机转向：

```text
东
```

W：

```text
向东
```

于是移动方向需要参考 Controller 的朝向。

Controller 的 `ControlRotation` 就用于表示受控 Pawn 的观察/瞄准方向，并可以受到鼠标和手柄输入影响。 [UE 5.8 API · AController](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AController?application_version=5.8)

---

## 十三、C++ 版本先看懂，不要求背

原课 C++ 节选用了角色自身的前、右方向。上节蓝图则用 `Get Control Rotation` 的 Yaw 算出水平前、右方向。让镜头转向角色侧面，就能看出这两种写法各自把哪里当作“前”。以下示例用于阅读，本次补录未编译。

```cpp
void AMyCharacter::Move(const FInputActionValue& Value)
{
    FVector2D MovementVector = Value.Get<FVector2D>();

    AddMovementInput(
        GetActorForwardVector(),
        MovementVector.Y
    );

    AddMovementInput(
        GetActorRightVector(),
        MovementVector.X
    );
}
```

现在只需要理解：

```cpp
MovementVector.Y
```

大致：

```text
前后
```

而：

```cpp
MovementVector.X
```

大致：

```text
左右
```

以下是这套 `Axis2D` 映射想得到的动作值。键盘上的 W 单独提供一维正值；在 W 的映射项上设置 `Swizzle Input Axis Values`（例如 `YXZ`），这个值才落在 Y 轴。S 还需取反。[Epic 文档 · Enhanced Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine)

```text
W
→ (0, 1)

S
→ (0,-1)

A
→ (-1,0)

D
→ (1,0)
```

然后：

```text
AddMovementInput
```

把这个输入交给移动系统。

Enhanced Input 的 C++ 使用方式也是通过 `BindAction` 把 Input Action 与对应处理函数关联起来。 [Epic 文档 · Enhanced Input](https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine)

---

## 十四、Blueprint 和 C++ 在这里是什么关系？

比如 Blueprint：

```text
IA_Jump
  ↓
Started
  ↓
Jump
```

C++ 可能写：

```cpp
EnhancedInputComponent->BindAction(
    JumpAction,
    ETriggerEvent::Started,
    this,
    &ACharacter::Jump
);
```

本质是一样的：

```text
输入事件
  ↓
调用函数
```

Blueprint：

```text
节点方式表达
```

C++：

```text
代码方式表达
```

所以学习 Blueprint 时，你其实也在学习 UE 的编程模型。

---

## 十五、今日实践任务

今天建议花 **30～45 分钟**。

创建：

```text
Third Person Template
```

然后找到：

```text
ThirdPersonCharacter
```

或对应角色 Blueprint。

### 任务 1：找到输入资源

Content Browser 搜索：

```text
IA_
```

观察：

```text
IA_Move
IA_Look
IA_Jump
```

然后搜索：

```text
IMC_
```

找到默认 Mapping Context。

---

### 任务 2：追踪 W

打开：

```text
IMC_Default
```

找到：

```text
W
```

然后观察它对应哪个：

```text
Input Action
```

你要亲手确认：

```text
W
↓
IA_Move
```

而不是只记住我的结论。

---

### 任务 3：找到 IA_Move

进入角色 Blueprint。

搜索：

```text
IA_Move
```

然后沿节点一路看：

```text
IA_Move
 ↓
Movement Input
 ↓
方向计算
 ↓
AddMovementInput
```

不用马上理解所有节点。

今天只需要能够画出：

```text
W
↓
IMC
↓
IA_Move
↓
Blueprint
↓
AddMovementInput
↓
CharacterMovementComponent
```

---

## 十六、做一个非常重要的小实验

把：

```text
W
```

所在映射项的按键改成上方向键，保留这行原有的轴修饰器。先确认练习工程里没有另一条生效的 W 或上方向键映射。

新的按键是：

```text
Up Arrow
```

运行游戏。

如果：

```text
↑
```

可以向前走，

而：

```text
W
```

不行了，

你就真正理解了：

```text
Character 并不知道 W 是什么
```

Character 只知道：

```text
IA_Move
```

这就是：

**解耦**

这是程序架构里非常重要的思想。

---

## 十七、今天顺便学一个调试方法

以后遇到：

> 为什么角色按键没反应？

不要乱改代码。

按照链路排查：

```text
1. 当前本地玩家已启用这个 IMC 吗？
          ↓
2. 按键映射对吗？
          ↓
3. Input Action 触发了吗？
          ↓
4. Blueprint Event 进了吗？
          ↓
5. Pawn 被 Possess 了吗？
          ↓
6. AddMovementInput 调用了吗？
          ↓
7. MovementComponent 正常吗？
```

Blueprint 最简单的调试办法之一：

在：

```text
IA_Move
```

后面暂时接：

```text
Print String
```

打印：

```text
Move Input
```

运行。

按 W。

屏幕出现：

```text
Move Input
```

说明：

```text
硬件
↓
IMC
↓
Input Action
```

这一段基本正常。

这就是以后做 UE 工具和引擎排错时非常重要的思想：

> **沿数据流逐层定位，而不是凭感觉改东西。**

---

## 十八、把前三课串起来

这张图把继承、控制和移动输入分开标出。沿下方的输入路径可以看到按键怎样影响角色位置。

```mermaid
flowchart TD
    Obj[UObject] -->|派生| Actor[AActor]
    Actor -->|派生| Pawn[APawn]
    Pawn -->|派生| Char[ACharacter]
    PC[APlayerController] -->|Possess 接管| Char
    Char -->|拥有组件| Movement[CharacterMovementComponent]
    W[键盘 W] --> IMC[本地玩家已启用的 IMC]
    IMC -->|轴映射| IA[IA_Move]
    IA -->|Triggered| Handler[受控角色的移动处理函数]
    Handler --> Add[AddMovementInput]
    Add -->|累积输入| Pending[Pawn 的待处理移动输入]
    Pending -->|移动更新时读取| Movement
    Movement -->|按移动模式和碰撞结果更新| Location[角色位置]
```

以后很多 UE 系统，都可以慢慢挂到这棵树上。

---

## 今日复盘

不用看答案，试着自己回答：

1. `PlayerController` 和 `Character` 为什么要分开？
2. `Possess` 是什么意思？
3. `Input Action` 和具体键盘按键有什么区别？
4. `Input Mapping Context` 是干什么的？
5. 为什么 `IA_Move` 比直接写死 `W` 更合理？
6. `AddMovementInput` 最终和哪个重要 Component 有关系？

今天只要能说清楚一句：

```text
W
→ IMC
→ IA_Move
→ Character
→ AddMovementInput
→ CharacterMovementComponent
```

这一课就达标了。

**下一课：GameMode、PlayerController、Default Pawn 是怎么把一个玩家“出生”到地图里的。**

到那一课，我们会解释一个你以后打包、切地图、多人游戏和排查“为什么启动后角色不对”都会遇到的问题：

```text
点击 Play 后，

UE 到底是怎么决定
“生成哪个 Character”的？
```

## 配套官方视频

Unreal Engine 官方频道用手电筒开关演示如何把按键映射到 Input Action。对照本课的改键实验，观察按键改变时，接收动作的蓝图事件为什么仍能复用。[Introduction to Enhanced Input Action Mapping in Unreal Engine](https://www.youtube.com/watch?v=TiDo_J4VOFA) · [Epic 配套课程](https://dev.epicgames.com/documentation/en-us/unreal-engine/module-2-create-a-flashlight-with-enhanced-input)


---

## 迁移后补充 · 图文与交互练习

本课已归档于 `Kino521/UE_DAY/engineering-notes`，保留第 3 课编号，不占用另一个独立体系的 Day003。2026-12-16 新增两张自绘中文 SVG 图和一个离线交互模拟器；Epic 的 [Enhanced Input 官方文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/enhanced-input-in-unreal-engine?application_version=5.8) 与 [官方 Enhanced Input 视频](https://www.youtube.com/watch?v=TiDo_J4VOFA) 已核对。上述 HTML 是教学模拟，不是 UE 源码运行环境；本次未执行编辑器或 Android 真机测试，学习完成度未确认。

[上一课](002-uobject-actor-pawn-character.md) · [下一课](004-gamemode-default-pawn-player-start.md) · [进阶归档进度](../../../ADVANCED_PROGRESS.md)
