# 第 130 课 · 加密了，为什么还要签名？

[Pak 路线](PAK_SERIES.md) · [← 129](129-pak-file-read-compression.md) · [131 →](131-pak-list-audit.md)

UE 5.8 · Pak 连载 6/10 · 约 80 分钟 · 2026-12-17

第129课，我们终于弄清了为什么只读4 KiB，解压器却可能要处理两个块。现在手机上的登录页已经能显示 Version=2。测试同事把补丁复制到另一台机器，发现两份文件大小完全一样。

你能据此批准上线吗？

假设一份是你发出的补丁，另一份在传输途中损坏了一个字节。再假设第三份是另一次正式发布的旧补丁。它们可能大小相同，甚至第三份有合法签名。我们要分别回答：数据是否完整、谁批准的、这是不是本次允许激活的版本。

## 先别打开 UE：你会怎么发明验证机制？（15 分钟）

在空目录用 PowerShell 创建两份没有 BOM、没有换行的文本：

~~~powershell
[IO.File]::WriteAllBytes("$PWD/VersionA.txt",[Text.Encoding]::ASCII.GetBytes("Version=2"))
[IO.File]::WriteAllBytes("$PWD/VersionB.txt",[Text.Encoding]::ASCII.GetBytes("Version=1"))
Get-Item VersionA.txt,VersionB.txt | Select-Object Name,Length
Get-FileHash VersionA.txt,VersionB.txt -Algorithm SHA256
~~~

先预测：两份文件是否都是9字节？摘要会不会相同？如果下载者拿到的文件和旁边写着的摘要都被替换了，他拿什么判断？

<details>
<summary>展开预测答案</summary>

长度相同。对这两份具体输入，预计 SHA-256 不同，可自行运行验证；摘要不是秘密。如果预期摘要来自同一个不可信下载位置，两个文件一起被替换就失去了独立信任依据。可信发布清单中的摘要才有意义。摘要也不能隐藏内容。

</details>

如果只允许服务端和客户端持有同一个秘密，可以设计消息认证码。但游戏客户端运行在玩家控制的设备上，不能把它当作可信签名服务器。我们需要一种能力分离：客户端能检查发行者的授权，却不需要拥有发行者的签名私钥。

于是让发布端保管私钥，客户端持有可信公钥，发布时签名，读取时验证。验证失败就不能把数据视为经过授权。签名不需要隐藏文件正文。

最后，如果美术希望未发布的素材不轻易被读取，就再加一层加密。AES 是对称加密，解密方需要能获得相应秘密；这与只有发布方才有签名私钥，是两套不同的权限设计。

| 机制 | 解决的问题 | 不解决的问题 |
| --- | --- | --- |
| SHA-256 等摘要 | 对照可信预期值检查字节 | 自行证明发布者身份、隐藏内容 |
| AES 加密 | 限制无密钥者读取被保护内容 | 单独证明来源、版本新鲜度 |
| 数字签名 | 在信任公钥、算法与实施条件下验证签名数据的来源和完整性 | 隐藏内容、自动拒绝旧的合法版本 |
| 业务发布策略 | 匹配渠道、构建版本、允许激活与回退的范围 | 替代底层加密或签名 |

**今天的核心概念：密钥、签名和版本是三个不同的信任边界。**

![图1：发布端与客户端的信任边界（中文自绘示意）](130-trust-boundary.svg)

图1不是 Pak 字节布局，也不表示精确的函数调用先后。客户端如果已经被控制，不能靠本地 Pak 机制解决所有作弊或授权问题；关键游戏规则仍应由可信服务端验证。

## 把我们设计的机制放回 UE（20 分钟）

打开独立教学工程的 Edit → Project Settings，搜索 Encryption（CryptoKeys），再搜索 Packaging。先不要把所有开关都打开。5.8 官方配置页和 UCryptoKeysSettings API 将加密与签名分开。

| 配置 | 你在选择什么 |
| --- | --- |
| Encrypt Pak Index | 保护索引，影响文件名、位置等索引信息的访问 |
| Encrypt Pak Ini Files | 保护容器中 ini 文件 |
| Encrypt UAsset Files | 保护 uasset 文件的一部分资产信息，不能认为所有关联载荷都被保护 |
| Encrypt All Asset Files | 扩大加密范围，增加运行时处理成本，也可能使基于二进制差分的补丁更难压缩 |
| Enable Pak Signing | 为 Pak 生成签名并让匹配的运行时按签名策略处理 |

