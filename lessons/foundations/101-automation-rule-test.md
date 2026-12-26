# 第 101 课 · 一瓶药能不能堆到 99，为什么要等打包后才发现？

[目录](../README.md) · [上一课](100-mobile-performance-review.md) · [离线实验](../../demos/advanced/101-automation-rule-test.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 100 课做一次真机性能回归要准备设备、安装包和测试脚本。可这周的故障只是把小于等于写成了小于，恰好 99 瓶时合并失败。这个判断既不需要手机，也不需要地图。先让它在编辑器里独立失败一次。

![用刚好装满的请求检查边界](../../assets/advanced/101-automation-rule-test.svg)

## 一、把需求缩成能推翻的约定 · 10 分钟

沿用第 57 课的药水上限。先把规则写成一句完整的话，合法堆叠上限为 1 到 99，当前数量允许为 0，只允许增加正数，而且必须能整批放入。失败不得改变原数量。

| 当前 | 增量 | 上限 | 预期 | 这行防什么 |
|---:|---:|---:|---|---|
| 98 | 1 | 99 | 接受 | 上界被排除 |
| 98 | 2 | 99 | 拒绝 | 容量不足 |
| 0 | 1 | 1 | 接受 | 最小合法上限 |
| 7 | 0 | 99 | 拒绝 | 空请求 |
| 1 | 2147483647 | 99 | 拒绝 | 先相加导致溢出 |

## 二、让业务和测试调用同一份实现 · 20 分钟

在 BagRules 模块可被调用方访问的 BagStackRules.h 中放纯函数。头文件使用 inline，包含 CoreMinimal.h。这里返回准入结果，不改库存。正式调用方在通过之后再执行数量更新。

~~~cpp
#pragma once
#include "CoreMinimal.h"

namespace BagStack
{
    inline bool ValidLimit(int32 Limit)
    {
        return Limit >= 1 && Limit <= 99;
    }

    inline bool CanAdd(int32 Have, int32 Add, int32 Limit)
    {
        return ValidLimit(Limit) && Have >= 0 && Have <= Limit
            && Add > 0 && Add <= Limit - Have;
    }
}
~~~

为什么不直接判断 Have + Add？非法请求也会进入判断式。先验证当前值和上限，依靠短路求值让剩余容量落在安全范围，再比较增量。测试代码若复制一份实现作为预期值，两份代码可能一起犯错，因此预期值由上表独立给出。

## 三、跟一遍测试注册与执行 · 20 分钟

在同模块 Private/Tests 下建立 BagStackTest.cpp，确保该模块已由 Editor 目标加载。每次修改后重新编译目标，必要时重启编辑器确认新测试被发现。

~~~cpp
#include "BagStackRules.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FBagStackBoundary,
    "BagLab.Rules.StackBoundary",
    EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FBagStackBoundary::RunTest(const FString& Parameters)
{
    TestTrue(TEXT("Exact fit"), BagStack::CanAdd(98, 1, 99));
    TestFalse(TEXT("Over limit"), BagStack::CanAdd(98, 2, 99));
    TestTrue(TEXT("Smallest stack"), BagStack::CanAdd(0, 1, 1));
    TestFalse(TEXT("Zero request"), BagStack::CanAdd(7, 0, 99));
    TestFalse(TEXT("Huge request"), BagStack::CanAdd(1, MAX_int32, 99));
    return !HasAnyErrors();
}
#endif
~~~

从 Runtime/Core/Public/Misc/AutomationTest.h 展开宏，查生成的测试类和注册逻辑。再跟 FAutomationTestFramework 的测试发现和执行路径。在 Session Frontend 的 Automation 面板筛选 BagLab.Rules.StackBoundary，核对完整测试名和执行结果。若结果为零条，先查模块加载、编译开关和上下文过滤。

## 四、故意打破一次上界 · 15 分钟

打开[交互实验](../../demos/advanced/101-automation-rule-test.html)，尝试 98 加 1，再切换到严格小于。最小上限 1 时从空背包加一也会失败。项目里临时把最后一个比较符改为严格小于，确认 Exact fit 与 Smallest stack 两项失败，恢复原实现后重跑。只在隔离测试分支做这个反例。

这个测试验证了准入函数，尚未覆盖实际库存写入、复制或存档。下一课把同一个 ValidLimit 用到策划编辑的物品资产，尽量让坏数据在提交之前就暴露。

## 资料与验证范围

[编写 C++ 测试](https://dev.epicgames.com/documentation/unreal-engine/write-cplusplus-tests-in-unreal-engine) · [运行自动化测试](https://dev.epicgames.com/documentation/unreal-engine/run-automation-tests-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 策划把上限填成 0，能不能在提交前指出具体资产？](102-asset-data-validation.md) · [返回目录](../README.md)
