# 第 126 课 · 30 万个文件，怎么找到那 9 个字节？

[Pak 路线](PAK_SERIES.md) · [← 125](125-platform-file.md) · [127 →](127-pak-platform-file-mount.md)

UE 5.8 · Pak 连载 2/10 · 含实验约 80 分钟

上节课你给手机发了 Game.pak，忘了发那张写着“Version.txt，从 6 开始，读 9 个字节”的纸。

现在给你一次重新制包的机会。你会把表放在文件头，还是文件尾？

## 我先投文件头一票

打开就能读，多方便。我们先给索引留 4 KiB，再依次写入图片、配置和声音。小样运行得很好。

第二天美术资源齐了。假设 30 万条记录平均占 80 字节，光这张表就要 2400 万字节。头部留小了，正文要挪位置。留大了，空隙又浪费空间。

这个设计还能救。可以先扫描一遍输入，提前算大小。也可以在头部只留一个固定长度的位置，最后回去填索引地址。两种方法都可行。

但要是我告诉你，写入过程中才确定压缩后的长度，而且你想一路往后写呢？

## 把最后才知道的事，写在最后

![读者先去文件尾，再回来取正文](126-design.svg)

*写入从左向右，首次定位按右、中、左的顺序进行。图中长度未按比例绘制。*

这里有个小小的设计技巧。表可以一直长，只要读者知道如何找到末尾那段信息。下面的 Python 可以直接运行，最后四字节只属于我们的练习格式。

```python
import json

body = b"ABCDEFVersion=1BEEP"
table = {"Hero.bin": [0, 6], "Version.txt": [6, 9], "Login.bin": [15, 4]}
index = json.dumps(table, separators=(",", ":")).encode("ascii")
pak = body + index + len(index).to_bytes(4, "little")

# 模拟另一个进程。以下只使用收到的 pak。
size = int.from_bytes(pak[-4:], "little")
start = len(pak) - 4 - size
entries = json.loads(pak[start:-4])
offset, count = entries["Version.txt"]
assert start == 19
assert pak[offset:offset+count] == b"Version=1"
print(start, offset, count, pak[offset:offset+count])
```

现在做个小改动。只改表里的 Version.txt 改成 Channel.txt，查找时仍用旧名。你会得到 KeyError。原来的 9 个字节一个都没动。

这就解释了一个常见争论。有人在包里搜到了某段文本，另一个人说运行时找不到文件。两个人的观察完全可以同时成立。

## 先找到表，再相信表里的偏移

如果手机只收到了正文，尾部四字节恰好是 BEEP。把这四字节无条件当长度，读取位置很可能跑到文件开头之前。先验证边界，才能谈随机访问。下面专门给练习格式加两道检查。

**纸上推演**　以下是教学记录或伪代码。

~~~text
require total >= 4
require 0 <= N <= total - 4
indexStart = total - 4 - N
require 0 <= offset <= indexStart
require 0 <= count <= indexStart - offset
~~~

### 一次打开容器和一次查文件，各自需要读哪些信息？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'LoadIndexInternal|FindLocationFromIndex|GetPakEntry' Runtime/PakFile
~~~

在 `PakFile.cpp` 看 `FPakFile` 如何取得 `FPakInfo`，再进 `LoadIndexInternal`。把 `IndexOffset`、`IndexSize` 标在索引那一段。随后对一个已知文件跟进 `Find` 和条目定位，区分索引中的位置、条目所在的容器偏移以及调用者的读位置。查名字并不要求把每份正文都读进内存，代价是必须维护可查找的索引。

**断点记录**　在图上标出表的位置、条目位置和读游标。

**反例实验**　在 Python 样例中把配置长度改成 10。上述边界检查仍会通过，因为 6 + 10 没有越过正文末端。实际会多读一个 `B`。这说明合法的区间也可能描述了错误的内容，业务断言仍要保留。

## 翻开 UE 源码，找三个完全不同的位置

在 `IPlatformFilePak.h` 搜 `FPakInfo::IndexOffset`。它回答索引在容器里的什么地方。再到 `FPakFile::Find` 看名字怎样得到查找结果。若走的是索引定位路径，请在 `GetPakEntry` 附近停下来。

**手里已经有一个 Location 了，为什么还要取 Entry？**

