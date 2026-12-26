# 第 87 课 · 插件写进了 XML，为什么最终清单里没有？

[目录](../README.md) · [上一课](086-gradle-dependency.md) · [离线实验](../../demos/advanced/087-android-upl-manifest.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

你给插件加了一个 meta-data，在生成目录里打开 AndroidManifest.xml，能搜到。交给测试的 APK 里却没有。把中间文件手改一遍，下次打包又恢复。我们用一条不申请权限、不含业务信息的标记，追一次完整的传递过程。

![追踪同一个 meta-data 标记](../../assets/advanced/087-android-upl-manifest.svg)

## 一、先画清两次加工 · 10 分钟

~~~mermaid
flowchart TD
 A[模块 Build.cs] --> B[目标构建收据]
 B --> C[UE 读取 UPL]
 D[UE 平台设置] --> E[应用清单输入]
 C --> E
 E --> F[Android 清单合并]
 G[依赖库清单] --> F
 H[变体清单] --> F
 F --> I[最终 APK 清单]
~~~

UPL 是 UE 打包流程使用的指令。Android Gradle Plugin 接着处理应用、变体和依赖库的清单输入。两个阶段相邻，却由不同的代码处理。检查任意一份叫 AndroidManifest.xml 的文件都不足以判断最终值。

## 二、从一个最小标记开始 · 20 分钟

在实际参与 Android 游戏目标的 Runtime 模块中，把 BagLab_UPL.xml 放在模块 Build.cs 旁边。以下写入模块规则构造函数，路径相对当前引擎目录。

~~~csharp
if (Target.Platform == UnrealTargetPlatform.Android)
{
    string Relative = Utils.MakePathRelativeTo(
        ModuleDirectory, Target.RelativeEnginePath);
    AdditionalPropertiesForReceipt.Add("AndroidPlugin",
        System.IO.Path.Combine(Relative, "BagLab_UPL.xml"));
}
~~~

XML 只对 application 添加一个有唯一名称的教学字段。使用字符串 v87 方便搜索。不要把密钥或个人数据写入应用清单。

~~~xml
<?xml version="1.0" encoding="utf-8"?>
<root xmlns:android="http://schemas.android.com/apk/res/android">
    <androidManifestUpdates>
        <addElements tag="application" once="true">
            <meta-data android:name="com.example.baglab.probe"
                       android:value="v87" />
        </addElements>
    </androidManifestUpdates>
</root>
~~~

once 限制本次指令只处理首个匹配的父节点。它不负责检查同名子节点是否早已存在。重复注册同一个脚本或多个插件写入同一个键，仍要单独处理。先用一个模块、一个架构、一个变体做基线。

## 三、找出标记第一次消失的位置 · 20 分钟

1. 在 UnrealBuildTool 搜 AdditionalPropertiesForReceipt，确认构建的是游戏目标，查看对应 .target 收据中的 AndroidPlugin 项。仅重新执行 Gradle 不会重算模块规则。
2. 在平台打包代码搜 AndroidPlugin 和 androidManifestUpdates，再到 UnrealPluginLanguage.cs 找节点处理逻辑。必要时在该 section 内短暂开启 trace，结束后关闭。核对收到的文件路径、架构和正在处理的节点。
3. 在实际 Gradle 工程确认应用输入和对应变体的合并结果，查看模块 build/outputs/logs 下的 manifest merger 报告或 Android Studio 的 Merged Manifest。按完整键名追来源。两个来源同名但值冲突时可能直接构建失败。
4. 使用 SDK 的 apkanalyzer 从本轮测试 APK 提取最终清单。PowerShell 下保留上下文，以免名称和值分行。

~~~powershell
apkanalyzer manifest print .\BagLab.apk |
    Select-String -SimpleMatch 'com.example.baglab.probe' -Context 2,2
~~~

## 四、用一次可逆变化验收 · 15 分钟

打开[交互实验](../../demos/advanced/087-android-upl-manifest.html)，分别关闭模块注册、节点匹配和最终制品选择。再模拟合并冲突。若构建失败，目录中旧 APK 仍可能存在，不能把它当成本轮结果。

在测试分支把 v87 改为 v87b，再跑同一流程。验证收据仍指向同一个文件，输入和最终结果都更新。最后撤下临时标记，确认最终值消失。若交付物是 AAB，手机上安装的可能是多个 APK，下一课核对实际选择了哪一组。

## 资料与验证范围

[UE 插件语言](https://dev.epicgames.com/documentation/unreal-engine/using-the-unreal-plugin-language-for-mobile-projects-in-unreal-engine) · [Android 清单合并](https://developer.android.com/build/manage-manifests) · [分析最终 APK](https://developer.android.com/tools/apkanalyzer)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · base.apk 里没有游戏 so，手机怎么还能运行？](088-android-bundle-splits.md) · [返回目录](../README.md)
