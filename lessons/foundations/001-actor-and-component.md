# 第 1 课 · Actor 和 Component 到底是什么

UE5 基础架构 · 历史讲义 · 2026-12-08 补录

今天先学 UE 最核心的一组概念：**Actor / Component**。

以后你学角色、摄像机、灯光、碰撞、移动、蓝图、C++，几乎都会不断遇到它们。把这两个概念理解清楚，后面的 UE 知识会顺很多。

## 一、先记住一句话

**Actor 是“场景中的一个对象”，Component 是“这个对象拥有的能力或组成部分”。**

比如场景里有一盏灯。下图列出概念上的组成，具体根节点以实际组件树为准：

```text
PointLight Actor
│
├─ SceneComponent
└─ PointLightComponent
```

你在关卡里看到的“灯”，整体可以理解为一个 Actor。

真正负责“发光”的，是里面的 `PointLightComponent`。

再比如一个添加了摄像机的角色：

```text
Character Actor
│
├─ CapsuleComponent      碰撞
├─ SkeletalMeshComponent 人物模型
├─ CharacterMovement     移动
└─ CameraComponent       摄像机
```

所以 UE 很常见的一种设计思想就是：

> Actor 负责“我是谁”，Component 负责“我能做什么”。

---

## 二、Actor 是什么

Actor 的 C++ 基类是：

```cpp
AActor
```

所有可以被直接放进 `Level` 里的对象，通常都是 Actor。

例如：

```text
StaticMeshActor
PointLight
CameraActor
TriggerBox
Character
Pawn
PlayerStart
```

它们最终都和 `AActor` 有关系。

最重要的一点：

**Actor 是存在于 World 中的。**

可以粗略理解为：

```text
Game
 └─ World
     └─ Level
         ├─ Actor
         ├─ Actor
         ├─ Actor
         └─ Actor
```

所以当 UE 加载一个地图时，本质上会构建一个 `World`，然后里面会存在大量 Actor。

---

## 三、Component 是什么

Component 本身一般不是一个“独立场景对象”。

它往往挂在 Actor 上，为 Actor 提供能力。

常见的 Component：

```text
UStaticMeshComponent
USkeletalMeshComponent
UCameraComponent
UAudioComponent
UBoxComponent
USphereComponent
UCharacterMovementComponent
```

例如一个箱子：

```text
AActor
│
└─ UStaticMeshComponent
```

StaticMeshComponent 提供：

- Mesh
- Transform
- Material
- Render
- Collision

所以真正负责“把箱子画出来”的，不是 `AActor`。

而是：

```cpp
UStaticMeshComponent
```

这一点非常重要。

---

## 四、为什么 UE 不把所有功能直接塞进 Actor？

假设没有 Component。

你想做一个：

```text
汽车
```

那么汽车类里面可能要同时包含：

```text
Mesh
Camera
Audio
Collision
Physics
Lights
Particle
Movement
```

代码会变成一个巨大的类。

例如：

```cpp
class ACar
{
    Mesh
    Camera
    Audio
    Collision
    Physics
    Light
    Particle
};
```

这样维护起来很困难。

UE 使用 Component 之后：

```text
Car Actor
│
├─ MeshComponent
├─ CameraComponent
├─ AudioComponent
├─ CollisionComponent
└─ MovementComponent
```

这就是软件设计里非常经典的：

**Composition（组合）**

而不是把所有功能都通过继承完成。

你以后会经常听到一句设计原则：

> Composition over inheritance

意思是：

**优先使用组合，而不是不断堆继承。**

UE 的 Component 系统正是在大量使用这种思想。

---

## 五、SceneComponent 又是什么

Component 里面还有一个非常重要的分类：

```text
UActorComponent
      ↑
USceneComponent
      ↑
UPrimitiveComponent
```

可以这样理解。

### ActorComponent

最基础的“功能组件”。

例如：

```cpp
UCharacterMovementComponent
```

它可以包含逻辑，但不一定有位置。

---

### SceneComponent

开始拥有：

```text
Location
Rotation
Scale
```

也就是：

```text
Transform
```

所以它可以存在于场景坐标系中。

比如：

```cpp
UCameraComponent
```

摄像机必须有：

```text
位置
旋转
```

因此 CameraComponent 属于 SceneComponent 系统。

---

### PrimitiveComponent

进一步拥有：

```text
Render
Collision
Physics
```

典型例子：

```text
UStaticMeshComponent
USkeletalMeshComponent
UBoxComponent
```

可以粗略记成：

```text
ActorComponent
    ↓
SceneComponent
    ↓
PrimitiveComponent

逻辑
 ↓
空间
 ↓
渲染/碰撞
```

这个层级以后学 UE 渲染、碰撞、Scene Proxy 时非常重要。

---

## 六、Root Component 是什么

假设一个 Actor：

```text
Actor
│
├─ Mesh
├─ Camera
└─ Audio
```

到底谁决定 Actor 的位置？

UE 引入了：

```text
RootComponent
```

例如：

```text
Actor
│
└─ RootComponent
      │
      ├─ Mesh
      ├─ Camera
      └─ Audio
```

Root Component 是 Actor 的空间根节点。

比如：

```text
Root
Location = (100,0,0)
```

Camera 相对于 Root：

```text
Location = (0,0,100)
```

假设 Root 没有旋转，缩放为 1，Camera 的世界坐标就是：

```text
(100,0,100)
```

