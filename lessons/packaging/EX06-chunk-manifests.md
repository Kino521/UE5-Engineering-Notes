# EX06　只开一个活动，为什么要下两个 Pak？

玩家点了一次「进入集市」。下载窗口先走完一个文件，又开始下第二个。两份文件的名字里都带着 1001。

测试问「同一个活动，是不是下了两遍？」

**把两个文件打开，看里面各装了什么。** 这一步比研究文件名快。

## 活动只有一个，文件可以有两个

单独拿集市里的三件东西来算。摊位 6 MiB，灯笼 4 MiB，雪景 7 MiB。假设我们给每个 Pak 设了 10 MiB 的预算，按这个顺序装。

![第一个 Pak 里有摊位和灯笼，正好 10 MiB。第二个只有 7 MiB 的雪景。](EX06-design.svg)

第一个正好装满。再放雪景就超了，只好另开一个。玩家只进了一个活动，三个资源也都只下了一次。

**1001 告诉你这几件东西要一起给玩家。文件大小上限决定它们能不能放在同一个 Pak 里。** 如果下载代码只取第一个文件，进度条能跑满，进场时却缺了雪景。

这里的大小是拆包练习的假设值。真实项目还要算压缩、索引和对齐。碰上单个就有 11 MiB 的资源，这条拆包逻辑还可能直接报错。

## 下次看到两份 Pak，按这个顺序查

1. 在构建日志里找这次用的 `pakchunklist.txt`。打开它列出的集市子清单，确认有哪些分卷。
2. 对两个传统 Pak 分别运行 `UnrealPak.exe "Pak 的绝对路径" -List`。把挂载根和条目名拼完整，找同一张图。
3. 两边装的东西不同，就把两个文件都写进下载清单。如果两边真有同路径、同内容的图，再回去查是谁要求打两份。

同名的两张图如果内容不同，先别删。等讲到 [EX08 的返场活动](EX08-generate-patch.md)，你会看到游戏为什么需要保留两张同名海报。

<details>
<summary>从规则到成品，在哪四个地方查这枚印章？</summary>

| 纸上记号 | 真正交给下游的东西 | 去哪里找 |
| --- | --- | --- |
| R，规则结果 | Package 的候选编号 | EX04 返回数组，Asset Audit 作辅助 |
| M，Cook 清单 | 分组列表及每组对应的条目 | 本轮 Metadata 下的 `ChunkManifest/pakchunklist.txt` 及它引用的文件 |
| S，暂存与写包输入 | 可供某个容器使用的源文件与目标名 | UAT 日志里的 `PakList_*.txt`、命令文件或 IoStore 对应输入 |
| P，成品 | 各物理容器实际包含的数据 | 传统包用 `-List`，IoStore 走 [EX10](EX10-iostore-patch.md) |

先把这四格写在纸上。R 是包名，M 可能是无扩展名的 Cook 路径，S 有源、目标两列，P 可能只显示相对名。**先确认说的是同一个包，再比较它出现在哪些组。** 例如 `Shared/T_Frame` 的导出文件和主体文件是配套数据。两个不同目录下的同名贴图也应分别计数。

</details>

<details>
<summary>读源码，查父子组去重、分卷上限和 UAT 的额外规则</summary>

### 第一次整理发生在 Cooker

打开 `Source/Editor/UnrealEd/Private/Commandlets/AssetRegistryGenerator.cpp`。从 `FinalizeChunkIDs` 进入 `FixupPackageDependenciesForChunks`，观察 `ChunkManifests`、`FinalChunkManifests` 和 `UnassignedPackageSet`（本地变量拼写按源码搜索）。已经 Cook 却尚无分配的包有进入 0 组的回退路径。没有 Cook 出来的资源，走不到这一步。

假如玩家安装 1001 前**必有** 0，且两个组都有边框，把子组里的副本拿掉仍满足使用要求。看 `SubtractParentChunkPackagesFromChildChunks` 的父级累计集合，并和 EX04 的 `RemoveRedundantChunks` 对照。一个处理包的候选 ID，另一个在清单上处理父子重复。两个可独立安装的兄弟组之间，不能按这个理由随手删一份。还要核对实际的依赖图和跳过解析的配置。

