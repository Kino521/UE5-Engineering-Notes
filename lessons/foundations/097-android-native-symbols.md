# 第 97 课 · 崩溃栈只有 so 名和 pc，怎么回到自己的 C++？

[目录](../README.md) · [上一课](096-android-logcat.md) · [离线实验](../../demos/advanced/097-android-native-symbols.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

测试发来一张截图，最后两行只看得见 libUnreal.so 和十六进制地址。你拿今天早上的符号一查，工具吐出了一个很像真的函数名。但昨晚打包后有人重链了一次。函数名能读，不代表它属于崩溃的那份机器码。

![符号文件与故障模块必须配对](../../assets/advanced/097-android-native-symbols.svg)

## 一、先把现场保存完整 · 15 分钟

从第 96 课的原始记录里保留崩溃区块开头的星号分隔行、ABI、进程与线程、信号、Abort message、backtrace 以及各模块的 BuildId。ndk-stack 解析日志时会寻找起始标记。复制到只有三行地址，工具可能找不到入口。

| 证据 | 能判断什么 | 暂时不能判断什么 |
|---|---|---|
| Java FATAL EXCEPTION | 先读异常类型和 cause 链 | 不能直接拿 Java 行号跑原生符号化 |
| SIGABRT | 查终止消息、断言和调用者 | 不能只看 libc 顶层断定系统有错 |
| SIGSEGV | 查故障地址、访问现场和对象寿命 | 不能只凭一个地址确定根因 |
| 无终止记录但界面不动 | 补查线程状态和 ANR | 不能直接归为原生崩溃 |

## 二、先验身份，再喂给工具 · 20 分钟

第 88 课已经定位实际交付的 ABI 拆分包。找到同一轮构建归档的未剥离共享库和对应源码提交。以下例子假设 Windows、arm64-v8a、NDKROOT 已指向本轮工具链。库名以自己的崩溃记录为准。

~~~powershell
$Tools = Join-Path $env:NDKROOT 'toolchains\llvm\prebuilt\windows-x86_64\bin'
$Symbols = '.\Build097\symbols\arm64-v8a'
& "$Tools\llvm-readelf.exe" -n "$Symbols\libUnreal.so" |
    Select-String 'Build ID'
~~~

比对崩溃模块和符号库的 Build ID，同时核对架构。若没有 Build ID，回到构建归档查可验证的制品对应关系。相同文件名、版本号甚至相同源码提交都不能单独证明二进制匹配。不要拿重新编译出来的文件碰运气。

~~~powershell
& "$env:NDKROOT\ndk-stack.cmd" -sym $Symbols -dump .\crash097.txt
~~~

把原始记录和输出分开保存。-sym 指向含匹配库的目录。若插件是单独的 so，需要该模块自己的匹配符号。若代码静态链接进游戏库，就沿最终链接产物查。同一份 APK 中抽出的已剥离库未必有完整行号信息。

## 三、别在栈顶停下 · 15 分钟

~~~mermaid
flowchart TD
 A[找到故障线程] --> B{模块身份吻合吗}
 B -->|否| C[回查构建归档]
 B -->|是| D[按模块解析调用栈]
 D --> E{是否有项目帧}
 E -->|有| F[打开对应提交和调用者]
 E -->|无| G[补符号并查终止消息]
 F --> H[还原对象和线程前置条件]
~~~

假设符号结果指向第 72 课的图标回填。打开当时的 UBagEntry 回调，核对完成线程、行绑定代次和 Icon 的有效性。若栈顶是断言处理，可在 Runtime/Core 下搜索 FDebug::CheckVerifyFailed，沿调用者回到触发条件。优化和内联会改变行号与栈形态，先形成能复现的假设。

## 四、做一次符号归档演练 · 15 分钟

打开[交互实验](../../demos/advanced/097-android-native-symbols.html)，尝试“同架构不同构建”和“身份一致但无行号”。这两种缺口需要不同的下一步。模型只模拟选择过程，不解析真实地址。

在自己的历史测试崩溃记录中挑一个已知问题，使用匹配的归档核对项目函数、源码版本和触发步骤。没有现成记录时先做符号身份核对，不需要故意制造崩溃。若只有卡死、没有任何终止信号，下一课改看系统等待链。

## 资料与验证范围

[ndk-stack](https://developer.android.com/ndk/guides/ndk-stack) · [原生崩溃记录](https://source.android.com/docs/core/tests/debug/native-crash) · [UE Android Studio 调试](https://dev.epicgames.com/documentation/unreal-engine/debugging-unreal-engine-projects-for-android-using-android-studio)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 游戏没崩，系统为什么说应用无响应？](098-android-anr.md) · [返回目录](../README.md)