因为这个定位值可能描述条目元数据保存在哪里。运行时还需要恢复条目，才能解释文件数据的位置、长度和压缩信息。拿索引内部定位值直接去磁盘 Seek，相当于把通讯录的行号当电话号码拨出去。

```mermaid
flowchart LR
 A["尾部格式信息"] --> B["找到索引"]
 B --> C["按相对路径查询"]
 C --> D["定位并恢复条目"]
 D --> E["按条目解释文件数据"]
```

练习里把整张 JSON 表一次性解码了。30 万个名字全展开，会占多少内存？如果游戏早就知道自己想打开哪个名字，又有多少时候需要列出整个目录？带着这两个问题去看 PathHashIndex 和目录索引裁剪，你就能理解按名查找和枚举为什么要分别测试。

把下方 UnrealPak 实验跑完后，留下一个包。现在让游戏先启动，再把这个包复制到一个不会自动扫描的目录。**磁盘上多出了一张新表，正在运行的游戏怎么知道？**

---

## 源码地图与上机实验

用 UnrealPak 和自己的小索引对照。先用 20 分钟读故事，20 分钟跟源码，35 分钟实验，最后 5 分钟复述判断依据。

> 故事与数字用于教学推演，玩具容器只演示原理。下列实验沿用独立 UE 工程和各自的文件名，未在 UE 或 Android 真机上运行。图示表达职责与预期路径，项目分支的实际调用栈需本地核对。

### 三个层次

```text
物理 Pak（概念示意，不按比例）
+---------------------------+
| Entry A 记录头 / 数据      |
| Entry B 记录头 / 数据块    |
| ...                       |
| 主索引 / 附加索引          |
| FPakInfo 尾部信息          |
+---------------------------+
```

Epic UE5.8 的 PakFileUtilities 模块列有 WritePakFooter，负责写入尾部索引等数据；FPakFile 文档也将 Info 描述为 trailer。不同格式版本的序列化布局、对齐、附加索引顺序必须以对应源码为准。

| 数据结构 | 问题 | 关键字段/方法 |
| --- | --- | --- |
| FPakInfo | 容器索引在哪里、怎样解释 | Magic, Version, IndexOffset, IndexSize, IndexHash, bEncryptedIndex, EncryptionKeyGuid, CompressionMethods |
| FPakEntry | 单个文件如何存储 | Offset, Size, UncompressedSize, CompressionMethodIndex, CompressionBlocks, Flags |
| FPakFile | 如何查询某个容器中的文件 | Find, HashPath, FindLocationFromIndex, GetPakEntry |

读取者从尾部识别版本，再定位索引。不要用 sizeof(FPakInfo) 当作磁盘长度，官方接口有 GetSerializedSize(InVersion) 与 Serialize(Ar, InVersion)。FPakEntry 同样具有版本相关序列化。

IndexHash 是索引数据的 SHA-1 损坏检测字段，不等于可信发布者签名。加密索引标志和密钥 GUID 也不是密钥本身。第130课再讨论安全边界。

### 设计一个只读检查器时的防御性思维

在确认格式版本后，以 int64 校验范围：Offset >= 0，Size >= 0，Offset <= TotalSize 且 Size <= TotalSize - Offset，避免 Offset + Size 溢出；进一步核对版本规定的尾部、主索引与附加索引边界。此处是通用防御性建议，不是 UE5.8 源码逐行复述。

### FPakEntry 与压缩块

Offset 指文件记录在 Pak 内的位置，Size 与 UncompressedSize 分别描述存储尺寸及解压后的逻辑尺寸。不能直接把 Offset 当作用户数据起点：还要考虑序列化记录头及版本规则。CompressionMethodIndex 指向容器的算法表，而不是任意固定算法编号。FPakCompressedBlock 有 CompressedStart 和 CompressedEnd；官方 FPakInfo 还提供 HasRelativeCompressedChunkOffsets()，所以读取压缩块不能不看版本就当作绝对地址。

假设教学模型中逻辑块大小为 64 KiB，读取区间从 60 KiB 开始、长 8 KiB，那么涉及块0和块1，可能要解压128 KiB 的逻辑内容（若没有缓存且块完整）。读取放大比为16倍；实际物理读取量还取决于压缩后尺寸、缓存、对齐及 I/O 合并。更小块有利于随机读取，更大块可能有利于压缩率。Android 应同时测加载耗时、CPU 解压成本及内存，而非只看 Pak 体积。64 KiB 仅为实验假设，不是对所有项目的默认设置断言。

