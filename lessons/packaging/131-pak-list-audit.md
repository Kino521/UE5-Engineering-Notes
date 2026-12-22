# 第131课 · 从零写一个自己的 Pak 分析工具

[Pak 路线](PAK_SERIES.md) · [← 130](130-pak-encryption-signing.md) · [132 →](132-pak-iostore-zen-loader.md)

UE5.8 · Pak 连载 7/10 · 约 80 分钟 · 2026-12-18

昨天，我们终于可以区分一个包是保密的、完整的，还是本次允许激活的。今天构建机送来一个全新的补丁，签名也正确。可是登录页依然显示 Version=1。

先别急着调 PakOrder。构建清单原本说应该有 Version.txt 和 Notice.txt，实际补丁却可能只包含 Notice.txt。签名可以证明这份数据由发行方授权，却不能替发行方发现内容遗漏。

## 先把问题变成一个能重复的判断（15分钟）

假设你今天负责验收，有三份测试包：

| 包 | 文件清单 | Version.txt 正文 |
| --- | --- | --- |
| A | Version.txt、Notice.txt | Version=2 |
| B | Version.txt | Version=2 |
| C | Version.txt、Notice.txt | Version=1 |

如果验收条件是“两个预期路径都在包里”，A、B、C 谁会通过？如果改成“包的签名正确”，能不能排除 C？请先写预测。

A、C 会通过路径检查，B 缺少 Notice.txt。C 完全可能有合法签名。我们今天只解决第一件事：实际制包清单与独立的预期清单是否一致；不把它冒充全部发布验收。

![图1：三层证据，中文自绘示意](131-evidence-layers.svg)

**核心概念：让每个工具回答一个可以证伪的问题。** 清单存在、内容完整、运行时命中，是三个不同的断言。不要让一个绿色的 PASS 代表三件事。

## 如果让你设计 UnrealPak 的清单功能（15分钟）

第126课已经发明了索引，第128课解决了 MountPoint 和相对路径。今天希望知道一个包有哪些文件，难道要把每一个贴图都解压到硬盘吗？通常不需要：索引和条目元数据就是最直接的入口。但具体 List 分支是否读取条目头或其他数据，要看当前实现，不声称只读索引、零 I/O。

我们的第一版不重写 UE 二进制格式，而是调用**与目标包相匹配的 UnrealPak**。这样避免自己维护版本差异、编码条目、压缩方法和加密边界；代价是文本输出格式可能变化，需要严格识别，不能解析失败却返回空清单成功。

~~~mermaid
flowchart TD
    A["独立预期清单 JSON"] --> D["路径集合核对"]
    B["本地自建 Pak"] --> C["匹配版本 UnrealPak -List"]
    C --> E{"退出码、日志格式、条目计数均可接受?"}
    E -->|否| F["未验证：保留原始日志，退出 2"]
    E -->|是| G["MountPoint + 相对路径"]
    G --> D
    D -->|不一致| H["missing / extra，退出 1"]
    D -->|一致| I["paths_match_only，退出 0"]
    I --> J["独立执行完整性、签名与真机读验证"]
~~~

图2：工具的数据流，而非 UE 内部逐行调用栈。没有向包写入、提取、挂载或密钥参数。

路径键为什么不只取文件名？例如 UI/Version.txt 和 Config/Version.txt 同名却不等价。也不能擅自把 ../../../ 删除，或用 Windows 的 os.path.abspath 转成宿主机目录：这是容器内的命名空间。教学工具仅统一斜杠、保持大小写，完整保留 MountPoint，再拼接合法相对条目；遇到不支持格式直接报未验证。它不模拟 UE 全部路径规范化与移动端文件系统语义。

## 先决定什么情况下工具必须拒绝下结论

第一版工具把实际输出按行切开，只找末尾的 Version.txt。今天 UI 和 Debug 目录恰好各有一份，漏掉 UI 也会通过。换用规范化的完整相对路径可以解决重名，但输出格式变了，解析器又可能得到一个空集合。需要为“无法取得可靠清单”保留独立状态。

![路径都在，为什么验收仍会出错？](131-design.svg)