不要把加密索引等同于加密正文，也不要把 Pak 签名与 APK 签名、iOS Code Signing 混在一起。APK 或 IPA 的安装与代码签名保护的是平台定义的应用边界，之后单独下载到应用数据目录的补丁仍需自己的验证策略。

回到第126课的 FPakInfo：5.8 公开字段中有 bEncryptedIndex、EncryptionKeyGuid、IndexHash、IndexOffset、IndexSize。GUID 是密钥标识，不是密钥本身；文档指出空 GUID 对应嵌入密钥的路径。IndexHash 是索引的损坏检测值，不能代替发行者认证。不要猜测它在加解密前后的具体计算范围，打开当前分支的索引实现确认。

### 为什么签名文件不是给每次读取都跑一次 RSA？

想象玩家每次读取4 KiB，若必须重新扫描50 GB 才知道这4 KiB 可不可信，随机访问就失去了意义。UE 的 Pak 签名格式将容器分成用于校验的区间，维护区间校验表并验证表的签名。5.8 FPakSignatureFile 文档描述 ChunkHashes 为连续64 KiB块的校验值表，DecryptedHash 为表的 SHA-1 值，EncryptedHash 为 RSA 处理后的摘要，另有 SignatureData 和版本字段。

这是该兼容格式的文档描述，不能把它包装成现代通用密码设计建议。TPakChunkHash 的实际类型、算法、末块处理和覆盖范围必须结合目标源码、编译配置及格式版本确认；不要把校验表叫作逐块 RSA 签名，也不要把第129课的压缩块大小当成这里的签名校验块大小。两套分块解决不同问题。

~~~mermaid
flowchart TD
    A["发布端：CryptoKeys 配置"] --> B["UAT / 制包工具"]
    B --> C["按策略生成 Pak"]
    C --> D["签名区间校验表与签名数据"]
    D --> E["输出 Pak + 对应 sig"]
    C --> E
    E --> F["客户端：可信发布策略"]
    F --> G["Pak 签名文件与索引处理"]
    K["可信公钥"] --> G
    M["AES 密钥与 GUID"] --> G
    G --> H["按需读取：校验 / 解密 / 解压"]
    H --> I["交付逻辑字节"]
    G --> J["失败：记录阶段并拒绝激活"]
    H --> J
~~~

图2：职责级流程。实际初始化顺序、按需校验触发点、错误返回或 Fatal 分支须读本地代码；不能假定所有文件在 Mount 返回 true 时已逐字节检查，更不能据此认定业务版本已切换。

## 给一份完全合法的旧包做验收

运营撤下了 v1。设备离线期间缓存了这份发布物。它从未损坏，签名依然有效。若启动器只问“能挂载吗”，你会把撤下的版本重新放给玩家。把发布策略独立出来，便能在不改容器格式的前提下约束客户端版本与内容版本。代价是还要设计离线策略和修复入口。

![三个独立判断，谁能批准上线？](130-design.svg)

*同一份合法旧包，前两项可以通过，最后一项仍可能拒绝。*

**纸上推演**　以下是教学记录或伪代码。

~~~text
假设可信策略要求内容版本至少为 2
v1   来源通过   完整性通过   版本不允许 → 停止激活
v2   来源通过   完整性通过   兼容性通过 → 进入业务试运行
~~~

### 密钥可用、索引就绪、数据验证各在什么时候发生？

在 `Engine/Source` 目录用 ripgrep 查找，或在 IDE 中逐个搜索符号。先看定义，再查调用方。路径与重载以项目分支为准。

~~~bash
rg -n 'GetPakSignatureFile|RegisterEncryptionKey|LoadIndexInternal' Runtime/PakFile
~~~

先在 `UCryptoKeysSettings` 区分构建选项，再到 `FPakInfo` 看索引加密标志及密钥标识。沿 `FPakPlatformFile::Mount` 分开记录索引准备结果和签名相关回调。查 `FPakSignatureFile` 的使用者，确认当前构建实际何时验证目标数据。发布策略的判断要在项目启动代码中找到，不能从引擎的挂载返回值推断。

**断点记录**　标明最早失败的阶段，以及仍然无法下结论的阶段。

**反例实验**　保留两份自建、合法签名的历史制品。只切换测试发布清单允许的版本集合。若同一制品的激活结果随策略变化，记录拒绝发生在项目层的哪一行。只记版本号、阶段和结果，日志不要输出密钥。

