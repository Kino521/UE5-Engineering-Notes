# EX08　返场换回夜景，补丁里怎么没有海报？

策划给你发了两张图。开幕用金色日出，右上角放个可领的礼盒。周末返场时，换回以前那张蓝色夜景，礼盒保留。

![原包是夜景和雪花。开幕换成日出和礼盒。返场换回夜景，保留礼盒。](fair-poster.svg)

你准备发返场补丁。美术问「那张夜景图放进去了吗？」

你解开补丁看了一眼。**只有礼盒。** 更奇怪的是，一台新手机装完以后，夜景和礼盒都对。

## 打补丁时，拿谁来比？

先看新玩家的手机。他装好最初的活动包，已经有蓝色夜景和一枚雪花。这次要给他蓝色夜景和礼盒，最省事的办法是什么？

给他礼盒，告诉游戏别再用雪花。夜景图手机上已经有了，省得再传一遍。

老玩家记得上周的日出，所以他会说「海报变了」。打包机拿到的对照物却是**最初发给所有人的那份原包**。这份拿来比较的包就叫基线。我们两次打补丁选的都是它。

![两次打补丁都和原包比较。开幕要写一张新图，返场可以沿用原图。](EX08-design.svg)

## 真的打一次，看看大小

这次用的是你刚才看到的[夜景图](build-lab/art/night.svg)、[日出图](build-lab/art/sunrise.svg)和小图标。两张海报写入包里都叫 `Poster.svg`。返场直接取回最初的那份文件，连一个字节都没改。

下面是 Windows 上用 UE 5.7.4 的 UnrealPak 实际生成的四个传统 Pak。后三行各自跟第一行比。

| 这次要做什么 | 生成的文件 | 能从中解出什么 | 另有删除记录 | 实测字节 |
| --- | --- | --- | --- | ---: |
| 先发原包 | `base.pak` | 夜景、边框、雪花 | 无 | 13,545 |
| 做个对照，只换日出 | `poster_P.pak` | 日出 | 无 | 12,839 |
| 正式开幕 | `fair_P.pak` | 日出、礼盒 | 雪花 | 13,290 |
| 周末返场 | `encore_P.pak` | 礼盒 | 雪花 | **828** |

「删除记录」是一条给查找代码看的信息。它让符合条件的旧条目不再被读到。原包本身还留在手机上。你在普通清单里能看见雪花的名字，解包却拿不到雪花图。

## 老玩家的手机多了什么？

多了上周的开幕补丁。假如查找顺序是「返场补丁、开幕补丁、原包」，第一份找不到海报，第二份就找到了金色日出。游戏不会接着去拿蓝色夜景。