*清单能区分 B。要区分 A 和 C，还得检查内容。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
期望  {UI/Version.txt, Notice.txt}
实际  {Debug/Version.txt, Notice.txt}
缺少  {UI/Version.txt}
多出  {Debug/Version.txt}
~~~

### 哪一步把容器里的名字变成工具输出行？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'ExecuteUnrealPak|ListFilesInPak|HasFilenames' Developer/PakFileUtilities Programs/UnrealPak Runtime/PakFile
~~~

在 `ExecuteUnrealPak` 搜索处理 List 参数的分支，跟到打开容器、枚举条目、格式化路径的实际位置。把索引中的相对名、挂载根、打印行和 Python 解析结果并排写下。若输出根变了，在解析边界处理，别让业务期望清单跟着错误产物重建。

**断点记录**　保留一条原始记录及其规范化结果。

**反例实验**　给工具喂一行只有同名 Debug 文件的合成记录，再喂一行无法识别的输出。前者不得满足 UI 的期望，后者不得报告发布成功。若需要发现重复记录，先保留原始行和计数，再转换为集合。

## 源码导航：进程入口与容器数据层（20分钟）

UE5.8 公开 API 可核对下列职责。进入本地同版本引擎源码后，按字符串搜索真正的调用点，不把推演箭头当已运行的调用栈。

| 位置（相对 Engine/） | 阅读任务 |
| --- | --- |
| Source/Programs/UnrealPak/ | 搜索 ExecuteUnrealPak 调用者；确认入口如何传递命令行、返回码如何映射到进程退出 |
| Source/Developer/PakFileUtilities/Public/PakFileUtilities.h | ExecuteUnrealPak；5.8 模块 API 确认该应用入口 |
| Source/Developer/PakFileUtilities/Private/ | 在本地搜索 List、Mount point、filtered bytes 和 sha1 日志字面量，定位参数分派与清单输出；具体私有函数名不预设 |
| Source/Runtime/PakFile/Public/IPlatformFilePak.h | FPakFile、FPakEntry、GetMountPoint、GetInfo、HasFilenames、GetNumFiles、FFilenameIterator、FPakEntryIterator |
| Source/Runtime/PakFile/Private/PakFile.cpp | FPakFile 构造、索引加载、条目访问；沿调用者验证 List 用的实际迭代器 |
| 同一 FPakFile API | ReadHashFromPayload、Check、Find：对照列表、数据检查和运行时查找的不同契约 |

值得停下来的地方：5.8 文档明确区分两类迭代器。FFilenameIterator 只访问还有文件名的条目；FPakEntryIterator 遍历条目，但如果完整目录索引已裁剪，可能没有对应文件名。这就是为什么“查得到某个路径”和“枚举出所有名字”不能随意画等号。第126课的目录裁剪在这里又出现了。

FPakEntry 有 Offset、Size、UncompressedSize、Hash、Flags 等字段；List 日志中的 size 和 sha1 具体来自哪里，必须读输出参数及 ReadHashFromPayload 调用者。不要直接将日志 size 当原始资源大小，也不要把日志摘要当重新读取明文后的 SHA-1。删除记录、加密标记、签名策略、索引完整性均需独立处理。

**断点挑战：** 在匹配版本 UnrealPak 调试进程中停在 ExecuteUnrealPak，找到 List 分支，再找到输出某条 Version.txt 日志的位置。记录实际使用的迭代器、GetMountPoint 的值、条目名称和是否读载荷。对照 FPakEntry::IsDeleteRecord。若实际日志格式不符，先升级解析适配器，不要放宽为“能匹配几行就算成功”。

## 上机：只读工具、测试和真实包对照（25分钟）

工具文件：[pak_audit.py](131-tool/pak_audit.py) · [test_pak_audit.py](131-tool/test_pak_audit.py) · [expected.json](131-tool/expected.json)。

Python 3.9+，无第三方库。程序使用 subprocess 参数数组，不调用 shell，不传递解密密钥。只调用 -List，输出新建目录内的原始日志与 JSON；UnrealPak 自身可能写引擎日志。请只使用可信的同版本工具与自己制作的隔离测试包，不需要公司工程或生产密钥。

先在 131-tool 目录运行：

~~~powershell
python -m unittest -v
~~~

