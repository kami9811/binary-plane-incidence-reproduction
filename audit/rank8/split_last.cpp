// Independent rank-seven to rank-eight enumeration using multiplicity splits.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <vector>

using Word = std::uint64_t;
constexpr int FIBERS = 128;
constexpr int AMBIENT = 256;
using Parent = std::array<int, FIBERS>;
using Child = std::array<int, AMBIENT>;

struct Counts {
    std::uint64_t eligible = 0, lifted = 0, saturation = 0, singleton = 0;
};

struct Fiber {
    int point, lo, hi;
    Word begin;
};

struct Enumerator {
    explicit Enumerator(bool check_weights) : weighted(check_weights) {}

    bool weighted;
    Counts totals;
    Parent parent{}, split{}, coordinates{};
    std::vector<Fiber> free_fibers, pivot_fibers;
    std::vector<Word> code;

    static int weight(Word word) { return __builtin_popcountll(word); }

    bool eligible() const {
        if (parent[0] < (weighted ? 2 : 1) || parent[0] > 5 ||
            *std::max_element(parent.begin(), parent.end()) > 10) return false;
        if (!weighted) return true;
        if (*std::max_element(parent.begin() + 1, parent.end()) < 4) return false;
        // Necessary projected saturation check. For an empty nonzero fiber,
        // pairs of source support points must represent both preimages.
        Parent capacity{};
        for (int p = 0; p < FIBERS; ++p) {
            for (int q = 0; q < p; ++q)
                capacity[p ^ q] += std::min(parent[p], 2) * std::min(parent[q], q == 0 ? 1 : 2);
        }
        for (int p = 1; p < FIBERS; ++p)
            if (!parent[p] && capacity[p] < 2) return false;
        return true;
    }

    void prepare() {
        free_fibers.clear();
        pivot_fibers.clear();
        coordinates.fill(0);
        split.fill(0);
        code.assign(FIBERS, 0);
        std::vector<int> points;
        Parent beginning{};
        int position = parent[0];
        for (int p = 1; p < FIBERS; ++p) {
            if (!parent[p]) continue;
            points.push_back(p);
            beginning[p] = position;
            position += parent[p];
        }
        std::sort(points.begin(), points.end(), [&](int a, int b) {
            return parent[a] != parent[b] ? parent[a] < parent[b] : a < b;
        });
        std::vector<int> span{0};
        for (int p : points) {
            Fiber fiber{p, std::max(0, parent[p] - 5), std::min(5, parent[p]),
                        Word(1) << beginning[p]};
            if (!coordinates[p]) {
                int size = static_cast<int>(span.size());
                for (int j = 0; j < size; ++j) {
                    int q = p ^ span[j];
                    coordinates[q] = size + j;
                    span.push_back(q);
                }
                fiber.hi = std::min(fiber.hi, parent[p] / 2);
                pivot_fibers.push_back(fiber);
            } else {
                free_fibers.push_back(fiber);
            }
            Word group = ((Word(1) << parent[p]) - 1) * fiber.begin;
            for (int f = 1; f < FIBERS; ++f)
                if (__builtin_parity(f & p)) code[f] |= group;
        }
        if (position != 35 || span.size() != FIBERS)
            throw std::runtime_error("parent does not span rank seven");
        for (int f = 1; f < FIBERS; ++f) {
            int w = weight(code[f]);
            if (!w || w > 20 || w % 4) throw std::runtime_error("invalid parent codeword weight");
        }
        std::sort(code.begin(), code.end(), [](Word a, Word b) { return weight(a) > weight(b); });
    }

    bool singletons_in_planes(const Child &child, const std::vector<int> &support) const {
        std::array<bool, AMBIENT> covered{};
        for (int p : support) {
            if (child[p] != 1 || covered[p]) continue;
            for (int a : support) {
                int b = p ^ a;
                if (a >= b || !child[b]) continue;
                for (int q : support) {
                    if (q == p || q == a || q == b) continue;
                    if (!child[q ^ p] || !child[q ^ a] || !child[q ^ b]) continue;
                    for (int t : {p, a, b, q, q ^ p, q ^ a, q ^ b}) covered[t] = true;
                    break;
                }
                if (covered[p]) break;
            }
            if (!covered[p]) return false;
        }
        return true;
    }

