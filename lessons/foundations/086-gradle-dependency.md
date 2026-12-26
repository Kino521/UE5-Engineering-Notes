# 第 86 课 · 我没加过这个 AAR，它怎么进了安装包？

[目录](../README.md) · [上一课](085-android-api-levels.md) · [离线实验](../../demos/advanced/086-gradle-dependency.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

Android 构建失败，提示某个库要求更高的 minSdk。你在项目源码里搜了半天，根本搜不到它的名字。同事提议把最低版本改高。先把第 85 课的测试矩阵留着，看看丢掉老设备支持的代价究竟由谁引入。

![同一模块的请求路径与结果](../../assets/advanced/086-gradle-dependency.svg)

## 一、画出两条请求路径 · 15 分钟

例子使用虚构的 Maven 坐标。在同一个运行时配置中，分享插件请求 core 1.0，统计插件通过 adapter 请求 core 2.0。假设没有强制版本、严格约束或替换规则。

~~~mermaid
flowchart TD
 A[app] --> B[分享插件]
 A --> C[统计插件]
 B -->|请求 1.0| D[同一模块 core]
 C --> E[adapter]
 E -->|请求 2.0| D
 D --> F[本例解析为 2.0]
~~~

依赖声明回答“谁请求过什么”，解析报告回答“这个配置最终选中了什么”。AAR 还可以带入 AndroidManifest、资源和本地库。它被解析进来不代表原始 aar 文件会原样躺在 APK 里。

## 二、先确认实际运行的 Gradle 工程 · 20 分钟

从第 83 课的 UAT 日志找运行 Gradle 的工作目录、包装脚本、模块名和任务名。UE 生成工程常位于 Intermediate/Android 下，按本次架构和日志路径进入。以下在 Windows 命令提示符执行，假定模块为 app，实际变体为 debug。使用项目生成的 wrapper，并沿用构建机的 JDK 和必要环境。解析依赖可能访问项目配置的仓库。

~~~bat
gradlew.bat --version
gradlew.bat projects
gradlew.bat :app:dependencies --configuration debugRuntimeClasspath
gradlew.bat :app:dependencyInsight --dependency com.example:core --configuration debugRuntimeClasspath
~~~

坐标请换成错误里真实的 group 和 module。若失败任务是 release 或带 flavor 的变体，先列出 :app:dependencies，对照确实存在的配置名。UE 的 Development、Shipping 与 Android 变体是两套命名体系，不要只按字面映射。

| 报告线索 | 下一步 |
|---|---|
| 1.0 指向 2.0 | 查 Selection reasons 和请求路径 |
| 某项 FAILED | 先查仓库、坐标和访问错误 |
| 没有目标模块 | 核对变体、编译或运行配置、本地 files 依赖 |
| 同时出现重复类错误 | 查不同坐标或本地包是否内嵌了同一类 |

## 三、反查 UE 里真正的修改位置 · 15 分钟

从 UEDeployAndroid 搜 Gradle 工程生成和插件注入位置，再搜插件的 AARImports、buildGradleAdditions 和本地库复制规则。将解析报告里的第一个直接依赖与生成的 build.gradle 对照。生成目录是取证点，持久修改应回到项目插件、受控模板或依赖声明。

若两个不同的 AAR 都把同一份辅助库打入自己的 classes.jar，Gradle 的同坐标版本选择无法自动拆开它们。反过来，同模块请求 1.0 和 2.0 也不能直接推导出 APK 内有两份重复类。先区分这两类问题，再决定统一 SDK 版本还是更换供应方包。

## 四、做一次只改一个入口的对照 · 15 分钟

打开[交互实验](../../demos/advanced/086-gradle-dependency.html)，让两个插件都启用，再关闭统计插件。教学数据设定 core 1.0 要求 API 28，2.0 要求 API 31。观察应用下限为 28 时，哪条路径引发冲突。提高应用下限会让条件满足，但改变了可安装范围。

在隔离分支上保留修改前后的同变体报告、合并清单结果和低版本机测试。不要把强制降级当成兼容证明，高版本调用方可能依赖新增方法。若库版本已统一，最终 Manifest 仍有一个陌生字段，下一课继续追 UPL 和清单合并。

## 资料与验证范围

[Android 依赖解析](https://developer.android.com/build/gradle-dependency-resolution) · [Gradle 依赖报告](https://docs.gradle.org/current/userguide/viewing_debugging_dependencies.html) · [UE 插件语言](https://dev.epicgames.com/documentation/unreal-engine/using-the-unreal-plugin-language-for-mobile-projects-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 插件写进了 XML，为什么最终清单里没有？](087-android-upl-manifest.md) · [返回目录](../README.md)
