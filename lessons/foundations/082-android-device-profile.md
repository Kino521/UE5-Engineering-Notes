# 第 82 课 · 明明配了低档，为什么手机还在用高档参数？

[目录](../README.md) · [上一课](081-memory-insights.md) · [离线实验](../../demos/advanced/082-android-device-profile.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

两台手机使用同一份包和同一组背包资源。你在项目配置里搜到了低档配置，便认定第二台手机一定用了它。可启动日志显示手机命中了另一个 Profile。更奇怪的是，手工切到预期配置以后，有一项参数仍然没变。

![先选择 Profile，再检查最终来源](../../assets/advanced/082-android-device-profile.svg)

## 一、按顺序问三个问题 · 15 分钟

| 问题 | 要拿到的证据 | 常见误判 |
|---|---|---|
| 选了谁 | 设备输入、实际规则顺序、命中项 | 看见规则存在就认为命中 |
| 继承了什么 | 当前 Profile、父级和应用的片段 | 只看子级那几行 |
| 最后谁设置了值 | 运行时 CVar 和 SetBy 来源 | 认为后执行的一定生效 |

Android 设备选择器按配置规则依次检查，遇到匹配项就停止。假设实验设备同时属于虚构的 GX 系列和 GX-Lite 型号。若先判断整个 GX 系列，再判断 Lite，后者可能永远没有机会。先在纸上算这台机器命中了谁，再去调影子或纹理参数。

## 二、沿启动链找规则和父级 · 15 分钟

在 Engine/Config 下搜索 AndroidDeviceProfileMatchingRules 和 MatchProfile，同时查看项目 Config 下参与合并的设备配置。再从 AndroidDeviceProfileSelector 模块查 GetRuntimeDeviceProfileName 及实际比较实现。记录 GPU 字符串、机型和系统版本等规则输入，测试记录可用匿名代号。

下例只演示配置继承，放在实验分支 Config/DefaultDeviceProfiles.ini。名称是教学用的，新增这段不会自动让任何设备选中它。

~~~ini
[Android_BagLab DeviceProfile]
DeviceType=Android
BaseProfileName=Android
+CVars=r.ShadowQuality=1
~~~

在 Runtime/Engine 中查 UDeviceProfileManager::InitializeCVarsForActiveDeviceProfile 及其调用处，观察实际选择、向父级收集配置和应用 CVar 的位置。若当前分支使用 Profile Fragments，记录实际启用的片段。r.ShadowQuality 只用于验证配置传递，不能据此断言背包纹理预算改变。

## 三、读最后的值，不要猜 · 20 分钟

在项目游戏实例初始化完成后与应用用户设置之后各调用一次。包含 DeviceProfiles/DeviceProfileManager.h、DeviceProfiles/DeviceProfile.h 和 HAL/IConsoleManager.h。用只读探针，先别在控制台给变量赋值。

~~~cpp
static void TraceBagDevice()
{
    const auto* Profile = UDeviceProfileManager::Get().GetActiveProfile();
    auto* Var = IConsoleManager::Get().FindConsoleVariable(
        TEXT("r.ShadowQuality"));
    if (!Var)
    {
        UE_LOG(LogTemp, Warning, TEXT("CVar unavailable"));
        return;
    }
    const uint32 Source = uint32(Var->GetFlags()) & uint32(ECVF_SetByMask);
    UE_LOG(LogTemp, Display, TEXT("profile=%s shadow=%d source=0x%08x"),
        *GetNameSafe(Profile), Var->GetInt(), Source);
}
~~~

用当前版本 IConsoleManager.h 中的 EConsoleVariableFlags 对照来源。SetBy 标志能缩小范围，不能单独告诉你是哪一份 ini 的哪一行。较高优先级的控制台设置可能让后来的低优先级写入无效。复测前清除实验覆盖，冷启动再读。

~~~mermaid
flowchart TD
 A[读实际 Profile] --> B{符合预期吗}
 B -->|否| C[核对输入和首条匹配]
 B -->|是| D[展开继承和片段]
 D --> E{CVar 值一致吗}
 E -->|否| F[按 SetBy 定位写入]
 E -->|是| G[检查消费路径与性能数据]
~~~

## 四、在同一份包里验证 · 15 分钟

打开[交互实验](../../demos/advanced/082-android-device-profile.html)，先交换专用规则和通用规则，再设置更高优先级的控制台值。此时两次命中结果可以不同，最终数值却相同。

实际测试记录构建号、包内配置版本、运行时 Profile、变量值和来源、显示模式、背包峰值。先核对两台设备输入，再一次只改一条测试规则。若本地文件改了、重新安装后判断仍没变化，要查构建过程到底把什么带进了安装包。下一课从打包日志里的 Build、Cook、Stage 和 Package 开始。

## 资料与验证范围

[Android 设备选择](https://dev.epicgames.com/documentation/unreal-engine/customizing-device-profiles-and-scalability-in-unreal-engine-projects-for-android) · [设备配置管理器](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Engine/UDeviceProfileManager) · [变量来源](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/EConsoleVariableFlags)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 打包显示成功，手机上为什么还是昨天的背包？](083-uat-build-cook-run.md) · [返回目录](../README.md)