    void candidate(Word word, bool has_mark) {
        if (weighted && !has_mark) return;
        if (weight(word) % 4) return;
        for (Word previous : code)
            if (weight(previous ^ word) > 20) return;
        ++totals.lifted;
        Child child{};
        child[FIBERS] = parent[0];
        std::vector<int> support{FIBERS};
        for (int p = 1; p < FIBERS; ++p) {
            child[p] = parent[p] - split[p];
            child[p + FIBERS] = split[p];
            if (child[p]) support.push_back(p);
            if (child[p + FIBERS]) support.push_back(p + FIBERS);
        }
        std::array<int, AMBIENT> pairs{};
        for (auto b = support.begin(); b != support.end(); ++b)
            for (auto a = support.begin(); a != b; ++a)
                ++pairs[*a ^ *b];
        for (int p = 1; p < AMBIENT; ++p) {
            int minimum = child[p] ? (weighted ? 0 : 3 * child[p]) : 1;
            if (pairs[p] < minimum) return;
        }
        ++totals.saturation;
        if (!singletons_in_planes(child, support)) return;
        ++totals.singleton;
        for (int t : child) std::cout << t << ' ';
        std::cout << '\n';
    }

    bool heavy_split(int p, int amount) const {
        return amount >= 2 && parent[p] - amount >= 2;
    }

    void choose_pivots(int j, int needed, int total, Word word, bool has_mark) {
        if (j == static_cast<int>(pivot_fibers.size())) {
            candidate(word, has_mark);
            return;
        }
        const Fiber &f = pivot_fibers[j];
        int low = f.lo + ((f.lo ^ (needed >> j)) & 1);
        for (int a = low; a <= f.hi && total + a <= 20; a += 2) {
            split[f.point] = a;
            choose_pivots(j + 1, needed, total + a,
                          word | (((Word(1) << a) - 1) * f.begin),
                          has_mark || heavy_split(f.point, a));
        }
    }

    void choose_free(int j, int syndrome, int total, Word word, bool has_mark) {
        if (j == static_cast<int>(free_fibers.size())) {
            choose_pivots(0, coordinates[syndrome], total, word, has_mark);
            return;
        }
        const Fiber &f = free_fibers[j];
        for (int a = f.lo; a <= f.hi && total + a <= 20; ++a) {
            split[f.point] = a;
            choose_free(j + 1, syndrome ^ (a & 1 ? f.point : 0), total + a,
                        word | (((Word(1) << a) - 1) * f.begin),
                        has_mark || heavy_split(f.point, a));
        }
    }

    void lift() {
        if (!eligible()) return;
        ++totals.eligible;
        prepare();
        choose_free(0, 0, parent[0], (Word(1) << parent[0]) - 1, false);
    }
};

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    const std::string mode(argv[1]);
    if (mode != "simple" && mode != "weighted") return 1;
    Enumerator search{mode == "weighted"};
    int parents = 0;
    while (std::cin >> search.parent[0]) {
        for (int p = 1; p < FIBERS; ++p)
            if (!(std::cin >> search.parent[p])) return 2;
        if (*std::min_element(search.parent.begin(), search.parent.end()) < 0 ||
            *std::max_element(search.parent.begin(), search.parent.end()) > 35 ||
            std::accumulate(search.parent.begin(), search.parent.end(), 0) != 35) {
            std::cerr << "invalid parent point multiplicities in row " << parents + 1 << '\n';
            return 2;
        }
        search.lift();
        ++parents;
    }
    const auto &t = search.totals;
    std::cerr << "parents " << parents << " eligible " << t.eligible
              << " lifts " << t.lifted << " saturation " << t.saturation
              << " singleton " << t.singleton << '\n';
}
