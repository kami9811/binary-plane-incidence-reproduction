#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <vector>

#define main children_entry
#include "leave_children_gauge.cpp"
#undef main

using Word = std::uint64_t;
constexpr int points = 128;
constexpr int length = 35;
using Parent = std::array<int, points>;
using Child = std::array<int, 2 * points>;

int weight(Word word) { return __builtin_popcountll(word); }
bool odd(Word word) { return __builtin_parityll(word); }

std::vector<Word> nullspace(std::vector<Word> rows) {
    std::vector<int> pivots;
    std::vector<Word> basis;
    for (int bit = 0; bit < length; ++bit) {
        const Word mask = Word(1) << bit;
        auto leading = std::find_if(rows.begin() + pivots.size(), rows.end(),
            [mask](Word row) {return row & mask;});
        if (leading == rows.end()) continue;
        auto next = rows.begin() + pivots.size();
        std::swap(*leading, *next);
        for (auto it = rows.begin(); it != rows.end(); ++it)
            if (it != next && (*it & mask)) *it ^= *next;
        pivots.push_back(bit);
    }
    for (int bit = 0; bit < length; ++bit) {
        if (std::find(pivots.begin(), pivots.end(), bit) != pivots.end()) continue;
        Word word = Word(1) << bit;
        for (std::size_t i = 0; i < pivots.size(); ++i)
            if (rows[i] & word) word |= Word(1) << pivots[i];
        basis.push_back(word);
    }
    return basis;
}

// Count actual support-pair sums. An odd point degree needs at least
// three odd line directions to sum to zero, an even positive degree at least one line.
bool can_saturate(const Child& child) {
    std::array<int, 2 * points> pairs{};
    std::vector<int> support;
    for (int p = 1; p < 2 * points; ++p)
        if (child[p]) support.push_back(p);
    for (auto q = support.begin(); q != support.end(); ++q)
        for (auto p = support.begin(); p != q; ++p)
            ++pairs[*p ^ *q];
    if (support.size() > 32) return false;
    for (int p = 1; p < 2 * points; ++p) {
        if (!child[p] && !pairs[p]) return false;
#ifndef NO_FINAL_DEGREE
        if (child[p] && pairs[p] < ((child[p] & 1) ? 3 : 1)) return false;
#endif
    }
    return true;
}

bool all_singletons_have_plane(const Child& child) {
    for (int p = 1; p < 2 * points; ++p) {
        if (child[p] != 1) continue;
        std::vector<int> dirs;
        for (int q = 1; q < 2 * points; ++q)
            if (q < (p ^ q) && child[q] && child[p ^ q]) dirs.push_back(q);
        bool found = false;
        for (auto q = dirs.begin(); q != dirs.end() && !found; ++q)
            for (auto r = dirs.begin(); r != q && !found; ++r)
                found = child[*q ^ *r] && child[p ^ *q ^ *r];
        if (!found) return false;
    }
    return true;
}

std::array<std::uint64_t, 4> check(const Parent& parent) {
    std::array<std::uint64_t, 4> result{};
    if (parent[0] < 2 || parent[0] > 5 ||
        *std::max_element(parent.begin(), parent.end()) > 10) return result;

    if (*std::max_element(parent.begin()+1, parent.end()) < 4) return result;
    std::array<Word, points> groups{};
    std::vector<Word> previous(7), equations;
    Word adjacent = 0, high = (Word(1) << parent[0]) - 1;
    std::array<int, 7> pivots{};
    int position = 0;
    for (int p = 0; p < points; ++p) {
        if (!parent[p]) continue;
        groups[p] = ((Word(1) << parent[p]) - 1) << position;
        for (int k = 0; k < 7; ++k) if ((p >> k) & 1)
            previous[k] |= groups[p];
        int residual = p;
        for (int k = 6; k >= 0; --k) {
            if (!((residual >> k) & 1)) continue;
            if (pivots[k]) {
                residual ^= pivots[k];
            } else {
                pivots[k] = residual;
                equations.push_back(Word(1) << position);
                break;
            }
        }
        // Require free bits in each column type to follow 0*1*. At
        // fixed pivot coordinates the first bit is already zero.
        adjacent |= groups[p] ^ (Word(1) << (position + parent[p] - 1));
        position += parent[p];
    }
    assert(position == length && equations.size() == 7);
    equations.insert(equations.end(), previous.begin(), previous.end());
    for (int i = 0; i < parent[0]; ++i) equations.push_back(Word(1) << i);
    const auto basis = nullspace(equations);

    std::vector<Word> code{0};
    for (Word row : previous) {
        const auto old_size = code.size();
        for (std::size_t i = 0; i < old_size; ++i) code.push_back(code[i] ^ row);
    }
    std::sort(code.begin(), code.end(), [](Word a, Word b){return weight(a) > weight(b);});
    Word word = high;
    for (Word i = 0; i < (Word(1) << basis.size()); ++i) {
        if (i) word ^= basis[__builtin_ctzll(i)];
        if (word & ~(word >> 1) & adjacent) continue;
        const int w = weight(word);
        if (!w || w > 20 || w % 4) continue;
        bool acceptable = true;
        for (Word row : code) {
            const int h = weight(word ^ row);
            if (!h || h > 20 || h % 4) {
                acceptable = false;
                break;
            }
        }
        if (!acceptable) continue;
        Child child{};
        for (int p = 0; p < points; ++p) {
            child[p + points] = weight(word & groups[p]);
            child[p] = parent[p] - child[p + points];
        }
        if (*std::max_element(child.begin(), child.end()) > 5) continue;
        const auto marked = [&](int p) { return child[p] >= 2 && child[p + points] >= 2; };
        bool has_mark = false;
        for (int p = 1; p < points; ++p) if (marked(p)) { has_mark = true; break; }
        if (!has_mark) continue;
        ++result[0];
        if (!can_saturate(child)) continue;
        ++result[1];
        if (!all_singletons_have_plane(child)) continue;
        #ifndef NO_STRONG_FINAL
        Children projection;
        V mults(child.begin(), child.end());
        if (!projection.parity_projection(mults) || !projection.projected_maximal(mults)) continue;
        #endif
        ++result[2];
        for (int t : child) std::cout << t << ' ';
        std::cout << '\n';
    }
    ++result[3];
    return result;
}

int main() {
    std::array<std::uint64_t, 4> totals{};
    int count = 0;
    Parent parent{};
    while (std::cin >> parent[0]) {
        for (int i = 1; i < points; ++i) std::cin >> parent[i];
        assert(std::cin);
        auto partial = check(parent);
        for (std::size_t i = 0; i < totals.size(); ++i) totals[i] += partial[i];
        ++count;
    }
    std::cerr << "parents " << count << " eligible " << totals[3]
              << " code lifts " << totals[0] << " saturation-and-degree bound "
              << totals[1] << " plus projected tests " << totals[2] << '\n';
}
