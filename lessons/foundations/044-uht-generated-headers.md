# 第 44 课 · 找不到 generated.h，是谁忘了提交文件？

[目录](../README.md) · [上一课](043-target-rules.md) · [离线实验](../../demos/advanced/044-uht-generated-headers.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

同事提交了一份装备结构。你同步后第一次编译就报 BagRewardLab.generated.h 找不到。去版本库里搜索，果然没有这个文件。同事却说他的机器上有。

先别让他传文件。你现在需要分清三件事：谁负责产生它，当前目标有没有要求生成它，编译器是否在正确的位置查找它。

![新建反射头的三个观察点](../../assets/advanced/044-uht-generated-headers.svg)

## 一、先设计一份不需要反射的结构 · 10 分钟

假设装备奖励只有一个数量。普通 C++ 的 struct 配一个 int32 足够让代码读取它。但现在策划要求在蓝图里拆开结构，编辑器还要能列出字段名称和类型。单靠运行时的一串字节，你不能可靠地猜出哪个字段叫 Count，哪一个允许在蓝图里读取。

UE 在构建时收集标注过的声明，生成配套的 C++ 代码。在运行时，反射系统可以按类型和属性查找相关信息。代价是有两套检查要满足，普通 C++ 语法可行不代表 UHT 支持把它暴露成蓝图属性。

## 二、跟着一个头文件走 · 15 分钟

在现有练习游戏模块 BagGame 的 Public 目录建立 BagRewardLab.h。确认模块依赖包含 Core 和 CoreUObject。若对外接口依赖反射类型，回看第 42 课的公共依赖。第 41 课只做数值计算的 BagRules 不需要承担这项职责。

~~~cpp
#pragma once

#include "CoreMinimal.h"
#include "BagRewardLab.generated.h"

USTRUCT(BlueprintType)
struct BAGGAME_API FBagRewardLab
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Reward")
    int32 Count = 1;

    int32 DebugCount = 2;
};
~~~

BAGGAME_API 需要与实际模块名一致。生成头对应的是文件基本名 BagRewardLab，不取结构的 F 前缀。让它排在本文件其他 include 后面。声明结构和属性的普通源文件由你维护，Intermediate 下的生成文件由构建工具维护。

在独立 .cpp 里包含这个头与 UObject/UnrealType.h，调用下面的函数。它不依赖打开编辑器面板。

~~~cpp
static void InspectRewardLab()
{
    const FBagRewardLab Reward;
    UScriptStruct* Type = FBagRewardLab::StaticStruct();
    const FProperty* Visible =
        Type->FindPropertyByName(FName(TEXT("Count")));
    const FProperty* Hidden =
        Type->FindPropertyByName(FName(TEXT("DebugCount")));

    UE_LOG(LogTemp, Display, TEXT("Values=%d,%d Reflected=%d,%d"),
        Reward.Count, Reward.DebugCount, Visible != nullptr, Hidden != nullptr);
}
~~~

预测输出 Values=1,2 Reflected=1,0。DebugCount 作为 C++ 字段完全存在，当前结构的反射属性列表中却没有它。再给它加上相同的 UPROPERTY 标注，关闭编辑器做一次完整构建。观察第二个反射标记是否变成 1。

## 三、读懂生成阶段的输入和输出 · 15 分钟

~~~mermaid
flowchart TD
    A["UBT 选择目标和模块"] --> B["收集反射头并准备清单"]
    B --> C["UHT 解析声明"]
    C --> D["生成头与注册代码"]
    D --> E["C++ 编译源文件和生成代码"]
    E --> F["链接并在运行时查找属性"]
~~~

这里描述一次需要更新反射代码的构建。增量构建可能复用已有产物，不要求每次日志都出现一轮完整解析。

在工程根目录用 PowerShell 搜当前目标的中间文件。只读取，别在里面修源代码。

~~~powershell
Get-ChildItem .\Intermediate -Recurse -File -Filter *.uhtmanifest |
    Select-Object FullName, LastWriteTime
Get-ChildItem .\Intermediate -Recurse -File -Filter "BagRewardLab*.h" |
    Select-Object FullName, LastWriteTime
~~~

先从构建日志确定对应目标和清单，避免把 Editor 生成物当成 Game 的证据。查看清单是否覆盖 BagGame 和练习头。生成的 cpp 可能按模块合并，搜 FBagRewardLab 或 Z_Construct_UScriptStruct_FBagRewardLab 比猜某个固定文件名稳妥。

在 Engine/Source/Programs/UnrealBuildTool 下查 UHTManifest、UnrealHeaderTool 和构建日志中实际的解析提示。再到 Engine/Source/Programs/Shared/EpicGames.UHT 下查 UhtScriptStruct、UhtProperty 及代码生成器。不同引擎分支可能移动实现，按同名类型或日志文本继续跟。回到 Runtime/CoreUObject 追 UStruct 的 FindPropertyByName，验证构建结果如何被消费。

## 四、做两次可恢复的错误实验 · 15 分钟

在独立练习分支，一轮只改一处。保留最早的报错和其上方正在执行的工具名称。

| 改动 | 查什么 | 如何恢复 |
| --- | --- | --- |
| 将 include 写成 BagReward.generated.h | UHT 的文件名诊断或编译器找不到文件 | 恢复与 BagRewardLab.h 一致的名称 |
| 在生成头之后新增普通 include | 当前分支对生成头顺序的诊断 | 将普通 include 移到生成头之前 |

如果第一条有效错误是另一个头里无法识别反射类型，先处理那个声明。后面的缺文件可能只是生成中断的结果。若实际构建成功而只有 IDE 红线，再核对索引和目标，别为了消红手写空生成头。

## 五、交叉验证 · 10 分钟

打开[交互实验](../../demos/advanced/044-uht-generated-headers.html)，依次改变头文件是否进入清单、声明是否能解析、生成物是否对编译器可见。网页模拟一次需要生成的新构建，前置失败会阻止后续判断。它不模拟 IDE 缓存或真实错误消息。

**验收题**　两份结构都能通过 C++ 成员访问，其中一份出现在蓝图里，另一份没有。先用 StaticStruct 与属性查询区分反射登记，再查 BlueprintType 和属性可见标记。下一课处理另一类本机成功、构建机失败的问题，漏写的 include 为什么会被隔壁 .cpp 遮住？

## 资料与验证范围

[Unreal Header Tool](https://dev.epicgames.com/documentation/unreal-engine/unreal-header-tool-for-unreal-engine) · [结构体](https://dev.epicgames.com/documentation/unreal-engine/structs-in-unreal-engine) · [属性](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-uproperties)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 没改过的 .cpp 为什么今天突然编不过？](045-unity-pch-iwyu.md) · [返回目录](../README.md)
