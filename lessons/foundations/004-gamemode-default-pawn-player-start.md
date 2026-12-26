# 第 4 课 · GameMode——点击 Play 后，UE 为什么知道要生成哪个角色？

UE5 基础架构 · 历史讲义 · 2026-12-09 补录

第 1 课讲了 Actor 的组成，第 2 课讲了 Controller 可以接管 Pawn，第 3 课追踪了输入怎样驱动角色移动。[第 1 课](001-actor-and-component.md) · [第 2 课](002-uobject-actor-pawn-character.md) · [第 3 课](003-enhanced-input-character-movement.md)

```text
Actor / Component
        ↓
Pawn / Character
        ↓
PlayerController
        ↓
Enhanced Input
```

今天补上这条链最上面的一块：

```text
GameMode
```

今天只解决一个问题：

> **当你点击 Play 时，UE 到底怎么知道该创建哪个 PlayerController、哪个 Character，并把玩家放在哪里？**

![图 1：GameMode 在正常启动流程中选择 Pawn 并生成角色](../../assets/advanced/004-gamemode-spawn-chain.svg)

*图 1 · 规则、类型、出生点和控制权分别有不同职责。自绘教学示意图，非真实 UE5 截图。*

**配套离线互动：**[GameMode Override / PlayerStart / 预放 Pawn 模拟器](../../demos/advanced/004-gamemode-spawn-lab.html)。


在 UE 5.8 的 Gameplay Framework 中，`GameMode` 定义本局的规则和默认 Gameplay 类。单人游戏在本机创建这个实例。联网时，服务器为游戏世界创建权威 GameMode，玩家的出生流程由它组织。 [UE 5.8 API · AGameModeBase](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)

## 配套官方课程