### 路径查找与目录裁剪

```mermaid
flowchart TD
 A[完整文件路径] --> B[结合 MountPoint 得到相对路径]
 B --> C{可用索引}
 C --> D[PathHashIndex]
 C --> E[DirectoryIndex]
 D --> F[FPakEntryLocation]
 E --> F
 F --> G[GetPakEntry]
 G --> H{查询结果}
 H --> I[Found: 文件元数据]
 H --> J[Deleted: 删除记录]
 H --> K[未命中]
```

该图是根据 API 职责组织的教学数据流，不是已追踪的固定函数调用栈。实际分支取决于格式、索引和配置。FPakFile 的 PathHashIndex 将路径哈希关联到 FPakEntryLocation；目录索引保存目录与文件名层次。EntryLocation 是索引内部定位标识，不是磁盘 Offset。GetPakEntry 可从紧凑编码数组或 Files 恢复条目，并处理删除记录；实际查找失败的分支也需结合 Find 阅读。

HashPath 接收相对路径、Seed 和 PakFileVersion。自制工具不能随便用 GetTypeHash(FString) 替代，也不能假设哈希索引可逆。AddEntryToIndex 的公开签名包含碰撞检测参数，具体处理规则需读实现。

为什么还要保留目录索引？按路径查找和目录枚举是不同需求。运行时可按配置裁剪目录索引来减少内存；HasFilenames 与 FPakEntryIterator 的文档明确提示，并非每个条目都一定保留可枚举文件名。因此枚举不到并不自动等于明确路径查找失败。删除记录也不等于一个普通零字节文件；跨 Pak 覆盖语义留给128课。

### 源码研读入口

| 位置（相对于 Engine/Source） | 阅读任务 |
| --- | --- |
| Runtime/PakFile/Public/IPlatformFilePak.h | FPakInfo、FPakEntry、FPakCompressedBlock、FPakFile、FPakEntryLocation |
| Runtime/PakFile/Private/PakFile.cpp | FPakFile 构造函数、LoadIndexInternal；追踪 Find、HashPath、GetPakEntry 的定义 |
| Developer/PakFileUtilities/ | 搜索 WritePakFooter、ExecuteUnrealPak，观察工具侧生成索引 |

UE5.8 官方构造函数及 LoadIndexInternal 页面明确标注实现位于 PakFile.cpp。不要直接套用旧版本 IPlatformFilePak.cpp 中的路径。具体函数定义以本地源码搜索为准。

建议在 Rider 依次搜索 LoadIndexInternal → Find → FindLocationFromIndex → GetPakEntry → DecodePakEntry，并画出自己分支的调用图；留意目录索引访问的锁和裁剪行为。

### Android 排查与边界

下载的 Pak 文件存在并不能证明容器完整。按顺序检查可信版本清单与下载长度、哈希或签名校验、文件格式和版本、索引可读性、密钥配置、MountPoint、目标文件路径。下载到临时文件；校验完成后发布至正式目录，避免读取未写完文件。不可将损坏检测等同签名验证。

若项目开启 IoStore，Package 数据可能位于 .utoc/.ucas，由 IoDispatcher 访问；此处讲的传统 Pak Entry 查找不代表全部 Package 加载路径，也不能因同时存在 .pak 就判定所有资产都在其中。

```mermaid
sequenceDiagram
    participant A as 读取端
    participant B as FPakFile
    participant C as 索引与条目
    A->>B: 按格式加载索引
    B->>C: 查询相对路径并解析条目
    C-->>B: 定位结果
    B-->>A: 返回查询状态与元数据
```

初次加载索引和后续查询分开计时，顺序图将二者放在一次观察窗口内。

<details>
<summary>上机实操 · 完整步骤、命令和代码</summary>

测试对象为同一测试 Pak 中的 A.txt。

| 轮次 | 操作 |
| --- | --- |
| A | 列出 A.txt，保存逻辑名并按正确名字查询 |
| B | 保持容器不变，只把查询名改为一个确定不存在的名字 |

**如何判读**　正确名能命中且错误名未命中，证明查找能区分两者。要验证索引成本，另测初始化和重复查询，不能拿一次 -List 的耗时当单文件定位耗时。


