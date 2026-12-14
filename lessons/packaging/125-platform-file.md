# 第125课 · PlatformFile：为什么 UE5 不直接使用操作系统文件接口？

2026-12-14 · Pak 专项 01/10 · 面向 UE5.8 · 75分钟 · 提前发布

## 一、从工程问题出发

Android 游戏读取配置文件时，原始安装资源、补丁 Pak 和外部调试文件可能各有一个版本。业务代码希望保持不变，但不同来源的优先级必须由明确的文件系统规则决定，而非假设外部文件天然覆盖 Pak。

直接 fopen 只能访问操作系统可见的文件，不能理解 Pak 内部路径、索引、压缩和补丁优先级。若每个业务模块都自行实现这些功能，资源加载、配置和工具代码会重复依赖容器格式。

核心概念：文件访问意图与存储实现分离。与第122课 RHI 的抽象思想相似，但 PlatformFile 还允许链式包装。

## 二、系统边界与调用链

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

## 三、C++ 实验：打印真实文件系统链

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

## 四、源码阅读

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

## 五、工程排错：挂载成功但资源未更新

自拟复现场景，非实测事故。按层检查：当前文件系统链是否有 PakFile；目标 Pak 是否已挂载；MountPoint 是否正确；PakOrder 是否符合预期；新增资产是否可发现；Package Loader 是否走 IoStore；旧 UObject 是否仍在内存中。

挂载成功不等于目标文件读取成功，更不等于新 UObject 加载成功。不要把传统 Pak 的 OpenRead 当作所有 IoStore Package 的必经路径。

## 六、最小文件读取验证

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

## 七、复盘与时间分配

15分钟设计动机、15分钟 IPlatformFile、10分钟管理器、15分钟调用链、15分钟实验、5分钟复盘。

1. 为什么不直接使用 fopen？
2. 为什么 GetPlatformFile 不一定返回 PakFile？
3. 包装层顺序会影响什么？
4. Mount 成功为何不代表资源更新？
5. IoStore 是否必经传统 Pak OpenRead？

## 八、官方资料入口

以下为待逐一在线核实的 Epic API 导航链接，尚未确认 5.8 页面及专项视频，不将其标为已核实：

- [IPlatformFile](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/IPlatformFile)
- [FPlatformFileManager](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/FPlatformFileManager)
- [FPakPlatformFile](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/PakFile/FPakPlatformFile)
- [FFileHelper](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/FFileHelper)
- [IFileHandle](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/Core/IFileHandle)

下一课：Pak 文件内部结构与索引，FPakInfo、FPakEntry、FPakFile。渲染专题暂缓，专项结束后再衔接。
