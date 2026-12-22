# 第 125 课 · 假如让你从零发明 Pak

[Pak 路线](PAK_SERIES.md) · [← 124](../rendering/124-gpu-upload-dynamic-buffer.md) · [126 →](126-pak-format-index.md)

UE 5.8 · Pak 连载 1/10 · 含实验约 80 分钟

假设今天轮到你负责一个手游的版本发布。游戏有 50 GB，构建目录里散着 30 万个文件。发行同事提了个要求。

> 能不能把这些文件合起来发？还有，今天下午改了登录界面上的版本号，别漏掉。

你看了一眼。`Version.txt` 里只有一行 `Version=1`。按 ASCII 编码，不带换行，恰好 9 个字节。

我们就跟着这 9 个字节，看看一个游戏引擎得做多少事。

## 先把文件粘起来

拿一份 6 字节的假图片数据，一份版本配置，再加 4 字节的假音频数据。你把它们依次写进 Game.pak。先别管 UE 的格式，看看自己的第一版能不能工作。

![谁负责把文件名变成一段字节？](125-design.svg)

*句柄从 0 开始计数，配置却从容器的第 6 字节偏移处开始。*

现在，把打包程序关掉。假设你是另一位同事，拿到这 19 个字节，怎么知道音频从哪儿开始？

你当然可以搜 BEEP。下一版音频换成别的内容呢？

于是你给打包程序加了一张表。

| 名字 | 从哪里开始 | 取多少字节 |
| --- | ---: | ---: |
| Hero.bin | 0 | 6 |
| Version.txt | 6 | 9 |
| Login.bin | 15 | 4 |

这张表，就是我们自己发明的第一版索引。先借用一张纸保存它，下节课再想办法把它装进包里。

## 现在，登录界面坏了

同事的代码一直在打开 `Content/Version.txt`。你交付的目录里只剩 Game.pak。直接走操作系统的文件接口，它自然找不到那份独立的文本。

你准备交给他一个新函数，叫 ReadFromPak。他看完问了一句。

> 我在编辑器里改完文案也得重新打包，才能看效果吗？

这句话把我们刚才的方案推翻了一半。开发时想直接读散文件，发布后想从容器取同一份内容。你可以让登录界面写个 if。等音频、字体、脚本也都写完这个 if，测试又提了一个要求，要统计每个文件被打开多少次。

这次你愿意再改多少个模块？

## 试着只改一个地方

我们让业务保留“打开某个名字”这个动作。先给它一个能读磁盘的对象，后来换成一个懂 Pak 的对象。再往前走半步，**让懂 Pak 的对象也拿着原来的磁盘对象**。

为什么要留着它？想一想，Game.pak 本身也是个文件。负责解释索引的那一层，还得找人帮它读出容器的字节。

```mermaid
flowchart TD
 UI["登录界面请求 Version.txt"] --> Count["可选的计数层"]
 Count --> Pak["Pak 层查表"]
 Pak -->|命中| Slice["给调用者一个逻辑文件句柄"]
 Slice -->|需要容器字节| Disk["下层文件接口"]
 Pak -->|未命中且允许回退| Disk
 Disk --> File["磁盘上的容器或散文件"]
```

现在你可以回答测试同事了。把计数层放在最上面，统计业务打开了多少次。移到 Pak 层下面，统计经过那里的底层打开动作。两种放法都合理，数字却可能相差很大。容器读句柄可以复用，打开十个逻辑文件未必重新打开十次容器。

## 给配置文件单独开一扇窗

想象音频和登录页同时打开同一个容器。登录页刚把光标移到 6，音频线程就把光标推到了 15。两边的偏移计算都对，读出的内容还能错。给每次打开保留独立的逻辑位置，可以让上层继续按普通文件的方式工作。底层若共用可变光标，还需要同步、独立读者或按偏移读取。

**纸上推演**　以下是教学记录或伪代码。