本课已在独立 Python 环境执行四个测试方法（包含多组异常格式子用例），全部通过，并完成 py_compile。测试数据为人工构造的文本，不是真实 UE5.8 输出。字段样式参考 Epic 社区公开的历史日志示例，不能当作 UE5.8 稳定协议。

<details>
<summary>展开 Windows 教学包制作与命令</summary>

使用 PowerShell，在有 Python 和匹配版本 UnrealPak.exe 的机器上操作。以下 -Create 只用于构造独立测试输入，不是审计工具的一部分。把 $u 改为实际安装路径；不要在生产目录执行。选择一个新的空目录，确认创建的是传统 Pak，不是 IoStore。

~~~powershell
$u = 'C:\UE_5.8\Engine\Binaries\Win64\UnrealPak.exe'
$tool = (Resolve-Path .\131-tool).Path
$lab = Join-Path $env:TEMP ('PakLab131-' + [guid]::NewGuid())
New-Item -ItemType Directory $lab | Out-Null
Set-Location $lab
[IO.File]::WriteAllBytes("$lab\Version.txt",[Text.Encoding]::ASCII.GetBytes("Version=2"))
[IO.File]::WriteAllBytes("$lab\Notice.txt",[Text.Encoding]::ASCII.GetBytes("N"))
$v = '"' + "$lab\Version.txt" + '" "../../../PakLab131/Content/PakLab/Version.txt"'
$n = '"' + "$lab\Notice.txt" + '" "../../../PakLab131/Content/PakLab/Notice.txt"'
Set-Content -Path A.rsp -Value @($v,$n) -Encoding ASCII
Set-Content -Path B.rsp -Value $v -Encoding ASCII
& $u "$lab\A.pak" "-Create=$lab\A.rsp"
if ($LASTEXITCODE -ne 0) { throw "A create failed" }
& $u "$lab\B.pak" "-Create=$lab\B.rsp"
if ($LASTEXITCODE -ne 0) { throw "B create failed" }
[IO.File]::WriteAllBytes("$lab\Version.txt",[Text.Encoding]::ASCII.GetBytes("Version=1"))
& $u "$lab\C.pak" "-Create=$lab\A.rsp"
if ($LASTEXITCODE -ne 0) { throw "C create failed" }
& $u "$lab\A.pak" -List
python "$tool\pak_audit.py" --unrealpak "$u" --pak "$lab\A.pak" --expected "$tool\expected.json" --out "$lab\audit-A"
$LASTEXITCODE
python "$tool\pak_audit.py" --unrealpak "$u" --pak "$lab\B.pak" --expected "$tool\expected.json" --out "$lab\audit-B"
$LASTEXITCODE
python "$tool\pak_audit.py" --unrealpak "$u" --pak "$lab\C.pak" --expected "$tool\expected.json" --out "$lab\audit-C"
$LASTEXITCODE
Get-FileHash A.pak,C.pak -Algorithm SHA256
~~~

脚本假定从 packaging 目录启动、其下存在 131-tool。请用 ASCII 路径和无加密、无删除记录的简单包做首轮实验。预期 MountPoint 加相对文件名组成 expected.json 中的路径。如果本地工具输出格式、编码、路径前缀或 summary 不同，先核实制包参数和实际 List 分支；不要为使坏包通过而从它自己的清单重新生成预期清单。

</details>

| 组 | 预期退出码 | 预期证据（真实 UE 尚待测） |
| --- | --- | --- |
| A | 0 | missing / extra 均空；仅路径一致 |
| B | 1 | missing 包含 Notice.txt |
| C | 0 | 路径仍一致；与 A 的报告摘要可能不同 |
| 解析错误、非零进程退出、超时 | 2 | unverified，检查原始日志；不得视作空包 |

四项 Python 单测验证了正常列表、缺项、同名摘要变化、异常/截断/重复/过滤/错误日志等分支。实际 UE5.8 exe 未运行；示例命令、真实日志适配和三组构建尚待你本机验证。工具仅支持固定日志样式、UTF-8、未过滤的完整传统 Pak 列表，整份输出暂存内存，120秒超时；大包、国际化路径、裁剪、删除记录以及加密和签名严格验证不在适用范围。即便计数相等，也不等于验证了每个载荷。生产 CI 应固定工具版本、增加真实日志回归集、控制输出规模、使用明确的可信制品摘要与签名验证。

