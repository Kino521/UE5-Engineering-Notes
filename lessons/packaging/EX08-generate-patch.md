# Pak 分包实战 08 · 只改了一个字节，补丁怎么有 484 字节？

[← EX07](EX07-delivery-layout.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX09 →](EX09-chunkdownloader.md)

**保存 Release，生成差异包，解释删除记录和同基线更新**　｜　约 90 分钟，构建等待另计

## 01　第一版补丁算法，只把 1 改成 2

把第 125 课的九个字节写出来。`Version=1` 变成 `Version=2`，偏移 8 那一位变了。你设计了一个聪明的下载协议，只传“偏移 8，写入 2”。

现在多问两句。玩家手里的文件带不带 BOM？这个偏移相对于明文、压缩块还是整个 Pak？只要旧文件的布局不同，一句“偏移 8”就失去意义。更麻烦的是，写到一半断电，唯一那份旧内容已经被你动过。

换个办法。保留旧容器，另外交付一份带名字的新条目。读者按[第 128 课的规则](128-mount-point-path-pak-order.md)查找同名项。补丁大了一点，但可以独立建立索引、检查、选择和撤回。**设计补丁的第一道题，是双方约定对哪份旧内容做什么粒度的比较。**

## 02　用真正的工具称四次重

下面是本次在 Windows 上用 UE 5.7.4 分支的 UnrealPak 对自建、未压缩普通文本的实测。每次给工具列出该版本的**完整目标集合**。三份补丁都只对比 base。每份都执行创建、两种列表和解包，逐文件核对解出字节。没有启动游戏。

| 文件 | 完整目标相对 base 的变化 | 解出正文 | 删除记录 | 本次文件大小 |
| --- | --- | --- | --- | ---: |
| base.pak | 基线 | Version=1、Stable、Old | 无 | 679 B |
| only_P.pak | 仅改变一个 ASCII 字节 | Version=2 | 无 | 484 B |
| v11_P.pak | 改版本、加 New、撤 Old | Version=2、New | Old | 608 B |
| v12_P.pak | 版本恢复 1，仍加 New、撤 Old | New | Old | 503 B |

`Stable.txt` 始终为 `OK`。`Old.txt` 和 `New.txt` 的正文分别是 `legacy`、`event`。表里把文件后缀省掉了。文件大小取决于工具、路径与格式，**应复现的是条目与字节关系**。在 `only_P.pak` 中，1 字节是编辑差异，9 字节是该普通文件的正文，484 字节是带结构的容器。剩下的 475 字节不能全叫索引，也不能拿这个比例估算游戏资源。

![1.1 与 1.2 都比较 1.0。恢复基线的 Version.txt 在第二份补丁中消失。](EX08-design.svg)

在 [build-lab](build-lab/README.md) 目录运行。脚本在现有父目录下新建随机目录，不会把实验包丢进运行时搜索目录。

~~~powershell
python real_pak.py "D:\UE\Engine\Binaries\Win64\UnrealPak.exe"
python lab.py patch
~~~

第一条调用真实工具。第二条用内存字典模拟同一路径按顺序覆盖，专门用来预测错误混装。两个结论请分开记。

## 03　为什么 1.2 没有把 2 改回 1

拿出 `v12_P.rsp`，明明写着 `Version.txt`。打开 `v12_P-list.stdout.txt`，却找不到它。校验出错了？

打包机在回答“相对 **1.0**，还需要交给玩家什么”。1.0 里已有 1，1.2 正好也要 1，所以这一项可以省下来。反过来，若设备先挂基包，再让 1.1 和 1.2 同时参与查询，即使优先查 1.2，新补丁也没有这项，查找可能落到 1.1 的 2。这个结果来自覆盖推演，尚未用游戏进程挂载验证。

| 活动集合 | 预测版本 | 解释 |
| --- | --- | --- |
| base + 1.1 | 2 | 1.1 有替换 |
| base + 1.2 | 1 | 1.2 继承基线 |
| base + 1.1 + 1.2 | 2 | 旧替换仍能命中 |

同基线的两份完整差异应按版本集合切换。旧版本可留在隔离的回退位置，退出本次搜索和挂载集合。若设计成逐版增量链，基线就变了，必须另外验证前置、顺序和跨版本升级，不能直接套这张表。

## 04　去源码里找出谁把它划掉了

先看 `Source/Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs`。`CreatePaks` 中观察 `IsGeneratingPatch`、平台对差异包的选择、基线目录、各组的跳过规则。追到 `GetPakFileSpecificUnrealPakArguments`。此处有一次很容易看漏的翻译。

| 交谈双方 | 传递的参数 | 它代表什么 |
| --- | --- | --- |
| 发布人员 → UAT | `-GeneratePatch -BasedOnReleaseVersion=1.0` | 以命名 Release 发起补丁构建 |
| UAT → UnrealPak | `-Create=<目标响应文件> -GeneratePatch=<实际源 Pak 路径或匹配式>` | 工具实际拿来比较的输入 |