## 源码课：从一次 Mount 失败追到两类安全失败（20 分钟）

在源码编辑器中同时打开发布端、容器元数据、运行时三个层次。先找调用者，再找错误分支；不要只读函数名。

| 源码导航（相对 Engine/） | 入口与阅读任务 |
| --- | --- |
| Plugins/Editor/CryptoKeys/Source/CryptoKeys/Classes/CryptoKeysSettings.h | UCryptoKeysSettings、IsEncryptionEnabled、IsSigningEnabled；配置属于 Crypto，不是业务密钥管理系统 |
| Source/Programs/AutomationTool/、Source/Developer/PakFileUtilities/ | 搜索 CryptoKeys、cryptokeys、签名参数及 SetChunkHashesAndSign 的调用者，核对构建日志实际传递内容；具体私有函数名以本地分支为准 |
| Source/Runtime/PakFile/Public/IPlatformFilePak.h | FPakInfo、FPakSignatureFile、FPakListDeferredEntry、FPakChunkSignatureCheckFailedData；识别数据所有权和错误信息 |
| Source/Runtime/PakFile/Private/IPlatformFilePak.cpp | FPakPlatformFile::Mount、RegisterEncryptionKey、GetPakSignatureFile 的定义；定位延迟挂载、签名文件加载与失败通知 |
| Source/Runtime/PakFile/Private/PakFile.cpp | FPakFile 构造、LoadIndexInternal；追踪索引读取、密钥需求和返回/致命错误 |
| Source/Runtime/Core/Public/Misc/AES.h | FAES::FAESKey、EncryptData、DecryptData；理解256位密钥和128位 AES 块（16字节）不是同一个概念 |

上述公开接口及标明的定义文件已通过 5.8 API 核对；构建工具目录为本地检索起点，未读取完整授权引擎源码，不声称已逐行追完私有实现。

推荐断点路线（不是已实测栈）：

1. 从第127课的挂载委托进入实际 Mount 重载，查目标 Pak 是否被识别为需要签名、需要密钥。不要在挂载失败时一律提高 PakOrder。
2. GetPakSignatureFile：5.8 文档明确说明该入口会读签名文件、核对签名表，缺失或失败返回空指针并触发相应通知。继续查看调用者如何处理空值。
3. FPakSignatureFile::DecryptSignatureAndValidate 与 SetChunkHashesAndSign：分别理解运行时验证和制包端签名；它们不是 AES 解密入口。签名校验表通过后，追真正读取数据的区间校验分支。
4. RegisterEncryptionKey：公开契约表明它按 GUID 注册 AES 密钥，并触发已遇到、使用该密钥的 Pak 的挂载。检查本地延迟队列、并发约束和实际挂载通知；不要假定所有失败均会自动重试。
5. 观察 FPakSigningFailureHandlerData 的两类通知：GetPrincipalSignatureTableCheckFailedDelegate 与 GetPakChunkSignatureCheckFailedDelegate。后者相关数据包含 Pak 名称、块编号、预期及实际校验值。核对回调线程与锁，不要在可能持锁的回调中直接重入挂载或 UI。实际签名策略由目标构建决定。

**一个值得记住的警告：** Epic 在 FAES API 中明确提醒其历史兼容实现逐个 AES 块独立处理，并不适合直接复制到新的加密设计。若新建应用层协议，应选择成熟的认证加密实现与标准密钥管理，而不是把 FAES 调一次就叫安全传输。不要在日志、命令参数记录、Git、崩溃上传或客户端中保存发布私钥。客户端必须解密的内容也不是绝对保密的。

## 上机：同一个 Version.txt，四种包（20 分钟；首次完整构建可课后完成）

<details>
<summary>展开独立工程操作、对照实验和 C++ 探针</summary>

在独立 C++ 工程 PakLab130 中准备 Content/PakLab/Version.txt，写入无换行 ASCII Version=2。沿用129课的 Additional Non-Asset Directories to Package（UFS），把 PakLab 放进包。目标支持传统 Pak 时，开启 Use Pak File、关闭 Use Io Store；确认不是 PIE 或 loose file。使用 Windows Development 先快速构建，再在 Android ASTC 或 iOS Development 上复核实际支持的产物。每一组独立输出、独立进程，避免其他挂载包和缓存掩盖结果。

在 CryptoKeys 生成**一次性教学密钥**，不使用任何生产密钥，不把 DefaultCrypto.ini、构建生成的密钥文件或私钥提交到仓库。保留相同 Cook 输入、压缩配置和测试文本，构建：

