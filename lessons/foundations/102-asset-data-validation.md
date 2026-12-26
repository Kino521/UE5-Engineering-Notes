# 第 102 课 · 策划把上限填成 0，能不能在提交前指出具体资产？

[目录](../README.md) · [上一课](101-automation-rule-test.md) · [离线实验](../../demos/advanced/102-asset-data-validation.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 101 课的单元测试全部通过，可新做的药水一瓶也放不进去。调试器里 Have 是 0，Add 是 1，Limit 竟然也是 0。规则正确拒绝了请求，真正需要修改的是产生这个输入的资产。

![检查是否执行，再看各层结果](../../assets/advanced/102-asset-data-validation.svg)

## 一、错误应当在哪儿被看见 · 10 分钟

运行时防御继续保留，编辑期再把错误放到内容作者能操作的地方。理想报告包含资产路径、字段、实际值和允许范围。只写一行“Invalid item”会让人再次打开调试器。

| 检查 | 适合的入口 |
|---|---|
| 整批加药是否越界 | 第 101 课的纯函数测试 |
| 一份物品定义的 MaxStack 是否有效 | 资产类的 IsDataValid |
| 无法修改的第三方资产 | 评估 UEditorValidatorBase |
| 两个不同资产共用同一业务 ID | 集合级检查，下一阶段处理 |

## 二、写一个能定位字段的验证器 · 20 分钟

启用 Data Validation 插件。在依赖 BagRules 的项目模块中建 BagItemDefinition.h，包含 Engine/DataAsset.h、Misc/DataValidation.h，最后包含 BagItemDefinition.generated.h。如果 BagRules 的函数只在 cpp 使用，可作为私有依赖。

~~~cpp
UCLASS()
class UBagItemDefinition : public UDataAsset
{
    GENERATED_BODY()
public:
    UPROPERTY(EditAnywhere, Category="Bag")
    int32 MaxStack = 1;

#if WITH_EDITOR
    virtual EDataValidationResult IsDataValid(
        FDataValidationContext& Context) const override;
#endif
};
~~~

在 cpp 包含自己的头与 BagStackRules.h。父类可能已经拒绝该对象，不能让本地检查通过覆盖父类错误。

~~~cpp
#if WITH_EDITOR
EDataValidationResult UBagItemDefinition::IsDataValid(
    FDataValidationContext& Context) const
{
    const auto Parent = Super::IsDataValid(Context);
    if (!BagStack::ValidLimit(MaxStack))
    {
        Context.AddError(FText::FromString(FString::Printf(
            TEXT("%s MaxStack=%d, expected 1..99"),
            *GetPathName(), MaxStack)));
        return EDataValidationResult::Invalid;
    }
    return Parent == EDataValidationResult::Invalid
        ? Parent : EDataValidationResult::Valid;
}
#endif
~~~

本类实际检查了字段，所以父类没有执行检查时，本类仍可给出自己的有效结论。若连本地也没检查，应保留未验证的语义。验证函数只报告问题，不把 0 自动改成 1。否则批量验证可能意外修改内容，而且 0 也可能暴露了新的产品需求。

## 三、从内容浏览器走到断点 · 15 分钟

在 /Game/BagLab/Items 建四个测试数据资产，MaxStack 分别为 0、1、99、100。通过内容浏览器的资产验证操作执行检查，记录实际命中的对象路径。临时无效资产仅用于隔离实验。再从命令行运行项目验证，注意它可能覆盖比这四项更大的范围。

~~~bat
UnrealEditor-Cmd.exe "D:\Lab\BagGame.uproject" -run=DataValidation -unattended
~~~

在 Runtime/CoreUObject/Public/Misc/DataValidation.h 查 Context 如何收集错误。在 DataValidation 插件里搜索 UEditorValidatorSubsystem 和 IsDataValid 调用点，从断点向上看调用者是交互验证还是命令行。检查项目当前分支的自动发现和过滤条件，不能假定两种入口的验证集合完全一样。

## 四、验证“没有错误”是否有含义 · 20 分钟

在[交互实验](../../demos/advanced/102-asset-data-validation.html)中先让本地字段为 99、父类无效，再关闭扫描命中。区分字段通过、整份资产通过和根本未运行三件事。

实操预期两项通过、两项报告字段错误。把两个非法值修正后重新验证，再将一项临时移出检查范围，观察报告中扫描数量是否变化。一个只验证三项的绿色结果，不能替代四项均通过。下一课用 Python 把扫描到的对象列成可比较的清单。

## 资料与验证范围

[数据验证](https://dev.epicgames.com/documentation/unreal-engine/data-validation-in-unreal-engine) · [验证上下文](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/FDataValidationContext) · [对象验证](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UObject/IsDataValid)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 验证全绿，怎么证明它真的扫到了四份资产？](103-editor-python-inventory.md) · [返回目录](../README.md)
