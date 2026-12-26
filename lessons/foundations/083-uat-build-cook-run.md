# 第 83 课 · 打包显示成功，手机上为什么还是昨天的背包？

[目录](../README.md) · [上一课](082-android-device-profile.md) · [离线实验](../../demos/advanced/083-uat-build-cook-run.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 82 课改了设备配置。今天又换了药水贴图，给 C++ 日志加了版本标记。构建机一片绿色，手机上日志是新的，图标却还是旧的。三个改动走的生产路径不同，先把它们分开追踪。

![分别追代码、资源和配置](../../assets/advanced/083-uat-build-cook-run.svg)

## 一、从手机往回找 · 10 分钟

先记录手机实际运行的包名和版本，再找这次部署选中的文件。若归档目录里放着多个旧包，只看文件夹的更新时间很容易认错。下面以常规本地 Android Development 构建为例。

| 阶段 | 它要解决的问题 | 本次该找什么 |
|---|---|---|
| Build | 生成目标程序 | 游戏目标、架构、编译或复用记录 |
| Cook | 把资源转换为目标平台可用数据 | 药水资产包名、目标平台、是否纳入 |
| Stage | 收集运行和打包所需文件 | 收集清单、配置、容器输入 |
| Package | 生成平台交付产物 | Gradle 任务、APK 或 AAB 路径 |
| Archive | 把制品收进指定位置 | 归档目录与构建号 |
| Deploy / Run | 安装并启动 | 实际设备、包名和启动日志 |

这些是职责划分。Cook 可能复用结果，Stage 可能生成容器，平台步骤也可能交错。Archive 完成不意味着手机已经更换版本。

## 二、沿一条命令进入源码 · 20 分钟

Windows 下从引擎根目录运行帮助命令。再从编辑器打包日志找到自己项目真实的 BuildCookRun 参数，保留原始顺序，分享前去掉凭据和机器路径。

~~~bat
Engine\Build\BatchFiles\RunUAT.bat BuildCookRun -Help
~~~

在 Engine/Source/Programs/AutomationTool 搜 BuildCookRun.Automation.cs，找到 ExecuteBuild、项目参数构造与后续调用。逐一标出本分支如何判断 Build、Cook、Stage、Package、Archive 是否执行。再跟到 Project.Cook 和 Project.CopyBuildToStagingDirectory，观察选择的平台、目标和输入清单。AutomationTool 组织任务，C++ 编译细节继续追 UnrealBuildTool，资源转换则看 Cook 命令行及其日志。

下面是教学用参数组合，替换项目路径和独立输出目录。先确认本分支帮助支持对应选项，命令不含安装和启动。

~~~bat
Engine\Build\BatchFiles\RunUAT.bat BuildCookRun ^
 -project="D:\Lab\BagGame.uproject" -platform=Android ^
 -clientconfig=Development -cookflavor=ASTC ^
 -build -cook -stage -pak -package -archive ^
 -archivedirectory="D:\LabOutput\Run083" -utf8output
~~~

项目原有的 IoStore、分包和平台设置仍需一起检查。不能只看到 -pak 就断定全部资产都在单一 pak 中。

## 三、做三支独立探针 · 20 分钟

在游戏启动处打印一条仅供测试的代码标记，给测试地图直接引用的图标画一个显眼角标，再在第 53 课的配置字段填入容易辨认的合法值。每次只改变一项。

~~~mermaid
flowchart TD
 A[确认安装版本] --> B{代码标记正确吗}
 B -->|否| C[核对目标和实际安装文件]
 B -->|是| D{图标和配置都正确吗}
 D -->|仅图标旧| E[查 Cook 收录和运行时资源来源]
 D -->|仅配置旧| F[查 Stage 和配置覆盖]
 D -->|均正确| G[保存本轮证据]
~~~

对图标沿长包名查 Cook 记录与容器清单，再打印运行时实际加载路径。对配置比较源文件、收集结果和运行时有效值。若包内都正确，还要检查旧补丁和存档覆盖，先记录现状，避免清理后丢失复现条件。

## 四、练习定位第一处断点 · 15 分钟

打开[交互实验](../../demos/advanced/083-uat-build-cook-run.html)，让代码保持新版、资源停在旧版，再切换部署选择。模型把收集和打包合成一个阶段。把三组标记逐级记录下来，说明为什么一次成功退出只能证明所请求的流程完成。

如果连 Build 都没进入，日志已经提示 Android SDK 不合格，下一课先查是谁决定这台机器可以参与构建。

## 资料与验证范围

[构建操作](https://dev.epicgames.com/documentation/unreal-engine/build-operations-cooking-packaging-deploying-and-running-projects-in-unreal-engine) · [Android 打包](https://dev.epicgames.com/documentation/unreal-engine/packaging-android-projects-in-unreal-engine)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · Android Studio 能编译，为什么 UE 说 SDK 不可用？](084-turnkey-toolchain.md) · [返回目录](../README.md)
