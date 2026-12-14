# 第126课 · Pak 文件结构与索引：怎样从数 GB 容器定位一个 4 KiB 文件？

2026-12-15 · Pak 专项 02/10 · UE5.8 · 80分钟

前置：[125 PlatformFile](125-platform-file.md)。本课在此前对话预习版基础上补充 UE5.8 官方 API 核对、可复现实验和版本边界。官方声明及源码导航已核实，私有函数体、实验运行结果未核实。

## 一、真实工程问题与学习目标（10分钟）

Android 热更新下载 2 GiB 的补丁 Pak 后，应用只需要一份 4 KiB 的文本。为什么不必扫描整个文件？如果工具只能枚举文件名，能否据此判定每个资源都存在？

第125课解决“谁负责打开文件”；本课解决“容器如何定位文件”。理解容器尾部、索引、Entry 三层；区分逻辑文件偏移、容器偏移和压缩块偏移；掌握检查下载损坏与索引异常的方法。

若直接拼接文件而不建索引，读取方无法知道边界；即使记录文件名，线性扫描仍会随条目数增加而变慢。把路径到元数据的映射独立出来，能减少定位成本；代价是索引占用磁盘和内存，加载索引也需要 I/O。尾部写索引是便于顺序构建容器的设计解释，而非已核实的历史决策记录。

## 二、三个层次（15分钟）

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

## 三、FPakEntry 与压缩块（15分钟）

Offset 指文件记录在 Pak 内的位置，Size 与 UncompressedSize 分别描述存储尺寸及解压后的逻辑尺寸。不能直接把 Offset 当作用户数据起点：还要考虑序列化记录头及版本规则。CompressionMethodIndex 指向容器的算法表，而不是任意固定算法编号。FPakCompressedBlock 有 CompressedStart 和 CompressedEnd；官方 FPakInfo 还提供 HasRelativeCompressedChunkOffsets()，所以读取压缩块不能不看版本就当作绝对地址。

假设教学模型中逻辑块大小为 64 KiB，读取区间从 60 KiB 开始、长 8 KiB，那么涉及块0和块1，可能要解压128 KiB 的逻辑内容（若没有缓存且块完整）。读取放大比为16倍；实际物理读取量还取决于压缩后尺寸、缓存、对齐及 I/O 合并。更小块有利于随机读取，更大块可能有利于压缩率。Android 应同时测加载耗时、CPU 解压成本及内存，而非只看 Pak 体积。64 KiB 仅为实验假设，不是对所有项目的默认设置断言。

## 四、路径查找与目录裁剪（15分钟）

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

## 五、最小实验（20分钟）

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

## 六、源码研读入口

| 位置（相对于 Engine/Source） | 阅读任务 |
| --- | --- |
| Runtime/PakFile/Public/IPlatformFilePak.h | FPakInfo、FPakEntry、FPakCompressedBlock、FPakFile、FPakEntryLocation |
| Runtime/PakFile/Private/PakFile.cpp | FPakFile 构造函数、LoadIndexInternal；追踪 Find、HashPath、GetPakEntry 的定义 |
| Developer/PakFileUtilities/ | 搜索 WritePakFooter、ExecuteUnrealPak，观察工具侧生成索引 |

UE5.8 官方构造函数及 LoadIndexInternal 页面明确标注实现位于 PakFile.cpp。不要直接套用旧版本 IPlatformFilePak.cpp 中的路径。具体函数定义以本地源码搜索为准。

建议在 Rider 依次搜索 LoadIndexInternal → Find → FindLocationFromIndex → GetPakEntry → DecodePakEntry，并画出自己分支的调用图；留意目录索引访问的锁和裁剪行为。

## 七、Android 排查与边界

下载的 Pak 文件存在并不能证明容器完整。按顺序检查可信版本清单与下载长度、哈希或签名校验、文件格式和版本、索引可读性、密钥配置、MountPoint、目标文件路径。下载到临时文件；校验完成后发布至正式目录，避免读取未写完文件。不可将损坏检测等同签名验证。

若项目开启 IoStore，Package 数据可能位于 .utoc/.ucas，由 IoDispatcher 访问；此处讲的传统 Pak Entry 查找不代表全部 Package 加载路径，也不能因同时存在 .pak 就判定所有资产都在其中。

## 八、复盘（5分钟）

1. 为什么容器尾部保存索引定位信息？
2. 为什么不能把 sizeof(FPakEntry) 当作磁盘记录长度？
3. EntryLocation 和 Offset 的区别？
4. 60 KiB 开始读取8 KiB，为何跨两个64 KiB块？
5. 为什么目录枚举可能比按路径查找更不完整？
6. 文件存在、索引有效、签名可信、资源加载成功，分别属于什么验证阶段？

通过标准：能解释上述问题，并提供本地实验的命令、日志与至少一条实际路径查询结果；课程发布不代表已完成。

## 九、官方资料（2026-12-15 核对）

- [FPakInfo，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakInfo?application_version=5.8)
- [FPakEntry，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakEntry?application_version=5.8)
- [FPakCompressedBlock，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakCompressedBlock?application_version=5.8)
- [FPakFile，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile?application_version=5.8)
- [FPakFile 构造函数（页面标注5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/__ctor)
- [LoadIndexInternal（页面标注5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/LoadIndexInternal)
- [PakFileUtilities，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Developer/PakFileUtilities?application_version=5.8)
- [PruneDirectoryIndex，UE5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile/PruneDirectoryIndex?application_version=5.8)

上述资料的 API 内容已读取；WritePakFooter 独立页面访问失败，使用已核实的模块索引代替。没有找到经过核实的直接讲解 UE5.8 Pak 二进制格式的 Epic 官方专项视频。不声称已访问 Epic 私有源码或完成实机测试。

下一课：127 · FPakPlatformFile 与 Mount，容器何时进入文件查找系统。