~~~text
open("Version.txt") → view(base=6, length=9, cursor=0)
seek(8)            → cursor=8
read(1)            → body[6+8] = "1"
read(1)            → 已到视图末尾，不能把音频的 B 交给调用者
~~~

### 从顶层到下一层，哪一个对象真正创建了这次返回的句柄？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'IPlatformFile|OpenRead|GetLowerLevel' Runtime/Core/Public/GenericPlatform Runtime/PakFile
~~~

从 Core 的 `IPlatformFile::OpenRead` 跟进实际虚函数。先看返回的 `IFileHandle` 由谁创建，再进 `Size`、`Seek` 和 `Read`。如果句柄报告 19，业务就看见了整个容器。对这份配置，它应该只看见 9。UE 的真实 Pak 还要处理条目头和压缩，不能直接套用这里的加法。

**断点记录**　记录顶层类型、句柄类型与逻辑长度。

**反例实验**　在同一线程交替操作两个独立打开的配置句柄。A 定位到 8，B 定位到 0，依次各读一字节，应得到 `1` 与 `V`。若两个结果都跟最后一次 Seek 走，先查是否误用了同一个句柄。

## 这时再看 UE 的接口

打开 `GenericPlatform/GenericPlatformFile.h`，先沿着 `IPlatformFile::OpenRead` 的返回类型看一眼。调用者拿到一个 `IFileHandle`。现在问个具体的问题，**登录界面对这个句柄执行 Seek(0)，应该读到 A 还是 V？**

<details>
<summary>想好以后再看</summary>

应该是 V。登录界面的零点在配置开头。对我们这个无压缩、无额外头部的小容器，底层地址是 6 + 0。若你看到 A，说明容器的坐标泄漏到了文件接口。若继续读到了 BEEP，说明句柄又漏掉了长度边界。真实 Pak 的头部、压缩和加密会改变底层映射。

</details>

在 IDE 里顺着 `FPlatformFileManager::Get().GetPlatformFile()` 取得活动入口，再用 `GetLowerLevel()` 沿链往下走。逐层实现相同接口、添加行为并转交请求，这就是装饰器模式在这里的用处。你本机可能没有图里的计数层，甚至不一定启用了 Pak 层。

今天下机前，把打印链的代码跑一次。最值得记下的是你原本以为会出现、实际却没出现的那一层。

**还有一个没解决的问题。** 刚才那张纸还在你桌上。玩家只下载了 Game.pak，手机到哪里去拿这张表？

---

## 源码地图与上机实验

打印文件链，再对比两种读取入口。先用 20 分钟读故事，20 分钟跟源码，35 分钟实验，最后 5 分钟复述判断依据。

> 故事与数字用于教学推演，玩具容器只演示原理。下列实验沿用独立 UE 工程和各自的文件名，未在 UE 或 Android 真机上运行。图示表达职责与预期路径，项目分支的实际调用栈需本地核对。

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

<details>
<summary>上机实操 · 完整步骤、命令和代码</summary>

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

</details>

<details>
<summary>展开 Epic 官方资料与版本说明</summary>

已核对 UE 5.8 的 IPlatformFile 和 FPakPlatformFile 页面。其余为导航入口，未核实匹配的专项视频。

- [IPlatformFile](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IPlatformFile?application_version=5.8)
- [FPlatformFileManager](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FPlatformFileManager?application_version=5.8)
- [FPakPlatformFile](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile?application_version=5.8)
- [FFileHelper](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FFileHelper?application_version=5.8)
- [IFileHandle](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/IFileHandle?application_version=5.8)

</details>

---

**带走一个问题**　在没有纸质索引的另一台机器上，谁还知道 6 和 9？

[配套 Python 练习](pak_walk.py) · [Pak 路线](PAK_SERIES.md) · [← 124](../rendering/124-gpu-upload-dynamic-buffer.md) · [126 →](126-pak-format-index.md)