用 [real_pak.py](build-lab/real_pak.py) 产生的命令调试第二层。打开 `Source/Developer/PakFileUtilities/Private/PakFileUtilities.cpp`，从 `ExecuteUnrealPak` 内的写包分支按顺序停下。

1. `GenerateHashesFromPak` 读取源包已有条目。核对实际命中的源包和规范化名称。查错版本时，后面的每个比较都可以算得很“正确”。
2. `CollectFilesToAdd` 形成新目标候选。此时 v12 仍有 Version。试想只把改动过的文件写进响应文件，工具如何判断没写的 Stable 是“没变化”还是“要删除”？
3. `GetNewDeleteRecords` 从旧集合找新目标缺席的项。本例为 Old。普通 `-List` 看得到它，`-List -ExcludeDeleted` 看不到它，解包也没有正文。空文件则应该真能读出零字节。删除记录和空文件必须分开计数。
4. `RemoveIdenticalFiles` 内看 `FileIsIdentical` 与保留掩码。分别盯 Stable、Version、New。v12 的 Version 在这里能因与基线相同而被剔除。最后停在 `FPakWriterContext::AddPakFile`，核对剩下的条目。
5. 回到 `Source/Runtime/PakFile/Private/IPlatformFilePak.cpp` 的 `Mount` 和 `FindFileInPakFiles`，查看 `_P.pak`、初始顺序、文件名版本和删除记录的处理。后缀只影响特定路径的优先级，不能弥补目标路径不匹配或缺项。

## 05　换成真正的项目 Release

使用有完整构建能力的 **Windows Development 传统 Pak** 练习项目，关闭 IoStore 及不兼容的 Zen Cook 输出。保留一致的引擎、平台、构建配置、地图集和分包规则。先在 Project Launcher 自定义配置中确认完整包能运行。下列 PowerShell 是项目命令模板，未在本次环境执行。项目特有的 Target 和地图参数以自己的成功日志为准。

~~~powershell
$uat = 'D:\UE\Engine\Build\BatchFiles\RunUAT.bat'
$project = 'D:\Lab\PakLab\PakLab.uproject'
$common = @('BuildCookRun', "-project=$project", '-noP4', '-platform=Win64',
            '-clientconfig=Development', '-build', '-cook', '-stage', '-pak', '-package')
& $uat @common '-CreateReleaseVersion=1.0'
if ($LASTEXITCODE -ne 0) { throw 'Baseline failed' }
~~~

**先停。** 核对项目 `Releases/1.0/` 下目标平台的实际元数据和比较输入，并另存这一轮的 Cook 结果、注册表、完整分组、暂存产物、工具版本和构建日志。缺项就先定位本分支存放位置。保留独立副本，下一轮复用的 Stage 目录可能被重写。新实验别覆盖已有同名 Release。

只换一张海报，保持逻辑路径，保存后在同一个 PowerShell 会话执行。

~~~powershell
& $uat @common '-GeneratePatch' '-BasedOnReleaseVersion=1.0'
if ($LASTEXITCODE -ne 0) { throw 'Patch failed' }
~~~

检查工具的真实基线路径、完整响应文件与最终 `*_P.pak` 清单。用干净的测试副本分别启动 1.0 和 1.0 加候选，查海报和没动过的大厅。Project Launcher 的对应设置是指定所基于的 Release 并启用 Generate Patch。平台分发和 Android 客户端接入另看 EX11。

## 06　换一张图为什么带出了几十兆

Epic 在工程层面用 Cook 后的 Package 解释更新粒度。到传统工具层面还要看实际的文件条目、配套数据和写入策略。不能从普通文本实验推出某个版本必定成对重发所有 `.uasset/.uexp/.ubulk`。本地源码里还有受编译开关控制的配对路径，以及为减少寻道而保留额外内容的 `ApplyGapFilling` 分支。先核实开关，再归因。

做一个最有用的对照。**先不改任何资产，独立构建一份相对 1.0 的空改动补丁**。若它已经很大，按包名比较两轮 Cook 结果、分组漂移、序列化与工具设置。若它很小而换图后暴涨，按新增、变化、删除、跨组移动分别排序，挑最大的三个对象回查来源。最后另量下载器真正传输的字节。

真正的结课题是让 1.1 玩家和直接从 1.0 上来的玩家看到同一份 1.2。下一课开始，打包机得把“这一版需要哪些文件”准确告诉设备。

---

**Epic 资料**　[创建基线与传统补丁 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-in-unreal-engine?lang=en-US) · [发布后的补丁策略 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/updating-unreal-engine-projects-with-patches-after-release?lang=en-US)

源码相对 `Engine/`，实现细节取自本地 UE 5.7.4 分支静态阅读。链接标注查阅时的文档版本。[验证范围与复现实验](build-lab/README.md)

[← EX07](EX07-delivery-layout.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX09 →](EX09-chunkdownloader.md)
