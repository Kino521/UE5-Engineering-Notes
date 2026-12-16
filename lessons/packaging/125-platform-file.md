# 第 125 课 · PlatformFile · 同一份配置，为什么换个读取入口就找不到了？

[十课路线与实验记录](PAK_SERIES.md) · [上一课](../rendering/124-gpu-upload-dynamic-buffer.md) · [下一课](126-pak-format-index.md)

UE 5.8 · Pak 专项 01/10 · 80 分钟 · 初版 2026-12-14 · 2026-12-16 架构推导版

> 自建 Android 补丁案例。下文按工程约束推演设计，图示为职责和预期时序。官方资料与核实范围见第十节。未逐行验证项目分支实现，未编译示例或实测设备。各课实验项目相互独立。

## 一、同一份配置，为什么换个读取入口就找不到了？（5 分钟）

你把渠道配置放进补丁。工具能列出它，手机上的原生文件读取却失败。先问一个容易被忽略的问题，业务交给系统的是磁盘文件名，还是一个需要由容器解释的逻辑地址？

先写下你的预测，再列出一个足以推翻它的观察结果。本课最终需要交出**活动链与实际读取入口**。

## 二、如果由你从零实现（5 分钟）

写一个 ReadConfig，先试外部目录，再试安装目录。只要两处都是普通文件，这个办法就能工作。现在策划要求把一千份配置合成一个文件。操作系统能打开这个大文件，谁来解释里面的一千个名字？

## 三、让最小方案遇到反例（5 分钟）

把解包逻辑塞进 ReadConfig 也行。第二天音频、字体、脚本各写了一遍，补丁优先级一改就出现四种结果。换一个分工，让业务只提出打开请求，容器层解释名字，底层提供容器的字节。外部调试配置是否优先仍由项目明确规定。

## 四、UE 把决定权交给谁？（8 分钟）

从文件管理入口拿到 IPlatformFile 引用后，先读接口的约定，再看动态类型。一个对象既能接受打开请求，又能把请求交给下层。正是这个双重角色，让业务在没有 Pak 层的环境中仍可使用相同的调用形式。

## 五、核心类关系（5 分钟）

```mermaid
flowchart TD
 A["FPlatformFileManager"] -->|"取得活动入口"| B["IPlatformFile"]
 C -->|"实现文件接口并可包装下层"| B
 C["FPakPlatformFile"]
```

## 六、源码精读（15 分钟）

依次检索 `FPlatformFileManager::Get().GetPlatformFile()` 与 `GetLowerLevel()`。第一个调用拿到当前入口。第二个调用沿包装关系向下走。遍历只说明安装了哪些层。要证明某次打开命中了哪层，还要在 OpenRead 路径检查实际返回。若把链尾永久存成全局入口，之后增加的包装层就可能被绕过。

在本地源码旁记三行笔记，分别写出输入从哪来、哪条分支改变结果、调用者如何处理失败。下方展开后按需阅读，时间已计入本节。

<details>
<summary>展开技术详解、源码路径与工程排错</summary>

### 系统边界与调用链

```mermaid
flowchart TD
 A[业务代码] --> B[FFileHelper / IFileManager]
 B --> C[FPlatformFileManager]
 C --> D[顶层 IPlatformFile]
 D --> E[可选包装层]
 E --> F[FPakPlatformFile]
 F -->|命中| G[Pak 内部文件]
 F -->|未命中且允许回退| H[LowerLevel]
 H --> I[物理文件系统]
 I --> J[操作系统]
```

这是传统文件访问的概念图，不是固定调用栈。IoStore Package I/O 需要另行研究。

| 类型 | 职责 |
| --- | --- |
| FFileHelper | 常用文件读写辅助 |
| IFileManager | 较高层文件管理 |
| FPlatformFileManager | 管理文件系统链 |
| IPlatformFile | 文件操作抽象 |
| FPakPlatformFile | Pak 文件访问 |
| IFileHandle | 已打开文件的读写 |

IPlatformFile 定义 FileExists、OpenRead、OpenWrite、FileSize 等操作。具体实现决定文件来源。链式包装接近装饰器模式：包装层可以增加能力并按规则转交下层。代价是查找顺序、路径映射、回退限制及生命周期变得复杂。

GetPlatformFile 返回顶层，不保证是 PakFile；不要未经检查强制转换。GetLowerLevel 可遍历链；FindPlatformFile 可按名称查找。

### 源码阅读

以下为建议导航，尚未直接核对本地 UE5.8 私有实现：

| 相对于 Engine/Source/Runtime 的路径 | 阅读入口 |
| --- | --- |
| Core/Private/Misc/FileHelper.cpp | LoadFileToString |
| Core/Public/HAL/FileManager.h | IFileManager |
| Core/Private/HAL/FileManagerGeneric.cpp | CreateFileReader |
| Core/Public/HAL/PlatformFileManager.h | GetPlatformFile |
| Core/Public/HAL/PlatformFile.h | IPlatformFile |
| PakFile/Public/IPlatformFilePak.h | FPakPlatformFile |
| PakFile/Private/IPlatformFilePak.cpp | OpenRead |

