# 第 52 课 · 改了 DefaultGame.ini，为什么手机还在用旧值？

[目录](../README.md) · [上一课](051-runtime-dependencies.md) · [离线实验](../../demos/advanced/052-config-hierarchy.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 39 课的商店窗口默认预取两把武器。测试想在桌面上改为四把，Android 仍只取一把。你改完 DefaultGame.ini，桌面果然变成四，手机却没动。

如果手机读到的正是 Android 专用配置里的 1，这个结果可能完全正确。先分清你修改的源文件、引擎合并后的值、业务对象实际使用的值。

![只跟踪 Game 类别的 WindowSize](../../assets/advanced/052-config-hierarchy.svg)

## 一、先发明一套覆盖规则 · 10 分钟

假如每个平台都复制一整份设置，只为了改一个数字，下一次修改共同参数就要到处同步。于是我们先给出共同默认值，再允许某个平台只写与默认值不同的项目。

本课只讨论一个标量整数。先在练习工程 Config/DefaultGame.ini 新增自定义节。若已经有这个节，直接修改其中的键，避免多份重复定义。

~~~ini
[BagLab.Preview]
WindowSize=4
~~~

再在项目 Config/Android/AndroidGame.ini 的相同节里写入下面的值。

~~~ini
[BagLab.Preview]
WindowSize=1
~~~

这里两份文件属于同一 Game 类别。按常见配置层级，后读取的 Android 专用层可以覆盖同节同键的项目默认值。完整链路还可能包含引擎基础层、平台扩展、其他项目层、生成文件与命令行覆盖。不要把本课的两层图当成所有版本的完整清单。

## 二、不要手拼一个你以为会生效的绝对路径 · 15 分钟

在游戏模块 .cpp 中增加下面的函数。等配置系统就绪后，在练习 Actor 的 BeginPlay 调用。这里使用普通自定义节，不需要先定义 UCLASS。

~~~cpp
#include "CoreMinimal.h"
#include "Misc/ConfigCacheIni.h"

static int32 ReadPreviewWindowLab()
{
    constexpr int32 Fallback = 2;
    int32 Raw = Fallback;
    const bool Found = GConfig && GConfig->GetInt(
        TEXT("BagLab.Preview"), TEXT("WindowSize"), Raw, GGameIni);
    const int32 Applied = Found ? FMath::Clamp(Raw, 0, 8) : Fallback;
    UE_LOG(LogTemp, Display,
        TEXT("GameIni=%s Found=%d Raw=%d Applied=%d"),
        *GGameIni, Found, Raw, Applied);
    return Applied;
}
~~~

GGameIni 表示当前进程使用的 Game 配置入口。只打印这个名字不能证明哪一份源文件最后贡献了 WindowSize。0 到 8 是本练习的业务限制，不属于 UE 的通用约束。若输入需要严格区分非法文本和合法零，另用 GetString 取得原始字段并进行严格整数解析，不能仅凭 GetInt 的成功标记断言输入格式完整。

| 观察 | 能推断什么 |
| --- | --- |
| Found=0，Applied=2 | 使用后备值，先查类别、节、键和读取时机 |
| Found=1，Raw=1，Applied=1 | 引擎给出的值就是 1，优先追来源 |
| Found=1，Raw=12，Applied=8 | 读取成功，业务钳制改变了结果 |
| Applied=4，实际请求仍为 2 | 查窗口对象是否沿用旧副本，也检查剩余可预取物品数量 |

## 三、构建一个只有一个变量的实验 · 15 分钟

1. A 轮只保留 DefaultGame.ini 的值 4。先跑桌面独立游戏，再用相同配置重新 Stage 安装 Android Development 练习包。记录两端读取结果。不要用编辑器选择的预览画质代替 Android 平台配置。
2. B 轮加入 AndroidGame.ini 的值 1，保持相同目标、打包配置和测试账号。重启并重新部署变更后的制品。预期桌面仍为 4，Android 为 1。
3. C 轮把项目默认值改为 6，保留 Android 的 1。预期桌面变 6，手机仍是 1。
4. 在练习副本只撤回平台键，重建并复测。若手机变成 6，支持“平台覆盖”的解释。若仍是 1，排查其他层、旧制品或运行中写入。不要删除玩家存档来替代诊断。

在四轮中保留包的唯一构建标识。若安装端根本没有更新，仅凭日志数字不变无法区分“覆盖正常”和“装错包”。

## 四、从 GConfig 走到最后一次赋值 · 15 分钟

在 Engine/Source/Runtime/Core/Public/Misc/ConfigCacheIni.h 找 FConfigCacheIni 的 GetInt 与 GetString，进入当前版本 Private/Misc 下的配置实现。以下分三趟读，每趟只回答一个问题。

- **读取哪一个类别？** 从 GGameIni 的初始化和实际传参查找 Game 配置。把探针最后一个参数临时换成 GEngineIni，观察自定义节是否仍存在。实验后恢复。
- **谁覆盖了它？** 在 Core 中搜 LoadGlobalIniFile、LoadLocalIniFile 与当前版本配置上下文的合并实现。对照实际文件层级追踪目标节和键。平台与已打包配置可能采用不同加载路径，不预设设备会逐份打开源码目录下的 ini。
- **谁最后消费了它？** 在业务层搜 WindowSize 的所有赋值点，特别是保存设置、初始化副本和调试覆盖。分别记录读出时和发起预取时的值。

~~~mermaid
flowchart TD
    A["项目默认配置"] --> B["平台和其他适用层"]
    B --> C["运行时配置缓存"]
    C --> D["GetInt 读取"]
    D --> E["业务校验与钳制"]
    E --> F["窗口保存并实际使用"]
~~~

磁盘文件已修改、GConfig 已更新、对象重新读取是三个动作。先通过重启消除热更新变量。若必须支持运行中修改，应为具体业务设计刷新和通知，不要每帧重新加载全部配置。

## 五、让错误的假设自己暴露出来 · 10 分钟

打开[交互实验](../../demos/advanced/052-config-hierarchy.html)。选择 Android，保留平台覆盖。把默认值从 4 拖到 6，再关掉覆盖。最后把默认值推到 12，观察读到的数字和应用的数字。模型只模拟已存在且格式合法的标量，省略其余配置层。

**拓展题**　如果把预取窗口换成一个路径数组，仍然能直接套用最后一个值覆盖的规则吗？配置数组有专门的添加、移除和清空操作。下一阶段会把可编辑项目设置和运行时用户设置分别接入这条链路。

## 资料与验证范围

[配置层级与数组操作](https://dev.epicgames.com/documentation/unreal-engine/configuration-files-in-unreal-engine) · [FConfigCacheIni](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FConfigCacheIni)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 策划改了预览数量，为什么游戏还在读 2？](053-developer-settings.md) · [返回目录](../README.md)
