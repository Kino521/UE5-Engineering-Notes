// C++17 teaching model for lessons 21 and 22. No UE dependency.
// g++ -std=c++17 -pthread bag_lab.cpp -o bag_lab
#include <atomic>
#include <cassert>
#include <future>
#include <iostream>
#include <numeric>
#include <vector>

int main() {
    // Each access is atomic. Force BOTH reads to finish before either store.
    std::atomic<int> count{0};
    std::promise<void> go, readA, readB;
    auto start = go.get_future().share();
    auto split = [&](std::promise<void>& ready) {
        int old = count.load();
        ready.set_value();
        start.wait();
        count.store(old + 1);
    };
    auto a = std::async(std::launch::async, [&]{ split(readA); });
    auto b = std::async(std::launch::async, [&]{ split(readB); });
    readA.get_future().wait();
    readB.get_future().wait();
    go.set_value();
    a.get();
    b.get();
    assert(count.load() == 1);
    std::cout << "split = " << count.load() << '\n';

    count.store(0);
    auto add = [&]{ count.fetch_add(1); };
    auto x = std::async(std::launch::async, add);
    auto y = std::async(std::launch::async, add);
    x.get();
    y.get();
    assert(count.load() == 2);
    std::cout << "fetch_add = " << count.load() << '\n';

    // Independent immutable snapshots. Join on the console thread only.
    std::vector<int> bag{7, 13, 4, 6};
    int revision = 1;
    const int ticket = revision;
    auto sum = [](std::vector<int> part) {
        return std::accumulate(part.begin(), part.end(), 0LL);
    };
    auto left = std::async(std::launch::async, sum,
                           std::vector<int>(bag.begin(), bag.begin()+2));
    auto right = std::async(std::launch::async, sum,
                            std::vector<int>(bag.begin()+2, bag.end()));
    bag.push_back(5);
    ++revision;
    const auto total = left.get() + right.get();
    assert(total == 30 && ticket != revision);
    const auto current = sum(bag);
    assert(current == 35);
    std::cout << "discard v" << ticket << " = " << total
              << ", accept v" << revision << " = " << current << '\n';
}