[下载试玩，选「03 活动返场」](https://github.com/Kino521/UE5-Engineering-Notes/raw/refs/heads/main/lessons/packaging/poster-lab.html)，先看新玩家，再切到老玩家。点一下「停用开幕补丁」，观察哪样东西变了、哪样没变。

这里能单独停用开幕补丁，是因为我们专门制作了两份都能搭配同一个原包使用的补丁。若下一次是按开幕后的内容继续做增量，就要先核对缺了开幕包还能不能用。

<details>
<summary>跟着做一遍，为什么输入清单上有图，输出包里却没图？</summary>

到仓库的 [build-lab](build-lab/README.md) 目录执行。脚本只读本课自带的几张图，所有输出都放在新建的 `PakLab-…` 文件夹里。

~~~powershell
$tool = 'D:\UE\Engine\Binaries\Win64\UnrealPak.exe'
python real_pak.py $tool
~~~

进入输出目录。先打开 `encore_P.rsp`，里面列了海报、边框、礼盒。它表达的是**这次希望玩家最终拥有的完整内容**。如果只写礼盒，工具就难以区分另外两项是「照旧」还是「不要了」。

再打开 `base.rsp`。新旧两行海报的来源目录不同，右列的名字都是 `../../../PakLab/Content/Fair/Poster.svg`。这次两份源图的内容也完全相同。

~~~powershell
& $tool (Resolve-Path -LiteralPath '.\encore_P.pak').Path -List
& $tool (Resolve-Path -LiteralPath '.\encore_P.pak').Path -List -ExcludeDeleted
Get-ChildItem -LiteralPath .\encore_P-extracted -Recurse -File
~~~

第一条能列出礼盒和雪花的删除记录，第二条只剩礼盒，第三条在脚本解出的文件里也只能找到礼盒。边框和夜景都由原包提供。

想单独重做返场补丁，在上述目录运行下面的命令。工具启动后可能切换工作目录，输入和输出都传绝对路径。`-Create` 右边是你希望得到的全套内容，`-GeneratePatch` 右边是拿来比的原包。

~~~powershell
$out = Join-Path (Get-Location).Path 'replay_P.pak'
if (Test-Path -LiteralPath $out) { throw 'Choose a fresh name' }
$rsp = (Resolve-Path -LiteralPath '.\encore_P.rsp').Path
$base = (Resolve-Path -LiteralPath '.\base.pak').Path
& $tool $out "-Create=$rsp" "-GeneratePatch=$base"
if ($LASTEXITCODE -ne 0) { throw 'Patch failed' }
& $tool $out -List
~~~

[real_pak.py](build-lab/real_pak.py) 还会自动核对每份清单、解出的文件名和内容。把四个字节数当作本次记录，换工具时先核对内容。

</details>

<details>
<summary>换成游戏工程，在 Project Launcher 里怎么生成补丁？</summary>

用自己的 Windows Development 练习项目做一遍。固定引擎、目标平台、地图、分包设置和 Cook 输出方式。下面是项目练习步骤，表格中的数字来自上面的独立 SVG 实验。

1. 在 Project Launcher 新建自定义配置，选择支持传统 Pak 的输出，打开打 Pak，关闭 IoStore 及不兼容的 Zen Cook 输出。用 **By the Book** 做完整 Cook。在发布选项创建命名发布 `SnowBase`。先验证大厅和集市都能启动。
2. 核对 `Releases/SnowBase/` 下目标平台的元数据。独立保存原始 Cook 结果、资产注册表、分组、完整 Pak、构建参数和日志。后续暂存目录会被复用。先确认能找到供比较的源包。
3. 保持 `T_Poster` 的资产路径不变，重新导入日出图，加礼盒，移除雪花及对应引用。复制配置，关闭创建原始发布的选项，选择基于 `SnowBase`，勾选 **Generate Patch**。构建后检查 UAT 交给工具的真实源包路径和生成的 `*_P.pak`。保存这一轮产物。
4. 从源代码管理中恢复最初那份海报资产，保留礼盒，再次以 `SnowBase` 为依据生成返场补丁。确认命令行没有把开幕补丁也选作比较输入。用两份干净的原包副本分别加开幕、返场补丁，冷启动检查画面。
5. 如果平台实际走整包或 IoStore 分支，记录它使用的构建方式。[EX10](EX10-iostore-patch.md) 会讲另一种对比方法。

</details>

<details>
<summary>从源码看，哪一行决定不再写入夜景图？</summary>

从 `Source/Programs/AutomationTool/Scripts/CopyBuildToStagingDirectory.Automation.cs` 的 `CreatePaks` 追到 `GetPakFileSpecificUnrealPakArguments`。看 `IsGeneratingPatch`、目标平台的策略、源 Pak 路径和本次分组。UAT 把选中的发布名换成工具能读到的实际文件路径或匹配式。

在 `Source/Developer/PakFileUtilities/Private/PakFileUtilities.cpp` 的 `ExecuteUnrealPak` 写包分支依次看下面几处。

1. `GenerateHashesFromPak` 从源包建立比较数据。确认读的是原包，尤其留意通配符是否还匹配到了别的补丁。
2. `CollectFilesToAdd` 整理目标文件。这时返场的 `Poster.svg` 还在。
3. `GetNewDeleteRecords` 找出旧包有、目标里没有的条目。这里是 `Snow.svg`。零字节文件仍有正文条目，和删除记录分开观察。
4. `RemoveIdenticalFiles` 里看 `FileIsIdentical` 和保留标记。夜景图和边框与原包相同，礼盒是新的。停在 `FPakWriterContext::AddPakFile` 查看最后留下了什么。
5. 回到 `Source/Runtime/PakFile/Private/IPlatformFilePak.cpp` 的 `Mount` 和 `FindFileInPakFiles`。记录实际挂载顺序、查找顺序、命中的文件与删除记录。这里只演示一种顺序，文件后缀不能保证所有项目按这三张表查找。

</details>

<details>
<summary>游戏里只改一张图，为什么能打出几十兆？</summary>

Epic 在工程层面用 Cook 后的 Package 解释更新粒度。到传统工具层面还要看实际的文件条目、配套数据和写入策略。不能从普通 SVG 文件实验推出某个版本必定成对重发所有 `.uasset/.uexp/.ubulk`。本地源码里还有受编译开关控制的配对路径，以及为减少寻道而保留额外内容的 `ApplyGapFilling` 分支。先核实开关，再归因。

做一个最有用的对照。**先不改任何资产，独立构建一份相对原包 的空改动补丁**。若它已经很大，按包名比较两轮 Cook 结果、分组漂移、序列化与工具设置。若它很小而换图后暴涨，按新增、变化、删除、跨组移动分别排序，挑最大的三个对象回查来源。最后另量下载器真正传输的字节。

</details>

---

**Epic 资料**　[创建基线与传统补丁 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-in-unreal-engine?lang=en-US) · [发布后的补丁策略 · 5.9](https://dev.epicgames.com/documentation/unreal-engine/updating-unreal-engine-projects-with-patches-after-release?lang=en-US)

源码路径从 `Engine/` 算起。按本地 UE 5.7.4 分支核对，其他分支可按函数名搜索。[验证范围与复现实验](build-lab/README.md)

[← EX07](EX07-delivery-layout.md) · [Pak 总路线](PAK_SERIES.md) · [实验台](build-lab/README.md) · [EX09 →](EX09-chunkdownloader.md)
