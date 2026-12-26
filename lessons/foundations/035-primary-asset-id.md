# 第 35 课 · 内容浏览器里有两把武器，为什么主资产列表为空？

[目录](../README.md) · [上一课](034-data-asset-boundary.md) · [离线实验](../../demos/advanced/035-primary-asset-id.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 34 课做了两份展示配置。现在活动界面要列出所有传奇展示，但不能为了列名单把所有网格都加载进来。你试着搜了一次主资产，数量却是 0。

先选一份配置问三个问题。它怎样介绍自己？管理器去哪里找？查询时你用了哪个类型？下图模拟两份配置分别在练习目录内外的情况。

![扫描范围与查询类型分开验证](../../assets/advanced/035-primary-asset-id.svg)

## 一、先发一个能查到的名字 · 10 分钟

给每个资产写一个完整路径很直观，问题是增加一种展示就要修改名单。换个做法，让展示配置报告统一的类型和各自的名称，管理器按规则收集；界面只问某个类型有哪些成员。

| 名字 | 教学示例 | 用途 |
| --- | --- | --- |
| 玩家装备实例 | 101 | 找玩家手里的那把剑 |
| 展示配置主资产 ID | BagShowcaseLab:DA_Twin | 识别一份可管理的展示配置 |
| 对象路径 | /Game/BagLab/Shows/DA_Twin.DA_Twin | 定位这份资产的对象 |
| 预览网格路径 | 配置中 PreviewMesh 的值 | 进入展示时再按需使用 |

两把剑可以共用一份配置。主资产 ID 的数量不能推导出背包有几件东西。身份和路径可以分开管理，但如果用资产名生成 ID，改名就会影响身份。

## 二、单独建一个实验类型 · 15 分钟

保留第 34 课的普通 Data Asset，再新建 BagPrimaryLab.h。用显式类型名避开蓝图继承层级对默认类型推导的影响。下例创建的是原生类的数据资产实例。

~~~cpp
#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Engine/StaticMesh.h"
#include "BagPrimaryLab.generated.h"

UCLASS(BlueprintType)
class UBagPrimaryLab : public UPrimaryDataAsset
{
    GENERATED_BODY()
public:
    virtual FPrimaryAssetId GetPrimaryAssetId() const override
    {
        return FPrimaryAssetId(FPrimaryAssetType(TEXT("BagShowcaseLab")),
                               GetFName());
    }

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Preview")
    TSoftObjectPtr<UStaticMesh> PreviewMesh;
};
~~~

编译后创建 DA_Twin 与 DA_Hammer。前者放进 /Game/BagLab/Shows，后者放进同级 /Game/BagLab/Reserve。保存资产。若旧资产在新增或修改 ID 规则前就已存在，先核对资产注册信息，必要时重新保存。

进入 Project Settings → Game → Asset Manager，在 Primary Asset Types to Scan 新增一行。只改练习类型。

| 设置 | 本轮填写 | 理由 |
| --- | --- | --- |
| Primary Asset Type | BagShowcaseLab | 和函数返回值一致 |
| Asset Base Class | UBagPrimaryLab 对应的原生类 | 限制扫描对象 |
| Has Blueprint Classes | 关闭 | 本例管理数据实例 |
| Directories | /Game/BagLab/Shows | 先故意只覆盖一份 |
| Is Editor Only | 关闭 | 后续要用独立游戏进程复核 |

先在编辑器测试默认规则，不提前改全项目 Cook 策略。保存设置并重启编辑器，确认初始化扫描完成，避免热重载和老的注册状态干扰结果。

## 三、把查名单和加载拆成两步 · 15 分钟

在练习 Actor 的 BeginPlay 调用下面函数。先确认该项目已完成初始扫描。若项目自定义了延后注册流程，应在注册完成后再执行同一个探针。

~~~cpp
#include "Engine/AssetManager.h"

static void DumpShowcaseIdsLab()
{
    UAssetManager& Manager = UAssetManager::Get();
    TArray<FPrimaryAssetId> Ids;
    Manager.GetPrimaryAssetIdList(
        FPrimaryAssetType(TEXT("BagShowcaseLab")), Ids);
    UE_LOG(LogTemp, Display, TEXT("Shows=%d"), Ids.Num());
    for (const FPrimaryAssetId& Id : Ids)
    {
        const FSoftObjectPath Path = Manager.GetPrimaryAssetPath(Id);
        UE_LOG(LogTemp, Display, TEXT("%s -> %s"),
            *Id.ToString(), *Path.ToString());
    }
}
~~~

这个探针只要求返回 ID 和路径，不调用 LoadPrimaryAsset。蓝图可用 Get Primary Asset Id List 先看长度，再遍历输出各项。不要把数组第一个成员当作“默认展示”，除非自己做了明确排序和选择。

## 四、沿源码追一条断掉的登记路径 · 15 分钟

在 Engine/Source/Runtime/Engine 下，从 Classes/Engine/DataAsset.h 的 UPrimaryDataAsset 读起，再到 Private/AssetManager.cpp 搜下列入口。它们是观察点，具体调用先后由本地初始化流程确定。

1. 在 UBagPrimaryLab::GetPrimaryAssetId 观察实例的 GetFName。查询名单时可能直接用已保存的元数据，没打到构造或身份函数断点不能证明扫描失败。
2. 在 StartInitialLoading、ScanPathsForPrimaryAssets 或当前分支实际调用处记录类型、基类、路径和蓝图标志。哪一步把 Reserve 排除在外？
3. 查 GetPrimaryAssetIdList 的类型查找和过滤条件，再查 GetPrimaryAssetPath。若列表为空，分别记录扫描时与查询时的类型。若路径正常，下一步再讨论加载或资产是否交付。

## 五、每轮只动一个条件 · 10 分钟

打开[交互实验](../../demos/advanced/035-primary-asset-id.html)。先打开第二个目录，再改错查询类型。回到 UE，用同样顺序做实验。假设没有其他扫描路径、动态注册或插件额外注入资产。

| 轮次 | 改动 | 预期 |
| --- | --- | --- |
| A | 只扫描 Shows | 只有 DA_Twin |
| B | 增加 Reserve | 两个不同 ID |
| C | 保留两目录，查询类型改为 BagOtherLab | 当前查询无匹配 |
| D | 恢复类型 | 两项恢复 |

若两个目录里有完全同名的资产，本例的 ID 生成方式会产生冲突。检查重复 ID 日志和两份对象路径，修正命名或重新定义身份。不要把最后登记的某个对象当作规定的胜者。

**复盘**　如果列表里已有两项，怎样只列出“传说品质”又不解引用全部配置？下一课把品质写进资产注册表元数据。

## 资料与验证范围

[Epic 资产管理](https://dev.epicgames.com/documentation/unreal-engine/asset-management-in-unreal-engine) · [UPrimaryDataAsset](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UPrimaryDataAsset) · [查询主资产列表](https://dev.epicgames.com/documentation/unreal-engine/BlueprintAPI/AssetManager/GetPrimaryAssetIdList)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 只找传说装备，得把每件配置都加载一次吗？](036-asset-registry-tags.md) · [返回目录](../README.md)