这就是 UE 的组件层级。

你在 Blueprint 左上角经常看到：

```text
DefaultSceneRoot
```

它本质上就是一个默认的 Root Scene Component。

---

## 七、和 Blueprint 的关系

当你创建一个 Blueprint Actor：

```text
BP_Lamp
```

然后添加：

```text
StaticMesh
PointLight
```

你实际上构建的是：

```text
BP_Lamp : AActor
│
├─ StaticMeshComponent
└─ PointLightComponent
```

Blueprint 并没有创造一种完全不同的 Actor 系统。

它其实还是：

```text
Actor + Component
```

只是通过可视化方式编辑。

所以以后看到 Blueprint，不要把它当成“另一套系统”。

底层仍然是：

```text
UObject
AActor
UActorComponent
USceneComponent
```

---

## 八、C++ 中如何创建 Component

下面是原课的 C++ 节选，展示构造函数如何创建默认组件。省略了头文件和 UE 反射宏，补录时未编译。

```cpp
class AMyActor : public AActor
{
public:

    AMyActor();

    UPROPERTY()
    UStaticMeshComponent* Mesh;
};
```

构造函数：

```cpp
AMyActor::AMyActor()
{
    Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));

    RootComponent = Mesh;
}
```

关键是：

```cpp
CreateDefaultSubobject
```

它表示：

**创建一个属于这个 Actor 的默认 Component。**

以后你看到：

```cpp
CreateDefaultSubobject
```

应该立刻想到：

> 这个 Component 是 Actor 组成的一部分。

---

## 九、今天的实践任务

打开一个 UE5 项目。

### 第一步

创建 Blueprint：

```text
Blueprint Class
→ Actor
```

命名：

```text
BP_TestActor
```

### 第二步

添加：

```text
Static Mesh Component
```

选择：

```text
Cube
```

### 第三步

再添加：

```text
Point Light Component
```

最终结构：

```text
BP_TestActor
│
├─ StaticMesh
└─ PointLight
```

### 第四步

调整 PointLight：

```text
Location Z = 100
```

观察组件树。

然后拖动：

```text
BP_TestActor
```

你应该会发现：

**Cube 和 Light 会一起移动。**

原因就是：

```text
Actor Transform
        ↓
RootComponent
        ↓
Child Components
```

组件 Transform 是有父子关系的。

---

## 十、再做一个实验

把 PointLight 拖到 StaticMesh 下面：

```text
BP_TestActor
│
└─ StaticMesh
      └─ PointLight
```

保持灯光相对位置 Z = 100，然后绕 X 或 Y 轴旋转：

```text
StaticMesh
```

观察 PointLight。

你会发现：

**PointLight 会跟着父组件一起变化。**

这就是：

```text
Component Hierarchy
```

也就是 UE 的 Scene Graph 基础。下面是第二个实验完成后的层级。

```mermaid
flowchart TD
    W[World] -->|包含| A[BP_TestActor]
    A -->|根组件| R[DefaultSceneRoot]
    R -->|附着| M[StaticMesh]
    M -->|附着| L[PointLight]
```

---

## 十一、今天真正要理解的不是操作

今天最重要的是脑中形成这张图：

```text
World
│
└─ Actor
    │
    └─ RootComponent
        │
        ├─ MeshComponent
        ├─ CameraComponent
        ├─ LightComponent
        └─ CollisionComponent
```

以后你看到游戏里的：

```text
角色
汽车
怪物
武器
摄像机
灯
特效
```

都可以先问自己：

> 哪个是 Actor？
> 哪个是 Component？

这是理解 UE 架构最基础的思维方式。

---

## 今日复盘

试着不看上面的内容回答这 4 个问题：

1. `Actor` 和 `Component` 最大的区别是什么？
2. 为什么 UE 要使用 Component，而不是把所有功能写进 Actor？
3. `SceneComponent` 比普通 `ActorComponent` 多了什么能力？
4. `RootComponent` 在 Actor 中负责什么？

### 今日一句话总结

```text
Actor = 场景中的对象
Component = Actor 的能力
RootComponent = Actor 的空间根节点
World = Actor 生存的世界
```

下一课最适合继续学：

**UObject → Actor → Pawn → Character 的关系。**

这会把 UE 最重要的类继承体系真正串起来。

## 官方资料

- 对照 `BP_TestActor` 的组件树，查看 Actor 如何通过根组件取得位置、旋转与缩放。[Epic 文档 · Actors](https://dev.epicgames.com/documentation/unreal-engine/actors-in-unreal-engine)
- 读完第五节后，比较三类组件，再用 *Attachment* 一节解释第二个实验中灯光的运动。[Epic 文档 · Components](https://dev.epicgames.com/documentation/en-us/unreal-engine/components-in-unreal-engine)
- 在 API 页查找 `GetRootComponent` 和 `GetActorLocation`，把编辑器里的根节点对应到 C++ 接口。[UE 5.8 C++ API · AActor](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/AActor?application_version=5.8)
- Epic 教学团队的课程章节讨论何时创建独立 Actor、何时把行为放进组件。演示使用 UE 4.23，可用来对照本课的组合设计。[官方课程 · Actors vs Components](https://dev.epicgames.com/community/learning/courses/KJ/unreal-engine-converting-blueprint-to-c/Xd9/unreal-engine-actors-vs-components)

[课程目录](../README.md) · [下一课 · 第 2 课](002-uobject-actor-pawn-character.md)