### 实验 A：用同版本 UnrealPak 制造授权测试容器

Windows 上找到本地 Engine/Binaries/Win64/UnrealPak.exe。使用 PowerShell，在已有的可写 D: 盘创建新目录（若不存在 D:，自行替换路径）：

```powershell
$lab = 'D:\PakLab126'
New-Item -ItemType Directory -Force $lab | Out-Null
Set-Content "$lab\A.txt" 'Version=100' -Encoding ascii
Set-Content "$lab\B.txt" ('UE5 test block ' * 10000) -Encoding ascii
@(
  ('"{0}\A.txt" "../../../PakLab/Content/A.txt"' -f $lab)
  ('"{0}\B.txt" "../../../PakLab/Content/B.txt"' -f $lab)
) | Set-Content "$lab\response.txt" -Encoding ascii
$tool = 'D:\UE_5.8\Engine\Binaries\Win64\UnrealPak.exe'
& $tool "$lab\Test.pak" "-Create=$lab\response.txt"
& $tool "$lab\Test.pak" -List
& $tool "$lab\Test.pak" -Test
& $tool "$lab\Test.pak" -Extract "$lab\Extracted"
```

调整 $tool 为真实路径，每条命令运行后检查退出码 $LASTEXITCODE，失败则停止后续步骤。UE5.8 官方模块说明确认 Create、Test、Extract；List 及 response 文件的具体语法是常见用法，尚未在本机运行核验，若不适用请检查当前 UnrealPak 帮助及 ExecuteUnrealPak 实现。使用自己的测试文件，不要覆盖真实工程数据。

预期：容器包含两个逻辑文件；列表中观察路径、存储大小与偏移（输出列因版本而异）；Test 成功；提取文件内容与原始一致。可对原件和提取件分别运行 Get-FileHash -Algorithm SHA256 验证。另建一个副本，用 -compress 重新生成第二个 Pak，比较 B.txt 的压缩效果；实际算法及可用性以日志为准。

### 实验 B：C++ 验证索引的两阶段思想

这段只演示路径到条目、条目到数据范围，绝不用于解析真实 Pak：

```cpp
#include "CoreMinimal.h"

void RunPakIndexModel()
{
    struct FEntry { int64 Offset; int64 Size; };
    TMap<FString, int32> Index;
    TArray<FEntry> Entries = {{0, 100}, {100, 200}};
    Index.Add(TEXT("A.txt"), 0);
    Index.Add(TEXT("B.txt"), 1);
    if (const int32* Id = Index.Find(TEXT("B.txt")))
    {
        if (Entries.IsValidIndex(*Id))
        {
            const FEntry& Entry = Entries[*Id];
            UE_LOG(LogTemp, Display, TEXT("Id=%d Offset=%lld Size=%lld"),
                *Id, Entry.Offset, Entry.Size);
        }
    }
}
```

预期 Id=1 Offset=100 Size=200。Id=1 并不是 Offset=1。代码未经 UE5.8 编译执行。

</details>

<details>
<summary>展开 Epic 官方资料与版本说明</summary>

- [FPakInfo，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakInfo?application_version=5.8)
- [FPakEntry，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakEntry?application_version=5.8)
- [FPakCompressedBlock，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakCompressedBlock?application_version=5.8)
- [FPakFile，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile?application_version=5.8)
- [FPakFile 构造函数（页面标注5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/__ctor)
- [LoadIndexInternal（页面标注5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/LoadIndexInternal)
- [PakFileUtilities，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Developer/PakFileUtilities?application_version=5.8)
- [PruneDirectoryIndex，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/PruneDirectoryIndex?application_version=5.8)

上述资料的 API 内容已读取；WritePakFooter 独立页面访问失败，使用已核实的模块索引代替。没有找到经过核实的直接讲解 UE5.8 Pak 二进制格式的 Epic 官方专项视频。不声称已访问 Epic 私有源码或完成实机测试。

</details>

---

**带走一个问题**　索引随容器交付了。游戏怎样知道下载目录里多了一张表？

[配套 Python 练习](pak_walk.py) · [Pak 路线](PAK_SERIES.md) · [← 125](125-platform-file.md) · [127 →](127-pak-platform-file-mount.md)
