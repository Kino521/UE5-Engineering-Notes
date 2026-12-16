# 材质加课 EX01 · 我只改了左边的颜色，为什么右边也变了？

[材质十二课](MATERIAL_SERIES.md) · UE 5.8 · 约 30 分钟 · 独立实验，无需前置课程

打开一个空白关卡，摆两个白色立方体。我们给它们装一个很简单的开关。游戏开始一秒后，左边变成红色，右边保持白色。

你可以复制一份材质，把左边那份调红。行得通。现在把要求改一下，颜色由玩家在游戏里随时选择。你准备提前做多少份材质？

## 先把“怎样画”和“这次用什么颜色”拆开

假如你在写一个函数，画两个立方体时，愿意复制两遍函数体，还是把颜色作为参数传进去？

```text
画左边 = 同一套着色计算(左边的颜色)
画右边 = 同一套着色计算(右边的颜色)
```

这给了我们一个起点。材质图描述计算方式。把颜色做成有名字的参数，实例就可以给它不同的值。现在还有一个决定要做，**两边各自保存一份颜色，还是共同读一份颜色？**

我们先故意选错一次。

## 在编辑器里留一个能改的入口

1. 在内容浏览器新建 Material，命名为 `M_Cube`，双击打开。保留 Surface 和 Opaque，把 Shading Model 设成 Unlit。这样即使空关卡没有灯，也能观察颜色变化。
2. 在图里添加 Vector Parameter，参数名填 `Tint`，默认值设为白色 (1, 1, 1, 1)。把 RGB 输出接到 Emissive Color，应用并保存。这里用自发光隔离光照影响，屏幕亮度仍可能受曝光影响。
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

红色填 (1, 0, 0, 1)。预期等一秒后两个立方体一起变红。先别删节点。请找出图里哪一根连线让右边也参与了这次修改。

```mermaid
flowchart LR
 L["Left 槽 0"] --> D["同一个 MID · Tint 变红"]
 R["Right 槽 0"] --> D
 D --> P["父材质 M_Cube · 默认白色"]
```

关键在 Right.SetMaterial。我们交给右边的是同一个对象的引用。变量名 LeftMID 方便我们识别它，变量名并不限制谁能用它。最后一次写入只改了一个对象，两个组件都能看到变化。

## 第二次运行，只改右边拿到的对象

停止模拟。保留左边创建、延时和改色的节点。把 Right.SetMaterial 那一步替换成从 Right 组件创建动态材质实例，槽仍为 0，Source Material 仍明确指定 M_Cube，返回值保存为 RightMID。把执行线重新接回 Delay。

```mermaid
flowchart LR
 L["Left 槽 0"] --> A["LeftMID · 红色"]
 R["Right 槽 0"] --> B["RightMID · 白色"]
 A --> P["同一个父材质 M_Cube"]
 B --> P
```

这次预期只有左边变红。父材质没换，参数名没换，连改色节点也没动。变化发生在两个组件引用的对象上。

再做一次更有意思的验证。在 Delay 前分别对 Left、Right 调用 Get Material(0)，先确认两边有效，再用 Equal (Object) 比较两个返回值，把结果连到 Print String。这样你在变色以前就能预测画面。

| 检查时机 | 第一次运行 | 第二次运行 |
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

以上是独立教学实验。表格为预期结果。未在编辑器运行蓝图、编译 C++ 或逐行核对引擎实现。