### 补上运行时那一条证据（5分钟）

回到第130课的独立工程，用 UFS 配置将自建 PakLab/Version.txt 打入传统 Pak。在匹配构建的 Development 真机中实际读，不用 PIE 的 loose 文件冒充 Pak 命中。下面的 C++ 探针仅记录业务可见正文；需要在你自己的教学 Actor 中调用一次，且头文件包含 CoreMinimal.h、Misc/FileHelper.h、Misc/Paths.h：

~~~cpp
FString Version;
const FString Path = FPaths::ProjectContentDir() / TEXT("PakLab/Version.txt");
const bool bOk = FFileHelper::LoadFileToString(Version, *Path);
UE_LOG(LogTemp, Display, TEXT("Pak131 read=%d value=%s"), bOk, *Version);
~~~

Android 用 adb logcat，iOS 用 Xcode 设备日志检查实际进程；首先确认对应渠道、构建号、挂载来源与读的路径。若报告 paths_match_only 而实际仍是 Version=1，先定位实际命中的 Pak，再看业务缓存。若清单已缺文件，检查 UFS/制包响应、Cook/Stage 和 Chunk 分配；此时不应先改运行时挂载优先级。

大包的 List 耗时不能等同于手机读文件耗时。Python 的 subprocess 启动、日志输出、解析都计入；若要测量热更新后首读卡顿，另在匹配 Development 构建启用目标支持的 CPU/File I/O trace，使用 Insights 对照第129课的冷读与热读。这里不提供伪造耗时或真机结果。

## 收课前复盘

1. 为什么合法签名的 B 包仍然可能缺少文件？C 为什么能通过路径检查？
2. 为什么工具遇到不认识的日志格式时必须报未验证，而不是输出空集合？
3. 为什么不能只以文件名作为键？为什么 List 里的摘要也不等于发行者授权？
4. 如果 Android 清单含有目标文件、实际读取却失败，下一条证据应该采什么？
5. 如果包内根本不是传统 Pak 资产条目，而是 .utoc/.ucas，今天的工具能否回答所有资源是否存在？

最后一道就是下一课。第132课：**有了 Pak，为什么还要引入 IoStore？** 我们从文件路径跨入 Package、Chunk 与容器寻址。

<details>
<summary>已核实的官方资料与边界（2026-12-18）</summary>

- [UE5.8 Packaging Unreal Engine Projects](https://dev.epicgames.com/documentation/unreal-engine/packaging-your-project?application_version=5.8)：Cook、Stage、Package、Pak/Chunk。
- [UE5.8 PakFileUtilities](https://dev.epicgames.com/documentation/unreal-engine/API/Developer/PakFileUtilities?application_version=5.8)：确认 ExecuteUnrealPak 公开入口；5.8 独立函数详情页面本次不可访问，未用旧版当作5.8源码。
- [UE5.8 FPakFile](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakFile?application_version=5.8)：构造、迭代器、Find、Check、ReadHashFromPayload。
- [UE5.8 FPakEntry](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakEntry?application_version=5.8)：字段、删除/加密标志。
- [官方视频：Packaging Unreal Engine Projects](https://www.youtube.com/watch?v=tcCcoY03ZWA)（Unreal Engine 官方频道，2026-05-20）：已核实标题、频道、简介；打包阶段辅助视频，未完整播放。未找到可核实的专讲 UE5.8 UnrealPak List 源码官方视频。
- [Epic 社区历史 List 日志示例（UE4.27）](https://forums.unrealengine.com/t/unrealpak-mount-point-and-file-path-help-ue4-27/2474000)；用于文本适配形态参考，不是 UE5.8 API 保证。

公开文档已核对；没有完整授权 UE5.8 源码，本课私有源码分派是本地导航任务；Python 单元测试与语法检查已执行，真实 UE5.8/Android/iOS 未执行，所有引擎实验结论均为预期。

</details>

---

**带走一个问题**　如果地图根本不在这类清单中，工具的适用范围在哪里？

[Pak 路线](PAK_SERIES.md) · [← 130](130-pak-encryption-signing.md) · [132 →](132-pak-iostore-zen-loader.md)
