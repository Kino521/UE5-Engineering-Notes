# 第 85 课 · 提高 targetSdk，老手机就一定装不上了吗？

[目录](../README.md) · [上一课](084-turnkey-toolchain.md) · [离线实验](../../demos/advanced/085-android-api-levels.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

同事说“把 Android 升到 35”。你打开 UE 设置，至少看见四个可能相关的输入框。若没听清到底要改变哪项，可能提高了安装门槛，却没改变真正需要测试的系统行为。今天只用假设数字推演兼容关系，不给发布政策或引擎最低版本下结论。

![分开检查安装门槛和原生依赖](../../assets/advanced/085-android-api-levels.svg)

## 一、把数字送到对应消费者 · 15 分钟

| 参数 | 谁使用 | 本课例子 |
|---|---|---|
| compileSdk | Java/Kotlin 编译时使用的 Android API | 35 |
| minSdk | 系统判断应用最低 API 要求 | 28 |
| targetSdk | 系统判断面向哪个目标版本，涉及行为兼容 | 35 |
| 原生目标 API | Clang 和 NDK 系统库基线 | 28 |

一台 API 30 的测试机满足表中的最低版本要求。只提高 targetSdk，并不会自动把 minSdk 改成 35。系统仍可能有其他安装限制，设备还要支持目标 ABI，所有原生库也要能加载。通过版本门槛不代表整包一定可运行。

## 二、从 UE 设置追到实际产物 · 20 分钟

先在 Project Settings 的 Android SDK 页面查 SDK API Level 与 NDK API Level，再看 Android 平台设置中的 Minimum SDK Version、Target SDK Version。记录原始选项和解析后的数字，尤其留意 latest 之类的动态选项。

1. 搜 UnrealBuildTool 中的 AndroidToolChain，找到生成 Clang 目标参数的位置。例如 aarch64-linux-android28 中 28 表示本次 arm64 编译的目标 API，不代表使用 NDK r28。
2. 搜 UEDeployAndroid 中有关 MinSDKVersion、TargetSDKVersion 和 Gradle 工程生成的代码。查实际构建变体的 compileSdk、minSdk、targetSdk。平台下限和插件要求可能使最终值与输入不同。
3. 不要在生成目录直接改完就算完成。用 Android SDK 自带 apkanalyzer 检查本次生成的测试 APK，设备侧独立查系统 API。

~~~text
apkanalyzer manifest min-sdk BagLab.apk
apkanalyzer manifest target-sdk BagLab.apk
adb shell getprop ro.build.version.sdk
~~~

compileSdk 主要从构建配置确认。上面两条清单命令不能告诉你每个第三方 so 的原生目标，也不能证明所有运行时功能可用。

## 三、为什么 Java 能编译，旧手机却可能启动失败 · 15 分钟

Java 侧看得到一个新方法，只证明编译平台声明了它。对较早系统需要合适的版本判断或兼容实现。原生侧若第三方预编译库强引用了旧系统没有的系统符号，动态链接可能在进入业务函数之前失败。此时放在业务函数内部的判断可能根本没机会运行。

~~~mermaid
flowchart TD
 A[拿到测试包] --> B{设备达到 minSdk 吗}
 B -->|否| C[安装门槛]
 B -->|是| D{ABI 与原生依赖可用吗}
 D -->|否| E[定位缺失库或符号]
 D -->|是| F[验证目标版本相关行为]
 F --> G[逐项测试权限和平台功能]
~~~

对预编译插件记录供应方支持的最低系统版本和每个 ABI 的实测结果。不能仅凭库的编译目标较高就断言某个具体符号必然缺失，需结合实际依赖和加载日志。

## 四、用矩阵替代一句“支持安卓” · 15 分钟

打开[交互实验](../../demos/advanced/085-android-api-levels.html)，把设备设为 30，最低值设为 28，来回调整目标版本。再假定某个必需强符号从 API 31 才存在。最后把最低值提高到 31，对比两次失败发生在哪一层。

真实验证至少包含最低支持设备、目标行为发生变化的系统和一台较新设备。每行记录是否安装、首个原生错误、进入首屏、关键平台功能。若 minSdk 来自某个 AAR 的更高要求，下一课要从 Gradle 依赖图里找出谁把它带进来。

## 资料与验证范围

[UE SDK 设置](https://dev.epicgames.com/documentation/unreal-engine/android-sdk-settings-in-the-unreal-engine-project-settings) · [UE Android 设置](https://dev.epicgames.com/documentation/unreal-engine/android-settings-in-the-unreal-engine-project-settings) · [Android 构建参数](https://developer.android.com/build) · [NDK 与 API 级别](https://developer.android.com/ndk/guides/sdk-versions) · [APK 分析工具](https://developer.android.com/tools/apkanalyzer)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 我没加过这个 AAR，它怎么进了安装包？](086-gradle-dependency.md) · [返回目录](../README.md)
