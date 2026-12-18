# 第 5 课 · Class、Object、Reference——Blueprint 里最容易混淆的三个概念

UE5 基础架构 · 历史讲义 · 2026-12-09 补录

上一课在 GameMode 的 `Default Pawn Class` 里选了角色蓝图。这一课接着问：为什么下拉框里选的是一个类，按下 Play 后控制的却是一个具体角色？[第 4 课 · GameMode 与默认角色](004-gamemode-default-pawn-player-start.md)

```text
GameMode
   ↓
PlayerController
   ↓
Pawn / Character
   ↓
Component
   ↓
Input
```

今天开始进入一个对 **Blueprint、C++、资源管理、内存分析都非常重要** 的主题：

```text
Class
Object
Reference
```

很多 UE 初学者真正开始“卡住”，往往不是不会拖蓝图节点，而是没有分清：

```text
BP_Enemy
BP_Enemy Class
场景里的 BP_Enemy
BP_Enemy Reference
```

它们到底是什么关系。

今天把这件事彻底拆开。

## 配套官方课程

- 图文实操选 Epic 的 UE5 教程。先读「直接蓝图通信」，在关卡中指定一个目标实例；再读「适用于生成的Actor的直接蓝图通信」，看怎样把 `Spawn Actor from Class` 的返回值保存为对象引用。[Epic 图文教程 · 蓝图通信](https://dev.epicgames.com/documentation/unreal-engine/blueprint-communications-in-unreal-engine?lang=zh-CN)
- Unreal Engine 官方短视频用 3 分 03 秒讲清对象变量和类变量分别适合什么场景。视频演示使用 UE 4.2，UE5 编辑器的操作可对照上面的图文教程。[Blueprint Essentials · Object and Class Variables](https://www.youtube.com/watch?v=xu7ymhN_7Lo)

---

![图 1：一个 Class 对应多个不同状态的对象实例](../../assets/advanced/005-class-object-instances.svg)

*图 1 · 类定义默认属性，实例保有各自状态；自绘教学示意图，非 UE5 编辑器截图。*

**离线互动练习：**[选择 TargetEnemy、扣血、Spawn 新实例与 Accessed None 模拟器](../../demos/advanced/005-class-object-reference-lab.html)。

## 一、从类型、实例和引用看同一个敌人

先记一句：

```text
Class     = 模板
Object    = 根据模板创建出来的具体对象
Object Reference = 指向某个对象实例
Class Reference  = 指向一个类
```

比如汽车工厂：

```text
BMW 3系设计图
      ↓
     Class

真正生产出来的汽车
      ↓
     Object

车钥匙 / 车辆编号
      ↓
   Reference
```

UE 也是类似思想。

例如：

```text
BP_Enemy
```

它作为 Blueprint Class，可以定义组件、变量和行为；把这个 Blueprint 放进 Level 后，会创建这个 Class 的一个实例。Epic 当前 Blueprint 文档也明确把 Blueprint Class 描述成一种“recipe”，可以据此在关卡中创建多个实例。 [Epic 文档 · Blueprint Class](https://dev.epicgames.com/documentation/en-us/unreal-engine/blueprint-class-assets-in-unreal-engine)

---

## 二、什么是 Class？

假设你创建：

```text
BP_Enemy
```

Parent Class：

```text
Character
```

然后你定义：

```text
BP_Enemy

Health = 100
Speed = 500

Components:
Capsule
Mesh
Movement
```

还写了：

```text
Attack()
Die()
Patrol()
```

这些东西定义的是：

```text
“一种敌人应该长什么样、有什么数据、会做什么”
```

而不是某一个具体敌人。

因此：

```text
BP_Enemy
=
Class
```

在内容浏览器中编辑的是 `BP_Enemy` 蓝图资产。编译后，它生成一个类，运行时常能看到形如 `BP_Enemy_C` 的类名。下文说「选择 BP_Enemy Class」，指在类选择器里选这个蓝图生成的类型。

可以写成：

```text
BP_Enemy Class
│
├─ Health
├─ Speed
├─ Mesh
├─ Attack()
├─ Die()
└─ Patrol()
```

这是“设计图”。

---

## 三、什么是 Object / Instance？

现在把：

```text
BP_Enemy
```

拖三次进入地图。下文给这三个实例起了便于辨认的名字，你在 World Outliner 中看到的标签可能不同。

```text
BP_Enemy_1
BP_Enemy_2
BP_Enemy_3
```

现在发生了非常重要的事情。

它们：

```text
Class 相同
```

但是：

```text
Object 不同
```

也就是：

```text
             BP_Enemy Class
              /     |     \
             /      |      \
            ↓       ↓       ↓

       Enemy_1   Enemy_2   Enemy_3
```

三个对象可以拥有不同状态：

```text
Enemy_1
Health = 100

Enemy_2
Health = 37

Enemy_3
Health = 0
```

因为：

```text
Class
```

定义的是：

```text
有什么变量
```

而：

```text
Object
```

保存的是：

```text
这个具体实例当前变量是多少
```

这就是面向对象里非常基础的：

```text
Class
vs
Instance
```

---

## 四、这和 C++ 是完全一样的

下面是用来说明实例身份的普通 C++ 节选，本次补录未编译。

```cpp
class FEnemy
{
public:
    int Health = 100;
};
```

这里只是定义：

```text
Enemy 是什么
```

还没有 Enemy 对象。

然后：

```cpp
FEnemy EnemyA;
FEnemy EnemyB;
```

此时：

```text
FEnemy
=
Class
```

而：

```text
EnemyA
EnemyB
=
两个不同实例
```

UE 的：

```text
BP_Enemy
```

与场景里的：

```text
BP_Enemy_1
BP_Enemy_2
```

基本就是这个思想。

Blueprint 不是完全独立于 C++ 的东西；Blueprint Class 同样遵循 UE 的对象与类系统。 [Epic 文档 · Objects](https://dev.epicgames.com/documentation/en-us/unreal-engine/objects-in-unreal-engine)

---

## 五、Object Reference 又是什么？

这就是今天真正重要的部分。

假设场景里：

```text
Enemy_1
```

已经存在。

Player 想攻击它。

Player 必须知道：

```text
“我要攻击哪一个 Enemy？”
```

于是需要：

```text
Enemy Reference
```

可以想象：

```text
Player
  │
  │ TargetEnemy
  ↓
Enemy_1
```

这个：

```text
TargetEnemy
```

并不是 Enemy 本身。

它只是：

```text
指向 Enemy_1
```

Epic 的 Blueprint Reference 文档也明确说明，Object Reference 变量并不是复制一个新的对象，而是保存对现有对象的引用，以便访问它的属性、函数和事件。 [Epic 图文教程 · 蓝图通信](https://dev.epicgames.com/documentation/unreal-engine/blueprint-communications-in-unreal-engine?lang=zh-CN)

---

## 六、用一个简单例子理解 Reference

场景：

```text
Player
Enemy_A
Enemy_B
```

Player 有：

```text
TargetEnemy
```

如果：

```text
TargetEnemy
     ↓
Enemy_A
```

假设你自己写了一个扣除生命值的函数，下图用伪代码表示调用：

```text
TargetEnemy → TakeDamage(20)
```

受伤的是：

```text
Enemy_A
```

如果改成：

```text
TargetEnemy
     ↓
Enemy_B
```

完全一样的 Blueprint：

```text
TargetEnemy
→ TakeDamage
```

现在攻击的是：

```text
Enemy_B
```

所以：

```text
Reference
```

解决的问题就是：

> **到底是哪个对象？**

---

## 七、为什么 Blueprint 节点经常出现 Target？

你以后会看到很多：

```text
Set Visibility
Target
```

或者：

```text
Set Actor Location
Target
```

或者：

```text
Destroy Actor
Target
```

这个：

```text
Target
```

本质上就是：

```text
“你到底要操作哪个对象？”
```

比如：

```text
EnemyReference
      ↓
Set Actor Location
```

意思是：

```text
修改 EnemyReference 指向那个 Actor 的位置
```

所以 Blueprint 中非常多的连线，本质上都是：

```text
拿到对象 Reference
       ↓
调用这个对象的函数
```

---

![图 2：Class Reference 与 Object Reference 的职责对照](../../assets/advanced/005-class-vs-object-reference.svg)

*图 2 · Class Reference 指向类型，Object Reference 指向具体已有对象；自绘教学示意图。*

## 八、Class Reference 又是什么？

接下来是最容易混淆的一组：

```text
Object Reference
```

和：

```text
Class Reference
```

先看：

```text
BP_Enemy Object Reference
```

它表达：

```text
某一个已经存在的 Enemy
```

例如：

```text
Enemy_37
```

而：

```text
BP_Enemy Class Reference
```

表达的是：

```text
Enemy 这种类型
```

而不是具体某一个 Enemy。

所以：

```text
Object Reference
      ↓
Enemy_37


Class Reference
      ↓
BP_Enemy Class
```

---

## 九、为什么 Spawn Actor 要 Class Reference？

你以后会经常看到：

```text
Spawn Actor From Class
```

其中最重要的输入：

```text
Class
```

为什么这里不是：

```text
Object Reference
```

？

因为你要创建一个**新的对象**。

例如：

```text
Spawn Actor From Class
       │
       │ Class = BP_Enemy
       ↓
创建 Enemy_101
```

逻辑就是：

```text
给我一张“设计图”
       ↓
我根据设计图
       ↓
创建一个新对象
```

所以 Spawn 需要：

```text
Class
```

而不是：

```text
已经存在的对象
```

在蓝图里观察同一个 `Spawn Actor from Class` 节点的两端。`Class` 引脚接收要生成的 Actor 类型；生成成功时，`Return Value` 引脚给出刚创建的 Actor 实例引用。 [Epic 文档 · 生成 Actor](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/spawning-actors-in-unreal-engine)

---

## 十、把昨天的 Default Pawn Class 重新理解一次

昨天我们学：

```text
GameMode
│
└─ Default Pawn Class
```

为什么叫：

```text
Default Pawn Class
```

而不是：

```text
Default Pawn
```

？

现在你应该能回答。

因为 GameMode 不知道未来具体的：

```text
PlayerCharacter_0
```

是什么。

游戏还没开始，它甚至可能还没有被创建。

GameMode 保存的是：

```text
BP_PlayerCharacter Class
```

之后：

```text
BP_PlayerCharacter Class
          ↓
       Spawn
          ↓
BP_PlayerCharacter_C_0
```

然后：

```text
PlayerController
        ↓
      Possess
        ↓
BP_PlayerCharacter_C_0
```

所以昨天学的：

```text
DefaultPawnClass
```

今天终于解释通了。

---

## 十一、UE 中还有一个非常重要的东西：UClass

在 C++ 世界里，UE 会用：

```cpp
UClass
```

描述一个 Unreal Class。

例如：

```cpp
Enemy->GetClass();
```

大概表示：

```text
这个 Enemy
到底是什么 Class？
```

UE 的 `UCLASS` 会让类型进入 Unreal Object System，而每个 UObject 实例都可以通过 `GetClass()` 获取描述自身类型的 `UClass`。 [Epic 文档 · Objects](https://dev.epicgames.com/documentation/en-us/unreal-engine/objects-in-unreal-engine)

于是：

```text
Object
  │
  │ GetClass()
  ↓
UClass
```

例如：

```text
Enemy_01
   ↓
GetClass()
   ↓
BP_Enemy Class
```

---

## 十二、顺便认识 CDO

这里稍微提前一点点讲一个将来非常重要的 UE 概念：

```text
CDO
=
Class Default Object
```

每一个 Unreal `UClass` 都会维护一个 Class Default Object，用来保存该 Class 的默认属性状态。官方当前 UObject 文档明确说明，每个 `UCLASS` 都拥有一个 CDO。

例如：

```text
BP_Enemy
默认：

Health = 100
Speed = 500
```

可以先粗略理解：

```text
BP_Enemy Class
        │
        ↓
       CDO
Health = 100
Speed  = 500
```

然后 Spawn：

```text
Enemy_01
```

初始值通常来自这些 Class Defaults。

因此你在 Blueprint 里点击：

```text
Class Defaults
```

现在应该开始理解它为什么叫这个名字了。

---

## 十三、Class Defaults 和 Instance Details

这是今天非常重要的编辑器知识。

假设：

```text
BP_Enemy
Health = 100
```

你打开 Blueprint：

```text
Class Defaults
```

修改：

```text
Health = 200
```

这表示：

```text
这个 Class 默认 Health = 200
```

而你在 Level 里选中：

```text
Enemy_01
```

然后 Details 修改：

```text
Health = 50
```

这个通常代表：

```text
Enemy_01 这个实例
Health = 50
```

所以：

```text
Class Defaults
         ↓
类的默认配置


Instance Details
         ↓
具体实例的配置
```

如果某个关卡实例已经把 `Health` 覆盖成 50，之后将类默认值从 100 改为 200，这个实例仍可保留 50。要让它重新使用默认值，可以在 Details 中对这个属性选择恢复默认值。 [Epic 文档 · Blueprint Variables](https://dev.epicgames.com/documentation/en-us/unreal-engine/blueprint-variables-in-unreal-engine)

---

## 十四、这和资源管理有什么关系？

这部分对你以后做内存分析非常重要。

假设：

```text
BP_Enemy
```

里面有一个变量：

```text
WeaponClass
=
BP_Rifle
```

又或者：

```text
BodyTexture
=
T_EnemyBody
```

这些：

```text
Reference
```

不仅仅是“方便你找到对象”。

它们还可能影响：

```text
资源依赖
加载
内存
Cook
```

UE 官方当前 Asset Reference 文档把引用大体区分成：

```text
Hard Reference
Soft Reference
```

硬引用通常会形成直接依赖，被引用资产往往会随着引用者加载；Soft Reference 则通过间接路径描述资源，可以让加载时机更可控。 [Epic 文档 · Referencing Assets](https://dev.epicgames.com/documentation/en-us/unreal-engine/referencing-assets-in-unreal-engine)

先不用深究。

今天只要留下这个印象：

```text
Reference
不仅影响代码关系

还可能影响资源加载关系
```

这会直接连接到以后非常重要的：

```text
为什么打开一个地图
会顺便加载一个巨大角色 Texture？
```

---

## 十五、结合实际 UE 内存问题理解

例如：

```text
Map
↓
BP_BossSpawner
↓
BossClass
↓
BP_Boss
↓
SkeletalMesh
↓
Material
↓
Texture 4K
```

假设图中各步都是保存在资产中的硬引用，这就是一条加载依赖链。这里用的是示意数据；确认具体项目的纹理驻留量还要做运行时测量。

```text
Map
 ↓
Blueprint
 ↓
Class
 ↓
Mesh
 ↓
Material
 ↓
Texture
```

于是你看到：

```text
Texture 在内存里
```

真正的问题可能不是：

```text
谁直接用了 Texture？
```

而是：

```text
谁引用了谁
最终把它拉进来的？
```

这就是以后：

```text
Reference Chain
Asset Dependency
Reference Viewer
Size Map
Memory Insights
```

这些工具存在的重要原因。

---

## 十六、今天的实践任务

今天建议花 **30～45 分钟**。

创建：

```text
BP_TestEnemy
```

Parent：

```text
Actor
```

给它添加：

```text
StaticMeshComponent
```

使用 Cube 就行。

然后增加变量：

```text
Health
类型：Integer
默认：100
```

勾选：

```text
Instance Editable
```

编译。

接着把它拖三次进入 Level：

```text
BP_TestEnemy_1
BP_TestEnemy_2
BP_TestEnemy_3
```

分别设置：

```text
Enemy_1
Health = 100

Enemy_2
Health = 50

Enemy_3
Health = 10
```

此时你亲手验证：

```text
同一个 Class

可以存在多个 Object Instance

每个 Object
可以拥有不同状态
```

---

## 十七、第二个实验：Object Reference

新建一个以 `Actor` 为父类的蓝图：

```text
BP_TestManager
```

添加一个变量：

```text
TargetEnemy
```

变量类型选：

```text
BP_TestEnemy
Object Reference
```

勾选：

```text
Instance Editable
```

把：

```text
BP_TestManager
```

放入地图。

然后在 Details：

```text
TargetEnemy
=
BP_TestEnemy_2
```

BeginPlay：

```text
TargetEnemy
→ Get Health
→ Print String
```

Play。

按上述设置，预期打印 `50`。停止 PIE，只把同一管理器实例的 `TargetEnemy` 改成指向第三个敌人，再运行一次，预期会打印 `10`。两次运行用的是同一段蓝图，读到的数值取决于 `TargetEnemy` 指向的实例。

第一次运行时的关系如下：

```text
TargetEnemy

不是 Enemy

它指向 Enemy_2
```

---

## 十八、第三个实验：Class Reference

再创建变量：

```text
EnemyClass
```

类型：

```text
BP_TestEnemy
Class Reference
```

赋值：

```text
BP_TestEnemy
```

然后使用：

```text
Spawn Actor From Class
```

把：

```text
EnemyClass
```

接到 `Class` 引脚。在 `BP_TestManager` 的 `BeginPlay` 中连接该节点的执行引脚；用 `Make Transform` 给 `Spawn Transform` 指定一处空位置，缩放设为 `(1, 1, 1)`。把 `Return Value` 提升为对象引用变量 `SpawnedEnemy`，用 `Is Valid` 检查生成成功后，再读取它的 `Health`。

保持本练习的类默认值为 100，让 `TargetEnemy` 指回已设置为 50 的第二个实例。把二者的 `Health` 都打印出来，预期分别是 `SpawnedEnemy = 100`、`TargetEnemy = 50`。场景中多了一个同类型的敌人，原先的目标仍然指向第二个实例。

```mermaid
flowchart LR
    ClassRef[EnemyClass 类引用] -->|指向| C[BP_TestEnemy 生成类]
    C -->|作为 Class 输入| Spawn[Spawn Actor from Class]
    Spawn -->|Return Value| New[新生成的实例 · Health 100]
    C -->|同一类型的关卡实例| Placed[预放的第二个实例 · Health 50]
    Target[TargetEnemy 对象引用] -->|关卡 Details 中指定| Placed
    Saved[SpawnedEnemy 对象引用] -->|保存生成结果| New
```

你现在应该能明确地区分：

```text
TargetEnemy
=
Object Reference
=
“哪个 Enemy？”


EnemyClass
=
Class Reference
=
“生成哪一种 Enemy？”
```

这是今天真正的核心。

---

## 十九、以后看 Blueprint，先问两个问题

看到一个变量：

```text
Enemy
```

不要只看名字。

第一件事看：

```text
变量类型
```

如果：

```text
BP_Enemy Object Reference
```

问：

```text
它现在指向哪个 Enemy？
```

如果：

```text
BP_Enemy Class Reference
```

问：

```text
它代表哪一种 Enemy Class？
```

这会极大减少以后看 Blueprint 时的混乱。

---

## 二十、常见错误：Accessed None

以后你一定会遇到：

```text
Blueprint Runtime Error:
Accessed None
```

例如：

```text
TargetEnemy
→ GetHealth
```

但：

```text
TargetEnemy
=
None
```

实际上就是：

```text
Reference 没有指向任何对象
```

可以想象：

```text
TargetEnemy
    ↓
   NULL
```

你却调用：

```text
TargetEnemy.Attack()
```

当然不知道该让谁 Attack。

所以排错时第一反应之一应该是：

```text
Reference 有效吗？
```

而不是：

```text
Attack 函数坏了吗？
```

---

## 二十一、今天学习一个基础调试节点：Is Valid

Blueprint：

```text
TargetEnemy
     ↓
 Is Valid?
```

然后：

```text
Valid
↓
Get Health
```

否则：

```text
Not Valid
↓
Print String
"TargetEnemy is invalid"
```

`Is Valid` 检查引用当前是否可以使用。未赋值和目标已经进入销毁流程都可能走无效分支，因此只靠这条打印还无法确定具体原因。

不过以后不要发展成：

```text
到处 Is Valid
```

更重要的是搞清楚：

```text
Reference 应该在什么时候被赋值？
谁负责赋值？
对象什么时候可能被销毁？
```

这才是真正的生命周期分析。

---

## 二十二、把五节课串起来

现在你的知识树已经开始进入真正的 UE 对象体系：

```text
UObject → AActor → APawn → ACharacter   （继承）
AActor 拥有组件                       （组合）

GameMode.DefaultPawnClass → 角色类      （类引用）
根据角色类 Spawn → 角色实例             （创建）
PlayerController → Possess → 角色实例   （接管）
```

注意这一次：

```text
GameMode → Character
```

中间已经不再只是一个箭头。

你现在知道真正发生的是：

```text
GameMode

保存：
Character Class Reference

          ↓

根据 Class
Spawn 一个 Character Object

          ↓

PlayerController 对新 Pawn 调用 Possess

          ↓

通过 GetPawn() 取得当前受控实例的对象引用
```

整个结构一下就清晰很多。

---

## 今日复盘

今天重点回答这 6 个问题：

```text
1. Class 和 Object 最大区别是什么？

2. BP_Enemy 与地图里的 BP_Enemy_3
   是不是同一个东西？

3. Object Reference 表达的是
   “哪一个对象”
   还是“哪一种对象”？

4. Class Reference 表达的是
   “哪一个对象”
   还是“哪一种对象”？

5. 为什么 Spawn Actor From Class
   需要 Class Reference？

6. Blueprint 报 Accessed None
   通常说明 Reference 出现了什么问题？
```

如果你能自己说出下面这句话，今天就达标：

```text
Class
=
定义一种对象

Object
=
真正创建出来的实例

Object Reference
=
指向某一个实例

Class Reference
=
指向一种 Class
```

下一课会继续沿着这条线进入 **资源管理基础：Hard Reference、Soft Reference、Reference Viewer**。

到时候重点解释一个非常实用的问题：

```text
为什么一个 BP_Enemy
只是引用了一张 4K Texture，

有时候加载 BP_Enemy
就会把 Texture 一起拉进内存？

而 TSoftObjectPtr
为什么能改变这种加载关系？
```

这会第一次把你现在学的 **Blueprint Reference** 正式连接到 **UE 内存、资源加载和包体管理**。


---

## UE_DAY 配套实验补充（2026-12-17）

原第 5 课正文、蓝图实验、源码概念与官方课程保留；本次补充两张中文 SVG 及单文件离线交互模拟器。可结合 [Epic Actor Communication](https://dev.epicgames.com/documentation/en-us/unreal-engine/actor-communication-in-unreal-engine?application_version=5.8) 与 [Blueprint Essentials: Object and Class Variables（Unreal Engine 官方视频，UE4.2 演示）](https://www.youtube.com/watch?v=xu7ymhN_7Lo) 阅读。交互器仅模拟对象创建、实例引用与状态变化，不模拟 Editor 对未覆盖实例默认值的传播，也不代替真实 Blueprint 执行。编辑器与 Android 真机行为本次未重新实测；发布不代表已学习或已掌握。

[下一课](006-hard-soft-references-reference-viewer.md) · [进阶目录](../README.md) · [独立进度](../../../ADVANCED_PROGRESS.md)