| 组 | Encrypt Pak Index | Encrypt All Asset Files | Enable Pak Signing |
| --- | --- | --- | --- |
| A 基线 | 关 | 关 | 关 |
| B 只加密 | 开 | 开 | 关 |
| C 只签名 | 关 | 关 | 开 |
| D 两者 | 开 | 开 | 开 |

确认 UAT 实际制包参数（脱敏）、Pak 文件、对应 sig 文件及匹配的运行时；如果构建配置不要求验证，不得用它证明签名生效。A/B/C/D 各自正确打包、各自配套运行时，不要跨组替换可执行程序后直接比较。若暂时没有引擎完整构建环境，先做前面的摘要实验和断点阅读。

使用同版本 UnrealPak 对教学包执行只读清单/测试：

~~~powershell
# 修改为自己的 UE 安装目录与自建教学包绝对路径
& $UnrealPak $LabPak -List
$LASTEXITCODE
& $UnrealPak $LabPak -Test
$LASTEXITCODE
~~~

先为变量赋实际路径；签名、加密参数与 -Test 的覆盖范围以本地工具帮助和调用分支为准。无密钥的 B/D 清单预期无法正常读取加密索引；有正确测试密钥的工具应能列出，密钥参数仅用本地构建日志核对，不复制其内容。本命令不能代替签名强制开启的运行时验证。

对 C/D 的已验证正常副本，再做两个独立负向测试：一份移走对应 sig；一份仅在**自建测试 Pak 的副本**中制造受控的一字节损坏，保留原 sig。可使用本地十六进制编辑器选择普通载荷内的字节；不要修改生产包或修改验证代码。测试副本必须单独运行，不覆盖正常包。先保留原始 SHA-256，测试完成恢复原件。损坏位置可能决定失败在签名、索引或实际读的哪个阶段；没有失败也要检查签名策略、覆盖区间、是否真的读到了目标数据，而不是宣布机制无效。

缺密钥用另一独立进程及受支持的测试配置复现（例如明确未注册的教学次级密钥）；如果缺失的是运行时内嵌主密钥，需单独构建或使用无密钥的工具进程。不要试图在已有密钥的进程里仅删本地 JSON 就宣称运行时无密钥。

C++ 探针放在教学 Actor 的 .cpp，在 BeginPlay 仅调用一次；前提是正常运行时已完成挂载。目标是记录业务可见读，不涉及加解密的自行实现。

~~~cpp
#include "CoreMinimal.h"
#include "HAL/PlatformFileManager.h"
#include "GenericPlatform/GenericPlatformFile.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "HAL/PlatformTime.h"

static void ProbeVersion()
{
    const FString Path = FPaths::ProjectContentDir() / TEXT("PakLab/Version.txt");
    IPlatformFile& PF = FPlatformFileManager::Get().GetPlatformFile();
    const double T0 = FPlatformTime::Seconds();
    TUniquePtr<IFileHandle> H(PF.OpenRead(*Path, false));
    const double T1 = FPlatformTime::Seconds();
    uint8 Buf[9] = {};
    const bool bOpened = H.IsValid();
    const bool bRead = bOpened && H->Size() == 9 && H->Read(Buf, 9);
    const double T2 = FPlatformTime::Seconds();
    const bool bV2 = bRead && FMemory::Memcmp(Buf, "Version=2", 9) == 0;
    UE_LOG(LogTemp, Display,
        TEXT("Pak130 Open=%d Read=%d V2=%d OpenMs=%.3f ReadMs=%.3f"),
        bOpened, bRead, bV2, (T1-T0)*1000.0, (T2-T1)*1000.0);
}
~~~

若启动或挂载已因签名失败退出，探针不会执行，这正是需要记录的阶段。Android 使用 adb logcat 查看目标进程；iOS 使用 Xcode 设备日志。探针的 Open/Read 计时包括其他开销，并非纯 AES 或签名时间。Insights 仅在对应 trace 通道启用且目标支持时记录 I/O/CPU；大量数据性能对照沿用129课，区分首读、缓存与校验/解码。不要根据9字节读取做性能结论。

