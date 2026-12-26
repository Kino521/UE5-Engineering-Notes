# 第 104 课 · 两份物品都合法，为什么组合起来就出错？

[目录](../README.md) · [上一课](103-editor-python-inventory.md) · [离线实验](../../demos/advanced/104-audit-commandlet.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

两位策划各自新建一份物品定义，MaxStack 都是 20，业务 ID 却都填了 PotionSmall。单独验证两份资产都能通过。等存档按 ID 恢复时，哪份数据应该胜出？今天把这次选择提前到构建阶段，发现冲突就把两个路径一起报出来。

![把规则失败与检查未完成分开](../../assets/advanced/104-audit-commandlet.svg)

## 一、先约定扫描边界 · 10 分钟

本课限定 /Game/BagLab/Items 只放第 102 课的 UBagItemDefinition，给它新增 UPROPERTY(EditAnywhere, Category="Bag") FName ItemId;。用 FName 作键，大小写差异不能区分两件物品。测试目录内出现错类型或加载失败都记为检查未完成，不能静默跳过。

| 项目约定的返回值 | 含义 |
|---|---|
| 0 | 扫描非空，样本可读且业务 ID 均合法 |
| 1 | 空 ID 或重复 ID |
| 2 | 未扫到候选、加载失败或目录内容不符合实验约定 |

这些数字是我们给 Main 的返回约定。引擎启动失败、自动化包装器和错误日志可能改变进程最终返回值，流水线还要读取结束标记。

## 二、把检查放进编辑器模块 · 25 分钟

在会随命令行编辑器加载的 BagAuditEditor 模块加入 AssetRegistry、Engine 和物品定义所在模块依赖。若 UBagItemDefinition 跨模块引用，给类加所属模块导出宏。不要把入口放进 EditorNoCommandlet 类型模块。

~~~cpp
// BagAuditCommandlet.h
#pragma once
#include "Commandlets/Commandlet.h"
#include "BagAuditCommandlet.generated.h"

UCLASS()
class UBagAuditCommandlet : public UCommandlet
{
    GENERATED_BODY()
public:
    virtual int32 Main(const FString& Params) override;
};
~~~

~~~cpp
// BagAuditCommandlet.cpp
#include "BagAuditCommandlet.h"
#include "BagItemDefinition.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Modules/ModuleManager.h"

int32 UBagAuditCommandlet::Main(const FString& Params)
{
    auto& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(
        TEXT("AssetRegistry")).Get();
    Registry.WaitForCompletion();
    TArray<FAssetData> Rows;
    Registry.GetAssetsByPath(FName(TEXT("/Game/BagLab/Items")), Rows, true, true);
    bool Incomplete = Rows.IsEmpty();
    bool Bad = false;
    TMap<FName, FString> First;
    for (const FAssetData& Row : Rows)
    {
        const FString Path = Row.GetSoftObjectPath().ToString();
        const auto* Item = Cast<UBagItemDefinition>(Row.GetAsset());
        if (!Item)
        {
            Incomplete = true;
            UE_LOG(LogTemp, Error, TEXT("Unreadable or wrong class %s"), *Path);
            continue;
        }
        const FName Id = Item->ItemId;
        if (Id.IsNone())
        {
            Bad = true;
            UE_LOG(LogTemp, Error, TEXT("Empty ID %s"), *Path);
        }
        else if (const FString* Other = First.Find(Id))
        {
            Bad = true;
            UE_LOG(LogTemp, Error, TEXT("%s: %s and %s"),
                *Id.ToString(), **Other, *Path);
        }
        else First.Add(Id, Path);
    }
    const int32 Code = Incomplete ? 2 : Bad ? 1 : 0;
    UE_LOG(LogTemp, Display, TEXT("BAG104_END rows=%d code=%d"), Rows.Num(), Code);
    return Code;
}
~~~

First 保留首个见到的路径，第三份重名资产也能指向同一参照。注册表顺序不保证固定，若要稳定报告，可以按完整路径先排序。这里逐个加载对象便于调试，海量项目可把 ItemId 做成可检索标签，先确认旧资产重存后的标签覆盖率。

## 三、看命令怎样进入 Main · 15 分钟

在 Runtime/Engine/Classes/Commandlets/Commandlet.h 读 UCommandlet，再从 LaunchEngineLoop.cpp 搜命令行分支与 Main 调用处。用调试启动参数检查是否加载到目标模块。下面在 PowerShell 执行。

~~~powershell
& UnrealEditor-Cmd.exe 'D:\Lab\BagGame.uproject' -run=BagAudit -unattended -nop4
$LASTEXITCODE
~~~

核对日志中的 BAG104_END、实际返回值和第 103 课预期名单。此代码没有自己验证“非空但缺一项”的情况，仍需单独比较清单。

## 四、回归实验 · 15 分钟

打开[交互实验](../../demos/advanced/104-audit-commandlet.html)，依次模拟重名、空 ID、加载失败和空目录。项目中用隔离测试资产跑同样四组，再构造两份路径不同但 ID 仅大小写不同的对象。确认报告能直接指到两份资产。若两个冲突对象来自不同的 P4 变更，单查本次提交够吗？

## 资料与验证范围

[Commandlet 基类](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UCommandlet) · [注册表](https://dev.epicgames.com/documentation/unreal-engine/asset-registry-in-unreal-engine) · [按目录查询](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/AssetRegistry/IAssetRegistry/GetAssetsByPath)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 只检查这次 P4 改动，为什么还是漏了重复 ID？](105-perforce-change-scope.md) · [返回目录](../README.md)
