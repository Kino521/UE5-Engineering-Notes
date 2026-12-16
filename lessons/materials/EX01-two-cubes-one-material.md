# 材质加课 EX01 · 我只改了左边的颜色，为什么右边也变了？

[材质十二课](MATERIAL_SERIES.md) · UE 5.8 · 看图入门约 5 分钟 · 立方体实验约 30 分钟 · 无需前置课程

## 哪辆车会变绿

两辆车用同一套车漆。出厂默认是白色，左车单独选了红色，右车没选。现在把出厂默认色改成绿色，哪辆车会变？

用手挡住**图 1 下排**，先猜一猜。然后移开手，顺着左右两列分别往下看。

![图 1 · 修改母材质后，左边的 MI_A 一直是红色，右边的 MI_B 从白色变为绿色](images/ex01-car-colors.webp)

*图 1　同一列是同一辆车，上下两排分别是改色前和改色后。*　AI 绘制的教学示意图 · [放大看图](images/ex01-car-colors.webp)

右车从白变绿，因为它一直跟着默认值走，叫作**继承**。左车一直是红色，因为它给自己选了颜色，叫作**覆盖**。图中提供默认值的是**母材质**，两辆车各自用的那份设置叫**材质实例**。

没有汽车模型也能试。图 2 到图 4 带你用编辑器自带的预览球重现图 1 的变色过程。已经会改实例颜色了？可以跳到[两个立方体的实验](#两个立方体的实验)。

### 颜色从哪里接进去

在内容浏览器新建一个材质 `M_Test`，双击打开，保留默认的 `Default Lit` 光照模型。在图的空白处右键搜索 `Vector Parameter`，添加一个颜色参数。选中它，在细节面板把 `Parameter Name` 填成 `MyColor`，`Default Value` 选白色。

**看图 2 左上角的蓝色色块。** 从这个节点右侧最上面的白色圆点拖一根线，接到右边大节点的 `Base Color`（基础颜色）。点击 **Apply**，再保存。预览球应该呈白色。

![图 2 · 材质图左上角的蓝色参数连接到右侧的 Base Color 输入口](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/518aff68-6e37-4040-b416-ade1fe8d3b8f/parameterized-material-example.png)

*图 2　沿最上面那根线看，左边提供颜色，右边决定颜色用在哪里。*　[Epic UE 5.8 原文](https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.8#parameterizedmaterialexample) · [放大看图](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/518aff68-6e37-4040-b416-ade1fe8d3b8f/parameterized-material-example.png)

图 2 里有两个 `Base Color`。左边是作者给参数取的名字，我们叫它 `MyColor`。右边是引擎的输入口，照图接到 `Base Color`。下面两根线先跳过。

### 怎样给两辆车各留一份设置

回到内容浏览器，右键单击 `M_Test`，选**图 3 菜单顶部高亮的 Create Material Instance**（创建材质实例），命名为 `MI_A`。再回到 `M_Test` 重复一次，命名为 `MI_B`。

![图 3 · 在内容浏览器中右键单击母材质，菜单顶部高亮 Create Material Instance](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/428194c4-0a6a-453e-95a0-b83ae031d8b0/create-material-instance-ue5.png)

*图 3　两次都右键单击同一个母材质。*　[Epic UE 5.8 原文](https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.8#creatingamaterialinstance) · [放大看图](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/428194c4-0a6a-453e-95a0-b83ae031d8b0/create-material-instance-ue5.png)

现在分别双击这两个实例，预览球应该都是白色。图 3 中的母材质用了蓝色，我们在上一步选了白色。

### 改颜色要勾哪里

双击 `MI_A`，看右侧的 **Details**（细节）面板。**看图 4 最下面带橙色色块的那一行。** 图中写着 `Base Color`，你的界面里要找的是 `MyColor`。上方黄色数字 1、2、3 标的是 `Roughness`（粗糙度），这次不用动。

![图 4 · Details 面板下方 Base Color 行左侧是勾选框，右侧是橙色色块，上方带黄色数字的是 Roughness 行](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/9bca6136-8f54-4f62-aefb-0ea064925717/override-parameters.png)

*图 4　左侧的勾决定用谁的颜色，右侧的色块用来选颜色。*　[Epic UE 5.8 原文](https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.8#adjustingmaterialparameters) · [放大看图](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/9bca6136-8f54-4f62-aefb-0ea064925717/override-parameters.png)

1. 在 `MI_A` 里勾选 `MyColor` 左边的方框，点右侧色块，选红色并保存。打开 `MI_B`，让这一项保持未勾选。现在对照[图 1](#哪辆车会变绿)上排，应该是一红一白。
2. 回到 `M_Test`，把[图 2](#颜色从哪里接进去)左边参数的默认色改成绿色，应用并保存。再看两个实例，应该和图 1 下排一样，A 仍然红，B 变成绿。
3. 试着在 `MI_A` 里取消[图 4](#改颜色要勾哪里)那一勾。如果预览球从红变绿，就说明它又开始用母材质当前的颜色了。

### 同一个母材质还能做出什么

沿着**图 5 的三根黄箭头**往下看。左边的球是蓝色，中间的球能映出地面，右边的球像金属。除了颜色，母材质还可以让每个实例分别调节粗糙度和金属感。刚才我们只开放了颜色，所以暂时只会看到颜色变化。

![图 5 · 三条黄色箭头把三个材质实例缩略图分别指向蓝色、镜面和金色的球](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/c27779ba-479d-4a43-b352-6c3b587713ab/three-instances-ue5-sm.png)

*图 5　同一个母材质可以做出三种外观。*　[Epic UE 5.8 原文](https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.8#materialinstancing) · [放大看图](https://d1iv7db44yhgxn.cloudfront.net/documentation/images/c27779ba-479d-4a43-b352-6c3b587713ab/three-instances-ue5-sm.png)

## 两个立方体的实验

刚才改的是**母材质的默认色**。现在换个玩法，母材质始终保持白色，游戏运行时只给左边发一次改色指令。右边也可能跟着变吗？

我们的目标很简单。游戏开始一秒后，左边的立方体变成红色，右边保持白色。

你可以复制一份材质，把左边那份调红。行得通。现在把要求改一下，颜色由玩家在游戏里随时选择。你准备提前做多少份材质？

## 先把“怎样画”和“这次用什么颜色”拆开

假如你在写一个函数，画两个立方体时，愿意复制两遍函数体，还是把颜色作为参数传进去？

```text
画左边 = 同一套着色计算(左边的颜色)
画右边 = 同一套着色计算(右边的颜色)
```

这给了我们一个起点。材质图描述计算方式。把颜色做成有名字的参数，实例就可以给它不同的值。现在还有一个决定要做，**两边各自保存一份颜色，还是共同读一份颜色？**

我们先故意选错一次。为了在游戏运行时改颜色，我们会创建一种能随时改参数的材质实例，叫**动态材质实例**，简称 `MID`。

## 在编辑器里留一个能改的入口

先打开一个空白关卡。这次新建一份材质，和车漆实验分开。对照[图 2](#颜色从哪里接进去)，左边的颜色参数这次叫 `Tint`。右边改接 `Emissive Color`（自发光），这样在没有灯的场景里也能观察颜色。选了 [Unlit（无光照）](https://dev.epicgames.com/documentation/unreal-engine/shading-models-in-unreal-engine?application_version=5.8#unlit) 后，看到 `Base Color` 变灰是正常的。

1. 在内容浏览器新建 Material，命名为 `M_Cube`，双击打开。保留 Surface 和 Opaque，把 Shading Model 设成 Unlit。
2. 在图里添加 Vector Parameter，参数名填 `Tint`，默认值设为白色 (1, 1, 1, 1)。把 RGB 输出接到 Emissive Color，应用并保存。屏幕亮度仍可能受曝光影响。
3. 新建 Actor 蓝图 `BP_TwoCubes`。在默认根组件下添加两个 Static Mesh 组件，命名 Left 和 Right，网格都选引擎基础 Cube。把它们沿 Y 轴分别移到 −100 和 100，两个组件的 Materials → Element 0 都指定 M_Cube。
4. 把蓝图放进关卡。让视口能同时看到两个立方体，使用 Simulate 观察，或在 Play 时把相机对准它们。若画面左右相反，以组件名为准。

为什么不用普通的 Constant3Vector？因为我们想让运行时能按名字找到这个值。把颜色直接写成常量，后面发出的 Tint 更新就找不到对应的参数了。

## 第一次运行，刻意让两边一起变红

打开 Event Graph。从 Left 组件引用的引脚拖出 **Create Dynamic Material Instance**，选带组件 Target 与 Element Index 的版本。将 Element Index 设为 0，Source Material 明确指定 M_Cube。把返回值提升为变量 LeftMID。

接着从 Right 组件拖出 **Set Material**，Element Index 填 0，Material 接刚才的 LeftMID。最后从 LeftMID 引用拖出 **Set Vector Parameter Value**，确认 Target 是动态材质实例。完整执行顺序如下。

```text
Event BeginPlay
  → Left 创建动态材质实例，槽 0，父材质 M_Cube
  → 保存返回值到 LeftMID
  → Right.SetMaterial(0, LeftMID)
  → Delay 1.0 秒
  → LeftMID.SetVectorParameterValue(Tint, 红色)
```

红色填 (1, 0, 0, 1)。预期等一秒后两个立方体一起变红。先别删节点。**看图 6，从 Right 槽 0 出发，沿箭头走一步。** 它和 Left 指向的是同一个 MID 吗？

```mermaid
flowchart LR
 L["Left 槽 0"] --> D["同一个 MID · Tint 变红"]
 R["Right 槽 0"] --> D
 D --> P["父材质 M_Cube · 默认白色"]
 style D fill:#ffe3e2,stroke:#bd3036,color:#771b22
```

*图 6　两根箭头都指向同一个动态实例。改一次颜色，两个立方体都变红。*　对象引用示意图

图 6 中从 Right 指向同一个 MID 的那根箭头，对应蓝图里的 `Right.SetMaterial(0, LeftMID)`。我们交给右边的是同一个对象的引用。你给它取名 `LeftMID`，右边照样能用。最后一次写入只改了一个对象，两个组件都能看到变化。

## 第二次运行，只改右边拿到的对象

停止模拟。保留左边创建、延时和改色的节点。把 Right.SetMaterial 那一步替换成从 Right 组件创建动态材质实例，槽仍为 0，Source Material 仍明确指定 M_Cube，返回值保存为 RightMID。把执行线重新接回 Delay。

**对照图 6 和图 7，只看 Right 右侧的第一根箭头。** 这次它指向谁？如果你只给 `LeftMID` 写入红色，右边会收到吗？

```mermaid
flowchart LR
 L["Left 槽 0"] --> A["LeftMID · 红色"]
 R["Right 槽 0"] --> B["RightMID · 白色"]
 A --> P["同一个父材质 M_Cube"]
 B --> P
 style A fill:#ffe3e2,stroke:#bd3036,color:#771b22
 style B fill:#fff,stroke:#808999,color:#27364a
```

*图 7　左右各自持有一份动态实例，两份实例仍然使用同一个母材质。*　对象引用示意图

图 7 中的 `RightMID` 没收到改色指令，所以右边保持白色。父材质没换，参数名没换，连改色节点也没动。变的是右边用的实例。

回头看[图 1](#哪辆车会变绿)，你改了母材质，所以要问“谁还在跟着默认色走？”到了图 6 和图 7，你改了 `LeftMID`，要问的就变成了“谁正在用这份实例？”

再做一次更有意思的验证。在 Delay 前分别对 Left、Right 调用 Get Material(0)，先确认两边有效，再用 Equal (Object) 比较两个返回值，把结果连到 Print String。这样你在变色以前就能预测画面。

| 检查时机 | 第一次运行（图 6） | 第二次运行（图 7） |
| --- | --- | --- |
| 延时前比较槽位对象 | 同一对象 | 不同对象 |
| 延时前画面 | 两边白 | 两边白 |
| 写入 LeftMID 后 | 两边红 | 左红右白 |

如果你只需要让右边一直保持白色，第二次运行还可以更省。删掉右边的动态实例创建步骤，让它保留原来的 M_Cube。只有需要独立变化的那一侧才需要可写的实例。

## 到这里再认三个名字

| 名字 | 什么时候用 |
| --- | --- |
| Material，常用前缀 M | 编写可复用的计算图，决定哪些属性对外开放 |
| Material Instance Constant，常用前缀 MI | 编辑器里保存一组稳定的参数覆盖，例如一款固定的蓝色外观 |
| Material Instance Dynamic，简称 MID | 运行期间改变参数，例如让同一个物件的颜色随时间变化 |

你可以用预设的 MI 作为动态实例的父级。今天改的是普通向量参数。Static Switch 之类的静态参数参与编译，不能照搬这里的运行时改色办法。

## 如果实际结果和预测不同

- **两个都不变**。在 Delay 后加断点，确认执行到了改色节点，检查 LeftMID 有效、参数名一致，且 Tint 真的连接到材质输出。
- **第二轮仍然一起变**。在改色前比较两个组件实际槽位的对象。若相同，沿 Set Material 的调用找最后一次赋值。若不同，检查是否还有另一条执行线也在写右边。
- **改色后又跳回白色**。比较改色前后 Get Material(0) 的返回对象。若组件已经换了材质，你保存的引用即使有效，也可能已不在屏幕上使用。

<details>
<summary>C++ 读者可以用这几行检查对象身份</summary>

在持有两个 UStaticMeshComponent 指针的 Actor 成员函数里，于两侧设置完毕后调用。片段假设成员名为 Left 和 Right，需要对应组件头文件和 Materials/MaterialInterface.h。

```cpp
if (!IsValid(Left) || !IsValid(Right)) return;
UMaterialInterface* A = Left->GetMaterial(0);
UMaterialInterface* B = Right->GetMaterial(0);
if (!IsValid(A) || !IsValid(B)) return;
UE_LOG(LogTemp, Display, TEXT("Left=%s Right=%s Same=%d"),
    *GetNameSafe(A), *GetNameSafe(B), int32(A == B));
```

在本地引擎搜 UPrimitiveComponent::CreateDynamicMaterialInstance，关注获取源材质和向槽位赋值的位置。再看 UMaterialInstanceDynamic::SetVectorParameterValue 接收的是哪个实例。最后回到调用者，检查第二个组件从哪里得到了这份引用。

</details>

**最后一题**　有 100 盏灯，左右半区各 50 盏。每区内部同步变色，两个区独立控制。只用本课的方法，你需要几个 MID？

<details>
<summary>展开答案</summary>

假定使用同一父材质，每区只有一个独立颜色值，两个 MID 就够了。每区的 50 个组件共同引用一个。决定实例数量的是有几组需要独立改变的状态。若其中一盏灯还要独自闪烁，可以再把它拆出来。

</details>

## Epic 图文与验证范围

- [Instanced Materials · UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/instanced-materials-in-unreal-engine?application_version=5.8)
- [Creating and Using Material Instances · UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/creating-and-using-material-instances-in-unreal-engine?application_version=5.8)
- [SetVectorParameterValue · UE 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UMaterialInstanceDynamic/SetVectorParameterValue?application_version=5.8)

图 1 是教学示意图。图 2–5 直接引用 Epic UE 5.8 官方文档的图片，若图片未加载，可点击图注里的原文或放大链接。图 6、图 7 画的是对象引用关系。实验结果为预期，未在编辑器运行蓝图、编译 C++ 或逐行核对引擎实现。
