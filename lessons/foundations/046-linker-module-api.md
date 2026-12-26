# 第 46 课 · 声明和实现都有，链接器为什么还说找不到？

[目录](../README.md) · [上一课](045-unity-pch-iwyu.md) · [离线实验](../../demos/advanced/046-linker-module-api.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 45 课的 Panel.cpp 终于能单独编译。链接阶段却出现 unresolved external symbol，后面跟着 BagScore(int, int)。你在代码库一搜，文件里明明就有个叫 BagScore 的函数。

先做一个实验。把实现的第一个参数改成 long，保留头文件里的 int。为什么这份实现自己竟然还能编过？

![同名函数与同一个符号](../../assets/advanced/046-linker-module-api.svg)

## 一、链接器需要的是同一个符号 · 10 分钟

在本课的普通 C++ 实验中，头文件告诉调用者存在 int BagScore(int, int)。调用者生成的目标文件会引用对应符号。实现文件若写成 int BagScore(long, int)，它可能只是定义了另一个合法重载。编译器没有义务在这一份源文件里找到所有函数的实现。

~~~cpp
// BagScore.h
int BagScore(int Base, int Extra);

// Score.cpp，包含上面的头后定义了另一个重载
int BagScore(long Base, int Extra)
{
    return static_cast<int>(Base) + Extra;
}
~~~

函数看起来像，参数类型却不同。即便某个平台上 long 和 int 的宽度相同，它们依然是不同的 C++ 类型。对非模板普通函数，单独改变返回类型也不能构成合法重载，不能用这个例子去推断所有签名错误都会延迟到链接时。

## 二、拿到一份失败的证据 · 15 分钟

运行 [build_probe.py](../../demos/advanced/build_probe.py)。它会生成 C++17 文件并在临时目录编译。标号 46 的几步把同一个调用方配给三种提供方。

| 参与链接的目标文件 | 实现 | 预期 |
| --- | --- | --- |
| 只有 Game.o | 没有提供方 | 失败 |
| Game.o 加 Score.o | 正确的 int、int 版本 | 链接成功，程序校验 42 + 8 等于 50 |
| Game.o 加重新生成的 Score.o | 只有 long、int 版本 | 两个文件都编过，仍然链接失败 |

要直接看符号，可以在 Linux 空目录单独做以下练习。全部命令只操作当前练习目录，先确认没有同名文件。

~~~bash
printf '%s\n' 'int BagScore(int,int);' > BagScore.h
printf '%s\n' '#include "BagScore.h"' 'int main(){return BagScore(42,8)==50?0:1;}' > Game.cpp
printf '%s\n' '#include "BagScore.h"' 'int BagScore(long a,int b){return a+b;}' > Score.cpp
g++ -std=c++17 -c Game.cpp Score.cpp
nm -C Game.o Score.o
~~~

在这个实验中通常能看到 U 对应尚未解析的 BagScore(int, int)，T 对应提供方定义的 BagScore(long, int)。把实现的 long 改回 int，再编译、比较符号，最后用 `g++ Game.o Score.o -o game` 链接。-C 让工具把修饰名还原成人能读的形式。不同架构和目标格式可能有不同输出。

## 三、回到 UE，多了一扇模块边界 · 15 分钟

第 41 课的 BagScore.h 用 BAGRULES_API 修饰公共函数。为什么仅仅把头放在 Public 还不够？编译消费者时它要能读到声明。若提供方和消费者属于不同动态库，提供方还得把相应符号暴露给外部，消费者也要有对应链接输入。

~~~cpp
// BagRules/Public/BagScore.h
namespace BagLab
{
    BAGRULES_API int32 Score(int32 Base, int32 Extra);
}
~~~

| 构建视角 | 观察什么 |
| --- | --- |
| 编译模块化提供方 BagRules | API 宏是否变成平台的导出标记 |
| 编译模块化消费者 BagGame | API 宏如何表达导入，消费者是否依赖提供方 |
| 单体构建 | 宏通常为空，仍需准确匹配的定义参与最终链接 |

这解释了某些“一个目标成功，另一个目标失败”的案例。不要把 Editor 永远等同于动态库，把 Android 永远等同于单体。先查目标实际 LinkType、平台和命令行。若失败的是普通全局辅助函数，还应检查是否放进匿名命名空间或被 static 限制在实现文件内部。

## 四、沿真实构建产物定位 · 15 分钟

1. 从首条 LNK2019、LNK2001 或 undefined symbol 开始，保留调用者和被引用的完整符号。核对命名空间、类名、参数类型、引用、成员函数末尾的 const。别只搜函数短名。
2. 在 Engine/Source/Programs/UnrealBuildTool 内搜 UEBuildModule、SetupPublicCompileEnvironment 和 _API。找到本地版本构造模块定义的位置，对比提供方与使用方的编译响应文件。继续查平台头中的导入导出宏。
3. 搜 UEBuildBinary 与当前平台工具链的 LinkFiles 或同等链接入口。查链接响应文件中是否包含目标对象、静态库或导入库。只有头文件目录不能给链接器提供定义。
4. Windows 的开发者命令行可用 `dumpbin /symbols` 看 obj，`dumpbin /exports` 看 DLL。Android 先取同一 ABI、同一构建批次的未剥离中间文件，用 NDK 的 llvm-nm -C 查看。动态导出表只包含部分符号，不能因为发布包已剥离而断言源码没编译。

若发现符号在错误的目标或平台库里，回到第 43 课检查条件分支。若链接失败提示的是重复定义，则反向查是否在公共头中定义了非 inline 的普通函数，不能套用缺符号的修法。

## 五、做四轮只改一项的对照 · 10 分钟

打开[交互实验](../../demos/advanced/046-linker-module-api.html)。默认模型假设调用方已通过编译，目标是一个跨模块调用。先移除提供方输入，再恢复并切换错误签名，最后只关闭导出，比较两种链接方式。

~~~mermaid
flowchart TD
    A["调用方存在未解析引用"] --> B{"提供方参加这次链接了吗？"}
    B -->|否| C["查目标和模块依赖"]
    B -->|是| D{"定义与引用完全匹配？"}
    D -->|否| E["核对签名和编译条件"]
    D -->|是| F["查跨库可见性和实际导入库"]
~~~

**验收**　给出一对真实或练习符号，说明它们在哪个文件里，哪一项改动使链接恢复。编译和链接完成后，模块仍可能在启动时没有执行。下一课沿 StartupModule 检查运行时加载。

## 资料与验证范围

[模块 API 导出规则](https://dev.epicgames.com/documentation/unreal-engine/module-api-specifiers-in-unreal-engine) · [模块依赖](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-modules) · [目标规则](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-build-tool-target-reference)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 点了三次 Play，StartupModule 应该执行几次？](047-startup-module-count.md) · [返回目录](../README.md)
