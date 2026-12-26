# 第 2 课 · UObject → Actor → Pawn → Character

UE5 基础架构 · 历史讲义 · 2026-12-08 补录

[第 1 课](001-actor-and-component.md)介绍了 **Actor / Component** 的基本概念。今天把 UE 里最重要的一条“类关系主干”串起来：

```text
UObject
  ↓
AActor
  ↓
APawn
  ↓
ACharacter
```

Epic 当前文档中，`AActor` 直接继承自 `UObject`，`APawn` 继承自 `AActor`，`ACharacter` 再继承自 `APawn`。理解这条继承链之后，你以后看到 UE C++ 类名，会更容易判断它“能不能放进场景”“能不能被玩家控制”“是不是已经自带角色移动系统”。 [AActor · UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor?application_version=5.8) · [APawn · UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/APawn?application_version=5.8) · [ACharacter · UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ACharacter?application_version=5.8)

## 一、核心概念：不是所有 UObject 都是 Actor

先建立一个非常重要的认知：

```text
UObject ≠ 场景物体
```

`UObject` 是 Unreal 对象体系的核心基类。UE 在普通 C++ 对象之上增加了自己的对象管理机制，例如反射、序列化以及垃圾回收等能力。普通 `UObject` 本身没有 Actor 那种内置的 World/Level 场景身份，也没有自动的 Actor Tick 机制。 [Epic 文档 · Objects](https://dev.epicgames.com/documentation/unreal-engine/objects-in-unreal-engine)

所以可以先粗略理解：

```text
UObject
=
UE 能够认识、管理的对象
```

例如以后你会接触：

```cpp
UTexture
UMaterial
UDataAsset
UActorComponent
```

它们都属于 UObject 世界，但它们不一定是“地图里面一个可以直接摆放的东西”。

---

## 二、AActor：进入游戏世界

当一个对象需要成为游戏世界里的实体时，就进入：

```cpp
AActor
```

Epic 对 Actor 的定义非常直接：**可以放入 Level，或者在 World 中动态 Spawn 的对象。** Actor 还可以作为 Component 的容器。 [AActor · UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor?application_version=5.8)

例如：

```text
灯
摄像机
门
宝箱
怪物出生点
触发器
```

都很适合使用 Actor。

所以：

```text
UObject
  ↓
AActor
```

可以理解成：

```text
“UE 管理的对象”
        ↓
“进入游戏世界的对象”
```

你之前学到的 Component 就会挂在 Actor 身上：

```text
AActor
│
├─ StaticMeshComponent
├─ BoxComponent
└─ AudioComponent
```

---

## 三、APawn：可以被“控制”的 Actor

接下来是今天最容易混淆的地方：

```cpp
APawn
```

Pawn 并不等于“人物”。

Pawn 的真正核心含义是：

> **可以被 PlayerController 或 AIController 控制的 Actor。**

Epic 的 Gameplay Framework 把 Pawn 定义为可由玩家或 AI 控制的 Actor；Controller 可以通过 **Possess** 获得对 Pawn 的控制权。 [Epic 文档 · Pawn](https://dev.epicgames.com/documentation/en-us/unreal-engine/pawn-in-unreal-engine)

因此：

```text
Actor
↓
Pawn
```

本质上增加的是：

```text
可控制性
```

例如下面这些东西都可以做 Pawn：

```text
人
汽车
飞机
坦克
无人机
一颗可控制的小球
```

所以千万不要形成：

```text
Pawn = 人物
```

这个错误印象。

更准确的是：

```text
Pawn = 游戏世界中的“可控制实体”
```

---

## 四、Controller 和 Pawn 为什么分开？

这是 UE Gameplay Framework 非常重要的架构思想。

UE 通常不会让“玩家本身”和“玩家控制的身体”完全绑死，而是拆成：

```text
Controller
    ↓ Possess
   Pawn
```

官方 Gameplay Framework 文档把 Controller 描述为负责控制 Pawn 的非实体 Actor；PlayerController 负责人的输入，AIController 则可以负责 AI 的决策与控制。 [Epic 文档 · Gameplay Framework Quick Reference](https://dev.epicgames.com/documentation/en-us/unreal-engine/gameplay-framework-quick-reference-in-unreal-engine)

想象一个游戏：

```text
玩家
 ↓
人物
```

然后人物进入汽车。

如果控制逻辑死写在人身上，就很麻烦。

UE 的思路则是：

```text
PlayerController
       │
       │ Possess
       ↓
   Character
```

进入汽车：

```text
PlayerController
       │
       │ UnPossess Character
       │ Possess Car
       ↓
     CarPawn
```

玩家没有变。

只是：

```text
控制对象变了
```

这就是为什么 `Controller` 和 `Pawn` 要拆开。

---

## 五、ACharacter：已经帮你做好的“人形 Pawn”

再往下：

```cpp
ACharacter
```

Epic 把 Character 定义为一种特殊的 Pawn，面向典型的直立角色，并预置了角色移动相关能力。官方 Gameplay Framework 文档明确提到 Character 在 Pawn 基础上组合了更完整的角色组件，包括 Character Movement、Skeletal Mesh 和 Capsule。 [ACharacter · UE 5.8 API](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/ACharacter?application_version=5.8)

可以粗略看成：

```text
ACharacter
│
├─ CapsuleComponent
├─ SkeletalMeshComponent
└─ CharacterMovementComponent
```

于是很多人物游戏需求：

```text
走
跑
跳
游泳
飞行
碰撞
网络移动
```

已经有大量基础设施可以直接利用。

所以开发第三人称人物时，通常没有必要从：

```cpp
AActor
```

重新造一个角色。

而是：

```cpp
class AMyCharacter : public ACharacter
```

---

## 六、现在把四个类重新串起来

实线空心箭头指向父类。虚线标出游戏运行时 Controller 对 Pawn 的控制关系。

```mermaid
classDiagram
    UObject <|-- AActor
    AActor <|-- APawn
    APawn <|-- ACharacter
    ACharacter <|-- BP_PlayerCharacter
    AActor <|-- AController
    AController ..> APawn : Possess
```

最后这一层：

```text
BP_PlayerCharacter
```

通常就是你项目自己的 Blueprint。

因此你在 Blueprint 里创建：

```text
Character Blueprint
```

实际上是在继续继承 UE 的 C++ 类：

```text
UObject
 ↓
AActor
 ↓
APawn
 ↓
ACharacter
 ↓
BP_MyCharacter
```

Blueprint 并不是独立于 C++ 的另一套世界，它仍然建立在 UE 的类体系之上。

---

## 七、一个非常实用的判断方法

以后不知道该创建什么类时，先问：

```text
它需要出现在地图里吗？
```

不需要：

```text
考虑 UObject
```

需要：

```text
Actor
```

然后再问：

```text
需要玩家 / AI 控制吗？
```

不需要：

```text
Actor
```

需要：

```text
Pawn
```

再问：

```text
是不是典型角色？
```

是：

```text
Character
```

于是：

```text
门
→ Actor

宝箱
→ Actor

摄像机无人机
→ Pawn

汽车
→ Pawn

第三人称玩家
→ Character

NPC士兵
→ Character
```

这个思路以后非常实用。

---

## 今日基础实践：亲手观察继承关系

打开 UE5：

```text
Content Browser
→ Add
→ Blueprint Class
```

这次不要直接选常见类。

点击：

```text
All Classes
```

依次搜索：

```text
Actor
Pawn
Character
```

在一个新的练习文件夹里分别建立：

```text
BP_TestActor

BP_TestPawn

BP_TestCharacter
```

打开它们。

重点观察 Components 面板。

比较 `BP_TestPawn` 与 `BP_TestCharacter`，找出 Character 自带的胶囊体、骨骼网格和移动组件。Pawn 新增的受控能力还可以在类默认值的 `Auto Possess Player` 中观察。

可以形成这样的感觉：

```text
Actor
比较空

↓ 增加控制能力

Pawn

↓ 增加人物能力

Character
功能明显更多
```

然后把三个 Blueprint 全部拖进 Level。

这样你脑子里“类继承关系”和编辑器里的实际对象就连接起来了。

---

## 再做一个 5 分钟实验

把：

```text
BP_TestPawn
```

拖入场景。

然后运行游戏。

你会发现一个重要现象：

**创建 Pawn，并不等于玩家一定会自动控制它。**

在默认设置下，单独摆放一个 Pawn 不会让它自动成为玩家操纵的对象。打开关卡蓝图，创建指向场景中这个 `BP_TestPawn` 实例的引用；在 `Event BeginPlay` 后把 `Get Player Pawn(0)` 的返回值和该引用接到 `Equal (Object)`，将结果用 `Print String` 打印出来。在单人 PIE 中，对比 `Auto Possess Player` 为 `Disabled` 和 `Player 0` 时的结果。即使两次画面相似，这个比较也能告诉你玩家实际控制了哪个实例。 [Epic 文档 · Pawn](https://dev.epicgames.com/documentation/en-us/unreal-engine/pawn-in-unreal-engine)

这就引出了 UE 下一个非常重要的概念：

```text
PlayerController
      ↓
   Possess
      ↓
     Pawn
```

---

## 今天顺便认识一行 C++

下面的 C++ 节选展示继承语法，省略了反射宏和头文件，补录时未编译。

```cpp
class AMyCharacter : public ACharacter
{
};
```

不要被 C++ 吓到。

这句话目前只需要读成：

```text
AMyCharacter
是一个
ACharacter
```

因为：

```cpp
: public ACharacter
```

就是 C++ 继承。

因此：

```cpp
class ACar : public APawn
```

可以读成：

```text
Car 是一种 Pawn
```

这就是 UE C++ 最基础的阅读方式。

---

## 今日复盘

今天只要求你真正记住这 5 个问题：

1. `UObject` 和 `Actor` 最大区别是什么？
2. 为什么汽车可以是 Pawn，却不一定是 Character？
3. `Pawn` 比普通 `Actor` 多出的核心概念是什么？
4. `Character` 为什么不直接继承 Actor，而要继承 Pawn？
5. `PlayerController → Possess → Pawn` 表达的是什么意思？

如果这几个问题能自己说清楚，今天就算掌握了。

### 今日一句话

```text
UObject = UE对象
Actor   = 世界中的对象
Pawn    = 可以被控制的Actor
Character = 为典型人物准备的Pawn
```

下一课建议继续沿这条线学习 **PlayerController、Possess 与 Input**。学完之后，你就能理解一个非常基础但关键的问题：

```text
为什么按下 W，
最终会让 Character 往前走？
```

这会第一次把 **输入 → Controller → Pawn/Character → MovementComponent** 整条 Gameplay 链路串起来。

## 配套官方视频

读完汽车换乘的例子后，留意视频中 Controller、角色和 HUD 各自负责哪一部分。Epic 教学团队使用 UE 5.0 演示了这几类对象在 Gameplay Framework 中的配合。[Begin Play · Gameplay](https://dev.epicgames.com/community/learning/tutorials/l21z/unreal-engine-begin-play-gameplay)

[课程目录](../README.md) · [下一课 · 第 3 课](003-enhanced-input-character-movement.md)
