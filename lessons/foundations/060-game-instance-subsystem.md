# 第 60 课 · 三个插件都想接管 GameInstance，怎么办？

[目录](../README.md) · [上一课](059-game-instance.md) · [离线实验](../../demos/advanced/060-game-instance-subsystem.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

存档插件的说明写着“请把项目 GameInstance 改成我们的子类”。下载插件也这么写。项目本身已经有一个自定义 GameInstance。其实存档队列只需要在每个游戏实例出现时启动一次，离开时停止。能不能让插件只声明这件事？

![对象存在和业务可用分开检查](../../assets/advanced/060-game-instance-subsystem.svg)

## 一、把继承问题改写成归属问题 · 10 分钟

UGameInstanceSubsystem 提供一个扩展点。每个合适的游戏实例拥有自己的子系统集合，插件把队列写成其中一种具体类型。调用者拿着当前 GI 按类型查找，项目仍能保留已有的 GI 类。

~~~mermaid
flowchart TD
 A[游戏实例 A] --> B[集合 A]
 B --> C[存档 A]
 B --> D[下载 A]
 E[游戏实例 B] --> F[集合 B]
 F --> G[存档 B]
 F --> H[下载 B]
 C --> I[各自的槽位策略]
 G --> I
~~~

集合隔离内存，平台文件仍可能共享。如果 A、B 都写同一个测试槽，两份独立队列仍可能相互覆盖。实际实验给两边不同的槽名。

## 二、写一个能观察生灭的最小子系统 · 20 分钟

在启动时已加载的 Runtime 模块中建立 BagSaveSubsystem.h。这里先用开关表示能否接收请求。

~~~cpp
#pragma once
#include "Subsystems/GameInstanceSubsystem.h"
#include "BagSaveSubsystem.generated.h"

UCLASS()
class UBagSaveSubsystem : public UGameInstanceSubsystem
{
    GENERATED_BODY()
public:
    virtual void Initialize(FSubsystemCollectionBase& C) override
    {
        Super::Initialize(C);
        bAccepting = true;
        UE_LOG(LogTemp, Display, TEXT("save start %s"), *GetPathName());
    }

    virtual void Deinitialize() override
    {
        bAccepting = false;
        UE_LOG(LogTemp, Display, TEXT("save stop %s"), *GetPathName());
        Super::Deinitialize();
    }

    bool IsAccepting() const { return bAccepting; }
private:
    bool bAccepting = false;
};
~~~

从 Actor 的 BeginPlay 查询，包含 Engine/GameInstance.h 和子系统头。

~~~cpp
if (UGameInstance* GI = GetGameInstance())
{
    auto* Save = GI->GetSubsystem<UBagSaveSubsystem>();
    UE_LOG(LogTemp, Display, TEXT("accept=%d"),
        Save && Save->IsAccepting());
}
~~~

把第 58 课的 Pump 和两个快照格子放到这个对象里。停止时关入口、解除订阅、使迟到通知失效。真实写入是否完成应在运行期间跟踪。不要在 Deinitialize 阻塞游戏线程等待一个必须回到游戏线程的回调。

## 三、为什么拿到指针还不能保存 · 20 分钟

去 Runtime/Engine/Private/Subsystems/SubsystemCollection.cpp 跟 FSubsystemCollectionBase::Initialize、AddAndInitializeSubsystem 和 InitializeDependency。观察集合的 Outer、候选类、ShouldCreateSubsystem 的接收对象，以及何时调用具体实例的 Initialize。若查不到实例，先确认模块加载、类是否抽象、创建条件是否允许。

假设另一个同集合子系统 UBagProfileSubsystem 负责档案。在上面 Initialize 内包含相应类型定义后，可调用 C.InitializeDependency<UBagProfileSubsystem>() 并检查返回值。这个接口用于同集合初始化期间安排依赖，不能跨集合安排一个尚未出现的 World，也不能让异步登录立刻完成。

| 档案状态 | 存档侧可以做什么 |
|---|---|
| 创建条件拒绝 | 禁用依赖功能，明确报错 |
| 已初始化，身份待定 | 注册就绪通知，暂缓向具体槽提交 |
| 身份已确定 | 核对档案 ID 后接受对应请求 |

为避免漏掉已经完成的登录，订阅后再读取当前状态，重复的就绪通知按档案代次去重。若两个子系统彼此要求对方先初始化，把共享前置数据拆出来。

## 四、验收 · 15 分钟

在[交互实验](../../demos/advanced/060-game-instance-subsystem.html)里先让档案初始化完成，把身份就绪推迟。预测能否写入，再关闭创建条件。模型展示项目的准入规则，示例头文件中的 bAccepting 只是生命周期开关。

用两次普通切图和一次停止 PIE 验证，按实例路径统计启动和停止日志。再启动同进程双客户端，分别从各自的 Actor 请求服务。如果两个窗口打印的地址完全相同，下一课先查调用者是怎么选 World 的。

## 资料与验证范围

[子系统编程](https://dev.epicgames.com/documentation/unreal-engine/programming-subsystems-in-unreal-engine) · [初始化依赖](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/Subsystems/FSubsystemCollectionBase/InitializeDependency)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 点的是第二个窗口，怎么改了第一个背包？](061-pie-world-context.md) · [返回目录](../README.md)
