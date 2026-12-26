# 第 21 课 · 两个线程各加一次，为什么背包只多了一件？

[基础课目录](../README.md) · [上一课](020-delegate-lambda-lifetime.md) · [离线实验](../../demos/advanced/021-thread-safety.html) · [C++17 源文件](../../demos/advanced/bag_lab.cpp)

UE5 C++ 基础 · 约 65 分钟 · 2026-12-26 新编

第 20 课消除了重复订阅。现在一次点击只刷新一次，手机却仍会顿一下。你用 Insights 看了一帧，假设游戏线程原来有 12 ms 工作，背包筛选和统计又占了 7 ms。目标是 60 FPS，每帧约 16.67 ms。两段串起来是 19 ms。

把统计交给工作线程，游戏线程可以先处理输入。代价是结果可能晚到，而且统计期间，玩家仍能捡新装备。**把计算搬走之前，先决定谁可以改数据。**

## 一、用两件装备演一次故障 · 10 分钟

两批掉落各一件。为了防止冲突，你已经把计数器改成了原子整数。A 和 B 都先读数量，在自己的局部变量里加一，再写回。最后应该是几？

![两个线程先后写回相同的值](../../assets/advanced/021-thread-safety.svg)

第一个线程算对了，第二个也算对了。问题出在它们用的是同一个旧值。点开[交互实验](../../demos/advanced/021-thread-safety.html)，依次按 A、B、A、B，再重置按 A、A、B、B。只改执行顺序，结果就变了。

这里要把两种错误分清楚。

- **数据竞争**。在 C++ 里，两个线程对同一内存位置有冲突的访问，至少一次是非原子操作，又缺少必要的先行发生关系，就可能构成数据竞争。普通 int 上并发执行无同步的自增会导致未定义行为，不能只预测结果为 1 或 2。
- **丢失更新**。本实验所有共享计数读写都用原子操作，仍能丢掉一次增加。一次 load 和一次 store 各自不可分割，组合起来的整段操作却能被穿插。

## 二、修好计数，再故意加一个需求 · 15 分钟

```cpp
#include <atomic>
std::atomic<int> Count{0};
// 假设下面两种写法分别在两个线程上运行，每次实验都从零开始。
void SplitAdd()
{
    int Old = Count.load();
    Count.store(Old + 1);
}
void AddOne()
{
    Count.fetch_add(1);
}
```

第二种写法把读、加、写合成一次原子读改写。现在策划说，背包只能装 100 件，超出的发邮件。如果数量是 99，两个线程先分别检查小于 100，再各自 fetch_add，最后可能得到 101。操作本身已安全，业务条件却被破坏了。

可以让一个游戏线程统一决定是否收下两件物品。若确实需要多个线程共同修改同一份普通 C++ 仓库，就让检查与插入使用同一把锁。这里用数组长度作唯一数量来源。

```cpp
#include "CoreMinimal.h"
#include "Misc/ScopeLock.h"

class FBagStoreLab
{
    FCriticalSection Mutex;
    TArray<int32> Items;
public:
    bool TryAdd(int32 Id)
    {
        FScopeLock Guard(&Mutex);
        if (Items.Num() >= 100) return false;
        Items.Add(Id);
        return true;
    }

    TArray<int32> Snapshot()
    {
        FScopeLock Guard(&Mutex);
        return Items;
    }
};
```

返回 false 的路径也会析构 Guard。Snapshot 返回副本，调用方解锁后才能慢慢筛选。若改成返回数组引用，锁的保护在函数返回时就结束了。另一个线程 Add 引起扩容，旧地址可能失效。

**再想一步**　如果持锁期间 Broadcast，接收者可能回到仓库、获取别的锁或更新 UI。更稳妥的做法是先收集变更，在锁外把必要信息交给游戏线程。拥有者还要保证仓库和锁活到最后一个使用者退出。

## 三、沿作用域读引擎 · 15 分钟

从 Engine/Source/Runtime/Core/Public 开始。在 Rider 对 Guard 的构造和析构分别单步，观察提前返回路径。

| 查找位置 | 你要追的问题 |
| --- | --- |
| Misc/ScopeLock.h 中的 FScopeLock | 构造时拿到哪一个锁对象？离开作用域时由谁解锁？ |
| HAL/CriticalSection.h 中的 FCriticalSection | 当前目标平台选中了哪个实现？切换编译目标后再跳一次定义 |
| Containers/Array.h 中的 Add、Emplace 和增长路径 | 什么条件导致重新分配？调用方保留的元素指针还能用吗？ |
| Templates/SharedPointerInternals.h 的引用计数操作 | 回看第 19 课，哪些操作保护控制块？哪里保护了 Items？ |

最后一问就是陷阱。即便采用 ESPMode::ThreadSafe，引用计数的同步也不会替数组的写入加锁。给每个调用者各造一把局部锁同样无效，参与者必须遵守同一套同步规则。

## 四、换一种设计，让后台根本碰不到原数组 · 10 分钟

```mermaid
flowchart TD
    A["游戏线程拥有背包 v1"] --> B["复制统计需要的数值"]
    B --> C["后台只读快照，算出 30"]
    A --> D["玩家拾取物品，背包变成 v2"]
    C --> E{"回到游戏线程，版本仍相同？"}
    D --> E
    E -->|否| F["丢弃旧结果，安排最新统计"]
    E -->|是| G["提交显示"]
```

背包数据只在游戏线程修改时，可以在该线程一次取出版本号与数值副本。若有并发写者，版本号和数组也必须在同一同步范围内取得。复制一组 UObject 指针依然指向原对象。这里只取整数，工作线程既不解引用控件，也不遍历仍在变化的背包。

## 五、上机验证 · 15 分钟

下载 [bag_lab.cpp](../../demos/advanced/bag_lab.cpp)，在文件所在目录执行。Windows 可在 Visual Studio 开发者命令行使用 `cl /EHsc /std:c++17 bag_lab.cpp`，然后运行 bag_lab.exe。

```bash
g++ -std=c++17 -pthread bag_lab.cpp -o bag_lab
./bag_lab
```

先观察 split = 1 和 fetch_add = 2。找到 readA、readB 和 go。主线程等两次读取结束才放行写入，所以故障可以稳定复现。它没有依靠 sleep，也没有故意执行未定义行为。最后一行留给下一课。

**练习**　在纸上走一次仅剩一个空位的流程，给每一次检查和插入编号。再在 UE 测试工程里提前装入 99 件，让两个任务调用同一个 TryAdd，等两者都结束后取快照。验收条件是只有一次成功，最终恰好 100 件，获胜者可以不同。不要在每次插入时打印日志来测性能。

**复盘**　如果复制数值本身就花了 7 ms，后台方案还能解决最初的卡顿吗？在设备上把复制、排队、计算、提交四段分开计时，下一课就用这四段决定是否值得拆任务。

[Epic · FScopeLock](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/Core/FScopeLock) · [C++ 数据竞争](https://en.cppreference.com/w/cpp/language/multithread.html) · [原子读改写](https://en.cppreference.com/w/cpp/atomic/atomic/fetch_add.html)

---

HTML 下载后在本地浏览器打开。网页是教学模型，已验证脚本逻辑。独立 C++17 实验已编译运行。引擎源码按 UE 5.8 研读，在线资料可能默认显示其他版本。UE 片段未在定制分支编译，Android 性能数据待实测。

[继续第 22 课 · 任务依赖与调度](022-task-dependencies.md)
