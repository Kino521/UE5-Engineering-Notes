# 第 33 课 · 只显示四个格子，为什么表里的图标都来了？

[目录](../README.md) · [上一课](032-data-table-rows.md) · [离线实验](../../demos/advanced/033-table-icon-loading.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

策划给第 32 课的表加了一列 Icon。背包首屏只有四个格子，表里却有十二件装备。你把列表改成控件复用，第一次打开仍有明显停顿。

先猜：列表少建了八个控件，加载数据表时经过的资产引用也会自动少八条吗？图中假设每件装备使用独立图标，且没有其他引用，记录的是简化模型中需要解析或请求的目标数。

![十二件独立图标的请求范围](../../assets/advanced/033-table-icon-loading.svg)

## 一、在纸上分出三份清单 · 10 分钟

拿十二张纸条写下物品名。把四张放到屏幕区域，剩余八张留在抽屉里。现在分别数一数。

- **控件清单**。现在有几个格子需要显示？
- **引用清单**。加载表资产时，哪些对象被序列化的硬引用带入依赖关系？
- **请求清单**。本轮业务主动发出了几个图标请求？有没有别的系统提前加载？

控件复用主要解决创建和布局成本。把新字段写进表的那一刻，配置层也可能改变资源加载行为。如果表行保存指向纹理的硬引用，加载整张表可能带入不可见行依赖的纹理对象。纹理对象存在、所有 mip 在显存中、发生了一次磁盘读取，这三件事不能画等号。

## 二、用最小改动做两张表 · 15 分钟

保留上节的 DT_BagLab。新建两个专用练习行结构，放在新的 BagIconRows.h 中。用同一组独立纹理做两套对照。其他业务字段省去，以免混入额外引用。

~~~cpp
#pragma once
#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "Engine/Texture2D.h"
#include "BagIconRows.generated.h"

USTRUCT(BlueprintType)
struct FHardIconRowLab : public FTableRowBase
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    TObjectPtr<UTexture2D> Icon = nullptr;
};

USTRUCT(BlueprintType)
struct FSoftIconRowLab : public FTableRowBase
{
    GENERATED_BODY()
    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    TSoftObjectPtr<UTexture2D> Icon;
};
~~~

在内容浏览器分别创建 DT_HardIcons、DT_SoftIcons。建立相同的行名和图标对应关系，先用三行跑通，再扩成十二行。用编辑器资产选择器赋值并保存。启动地图不能在默认属性里同时硬引用两张表，否则你测试软表以前，硬表可能已经把图标加载了。

在独立测试地图里只放一个测试 Actor，默认属性只指向本轮的表。切换表后完整重启独立进程。准备两张都引用同一张图标的行作额外对照，验证行数与不同资产数为何可能不同。

## 三、从“有地址”走到“可显示” · 15 分钟

下面片段放在包含 BagIconRows.h 的测试模块 .cpp。它只观察，不会主动把未加载的资产读进来。参数选当前可见的行，另选一条屏幕外的行。

~~~cpp
static void InspectIconLab(const UDataTable* Table, FName Name)
{
    if (!Table) return;
    const auto* Row = Table->FindRow<FSoftIconRowLab>(
        Name, TEXT("IconProbe"), false);
    if (!Row) return;

    const auto Icon = Row->Icon;
    UE_LOG(LogTemp, Display, TEXT("Row=%s Path=%s Empty=%d Loaded=%d"),
        *Name.ToString(), *Icon.ToSoftObjectPath().ToString(),
        Icon.IsNull(), Icon.IsValid());
}
~~~

先在刚加载表时调用一次。接着仅为首屏行启动第 18 课的 BindIcon，再于完成回调后检查。路径非空但当前无有效对象，只说明现在不能直接拿它显示。此时既可能尚未请求，也可能请求失败或对象已释放。继续看请求记录和 Cook 产物。

~~~mermaid
flowchart TD
    A["加载配置表"] --> B["取可见行的软引用副本"]
    B --> C{"当前对象有效？"}
    C -->|是| D["游戏线程设置图标"]
    C -->|否| E["显示占位，发起加载"]
    E --> F{"对象有效且仍对应本次绑定？"}
    F -->|是| D
    F -->|否| G["区分过期与失败"]
~~~

别在每行初始化时为了验证路径都调用 LoadSynchronous。这样会把本应按需加载的资源一次性取回来。异步操作期间保留必要路径和绑定编号，不捕获指向数据表行的裸指针。

## 四、沿源码定位真正的请求者 · 15 分钟

在 Engine/Source/Runtime 下从三处入手。

| 入口 | 观察动作 |
| --- | --- |
| Engine/Classes/Engine/DataTable.h 的 FindRow | 观察取行前后有没有出现新的显式加载调用 |
| CoreUObject/Public/UObject/SoftObjectPtr.h 的 Get 与 LoadSynchronous | 分别追到对象解析与主动加载的分岔点。主动加载只在隔离的对照轮执行 |
| Engine/Private/StreamableManager.cpp 的 RequestAsyncLoad | 在首屏绑定时记录实际提交的路径，核实后台有没有预加载全部图标 |

对两张表分别右键打开 Reference Viewer。确认显示了硬引用和软引用，沿引用方向检查是否还有其他路径指向图标。再打开 Size Map，记录当前平台和显示口径。它帮助估计依赖范围。要证明一次打开实际耗费了多少时间和内存，还要看独立进程的轨迹。

## 五、决定值不值得换 · 10 分钟

打开[交互实验](../../demos/advanced/033-table-icon-loading.html)，把主动预取从 0 提到 8。软表仍然保存路径，可业务主动请求的目标已经达到 12。继续缩小窗口，观察预取预算与首屏数怎样共同影响请求量。

手机上分别测冷启动首次打开、关闭再开、快速滚动。记录表加载时间、首屏最后一张图出现时间、滚动空白格数量和峰值内存。若首屏只快了 1 ms，却频繁出现空白格，优先尝试常驻小占位图和有限预取。若安装包根本没交付目标资产，则回到 Pak 分包加课检查。

**复盘**　几千件物品共享一种结构，数据表很自然。假设只有少数传奇武器还要配置一整套展示网格、特效与专属说明，是否要给其余每行也加上全部字段？

## 资料与验证范围

[异步资产加载](https://dev.epicgames.com/documentation/unreal-engine/asynchronous-asset-loading-in-unreal-engine) · [Reference Viewer](https://dev.epicgames.com/documentation/unreal-engine/reference-viewer-in-unreal-engine) · [对象指针](https://dev.epicgames.com/documentation/unreal-engine/object-pointers-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 三把传奇武器需要专属展示，要给全表加字段吗？](034-data-asset-boundary.md) · [返回目录](../README.md)