| 轮次 | 预测（非实测） | 实际 Mount / Read / V2 | 首条错误或通知 |
| --- | --- | --- | --- |
| A 正常 | 正常读取2；无签名保证 | 待填 | 待填 |
| B 正确密钥 | 读到2；无发行签名保证 | 待填 | 待填 |
| B 缺密钥 | 清单/挂载/读受阻或延迟（依保护范围） | 待填 | 待填 |
| C/D 原件 | 签名策略生效时读到2 | 待填 | 待填 |
| C/D 缺 sig | 强制验证下拒绝或报错 | 待填 | 待填 |
| C/D 损坏副本 | 对相关数据的校验应发现错误；具体失败点待测 | 待填 | 待填 |
| 恢复原件 | 恢复原正常行为 | 待填 | 待填 |

若没有正向基线和负向验证，不能说安全配置已经验收。实验尚未在 UE5.8 或手机上编译/运行，以上均是预期与复现设计。

</details>

## 真实工程问题：签名正确，登录页却显示1（5 分钟）

这是第三份合法旧补丁的问题。它可能有正确的签名、正确的 AES 密钥，甚至挂载成功。但这不代表它是该客户端应当激活的版本。

| 首个失败证据 | 应继续调查 |
| --- | --- |
| 下载的长度或可信清单摘要不符 | 下载、截断、存储、清单对应版本 |
| sig 缺失或签名表验证失败 | Pak/sig 是否配套、可信公钥与验证策略 |
| 加密索引不可用或待注册密钥 | GUID、密钥供应时机、保护范围 |
| 数据区间读取时报签名错误 | 实际命中的包、校验块、数据完整性 |
| 所有校验通过仍是旧值 | 合法旧版、挂载优先级、路径、业务缓存及激活版本 |

热更新系统应当把允许的构建号、版本、渠道、预期内容摘要和回退策略纳入独立可信发布清单，并在候选激活前验证；签名私钥留在发布环境。第133课会完整推演暂存、验证、激活、健康检查与回退，今天不提前实现。

### 收课前复盘

1. 为什么两份9字节的文本不一定是同一版本？如果摘要和文件同时来自不可信位置，信任依据在哪？
2. 为什么加密索引后仍然需要签名？为什么客户端需要 AES 密钥，却不该有签名私钥？
3. 64 KiB 校验块和第129课的压缩块为什么不是一回事？Mount 成功能证明所有数据都读过吗？
4. 收到旧的有效签名补丁，应该由哪个层拒绝？合法回退又如何授权？

能把一次失败归到正确的层，并指出下一条可采集证据，才算理解本课。下一课我们要把今天的手工证据整理成只读、可重复执行的 UnrealPak 清单工具。

<details>
<summary>Epic 官方资料与核实边界（2026-12-17）</summary>

- [UE5.8 Project Settings：Encryption / Signing / Packaging](https://dev.epicgames.com/documentation/unreal-engine/project-section-of-the-unreal-engine-project-settings?application_version=5.8)
- [UCryptoKeysSettings（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Plugins/CryptoKeys/UCryptoKeysSettings?application_version=5.8)
- [FPakInfo（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakInfo?application_version=5.8)
- [FPakSignatureFile（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakSignatureFile?application_version=5.8)
- [GetPakSignatureFile（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/GetPakSignatureFile?application_version=5.8)
- [RegisterEncryptionKey（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/RegisterEncryptionKey)
- [Mount（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/Mount?application_version=5.8)
- [FPakFile::LoadIndexInternal（5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/PakFile/FPakFile/LoadIndexInternal)
- [FPakSigningFailureHandlerData（5.8）](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Runtime/PakFile/FPakPlatformFile/FPakSigningFailureHandlerData)
- [FPakChunkSignatureCheckFailedData（5.8）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/PakFile/FPakChunkSignatureCheckFailedDat-)
- [FAES（5.8；含历史实现警告）](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FAES?application_version=5.8)
- 官方视频：[Packaging Your Project in Unreal Engine](https://www.youtube.com/watch?v=-OyVWhP2ekk)（Unreal Engine 官方频道，2025-12-17），已核对标题、频道与简介；仅作打包基础操作参考，未播放，未找到能核实的直接讲解 UE5.8 Pak 签名内部调用链的官方视频。

公开 API 与设置文档均已核对正文；图为自绘，调用图为职责推演；未访问完整 UE5.8 授权源代码或执行 UE/Android/iOS 实验。禁止把预期结果填成实测。

</details>

---

**带走一个问题**　即使是获准发布的新包，也可能漏了文件。谁来检查？

[Pak 路线](PAK_SERIES.md) · [← 129](129-pak-file-read-compression.md) · [131 →](131-pak-list-audit.md)
