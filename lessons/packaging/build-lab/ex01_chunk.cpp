// EX01 独立练习，C++17。这里没有链接 UE，也不加载项目。
// 只演示普通 /Game/ 资源，已知管理者。所有正编号都直接依赖 0。
// 刻意固定遍历顺序。真实 UE 还会处理平台、启动包、已有规则和自定义依赖图。
#include <algorithm>
#include <iostream>
#include <vector>

namespace Lesson
{
using Ids = std::vector<int>;
struct Label { const char* Name; int ChunkId; };
using Labels = std::vector<Label>;

void Watch(const char* Step, const Ids& List)
{
    std::cout << Step << "  [";
    for (size_t i = 0; i < List.size(); ++i)
        std::cout << (i ? ", " : "") << List[i];
    std::cout << "]\n";
}

bool GetPrimaryAssetSetChunkIds(const Labels& Managers, Ids& OutChunkList)
{
    bool FoundRule = false;
    for (const auto& Rule : Managers)
    {
        if (Rule.ChunkId == -1) continue;
        FoundRule = true;
        if (std::find(OutChunkList.begin(), OutChunkList.end(), Rule.ChunkId) == OutChunkList.end())
            OutChunkList.push_back(Rule.ChunkId);
        Watch(Rule.Name, OutChunkList);  // 每看完一张标签，观察同一个数组。
    }

    // 仅适用于本练习的依赖图。没有 0 时，绝不能凭空把两组改成 0。
    if (std::find(OutChunkList.begin(), OutChunkList.end(), 0) != OutChunkList.end())
    {
        OutChunkList.erase(std::remove_if(OutChunkList.begin(), OutChunkList.end(),
            [](int id) { return id > 0; }), OutChunkList.end());
    }
    Watch("after parents", OutChunkList);
    return FoundRule;
}

bool GetPackageChunkIds(const Ids& ExistingChunkList, const Labels& Managers, Ids& OutChunkList)
{
    OutChunkList.insert(OutChunkList.end(), ExistingChunkList.begin(), ExistingChunkList.end());
    Watch("after existing", OutChunkList);
    // 实际 UE 用包名反查管理者。本练习直接提供查到的标签，方便单步。
    return GetPrimaryAssetSetChunkIds(Managers, OutChunkList);
}

bool Run(const char* Asset, const Ids& Existing, const Labels& Managers,
         const Ids& ExpectedIds, bool ExpectedFlag)
{
    Ids TargetChunks;
    std::cout << "\n" << Asset << "\n";
    Watch("caller", TargetChunks);
    const bool Found = GetPackageChunkIds(Existing, Managers, TargetChunks);
    Watch("back in caller", TargetChunks);
    std::cout << "bool=" << std::boolalpha << Found << "\n";
    for (int Id : TargetChunks)  // 只打印分配结果，不会在这里写出 Pak 文件。
        std::cout << "manifest " << Id << " <- " << Asset << "\n";
    return Found == ExpectedFlag && TargetChunks == ExpectedIds;
}
}

int main()
{
    using namespace Lesson;
    const Label Lobby{"PAL_Lobby", 0}, Fair{"PAL_Fair", 1001}, Ski{"PAL_Ski", 1002};
    const Label Unset{"PAL_Unset", -1};
    bool ok = Run("T_Frame", {}, {Lobby, Fair}, {0}, true);
    ok &= Run("T_Poster", {}, {Fair}, {1001}, true);
    ok &= Run("T_Seal", {}, {Fair, Ski}, {1001, 1002}, true);
    ok &= Run("T_Preassigned", {1001}, {Unset}, {1001}, false);
    ok &= Run("T_SameId", {}, {Fair, {"PAL_Stall", 1001}}, {1001}, true);
    ok &= Run("T_Reverse", {}, {Fair, Lobby}, {0}, true);
    ok &= Run("T_NoRule", {}, {}, {}, false);  // 后续清单的兜底不在这个函数中。
    std::cout << (ok ? "\n7 checks passed\n" : "\nMismatch\n");
    return ok ? 0 : 1;
}