追踪 LoadFileToString → CreateFileReader → 文件系统 OpenRead → IFileHandle → 字节转字符串。具体重载及中间层以实际分支为准。

### 工程排错：挂载成功但资源未更新

自拟复现场景，非实测事故。按层检查：当前文件系统链是否有 PakFile；目标 Pak 是否已挂载；MountPoint 是否正确；PakOrder 是否符合预期；新增资产是否可发现；Package Loader 是否走 IoStore；旧 UObject 是否仍在内存中。

挂载成功不等于目标文件读取成功，更不等于新 UObject 加载成功。不要把传统 Pak 的 OpenRead 当作所有 IoStore Package 的必经路径。

</details>

## 七、把一次请求按时间展开（5 分钟）

```mermaid
sequenceDiagram
    participant A as 业务
    participant B as 活动文件接口
    participant C as 容器或下层
    A->>B: OpenRead 逻辑路径
    B->>C: 按本次规则查询
    C-->>B: 查询结果
    B-->>A: 返回句柄或失败
```

命中时和允许回退时分别画一次，标出哪次会继续向下。

## 八、工程实验（22 分钟）

测试对象为ProjectContentDir 下的独立测试文本。

| 轮次 | 操作 |
| --- | --- |
| A | 普通文件可见时记录活动链、打开结果和正文 |
| B | 保持逻辑路径和内容，改成仅在已挂载 Pak 内提供，移除测试目录中的同名散文件 |

**如何判读**　若两组都由活动接口读到相同字节，却只有散文件能经原生路径读取，就说明虚拟路径解析起了作用。原生对照须用可访问的绝对物理路径，先排除 Android 沙箱和相对目录差异。

### C++ 实验：打印真实文件系统链

在独立测试工程 BeginPlay 调用：

```cpp
#include "CoreMinimal.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformFile.h"

void DumpPlatformFileChain()
{
    IPlatformFile* Current =
        &FPlatformFileManager::Get().GetPlatformFile();
    int32 Depth = 0;
    while (Current)
    {
        UE_LOG(LogTemp, Display, TEXT("Depth=%d Name=%s"),
            Depth++, Current->GetName());
        Current = Current->GetLowerLevel();
    }
}
```

在 Editor、Windows Development 包及 Android Development 包分别观察。可能看到 PakFile 和物理文件层，具体名称与顺序以运行日志为准。只观察，不替换运行中的文件系统。

```cpp
IPlatformFile* PakFile =
    FPlatformFileManager::Get().FindPlatformFile(TEXT("PakFile"));
UE_LOG(LogTemp, Display, TEXT("PakFile exists: %s"),
    PakFile ? TEXT("Yes") : TEXT("No"));
```

### 最小文件读取验证

```cpp
#include "CoreMinimal.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformFile.h"

void TestPlatformFile()
{
    const FString Path = FPaths::ProjectSavedDir() /
        TEXT("PlatformFileTest.txt");
    IPlatformFile& PF =
        FPlatformFileManager::Get().GetPlatformFile();
    const bool bExists = PF.FileExists(*Path);
    FString Content;
    const bool bLoaded =
        FFileHelper::LoadFileToString(Content, *Path);
    UE_LOG(LogTemp, Display, TEXT("Exists=%d Loaded=%d Content=%s"),
        bExists, bLoaded, *Content);
}
```

先在实际 Saved 目录写入无敏感信息的测试文本，再运行。预期存在且可读时两个布尔值为真，内容一致。Android 需确认应用访问权限和实际路径。实验未经编译或真机运行。

## 九、换一个条件再想一次（6 分钟）

**如何证明当前业务使用了你打印出来的那条链？**

<details>
<summary>先写下判断，再展开参考答案</summary>

在实际打开位置记录入口地址和调用栈。单独打印 FPlatformFileManager 持有的入口证明不了调用者没有传入另一套接口。

</details>

1. 为什么不直接使用 fopen？
2. 为什么 GetPlatformFile 不一定返回 PakFile？
3. 包装层顺序会影响什么？
4. Mount 成功为何不代表资源更新？
5. IoStore 是否必经传统 Pak OpenRead？

## 十、延伸阅读（4 分钟）

已核对 UE 5.8 的 IPlatformFile 和 FPakPlatformFile 页面。其余为导航入口，未核实匹配的专项视频。

- [IPlatformFile](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IPlatformFile?application_version=5.8)
- [FPlatformFileManager](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FPlatformFileManager?application_version=5.8)
- [FPakPlatformFile](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile?application_version=5.8)
- [FFileHelper](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FFileHelper?application_version=5.8)
- [IFileHandle](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IFileHandle?application_version=5.8)

**留给下一课的问题**　接下来，接口接住了请求。一个数 GiB 的文件里，哪几个字节才属于我们？

[十课路线与实验记录](PAK_SERIES.md) · [上一课](../rendering/124-gpu-upload-dynamic-buffer.md) · [下一课](126-pak-format-index.md)
