# 第 57 课 · 新版把药水改名，老玩家的 7 瓶去了哪里？

[目录](../README.md) · [上一课](056-async-save-load.md) · [离线实验](../../demos/advanced/057-save-migration.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 55 课的存档还能打开，Counts.Num() 也没有变。可新版数据表里只剩 PotionHeal，背包查询 PotionSmall 失败，界面把那一行跳过去了。此时若把界面剩下的内容存回原槽，原本可以修复的问题就变成了真实损失。

![原档保留，在副本上合并](../../assets/advanced/057-save-migration.svg)

## 一、先决定什么需要迁移 · 10 分钟

如果只是中文显示名从“小药水”改成“治疗药水”，保留旧物品 ID 最省事。本课假设两个历史 ID 确实要合并。旧档有 PotionSmall 7 瓶和 PotionHeal 3 瓶，规则要求合成 10 瓶，单种上限 99。合计超过上限时保留原档等待处理，不能悄悄截断。

| 变化 | 先查哪里 |
|---|---|
| 加载结果为空 | 槽、平台结果、存档头和类是否仍能解析 |
| 反射属性换名 | 旧属性兼容读取路径，结合实际归档验证重定向 |
| Map 中 FName 值变化 | 项目自己的物品 ID 映射 |
| 两种物品合并 | 数量、溢出和补偿规则 |

Core Redirects 用于反射名称重定向。它不会替策划决定两个物品合并时该发多少。

## 二、旧档没写版本号，怎么识别 · 15 分钟

在 UBagSnapshot 中新增 UPROPERTY() int32 SchemaVersion = 0;。沿 UGameplayStatics::LoadGameFromMemory 追到创建对象和 Serialize 的顺序。对照第 55 课保留的旧档，在载入前后分别看该字段。

本例把“缺字段时保留的初始值 0”定义为旧格式。若直接把初始值设成最新版本 1，缺字段的旧档可能开局就跳过迁移。新建档案的工厂显式设置 1，以后加版本也保留 0 这个历史含义。引擎自身的存档头版本和背包规则版本解决不同问题。

## 三、在副本上试算 · 20 分钟

下面是本课两种 ID 的最小迁移函数。In 通过类型检查后再传入，Out 是独立的待发布结果。测试数据只包含这两种物品，真实项目还需对照完整物品表处理未知 ID。

~~~cpp
bool PrepareCounts(const UBagSnapshot& In, TMap<FName, int32>& Out)
{
    if (In.SchemaVersion < 0 || In.SchemaVersion > 1) return false;
    auto Next = In.Counts;
    const FName Old(TEXT("PotionSmall"));
    const FName Now(TEXT("PotionHeal"));
    for (const auto& Pair : Next)
        if (Pair.Value < 0 || Pair.Value > 99) return false;

    if (In.SchemaVersion == 0 && Next.Contains(Old))
    {
        const int32 Sum = Next.FindRef(Old) + Next.FindRef(Now);
        if (Sum > 99) return false;
        Next.Remove(Old);
        Next.Add(Now, Sum);
    }
    if (Next.Contains(Old)) return false;
    Out = MoveTemp(Next);
    return true;
}
~~~

先校验单项范围再相加，此时最大和为 198。先取值再改 Map 可以避开扩容导致的引用失效。失败时调用方必须检查返回值，不能把 Out 中上一次的成功结果当成本次结果。

成功后创建新的 UBagSnapshot，赋予 Out 的内容和版本 1，写入独立候选槽。回读比对版本、键集合和数量，再让调用方选用它。保留原槽，直到确认无需回滚。不要把版本字段先写回旧对象再去尝试转换。

## 四、拿真正的旧样本做回归 · 20 分钟

[交互实验](../../demos/advanced/057-save-migration.html)先用 7 和 3，接着试 96 和 3、97 和 3。再把版本改为 1 却保留旧键，预测结果。模型用 -1 表示没有旧键，0 表示旧键存在且数量为零。

1. 用第 55 课代码生成一份无版本字段的测试档，保存副本。用新版读取，记录实际版本和旧键。手动构造版本 0 只能测试迁移函数，不能证明旧字节兼容。
2. 对转换后的版本 1 再跑相同函数，结果应仍为 10。模拟版本 2，旧客户端必须停止写回。
3. 让候选槽写入失败，冷启动验证旧槽仍能读。迁移期间如果玩家又领了 1 瓶，怎么防止较旧的保存最后覆盖较新的数量？

## 资料与验证范围

[对象序列化](https://dev.epicgames.com/documentation/unreal-engine/unreal-object-handling-in-unreal-engine) · [名称重定向](https://dev.epicgames.com/documentation/unreal-engine/core-redirects-in-unreal-engine) · [读写存档](https://dev.epicgames.com/documentation/unreal-engine/saving-and-loading-your-game-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 连续捡了三瓶药，为什么最后只存下一瓶？](058-save-queue.md) · [返回目录](../README.md)