从 `SaveManifests` 进入 `GenerateStreamingInstallManifest`。找 `PakChunkMaxChunkSize`、`SubChunkIndex`、`CurrentPakSize`。这份实现使用可取得的包数据大小估算，依序尝试放入，超出就留到下一卷。一个条目大到空卷也放不下时有错误分支。**不能指望设置上限就自动把一张巨型贴图切开。** 压缩、索引、对齐和估算缺失还会让成品字节与预算不同。

### 用一对父子组验证，不靠文件名猜

以下仅用于本地 5.7.4 结构的隔离练习，放在测试项目 `Config/DefaultEngine.ini`。开始前确认没有重复父级定义，且发行流程确实保证先装 1003。其他版本先查类所在模块、配置域与加载后的 `DependencyArray`，特别是 5.8 的类路径差异。

~~~ini
[/Script/UnrealEd.ChunkDependencyInfo]
+DependencyArray=(ChunkID=1001,ParentChunkID=1003)
~~~

先让同一测试资产进入 1001、1003 的候选集合。A 轮两个组独立，B 轮只增加上述关系。全新启动 Cooker，核对 1001 的祖先、EX04 的去冗余前后、最终两份 M 和 P。若 1003 没有被分配这张图，单加这条配置不能帮你搬过去。若 B 轮确实只在父组交付，下一步就要验证客户端是否真的先取得父组。

### 第二次整理发生在 AutomationTool

切到 `Source/Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs`。在 `CreatePaksUsingChunkManifests` 看一次 `StagingFile` 的处理。

1. `GetChunkManifestPath` 从本轮部署上下文定位元数据。读 `pakchunklist.txt`，再读各子清单。启用不同存储后，读者可能从包存储取文件。优先沿本轮日志定位。
2. 搜索 `FileNameToChunks` 和 `StripPackageExtension`。看原路径、去扩展名路径与斜杠变体匹配了哪些分组。记下 `PakList`。
3. 在 `ApplyPakFileRules` 前后各停一次。查当前平台生效的 Pak 规则、排除和覆盖，尤其是 `DefaultPakFileRules.ini`。未命中的普通暂存文件还可能进入默认组，按需文件等分支另看。
4. 在 `ResponseFile.TryAdd` 和 `bForceOneChunkPerFile` 处观察。设置说明写明单组模式预期采用请求中的低编号。此处实际动作是加入后停止继续枚举，要核对当次候选的产生和遍历顺序。它无法替你决定两个活动能否独立安装。

</details>

<details>
<summary>在小项目里分别试一次拆卷、重复和强制只放一组</summary>

在 `build-lab` 运行 `python lab.py volumes`。把第三个资源从 7 改成 11，先预测会出现第三卷还是失败。再试一次让单张恰好等于上限。

在工程里用 EX04 单独放的那张印章图做对照。固定传统 Pak、开启 Generate Chunks，确认没有 Generate No Chunks 覆盖。保存整个 A 批次，再一次只改一个条件。这里用 R 表示规则给出的编号，M 表示 Cook 分组清单，S 表示 UAT 的写包清单，P 表示最后生成的包。

| 实验 | 改动 | 期待捕捉的第一个差异 |
| --- | --- | --- |
| A → B | Max Chunk Size 从不限制改到可容纳每个单包、却容不下全组的字节数 | M 是否多出子清单，R 是否不变 |
| A → C | 恢复原上限，仅让第二个独立标签显式选中印章 | R 是否新增第二个候选 |
| C → D | 确认 C 仍有两份后，仅开启 Force One Chunk Per File | S 与 P 里剩哪组，单独安装另一组会不会缺图 |

若目标中另有更大的单包，会提前触发构建错误。使用小型专用练习项目，先量完整基线。查看归档时用[第 131 课工具](131-tool/pak_audit.py)或逐包 `-List`，按完整挂载路径归并。同路径同内容可能重复，同路径不同内容先查版本覆盖，删除记录不能算一个可用副本。

</details>

---

**Epic 资料**　[清单生成器 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Editor/UnrealEd/FAssetRegistryGenerator?application_version=5.8) · [父子 Chunk 与去重 · 5.8](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/CoreUObject/UChunkDependencyInfo?lang=en-US) · [打包设置 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/project-section-of-the-unreal-engine-project-settings?lang=en-US)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX05](EX05-primary-asset-label-rules.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX07 →](EX07-delivery-layout.md)