- **在 UE5 里跟做。** 创建一个 GameMode 蓝图，在 `Class Defaults` 里指定 `Default Pawn Class`，再分别设置项目默认模式和当前关卡的覆盖项。这三个操作对应下文的换角色实验。[Epic 图文教程 · 设置游戏模式](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/setting-up-a-game-mode-in-unreal-engine)
- **对照视频看运行结果。** Unreal Engine 官方频道的第三人称蓝图系列第 14 集使用 UE 4.8。可直接跳到 [01:15 创建 GameMode](https://www.youtube.com/watch?v=r2flZ-rqQ2k&t=75s)、[04:20 设为默认模式](https://www.youtube.com/watch?v=r2flZ-rqQ2k&t=260s)、[12:34 检查 PlayerStart](https://www.youtube.com/watch?v=r2flZ-rqQ2k&t=754s) 或 [13:43 接管角色](https://www.youtube.com/watch?v=r2flZ-rqQ2k&t=823s)。[完整视频 · Game Mode & Testing](https://www.youtube.com/watch?v=r2flZ-rqQ2k)

---

## 一、先记住今天最重要的一句话

可以暂时把：

```text
GameMode
```

理解成：

> **这一局游戏的“规则配置中心”。**

它可以指定：

```text
GameMode
│
├─ Default Pawn Class
├─ Player Controller Class
├─ Game State Class
├─ Player State Class
├─ HUD Class
└─ Spectator Class
```

`AGameModeBase` 的确直接保存了这些 Class 配置，例如 `DefaultPawnClass` 和 `PlayerControllerClass`。 [UE 5.8 API · AGameModeBase](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)

注意这里配置的是：

```text
Class
```

不是已经存在的某个对象。

也就是说 GameMode 告诉 UE：

```text
“需要玩家角色的时候，
请创建 BP_PlayerCharacter 这种对象。”
```

---

## 二、为什么需要 GameMode？

假设你的游戏有两个模式。

模式 A：

```text
第三人称战斗
```

需要：

```text
PlayerController = BP_CombatController
Pawn             = BP_HeroCharacter
HUD              = BP_CombatHUD
```

模式 B：

```text
赛车
```

需要：

```text
PlayerController = BP_RacingController
Pawn             = BP_Car
HUD              = BP_RacingHUD
```

如果所有这些东西都硬编码在地图或者 Character 里，会越来越乱。

所以 UE 抽出：

```text
GameMode
```

用于描述：

```text
这一张地图 / 这一局游戏
应该使用哪套 Gameplay 规则
```

Epic 官方文档也明确说明 GameMode 可以定义玩家如何加入、暂停、关卡切换、胜利条件等规则，并且可以在不同关卡之间复用。 [Epic 文档 · Game Mode and Game State](https://dev.epicgames.com/documentation/en-us/unreal-engine/game-mode-and-game-state-in-unreal-engine)

---

## 三、GameMode 和 Character 是什么关系？

假设：

```text
BP_MyGameMode
```

里面设置：

```text
Default Pawn Class
=
BP_MyCharacter
```

这意味着：

> 当 GameMode 需要给一个玩家创建默认 Pawn 时，优先创建 `BP_MyCharacter`。

官方当前文档中，`DefaultPawnClass` 就是“玩家默认使用的 Pawn 类”。

所以你现在可以画出：

```text
BP_MyGameMode
        │
        │ Default Pawn Class
        ↓
BP_MyCharacter
```

---

## 四、PlayerController 也是 GameMode 决定的

同理：

```text
BP_MyGameMode
        │
        │ Player Controller Class
        ↓
BP_MyPlayerController
```

GameMode 中的 `PlayerControllerClass` 决定玩家登录时应该生成哪一种 PlayerController。 [UE 5.8 API · AGameModeBase](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)

现在前几天的知识终于连起来了：

```text
GameMode
│
├── 创建 / 指定 → PlayerController
│
└── 创建 / 指定 → Character
                     ↑
                     │ Possess
PlayerController ────┘
```

---

## 五、PlayerStart 又是什么？

打开一个 Third Person Template。

场景里通常能看到：

```text
PlayerStart
```

它不是角色。

它更接近：

> **玩家出生位置候选点。**

GameMode 在生成玩家 Pawn 时，会寻找合适的 PlayerStart；`FindPlayerStart()` 最终可以调用 `ChoosePlayerStart()`，默认实现会寻找适合玩家出生的位置。 [Epic 文档 · Player Start](https://dev.epicgames.com/documentation/en-us/unreal-engine/player-start-actor-in-unreal-engine) · [UE 5.8 API · AGameModeBase](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)

因此：

```text
PlayerStart
```

主要提供：

```text
Location
Rotation
```

可以把整个过程粗略理解成：

```text
PlayerStart
   │
   │ Transform
   ↓
Spawn Character here
```

---

## 六、点击 Play 后发生了什么？

这是今天最关键的部分。

以下以第三人称模板的单人 Play In Editor（PIE）为例。玩家允许立即进入，控制器还需要一个默认 Pawn。图中两处设置控制角色能否按预期出生：GameMode 选择 Pawn 的类，PlayerStart 提供出生位置和朝向。

```mermaid
flowchart TD
    Project[项目默认 GameMode] -->|本关使用默认值| Mode[当前 GameMode]
    Map[关卡 GameMode Override] -->|设置时优先| Mode
    Mode -->|玩家登录时按 PlayerControllerClass 创建| PC[PlayerController]
    Mode -->|准许玩家进入时| Restart[RestartPlayer]
    Restart --> Find[FindPlayerStart 选择出生点]
    Find -->|出生位置和朝向| Spawn[生成默认 Pawn]
    Mode -->|为此玩家选择 Pawn 类| Spawn
    Spawn --> Pawn[Pawn 实例]
    PC -->|Possess| Pawn
```

官方文档中，关卡开始 Gameplay 时会实例化 GameMode；`HandleStartingNewPlayer` 默认负责让新玩家进入游戏，`RestartPlayer` 开始玩家 Pawn 的生成过程，而 `SpawnDefaultPawnFor` / `SpawnDefaultPawnAtTransform` 实际完成默认 Pawn 的 Spawn。 [Epic 文档 · Game Mode and Game State](https://dev.epicgames.com/documentation/en-us/unreal-engine/game-mode-and-game-state-in-unreal-engine)

在 `AGameModeBase` 的 API 页面搜索下面几个函数，可以把图对应回代码。`FindPlayerStart` 可以沿用已有起点，也可以调用 `ChoosePlayerStart` 选择。默认 Pawn 的类型可由 `GetDefaultPawnClassForController` 针对当前控制器决定。

```text
HandleStartingNewPlayer()
        ↓
RestartPlayer()
        ↓
FindPlayerStart()
        ↓
SpawnDefaultPawnFor()
        ↓
Possess
```

以后你读 UE 源码，看到：

```cpp
RestartPlayer
```

不要理解成：

```text
“把游戏重新启动”
```

它这里主要表示：

```text
让这个 PlayerController
重新获得一个可控制 Pawn
```

这也是角色死亡重生系统的重要基础。官方对 `RestartPlayer` 的描述就是开始生成玩家 Pawn。 [UE 5.8 API · AGameModeBase](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)

---

## 七、现在重新理解 Third Person Template

假设你的项目结构是：

```text
BP_ThirdPersonGameMode
│
├─ Default Pawn Class
│      ↓
│   BP_ThirdPersonCharacter
│
└─ Player Controller Class
       ↓
    PlayerController
```

地图里：

```text
PlayerStart
```

那么 Play：

```text
GameMode
   ↓
创建 PlayerController
   ↓
找到 PlayerStart
   ↓
创建 ThirdPersonCharacter
   ↓
Possess
   ↓
Input
   ↓
CharacterMovementComponent
```

角色能够响应第 3 课的移动输入，要从两条关系看：

```text
出生：GameMode 安排生成 → PlayerController 接管 Character
移动：Enhanced Input → 已绑定的移动事件 → AddMovementInput → CharacterMovementComponent
```

---

## 八、GameMode 到底在哪里配置？

这是今天非常实用的一部分。

当前 UE 5.8 编辑器中，全局默认 GameMode 可以在：

```text
Edit
↓
Project Settings
↓
Maps & Modes
↓
Default GameMode
```

设置。 [Epic 图文教程 · 设置游戏模式](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/setting-up-a-game-mode-in-unreal-engine)

但还有第二个地方：

```text
World Settings
↓
Game Mode
↓
GameMode Override
```

它可以针对**当前 Level**覆盖项目默认 GameMode。下面比较三人称模板在编辑器中的这两项设置；如果通过 URL 显式传入 `?game=`，该选项优先。 [UE 5.8 API · AGameModeBase](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AGameModeBase?application_version=5.8)

所以一定要建立优先级意识：

```text
Project Settings
     │
     │ 默认
     ↓
Default GameMode

但是当前地图存在

World Settings
     ↓
GameMode Override

则当前关卡使用 Override
```

---

![图 2：预放角色与默认生成 Pawn 的来源对照](../../assets/advanced/004-pawn-spawn-sources.svg)

*图 2 · 看到两个角色时先追问谁创建了它们，再看 PlayerController Possess 谁。自绘教学示意图。*

## 九、为什么改了 GameMode，仍然生成旧角色？

以后你可能会遇到：

> 我明明修改了 GameMode，为什么游戏里还是旧角色？

很多新人会直接怀疑：

```text
Blueprint坏了？
缓存？
编译问题？
```

实际上经常只是：

```text
Project Settings
GameMode = BP_NewGameMode
```

但是：

```text
World Settings
GameMode Override = BP_OldGameMode
```

于是当前关卡还是：

```text
BP_OldGameMode
```

因为关卡级设置覆盖了项目默认设置。

这也是今天第一个真正的 **UE 调试思维**：

```text
角色生成错误

不要先看 Character

先追：

当前 Level
   ↓
当前 GameMode
   ↓
Default Pawn Class
```

---

## 十、为什么场景里有时候会出现两个角色？

这是另一个非常经典的问题。

假设你已经手动把：

```text
BP_PlayerCharacter
```

拖进地图：

```text
Level
│
└─ BP_PlayerCharacter
```

然后 GameMode 又配置：

```text
Default Pawn Class
=
BP_PlayerCharacter
```

Play 时 GameMode 可能仍会按照正常玩家启动流程生成默认 Pawn。

于是你可能看到：

```text
地图里手动摆的 Character

+

GameMode Spawn 出来的 Character
```

这时候不要马上认为：

```text
Spawn 出 Bug 了
```

而是先问：

```text
这个 Character
到底是谁创建的？
```

这是以后分析 UE 问题非常重要的一句话。

---

## 十一、预先放好的 Character 怎么直接控制？

假设你把 Character 手动放进地图。

选中它，在 Details 里你会看到类似：

```text
Auto Possess Player
```

例如设置：

```text
Player 0
```

含义可以简单理解成：

```text
游戏启动时
让本地 Player 0
自动控制这个 Pawn
```

这种方式和：

```text
GameMode
→ Spawn Default Pawn
```

是两个需要区分的路径。

所以以后看到一个角色，第一件事可以问：

```text
它是：

1. 地图里预先放好的？

还是

2. GameMode Spawn 出来的？
```

这个判断非常重要。

---

## 十二、今天认识一点 C++

Blueprint GameMode：

```text
Default Pawn Class
=
BP_Player
```

在 C++ 里，本质上对应：

```cpp
DefaultPawnClass
```

这段 C++ 节选展示了在构造函数里设置默认类的写法。本次补录未编译该示例。

```cpp
AMyGameMode::AMyGameMode()
{
    DefaultPawnClass = AMyCharacter::StaticClass();
}
```

现在不要求你写。

只要求你看懂：

```cpp
DefaultPawnClass
```

不是：

```text
一个 Character 对象
```

而是：

```text
一种 Character 的 Class
```

所以它的类型本质类似：

```cpp
TSubclassOf<APawn>
```

当前 `AGameModeBase` API 中，`DefaultPawnClass` 的类型就是 `TSubclassOf<APawn>`。

这会为以后理解：

```text
UClass
StaticClass()
TSubclassOf
SpawnActor
```

打基础。

---

## 十三、Blueprint 的 Class Defaults 是什么？

创建：

```text
BP_MyGameMode
```

然后打开。

点击：

```text
Class Defaults
```

在 Details 中可以看到：

```text
Default Pawn Class

Player Controller Class

Game State Class

Player State Class

HUD Class
```

Epic 官方当前的 GameMode 设置教程也是通过 `Class Defaults` 配置这些默认 Gameplay 类。 [Epic 图文教程 · 设置游戏模式](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/setting-up-a-game-mode-in-unreal-engine)

这里有一个非常重要的 Blueprint 概念：

```text
Class Defaults
```

修改的是：

> **这个 Blueprint Class 默认创建出来的对象应该具有什么属性。**

不是修改某个已经放进场景的实例。

这个概念以后会进一步变成：

```text
Class
vs
Instance
```

---

## 十四、今天的实践任务

建议 **30～45 分钟**。

打开 Third Person Template。

### 任务 1：找到当前 GameMode

进入：

```text
Project Settings
↓
Maps & Modes
```

找到：

```text
Default GameMode
```

记住它是什么。

然后进入：

```text
World Settings
↓
GameMode Override
```

看看当前地图有没有覆盖。

你的目标不是改东西。

而是能回答：

```text
“我现在这张地图到底用了哪个 GameMode？”
```

---

### 任务 2：找到 Default Pawn Class

打开 GameMode Blueprint：

```text
Class Defaults
```

找到：

```text
Default Pawn Class
```

记录实际选中的类名。在第三人称模板中可能看到：

```text
ThirdPersonCharacter
```

脑中建立：

```text
GameMode
   ↓
DefaultPawnClass
   ↓
ThirdPersonCharacter
```

---

### 任务 3：找到 PlayerStart

在 World Outliner 搜索：

```text
PlayerStart
```

观察它：

```text
Location
Rotation
```

然后把 PlayerStart 转动：

```text
90°
```

在 Play 下拉菜单中将 `Spawn Player At` 设为 `Default Player Start`。在只有一个可用出生点的测试关卡里点击 Play，对比旋转前后两次运行的结果。刚进入游戏时，先观察角色朝向，再移动鼠标，区分出生朝向与之后的镜头转动。 [Epic 文档 · Player Start](https://dev.epicgames.com/documentation/en-us/unreal-engine/player-start-actor-in-unreal-engine)

这个实验会让你真正理解：

```text
PlayerStart
≠ Player
```

而是：

```text
玩家生成位置的一部分
```

---

## 十五、一个非常好的 Debug 实验

创建一个：

```text
BP_TestCharacter
```

继承：

```text
Character
```

给它放一个明显不同的 Mesh，或者简单修改 Capsule / Camera，使它和原 Character 容易区分。

然后：

```text
GameMode
↓
Class Defaults
↓
Default Pawn Class
```

把：

```text
BP_ThirdPersonCharacter
```

改成：

```text
BP_TestCharacter
```

点击 Play。

如果玩家变成了 TestCharacter：

你就亲手验证了：

```text
GameMode
决定默认 Pawn 类型
```

如果外观难以区分，单人 PIE 运行时在蓝图调试器中查看 `Get Player Pawn(0)` 的返回对象，确认它的类名。实验完成后把默认类改回原值。

---

## 十六、今天学习一种排错方法：从“结果”逆推“创建者”

以后遇到：

> 为什么启动的是错误 Character？

不要在 Character Blueprint 里面乱找。

按下面顺序：

```text
① 当前地图是什么？
        ↓
② World Settings 的 GameMode 是什么？
        ↓
③ Project Settings 的默认 GameMode 是什么？
        ↓
④ 实际 GameMode 的 DefaultPawnClass 是谁？
        ↓
⑤ PlayerStart 是否正常？
        ↓
⑥ Character 是预放还是 Spawn？
        ↓
⑦ PlayerController 最后 Possess 了谁？
```

这已经接近真正的 UE 工程调试方式了：

> **沿生命周期和所有权关系排查。**

而不是：

```text
看到谁有问题
就只检查谁
```

---

## 十七、现在你的 UE 基础知识树

四天以后，已经可以开始形成：

```text
                 GameMode
                    │
       ┌────────────┴────────────┐
       ↓                         ↓
PlayerController             DefaultPawnClass
       │                         │
       │ Possess                 ↓
       └──────────────────→ Character
                                  │
                    ┌─────────────┼─────────────┐
                    ↓             ↓             ↓
                 Capsule         Mesh        Movement
                                  │
                                  ↓
                            Components

Input Device
     ↓
Mapping Context
     ↓
Input Action
     ↓
PlayerController / Character
     ↓
MovementComponent
```

这已经不再是：

```text
“知道几个 UE 名词”
```

而是在建立：

```text
UE Gameplay Framework
```

的整体模型。

---

## 今日复盘

先不要看上面的内容，自己回答：

1. `GameMode` 的核心职责是什么？
2. `DefaultPawnClass` 存的是一个 Pawn 对象，还是一种 Pawn Class？
3. `PlayerStart` 是角色吗？
4. 点击 Play 后，谁负责决定默认生成什么 Pawn？
5. `Project Settings → Default GameMode` 和 `World Settings → GameMode Override` 有什么区别？
6. 为什么地图里手动放 Character，同时又设置 Default Pawn Class，可能需要特别注意？
7. `RestartPlayer()` 在 Gameplay Framework 里大致做什么？

今天如果能自己画出这条关系：

```text
GameMode 选定出生点和 Pawn 类 → 生成默认 Pawn
PlayerController → Possess → 刚生成的 Pawn
```

就已经达标。

**下一课：Blueprint 的 Class、Object、Reference——为什么变量里经常有 `Actor Reference`、`Class Reference`，它们到底差在哪里？**

这节会正式开始连接 **Blueprint + UObject + C++ + 资源管理**，并解释很多 UE 初学时特别容易混淆的问题：

```text
BP_Enemy

BP_Enemy Class

场景里的 BP_Enemy 实例

它们到底是不是同一个东西？
```

答案：不是。下一课会把这三个概念彻底拆开。


---

## 迁移后补充 · 图文与交互练习

本课已归档于 `Kino521/UE_DAY/engineering-notes`，保留原第 4 课编号，不占用独立 50 天体系的 Day004。2026-12-16 新增两张自绘中文 SVG 和一个离线交互模拟器；Epic 的 [设置 GameMode 教程](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/setting-up-a-game-mode-in-unreal-engine?application_version=5.8)、[Player Start 文档](https://dev.epicgames.com/documentation/en-us/unreal-engine/player-start-actor-in-unreal-engine?application_version=5.8) 与 [官方 GameMode 视频（UE4.8 演示）](https://www.youtube.com/watch?v=r2flZ-rqQ2k) 已核对。本次没有重新运行 UE Editor，故未实测画面与实际 Spawn 时序，用户学习掌握情况仍未确认。

[上一课](003-enhanced-input-character-movement.md) · [进阶归档进度](../../PROGRESS.md)

[课程目录](../README.md) · [下一课 · 第 5 课](005-blueprint-class-object-reference.md)
