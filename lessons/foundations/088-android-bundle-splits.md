# 第 88 课 · base.apk 里没有游戏 so，手机怎么还能运行？

[目录](../README.md) · [上一课](087-android-upl-manifest.md) · [离线实验](../../demos/advanced/088-android-bundle-splits.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

测试从手机里取出 base.apk，解开后找不到预期的 arm64 游戏库。与此同时，游戏可以进入大厅。先别重打包。看看设备的包管理器到底为这个应用登记了几个安装文件。

![同一套安装物，检查范围不同](../../assets/advanced/088-android-bundle-splits.svg)

## 一、一份上传物可以产生多套安装物 · 10 分钟

| 名称 | 在本次实验里的作用 |
|---|---|
| .aab | 发布输入，包含模块及资源，不能直接当普通 APK 安装 |
| .apks | bundletool 生成的 APK 集合归档 |
| base APK | 基础模块的核心部分 |
| 配置 APK | 可按 ABI、密度、语言等条件分发的部分 |
| 设备安装集合 | 本机实际安装的基础包及相关拆分包 |

游戏可能用一个完整 APK，也可能将原生库放进 ABI 拆分包。实际结果取决于项目设置、交付方式和设备。Android 的配置拆分与 UE 的资源 Chunk 是两套机制，不能从一个名称推断另一个的内容。

## 二、先在设备侧建立清单 · 15 分钟

以下用虚构包名。连接一台授权测试设备，在 Android SDK 工具可用的终端中执行只读查询。多设备时给 adb 加 -s 和目标序列号。

~~~text
adb shell getprop ro.product.cpu.abilist
adb shell pm path com.example.baglab
adb shell dumpsys package com.example.baglab
~~~

保存 pm path 返回的每一条路径。从包信息中核对版本、拆分名和实际 ABI。设备支持的 ABI 列表不等于这一进程实际采用的 ABI。对能合法取得的同版本测试 APK 逐个运行 apkanalyzer files list，查 lib/arm64-v8a/ 下的库。不同 UE 分支或项目的库名可能不同，以本次构建日志为准。

~~~mermaid
flowchart TD
 A[发布 AAB] --> B[设备规格和拆分设置]
 B --> C[为目标设备选择 APK]
 C --> D[基础 APK]
 C --> E[配置 APK]
 D --> F[汇总该版本全部库路径]
 E --> F
 F --> G{目标 ABI 有所需库吗}
 G -->|有| H[继续查依赖和加载日志]
 G -->|无| I[回查原生编译和分包输入]
~~~

## 三、离线重现选择过程 · 20 分钟

使用本轮 AAB、官方 bundletool 和空测试目录。以下示例把本地 jar 简称 bundletool.jar。第一步从已连接设备获取规格。后两步使用保存的规格，无须安装到手机。每轮使用新输出路径。

~~~text
java -jar bundletool.jar get-device-spec --output=lab88.json
java -jar bundletool.jar build-apks --bundle=BagLab.aab --output=Lab88.apks --device-spec=lab88.json
java -jar bundletool.jar extract-apks --apks=Lab88.apks --output-dir=Lab88Extract --device-spec=lab88.json
~~~

本地生成 APK 的签名可能与线上不同。这里仅比较内容和选择结果，不直接覆盖设备已有应用。用 PowerShell 列出各 APK 内的原生库。

~~~powershell
Get-ChildItem .\Lab88Extract -Recurse -Filter *.apk | ForEach-Object {
    Write-Output $_.Name
    apkanalyzer files list $_.FullName | Select-String 'lib/.+\.so$'
}
~~~

随后用第 87 课的 manifest print 核对基础模块标记。若本地生成物和设备不一致，先排除包名、版本、设备规格和交付渠道差异。按需功能模块、资源包的交付还可能依赖后续下载。

## 四、反查 UE 哪一步决定了输入 · 20 分钟

在 AndroidRuntimeSettings.h 中搜索 Bundle、Split 和架构开关；沿 UEDeployAndroid 的 Gradle 生成路径查 bundle 任务、原生库复制目录和 ABI 过滤。对照生成工程、AAB 内容、提取结果与 pm path 四层。第一处缺失的位置决定下一步查编译、打包还是安装。

打开[交互实验](../../demos/advanced/088-android-bundle-splits.html)，先看单个基础包，再纳入匹配的 ABI 拆分包。最后模拟源 AAB 本身没有目标架构。这时补看更多文件也不会变出原生库。

找到了 so 只能证明它随包交付。下一课从启动 Activity 继续追到原生入口，解释“包里有库”和“库成功加载”之间还隔着什么。

## 资料与验证范围

[UE Android 打包](https://dev.epicgames.com/documentation/unreal-engine/packaging-android-projects-in-unreal-engine) · [bundletool](https://developer.android.com/tools/bundletool) · [Android ABI](https://developer.android.com/ndk/guides/abis) · [设备查询](https://developer.android.com/tools/adb)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 点下桌面图标，第一段游戏代码在哪里？](089-android-launch-activity.md) · [返回目录](../README.md)
