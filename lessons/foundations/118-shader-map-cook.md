# 第 118 课 · 编辑器秒开材质，为什么 Android 包还会缺 Shader？

[目录](../README.md) · [上一课](117-shader-permutations.md) · [离线实验](../../demos/advanced/118-shader-map-cook.html)

UE5 C++ 基础 · 新编 · 约 65 分钟

第 117 课的雨滴材质在编辑器里打开得很快。换到 Android 测试包，第一次进入雨天却显示回退材质。有人提议把开发机的 DDC 一起拷到手机。先定位这次需要的到底是哪一个平台、哪一组静态参数、哪一种顶点工厂的着色器。

![命中缓存只是构建过程中的一步](../../assets/advanced/118-shader-map-cook.svg)

## 一、三份记录不能互相替代 · 15 分钟

| 证据 | 可以确认 | 仍待确认 |
|---|---|---|
| 编辑器材质预览正常 | 当前预览路径可用 | Android 目标组合是否存在 |
| Cook 命中 DDC | 本次请求找到派生结果 | 交付时是否包含并可访问 |
| 运行时打开着色器代码库 | 某份库已打开 | 指定材质和变体是否可用 |

FMaterialShaderMap 组织与材质相关的着色器集合。DDC 保存构建过程可复用的派生数据。采用共享着色器代码库时，Cook 会把可共享的代码组织进目标产物。三者回答的问题分别是需要哪些、能否复用、怎样交付。

## 二、沿一次请求追到编译进程 · 20 分钟

在 Runtime/Engine/Private/Materials 下搜 FMaterial::CacheShaders、FMaterialShaderMap::LoadFromDerivedDataCache 和编译入口。不同版本存在异步查询和分段流程，沿本分支实际调用点观察。记录平台、质量级别、静态参数和依赖的着色器类型。

~~~mermaid
flowchart TD
 A[形成目标材质请求] --> B{已有可用映射吗}
 B -->|有| C[复用内存结果]
 B -->|没有| D[查询派生数据]
 D -->|命中| E[恢复映射]
 D -->|缺失且允许编译| F[编译管理器分派作业]
 F --> G[收集结果并写回缓存]
 E --> H[目标 Cook 收集]
 G --> H
 C --> H
~~~

继续到 ShaderCompiler.cpp 及 Engine/Source/Programs/ShaderCompileWorker。找 FShaderCompilingManager 如何收集和分派作业，如何处理失败输出。进程数、队列长度和唯一代码数量含义不同。图中是允许编译的开发或构建流程，常规 Cooked 移动包不能假设会在手机上补跑这套工具。

## 三、从交付物反向追 · 15 分钟

在 Runtime/RenderCore/Public/ShaderCodeLibrary.h 查 FShaderCodeLibrary，追目标平台收集和运行时 OpenLibrary 的路径。先确认项目是否启用了共享材质着色器代码，再从 Cook、Stage、安装清单和运行时挂载记录对齐构建号。若有按需内容，核对资产与相应代码是否同时可用。

下面是对照用的记录格式，字段来自不同阶段，需由实验者填写，不代表引擎自带日志。

~~~text
Build / Platform / Quality / Material / Static parameters
Vertex factory / Pass / Compile result / Cook inclusion
Installed content / Opened library / First material warning
~~~

看到默认材质时先读最早一条具体的编译、加载或材质用法警告。纹理缺失、材质不支持该顶点路径和渲染配置不同也会造成异常显示，不能由外观直接断定代码库缺失。

## 四、保留缓存做两轮实验 · 15 分钟

打开[交互实验](../../demos/advanced/118-shader-map-cook.html)，先让 DDC 命中但不交付，再让 DDC 未命中、编译成功且正常交付。比较谁能运行。模型固定目标请求合法、使用共享代码库，忽略其他失败来源。

实操固定同一个 Android 平台与质量配置，连续 Cook 两次，保留命中和作业统计。再只改第 117 课的静态参数，比较目标请求、Cook 警告和最终包。不要先清掉团队共享缓存，那会丢失对照条件。

现在即使着色器代码全都在包里，第一次绘制仍可能出现尖峰。下一课把同一对顶点与像素着色器放进两组不同的渲染状态。

## 资料与验证范围

[着色器开发](https://dev.epicgames.com/documentation/unreal-engine/shader-development-in-unreal-engine) · [派生数据缓存](https://dev.epicgames.com/documentation/unreal-engine/using-derived-data-cache-in-unreal-engine) · [着色器代码库](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/RenderCore/FShaderCodeLibrary)

以 UE 5.8 为研读目标，在线资料可能显示更新版本。HTML 下载后离线打开。图与实验为教学模型，未在项目分支编译或采集真机数据。

[下一课 · 顶点和像素着色器都一样，为什么还要第二条管线？](119-graphics-pso.md) · [返回目录](../README.md)
