# 第 84 课 · Android Studio 能编译，为什么 UE 说 SDK 不可用？

[目录](../README.md) · [上一课](083-uat-build-cook-run.md) · [离线实验](../../demos/advanced/084-turnkey-toolchain.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

同一台 Windows 机器，Android Studio 能运行示例，命令行也能找到 adb，UE 打包却停在 VerifySdk。假设机器上同时有两套 SDK，最值得先问的是，究竟哪个进程从哪个目录取了什么工具？

![一个设置字段的来源选择](../../assets/advanced/084-turnkey-toolchain.svg)

## 一、把“环境装好了”拆成四项 · 10 分钟

| 工具 | 本课要验证的角色 | 一个不足以证明成功的现象 |
|---|---|---|
| SDK Platform | 提供目标 API 的 android.jar | 能运行 adb |
| Build Tools | 提供平台构建工具 | 安装了对应模拟器 |
| NDK | 提供原生工具链、头和库 | Android Studio 能编译纯 Java 示例 |
| JDK | 运行 Java 构建工具 | 当前终端能执行 java |

引擎分支、Android Gradle Plugin 和项目插件都可能影响兼容组合。打开文末 Android 开发要求，切到所用引擎版本，记录要求与推荐值。若是公司维护的分支，再查实际版本验证规则。不要把另一版引擎的最新版本表直接抄到打包机。

## 二、先保留失败环境 · 20 分钟

在启动打包的同一用户和同一终端中，从引擎根目录用 PowerShell 检查。下面的探针不执行安装或更新，路径对外分享前需脱敏。

~~~powershell
Get-Item Env:ANDROID_HOME,Env:NDKROOT,Env:JAVA_HOME -ErrorAction SilentlyContinue
Get-Command java,adb -All -ErrorAction SilentlyContinue |
    Select-Object Name,Source
if ($env:NDKROOT) {
    Get-Content (Join-Path $env:NDKROOT 'source.properties')
}
if ($env:ANDROID_HOME) {
    Get-ChildItem (Join-Path $env:ANDROID_HOME 'platforms') -Name
}
& .\Engine\Build\BatchFiles\RunUAT.bat Turnkey -command=VerifySdk -platform=Android
~~~

对比项目设置中的 Android SDK、NDK、JAVA 显式路径。Epic 的设置说明列出了空字段对应的环境变量回退。若项目启用了 AutoSDK 或构建代理提前注入变量，还要检查运行时生效的那套环境。终端看到的路径只是候选。

在打包日志找原生编译器路径和 Gradle 选择的 JVM。运行服务的账号可能与登录桌面的账号不同。改完外部变量，已经运行的编辑器和构建代理也可能还保留旧环境，重新启动相关测试进程后再对照。

## 三、从 UAT 到 UBT 看谁给了结论 · 15 分钟

在 Engine/Source/Programs/AutomationTool 搜 VerifySdk，观察平台参数解析和它得到的 SDK 状态。进入 UnrealBuildTool 的 Android 平台目录，搜索 AndroidPlatformSDK、AndroidToolChain 和版本范围配置。分别记录检测到的版本、允许范围和最终编译工具路径。不同分支可能把范围移到数据文件中，以加载结果为准。

~~~mermaid
flowchart TD
 A[同一账号执行 VerifySdk] --> B{检测通过吗}
 B -->|否| C[比对实际路径和允许范围]
 B -->|是| D{失败在哪个阶段}
 D -->|原生编译| E[看 clang 路径和目标参数]
 D -->|Java 构建| F[看 Gradle JVM 和平台依赖]
 C --> G[只改变一个候选来源再测]
~~~

通过平台检查之后仍可能缺少某个编译平台、插件依赖或许可证。先读失败任务附近第一条可操作信息，保留完整子进程日志，不要只记录最末尾的退出码。

## 四、双目录实验 · 20 分钟

打开[交互实验](../../demos/advanced/084-turnkey-toolchain.html)，让显式路径指向不兼容的 A，环境变量指向可用的 B。先改环境变量，再把显式字段留空。解释为何第一种改法不起作用。模型只处理一个路径字段，没有模拟 AutoSDK。

在隔离测试配置中记录“来源、解析路径、版本、VerifySdk 结果、首条失败命令”五列。不动公共构建机配置，比较编辑器打包与命令行打包。若 NDK 修订号一致，编译命令中的 android 后缀却不同，下一课要把工具版本和目标 API 级别分开。

## 资料与验证范围

[Turnkey 命令行](https://dev.epicgames.com/documentation/unreal-engine/using-the-turnkey-commandline-for-unreal-engine) · [SDK 路径](https://dev.epicgames.com/documentation/unreal-engine/android-sdk-settings-in-the-unreal-engine-project-settings) · [Android 开发要求](https://dev.epicgames.com/documentation/unreal-engine/android-development-requirements-for-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 提高 targetSdk，老手机就一定装不上了吗？](085-android-api-levels.md) · [返回目录](../README.md)
