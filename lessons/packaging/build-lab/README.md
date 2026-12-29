# Pak 构建实验台 · 从九个字节到一次升级

[Pak 路线](../PAK_SERIES.md) · [构建入口](../EX02-uat-to-unrealpak.md) · [补丁实验](../EX08-generate-patch.md) · [验收记录](RECORD.md)

只有十分钟就做一个预测。`Version=1` 先变 2，再恢复成 1。两次都与原始版本比较，第二个补丁里还有 Version.txt 吗？以下命令均在本目录执行，使用 Python 3.9+ 标准库。本次使用 Windows、Python 3.10.11。

## 路线一　不用安装 UE

~~~powershell
python lab.py patch
python lab.py
python -m unittest -v
~~~

不传参数运行全部八组纸面模型。[lab.py](lab.py) 只读内置示例，不联网，不接触项目文件。练习时在独立副本中改一个输入，观察哪条预测需要重写。[test_lab.py](test_lab.py) 保留起始条件下的预期结果。

| 参数 | 改一个条件 | 检验的判断 |
| --- | --- | --- |
| `cook` | 把海报加入入口，或者补一条边 | 从起点能到哪里，第一条来路是什么 |
| `chunks` | 给两个兄弟组补一个已选父组 | 已有分配、编号去重和父组消冗 |
| `volumes` | 把 7 改成 11 | 单项上限、保序拆卷 |
| `layout` | 给 1003 加上对 1001 的前置要求 | 交付计划要拒绝环，共享组只取一次 |
| `patch` | 让 1.1 在 1.2 试验中仍可见 | 同基线补丁叠加的旧值 |
| `manifest` | 把 Tab 替换为空格，或把 1001 换成 1099 | 一份清单能解析，也可能没有业务必需组 |
| `io` | 改内容代号，保留同一 ID | 同一、变化、新增和旧集独有 |
| `release` | 在确认之前模拟下一次启动 | 回到先前确认的组合，旧回调不能越过试用检查 |

`groups` 由你显式提供已知的全部祖先，不实现 Asset Registry 的管理算法。`volumes` 按输入顺序装入不可分割条目，不估算真实压缩。`overlay` 按从低到高的顺序替换普通字典，没有模拟挂载根、重名同优先级或跨组移动。`check_manifest` 限定课堂的 Windows、简单文件名、单一子目录和五列格式。`Record` 只模拟整条记录替换，版本字符串用作教学标识。正式流程还需要独立的单次试用 ID，防止同版本重试时混入旧回调，以及真实持久化、授权、空间与失败处理。

## 路线二　让 UnrealPak 真的写一次

使用可信的本机 UnrealPak 工具和自建测试目录。脚本只生成普通文本，不需要项目、内容服务器、密钥或任何游戏安装包。

~~~powershell
python real_pak.py "D:\UE\Engine\Binaries\Win64\UnrealPak.exe"
~~~

[real_pak.py](real_pak.py) 在当前目录创建唯一 `PakLab-*` 子目录。可用 `--out` 指向一个已有的独立父目录。脚本保留所有输入、响应文件、工具日志、Pak 和解出的文本。不需要把这些临时内容提交进 Git。若本地实际工具的列表格式、命令或删除机制不同，脚本会报告失败，请对照该轮的 stdout 和日志，不要将异常改写成通过。

1. 打开 `v12_P.rsp` 找 Version。右侧目标名与基线相同。
2. 对照 `v12_P-list.stdout.txt` 和 `v12_P-live.stdout.txt`。第一个由 `-List` 产生，第二个额外传入 `-ExcludeDeleted`。只有第一份应出现 Old。
3. 看 `v12_P-extracted`。只有 New 可提取。再看 base 中 Version 的实际字节，推算客户端只激活 base 与 v12_P 的结果。

| 这次实际运行 | 可解出正文 | 只在未过滤列表出现 | 容器长度 |
| --- | --- | --- | ---: |
| base | Old、Stable、Version=1 | 无 | 679 B |
| only_P | Version=2 | 无 | 484 B |
| v11_P | New、Version=2 | Old | 608 B |
| v12_P | New | Old | 503 B |

这次运行使用基于 UE 5.7.4 的本地 Win64 工具。未显式请求压缩、加密或签名。每份执行 4 个工具操作，检查退出码、文件存在、两套列表和解出内容。长度只记录实测值，不作为跨版本断言。另用 EX02 单文件 PowerShell 实际验证了两个挂载根，用 EX09 脚本从 v11_P 生成了一行含真实 Tab 的清单。

## 路线三　再到引擎项目

**实验环境**　先用可独立打包的新工程和 Windows Development。项目名示例为 PakLab。所有改动使用工程副本，每轮使用独立归档。传统路径先启用 Use Pak File，关闭 Use Io Store，选择兼容的散文件 Cook 输出。若分支启用了 Zen Store，检查 `bUseZenStore` 的实际生效值与 UAT 日志，改用该分支支持的传统输出配置并做全新 Cook。不要拿旧的 Zen 清单继续暂存。目标要求 IoStore 时保留平台要求，改走 EX10 对照。

| 阶段 | 固定条件 | 留下什么供下一课使用 |
| --- | --- | --- |
| EX02–03 | 同一目录与地图，分别改变目标路径和 Cook 入口 | UFS 路径、本轮命令、CookedPackages、来源 |
| EX04–06 | 开 Generate Chunks，检查强制关闭设置、目标平台和标签扫描 | 管理者、分配前后、每组清单、UAT 响应文件与物理卷 |
| EX07–08 | 保留可重建的 1.0，独立归档，分别基于它产出候选 | 两份差异、完整目标和空改动对照 |
| EX09–10 | 下载清单与容器清单分开，平台与存储模式匹配 | 文件身份、版本、映射、I/O 数据与挂载结果 |
| EX11 | Android 独立基线，测试设备、包标识、文化和纹理目标固定 | [逐批次验收表](RECORD.md) |

**源码口径**　本文系列对照 Epic 5.8 公开 API 与本地 5.7.4 分支中的 AutomationTool、Cooker、AssetManager、PakFileUtilities、ChunkDownloader 及 IoStoreUtilities。文中实现分支、文件名与变量来自静态阅读，不代表每个版本都有同样行为。部分流程采用 Epic 5.9 文档补充，按查阅时的版本标记。可变链接打开后请核对页面版本。图均为自绘机制示意。

**验收范围**　已执行八组模型、22 项单元测试和上述独立文本实验。未执行项目级 UAT/Cook、编辑器标签组合、C++ 编译、插件联网、IoStore 实包和 Android 真机验收。正式项目不要用实验输入替换正在使用的制品。

[回到第一节](../EX02-uat-to-unrealpak.md) · [进入实战验收](../EX11-android-release-lab.md)
