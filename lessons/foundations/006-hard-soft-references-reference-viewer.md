# 第 6 课 · Hard Reference、Soft Reference 与 Reference Viewer

UE5 基础架构 · 历史讲义 · 2026-12-10 补录

上一课区分了 Class、Object、Object Reference 和 Class Reference。今天把 Reference 往资源系统里再推进一步。[第 5 课 · Class、Object、Reference](005-blueprint-class-object-reference.md)

> **为什么一个 Blueprint 只是引用了一个角色或一个 Mesh，就可能把一串材质和贴图一起带进内存？**

打开角色选择界面时，玩家还没选英雄，游戏就开始加载一排角色。要解释这个现象，先看蓝图怎样保存它们，再看引擎加载蓝图时会沿着哪些引用继续走。

## 配套官方课程

- 跟着 UE5 编辑器做下面的两个实验时，打开这篇中文图文教程。对照第一张图，先认出居中的资产、左侧的引用者和右侧的依赖项。[Epic 图文教程 · 引用查看器](https://dev.epicgames.com/documentation/unreal-engine/reference-viewer-in-unreal-engine?lang=zh-CN)
- 想看讲师在蓝图里演示，可以从 15:33 的概念讲解开始，19:50 进入演示，23:05 看蓝图示例。Epic 将这节课标为 UE 4.25，UE5 的菜单位置可对照上面的图文教程。[Unreal Engine 官方视频 · Demystifying Soft Object References](https://www.youtube.com/watch?v=K0ENnLV19Cw&t=933s)

![图 1：由生成器到角色、材质和纹理的硬引用链](../../assets/advanced/006-hard-reference-chain.svg)

*图 1 · 资产依赖链示意：引用者 → 依赖项。加载包不等于纹理所有 Mip 都已经驻留 GPU。*

**离线互动练习：**[切换 Hard/Soft，模拟加载生成器、主动加载 Boss 和释放请求](../../demos/advanced/006-hard-soft-loading-lab.html)。

## 一、先看同一个网格体的两种引用

假设 `BP_Enemy` 有一个变量指向骨骼网格体 `SK_Enemy`，它的材质又使用了一张身体贴图。分别把这个变量设成硬引用和软引用，比较加载蓝图时会发生什么。

| 蓝图保存的值 | 加载 `BP_Enemy` 时会发生什么 |
| --- | --- |
| 硬引用（Hard Reference），默认值直接指定 `SK_Enemy` | 网格体成为蓝图的加载依赖。网格体依赖的材质、材质依赖的贴图也可能随之加载。 |
| 软引用（Soft Reference），默认值指向同一个 `SK_Enemy` | 蓝图记录对象路径。只要其他地方也没有请求或硬引用它，网格体此时可以仍未加载。 |

看图时，箭头从**引用者**指向**被引用的资产**。沿一串硬引用往右走，能解释为什么加载入口只有一个，涉及的资产却有好几个。[Epic · 资产引用，UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/referencing-assets-in-unreal-engine?application_version=5.8)

## 二、什么是 Hard Reference？

给 `BP_Monster` 加一个 `BodyMesh` 变量，类型选 **Skeletal Mesh Object Reference**，在类默认值里指定 `SK_Boss`。假设网格体使用 `M_Boss`，材质分别采样身体颜色贴图和法线贴图。保存之后，资产关系可以画成这样。

```mermaid
flowchart LR
    BP[BP_Monster] -->|BodyMesh| SK[SK_Boss]
    SK --> M[M_Boss]
    M -->|Base Color| T1[T_Boss_Body_4K]
    M -->|Normal| T2[T_Boss_Normal_4K]
```

加载 `BP_Monster` 时，顺着硬引用能走到两张贴图。注意最后一步的分叉，两张贴图都是材质的依赖。如果地图上的生成器又硬引用了这个怪物类，入口就会往上延长到 `Map → BP_Spawner → BP_Monster`。蓝图文件本身很小，整条链的加载成本却可能很高。

## 三、哪些资产适合硬引用？

角色一出现就要显示身体，如果每个实例都需要同一个身体网格体，把它设为硬引用很自然。一个总会显示的 UI 图标、一个小道具始终使用的静态网格体，也是同样的道理。角色的胶囊体和移动组件是角色自身的组成部分，这里讨论的是默认值指向的**外部资产**。

换一个入口再看。假如 `GameInstance` 硬引用 `BP_AllCharacterManager`，这个管理器又硬引用 100 个角色类，每个类都有自己的网格体、材质和贴图，那只为读取一份角色名单就可能触发整批资源加载。此时值得问的是原课里的这个问题。

> **这项资产真的需要随当前对象一起加载吗？**

## 四、什么是 Soft Reference？

还是 `BP_Monster` 和 `SK_Boss`。把变量改成 **Skeletal Mesh Soft Object Reference**，再指定同一个网格体。保存下来的信息足够在之后找到资产，例如 `/Game/ReferenceLab/SK_Boss.SK_Boss`。

```text
BP_Monster 加载 → 得到 BossMesh 的软对象路径
需要显示 Boss   → 请求加载这个路径 → 取得 SK_Boss → 交给网格体组件使用
```

软引用把决定加载时机的机会留给调用者。目标已经加载时，可以直接取得对象。目标尚未加载时，读取这条引用本身不会发起加载，需要调用者显式请求。[Epic · 资产异步加载](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/asynchronous-asset-loading-in-unreal-engine)

## 五、软引用和内存占用有什么关系？

设想 `BossMesh` 只用于角色预览。打开菜单时，界面可以先保存它的路径。玩家点开预览后，游戏发出请求，网格体及其必要依赖才需要就绪。换成软引用能省下的是**当前用不到的那段加载与驻留**。等到实际显示同一个网格体，它仍然需要内存。

同一资产也可能已被别处加载。软引用本身不会让对象保持存活，清掉软引用也不能保证立即卸载。如果预览还要持续显示，可以让仍存活的预览组件持有加载完成的网格体。[Epic · UObject 对象指针](https://dev.epicgames.com/documentation/unreal-engine/object-pointers-in-unreal-engine?lang=en-US)

![图 2：硬引用与软引用的加载时机对照](../../assets/advanced/006-hard-vs-soft-loading.svg)

*图 2 · Soft Reference 允许按需加载，不代表永不加载，也不保证资产自动被 Cook；自绘教学示意图。*

## 六、用角色选择界面理解加载时机

假设有 100 个英雄。`BP_HeroSelect` 把 `BP_Hero01` 到 `BP_Hero100` 都放进硬类引用列表。你只是打开选择界面，就可能带出 100 个类各自的资产依赖。可是玩家最后只选了 `Hero37`。

保留界面马上要显示的名字和小图标，把用于生成英雄的字段改成 **Soft Class Reference**。这样可以把选择过程拆开。

```text
打开选择界面 → 显示名字和图标
选中 Hero37  → 异步请求 Hero37 的类 → 确认类已就绪 → Spawn Hero37
```

如果缩略图控件里又直接存了完整的英雄蓝图，原来的硬依赖就还在。稍后做实验时，也要留意指向同一目标的第二条路径。

## 七、Blueprint 中的四种引用

上一课问「要一个对象，还是一种类？」这一课再问「要随我加载，还是允许我以后再加载？」把这两个问题放在一起，四种变量就各有用处了。

| Blueprint 变量类型 | 例子 | 你拿它做什么 |
| --- | --- | --- |
| Object Reference | 已指定的静态网格体资产，或运行中已有的角色实例 | 直接使用具体对象。把外部资产指定为蓝图默认值时，会建立硬依赖。 |
| Class Reference | 默认值指定的 `BP_Hero37` 类 | 把类交给 `Spawn Actor from Class`，生成一个新实例。 |
| Soft Object Reference | 可选预览用的静态网格体资产 | 记录一个具体资产的位置，需要时加载并取得对象。 |
| Soft Class Reference | 候选英雄的蓝图生成类 | 先记录类的位置，加载类成功后再生成实例。 |

运行时把已经生成的 Actor 赋给对象变量，与在蓝图的默认值里指定一个资产，发生在两个不同的时刻。看资产依赖图时，要先确认值保存在哪里。

## 八、简单看一眼 C++

本例改用静态网格体 `UStaticMesh` 做预览。以下是同一个 `UObject` 成员的两种可选写法。在编辑器里给字段指定资产默认值后，它们就对应前面的两种蓝图实验。

```cpp
// 预览对象一加载，就需要这个网格体。
UPROPERTY(EditAnywhere)
TObjectPtr<UStaticMesh> BossMesh;
```

```cpp
// 保留网格体的路径，打开预览时才请求它。
UPROPERTY(EditAnywhere)
TSoftObjectPtr<UStaticMesh> BossMesh;
```

第一种写法中，带 `UPROPERTY` 的 `TObjectPtr` 是引擎能追踪的强对象引用。第二种写法中，`BossMesh.Get()` 只尝试取得已经加载的对象。即使路径已经填写，目标尚未加载时也会返回 `nullptr`。保存可选的 Actor 类则用 `TSoftClassPtr<AActor>`。[Epic · 对象指针的用途和垃圾回收行为](https://dev.epicgames.com/documentation/unreal-engine/object-pointers-in-unreal-engine?lang=en-US)

## 九、同步加载与异步加载

假如你在点击「预览」的那一帧调用同步加载，调用方会等到加载结束才继续执行。如果在游戏线程上等待大资源，玩家可能看到画面卡一下。可以把同一件事拆成两条时间线。

```text
同步    点击预览 → 等待网格体加载 → 显示网格体
异步    点击预览 → 发出请求 → 界面继续响应
                         └→ 完成回调 → 检查结果 → 显示网格体
```

在蓝图里，把静态网格体的软引用接到 `Async Load Asset` 的 Asset 输入。等 Completed 执行后，再把有效的 Object 输出交给预览组件的 `Set Static Mesh`。[Epic · Async Load Asset 蓝图节点](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/Utilities/AsyncLoadAsset)

C++ 可以把软对象路径交给 `FStreamableManager::RequestAsyncLoad`。回调到达后，先确认目标仍有效、玩家仍选中这个英雄，再更新预览。资产缺失时保留占位图，就不会把空对象当作加载成功。[Epic · 异步加载流程](https://dev.epicgames.com/documentation/zh-cn/unreal-engine/asynchronous-asset-loading-in-unreal-engine) · [FStreamableManager API · UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/FStreamableManager?application_version=5.8)

## 十、用 Reference Viewer 看谁引用了谁

假设运行时看到一张出乎意料的身体贴图 `T_ExampleBody`。你想知道「到底谁引用了这张 Texture？」在内容浏览器里找到这张贴图，右键选择 **引用查看器（Reference Viewer）**。选中的资产在中间，左侧列出谁引用它，右侧列出它引用了谁。[Epic · 引用查看器](https://dev.epicgames.com/documentation/unreal-engine/reference-viewer-in-unreal-engine?lang=zh-CN)

把某个网格体设成中心，最简单的一层可以这样读。

```text
左侧 · 谁引用我           中心 · 当前资产          右侧 · 我引用谁
BP_Enemy          →       [SK_Enemy]       →       M_Enemy
```

双击一个节点，可以把它移到中心继续追。引用查看器展示的是已经保存的资产依赖关系。要回答「这次游戏里，哪个包在什么时候加载」，还需要看那次运行的加载记录。单凭图里出现一张贴图，也读不出当前驻留了哪些纹理细节层级（mip）。

## 十一、Referencer 和 Dependency 分别指谁？

看同一条边 `BP_Boss → SK_Boss`。以 `BP_Boss` 为中心，右边的 `SK_Boss` 是它的 **Dependency（依赖项）**。以 `SK_Boss` 为中心，左边的 `BP_Boss` 是它的 **Referencer（引用者）**。

如果中心是 `T_ExampleBody`，问题是「谁可能把它带进来？」，就沿左侧逐层追。先找到使用它的材质，再看谁使用这个材质。反过来，从角色蓝图出发问「加载这个类还可能带上什么？」，就沿右侧走。

## 十二、这跟查内存问题有什么关系？

回到 `T_ExampleBody`。降低贴图分辨率可以减少这张贴图的内存开销。动手前可以先问，**这个关卡现在用得上它吗？** 假设关卡里还没有生成怪物，引用查看器里却能沿左侧追到一条链。下面每个箭头仍从引用者指向依赖项。

```text
Map → BP_MonsterSpawner → BP_Monster → SK_Boss → M_Boss → T_ExampleBody
```

检查生成器的类默认值。如果它直接填写了 `BP_Monster` 的硬类引用，那么加载生成器时就可能把怪物类及其身体资产带进来。即使还没执行 Spawn，这条依赖也已经存在。

用独立启动的游戏复现进入关卡的过程，在 Unreal Insights 的 Asset Loading 记录中核对这些包的加载时刻。如果怪物只在特定事件后才出现，可以将生成器的字段改为软类引用，在事件前请求加载，再用相同入口重新录一次。比较前后两次贴图包何时出现，就能检验这次调整有没有起作用。[Epic · Unreal Insights 中的资产加载分析](https://dev.epicgames.com/documentation/unreal-engine/unreal-insights-in-unreal-engine?lang=en-US)

## 十三、实验一 · 亲手制造一条 Hard Reference

两个实验合计约 40～60 分钟。准备一个项目里的静态网格体，下面叫它 `SM_ReferenceCube`。选一个平常没有到处复用的网格体，图会更容易读。两个蓝图都只需要默认根组件。

1. 新建继承自 `Actor` 的蓝图，命名为 `BP_AssetTest`。
2. 新建变量 `TestMesh`，类型选 **Static Mesh → Object Reference**，编译一次，让变量出现在类默认值里。
3. 在 **Class Defaults（类默认值）** 中把 `TestMesh` 设为 `SM_ReferenceCube`，再编译并保存。这个实验不需要把蓝图拖进关卡。
4. 在内容浏览器右键 `BP_AssetTest`，打开 **Reference Viewer** 并显示硬引用。从中间向右找，应看到 `SM_ReferenceCube`。
5. 双击 `SM_ReferenceCube` 把它放在中心，再往左找 `BP_AssetTest`。把刚才的同一条边读两遍：蓝图依赖网格体，网格体被蓝图引用。

如果没看到连线，先检查设置的是蓝图的**类默认值**，以及改动是否已保存。只给关卡中的某个实例赋值，会把引用保存在别处。

## 十四、实验二 · 把同一条边换成 Soft Reference

1. 在内容浏览器**复制** `BP_AssetTest`，命名为 `BP_SoftAssetTest`。保留原蓝图做对照。
2. 在副本中把 `TestMesh` 的类型改成 **Static Mesh → Soft Object Reference**。编译后重新检查类默认值，仍然选择同一个 `SM_ReferenceCube`，再编译并保存。确保副本的其他字段或组件没有同时硬引用它。
3. 右键 `SM_ReferenceCube` 打开引用查看器，把它作为中心。打开引用类型筛选，分别只显示 Hard 和只显示 Soft，观察**左侧的这两个测试蓝图**。已打开的图可刷新后再观察。

| 引用类型筛选 | 预期看到哪条直接连线 |
| --- | --- |
| 只显示硬引用 | `BP_AssetTest → SM_ReferenceCube` |
| 只显示软引用 | `BP_SoftAssetTest → SM_ReferenceCube` |
| 同时显示两类 | 两个蓝图都能在网格体的引用者一侧找到。 |

只显示软引用时还能看到副本，正是预期结果。你保存了一个可定位的资产路径，因此两者仍有依赖关系。编辑器里选取或预览网格体时，它可能已经在内存里。这组实验检验的是**连线的类型**，加载时机可以用上一节的独立运行记录检验。[Epic · 引用类型筛选与快捷键](https://dev.epicgames.com/documentation/en-us/unreal-engine/reference-viewer-in-unreal-engine)

## 十五、今天的调试思维

面对「这个资源为什么被加载？」这个问题，原课里的六步仍然适用。

1. 确认具体是哪项资产，记下它的对象路径。
2. 以它为中心，在左侧找直接引用者。
3. 继续向左，找出上游的蓝图、管理器或地图。
4. 检查每条边是硬引用还是软引用。遇到软引用，就再找是谁在运行时发起了加载请求。
5. 对照一次可复现的运行，确认哪个上游先被加载。
6. 回到玩法上判断：这个上游在那个时刻真的需要目标吗？

例如从 4K 贴图一路追到 `GameInstance`，值得回头看它保存的角色字段。这个对象的生命周期很长，一次无意的硬引用就可能把角色、网格体和材质都拉进来。

## 十六、如何给一个字段选引用类型？

> **这个对象出现时，这项资源是不是马上就要用？**

角色一出现就必须有身体网格体，又没有替代显示方式，硬引用通常很自然。100 套未选中的角色皮肤里，当前可能只需要其中一套，更适合用软引用，在预览或装备之前请求加载。

选软引用也就承担了相应工作：什么时候发请求，等待时显示什么，失败了怎么办，加载成功后由谁持有。选引用类型时，把这几件事和实际玩法放在一起考虑。

## 十七、把前六课串起来

```text
继承关系        UObject → Actor → Pawn → Character
组成关系        Character 持有胶囊体、网格体组件和移动组件
生成流程        GameMode → DefaultPawnClass → 生成 Pawn / Character 实例
资产关系        角色蓝图 → 网格体资产 → 材质 → 贴图
加载时机        硬引用让目标随引用者加载，软引用允许稍后请求目标
```

从第 4 课的 `DefaultPawnClass` 一路走到这里：GameMode 选定角色类，游戏生成一个角色实例，网格体组件使用网格体资产，网格体再引用材质与贴图。区分每一步是「生成实例」「持有组件」还是「引用资产」，就能说清楚哪一步可能触发资源加载。

## 今日复盘

合上讲义，用刚做的两个蓝图回答这七个问题。

1. Hard Reference 和 Soft Reference 最核心的区别是什么？
2. Soft Reference 是否意味着资源永远不会进入内存？
3. 为什么一个很小的 Blueprint 有可能间接拉进大量资源？
4. `TSoftObjectPtr` 保存的核心信息是什么？
5. 为什么大型资源运行时更适合考虑异步加载？
6. Reference Viewer 中，你看到一个 Texture 后应该优先向哪个方向找可能触发加载的上游引用？
7. `Referencer` 和 `Dependency` 分别表示什么？

**下一课**进入 UE 渲染基础。一个 Cube 为什么会出现在屏幕上？我们会沿着 Static Mesh、Material、Texture、Shader，一直讲到 RHI、GPU 和屏幕上的像素。

[返回课程目录](../README.md)


---

## UE_DAY 配套实验补充（2026-12-17）

保留原第 6 课的 Reference Viewer、Hard/Soft、同步与异步加载、资产依赖和蓝图对照练习；新增两张中文 SVG 与单文件离线互动演示。参考 [Epic Referencing Assets](https://dev.epicgames.com/documentation/en-us/unreal-engine/referencing-assets-in-unreal-engine?application_version=5.8)、[Reference Viewer](https://dev.epicgames.com/documentation/en-us/unreal-engine/reference-viewer-in-unreal-engine?application_version=5.8) 和 [Demystifying Soft Object References | Inside Unreal（Unreal Engine 官方视频）](https://www.youtube.com/watch?v=K0ENnLV19Cw)。模拟器的“加载状态”只是教学假设；实际资产可能被其他来源引用或加载，Soft Reference 并不单独保证资产被 Cook，GPU Mip 驻留也需单独测量。编辑器与 Android 真机行为本次未重新实测；学习掌握状态仍未确认。

[上一课](005-blueprint-class-object-reference.md) · [进阶目录](../README.md) · [独立进度](../../PROGRESS.md)

[下一课 · 第 7 课](007-static-mesh-to-screen.md)
