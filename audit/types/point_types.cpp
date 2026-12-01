#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <stdexcept>
#include <string>
#include <thread>
#include <unordered_map>
#include <utility>
#include <vector>

#include "nauty.h"

#if !HAVE_TLS
#error "Build nauty with thread-local storage enabled"
#endif

namespace {
constexpr int mass = 35;
constexpr int maximum_weight = 20;
constexpr int last_rank = 7;
constexpr int maximum_size = 1 << last_rank;
using Bits = std::uint64_t;
using Row = std::vector<unsigned char>;
using Classes = std::unordered_map<std::string, Row>;

int weight(Bits bits) { return __builtin_popcountll(bits); }
int parity(Bits bits) { return __builtin_parityll(bits); }
int top(Bits bits) { return 63 - __builtin_clzll(bits); }

template <class T, std::size_t N>
bool add_to_basis(std::array<T, N>& basis, T value) {
    while (value) {
        const int k = top(value);
        if (!basis[k]) {
            basis[k] = value;
            return true;
        }
        value ^= basis[k];
    }
    return false;
}

std::vector<int> support(const Row& row) {
    std::vector<int> points;
    for (int x = 0; x < static_cast<int>(row.size()); ++x)
        if (row[x]) points.push_back(x);
    return points;
}

std::vector<int> form_weights(const Row& row) {
    std::vector<int> result(row.begin(), row.end());
    for (std::size_t width = 1; width < row.size(); width *= 2) {
        for (std::size_t begin = 0; begin < row.size(); begin += 2 * width) {
            for (std::size_t i = begin; i < begin + width; ++i) {
                const int a = result[i], b = result[i + width];
                result[i] = a + b;
                result[i + width] = a - b;
            }
        }
    }
    for (int& x : result) x = (mass - x) / 2;
    return result;
}

bool share_heavy_line(const Row& row) {
    const auto points = support(row);
    for (int x : points)
        for (int y : points)
            if (0 < x && x < y && y < (x ^ y) && row[x] >= 2 &&
                row[y] >= 2 && row[x ^ y] >= 2) return true;
    return false;
}

std::vector<int> pencil_directions(const Row& row, const std::vector<int>& points, int p) {
    std::vector<int> directions;
    for (int x : points)
        if (x && x < (p ^ x) && row[p ^ x]) directions.push_back(x);
    return directions;
}

bool singleton_planes(const Row& row, const std::vector<int>& points) {
    std::array<bool, maximum_size> covered{};
    for (int p : points) {
        if (p == 0 || row[p] != 1 || covered[p]) continue;
        const auto directions = pencil_directions(row, points, p);
        bool found = false;
        for (int x : directions) {
            for (int y : directions) {
                if (x >= y || !row[x ^ y] || !row[x ^ y ^ p]) continue;
                for (int q : {p, x, y, x ^ p, y ^ p, x ^ y, x ^ y ^ p})
                    covered[q] = true;
                found = true;
                break;
            }
            if (found) break;
        }
        if (!found) return false;
    }
    return true;
}

// Multiplicity-colored points and weight-colored forms, joined on evaluation 1.
// A complete highest-weight prefix of the forms suffices once it spans.
std::string canonical_key(const Row& row, bool all_forms) {
    auto points = support(row);
    auto weights = form_weights(row);
    std::vector<int> forms(row.size() - 1);
    std::iota(forms.begin(), forms.end(), 1);
    std::stable_sort(points.begin(), points.end(),
                     [&](int a, int b) { return row[a] > row[b]; });
    std::stable_sort(forms.begin(), forms.end(),
                     [&](int a, int b) { return weights[a] > weights[b]; });
    if (!all_forms) {
        const int rank = top(row.size());
        std::array<int, last_rank> basis{};
        int dimension = 0, cutoff = 0;
        for (int form : forms) {
            if (add_to_basis(basis, form)) ++dimension;
            if (dimension == rank) {
                cutoff = weights[form];
                break;
            }
        }
        if (dimension != rank) throw std::runtime_error("nonspanning form family");
        forms.erase(std::remove_if(forms.begin(), forms.end(),
                                  [&](int u) { return weights[u] < cutoff; }), forms.end());
    }

    constexpr int max_vertices = mass + maximum_size - 1;
    const int n = static_cast<int>(points.size() + forms.size());
    const int width = SETWORDSNEEDED(n);
    const int first_form = static_cast<int>(points.size());
    std::array<int, max_vertices> lab{}, ptn{}, orbits{};
    std::array<graph, max_vertices * SETWORDSNEEDED(max_vertices)> graph_in{}, graph_out{};
    std::string key;
    key.reserve(n + n * width * sizeof(graph));
    for (int p : points) key.push_back(static_cast<char>(row[p]));
    for (int u : forms) key.push_back(static_cast<char>(mass + weights[u]));
    for (int i = 0; i < n; ++i) {
        lab[i] = i;
        ptn[i] = i + 1 < n && key[i] == key[i + 1];
    }
    for (int i = 0; i < first_form; ++i)
        for (int j = 0; j < static_cast<int>(forms.size()); ++j)
            if (parity(points[i] & forms[j]))
                ADDONEEDGE(graph_in.data(), i, first_form + j, width);
    DEFAULTOPTIONS_GRAPH(options);
    options.defaultptn = FALSE;
    options.getcanon = TRUE;
    statsblk stats{};
    densenauty(graph_in.data(), lab.data(), ptn.data(), orbits.data(),
               &options, &stats, width, n, graph_out.data());
    if (stats.errstatus) throw std::runtime_error("nauty failed");
    key.push_back(0);
    key.append(reinterpret_cast<const char*>(graph_out.data()), n * width * sizeof(graph));
    return key;
}

using Relations = std::array<Bits, mass>;

// Relations use indices in the list of occupied parent fibers.
Relations singleton_relations(const Row& row, const std::vector<int>& points) {
    Relations relations{};
    for (int p : points) {
        if (!p || row[p] != 1) continue;
        const auto directions = pencil_directions(row, points, p);
        Bits common = (Bits{1} << points.size()) - 1;
        bool found = false;
        for (int x : directions) {
            for (int y : directions) {
                if (x >= y || !row[x ^ y] || !row[x ^ y ^ p]) continue;
                Bits plane = 0;
                for (int i = 0; i < static_cast<int>(points.size()); ++i) {
                    const int q = points[i];
                    if (row[q] == 1 && (q == p || q == x || q == y || q == (x ^ y) ||
                        q == (x ^ p) || q == (y ^ p) || q == (x ^ y ^ p)))
                        plane |= Bits{1} << i;
                }
                common &= plane;
                found = true;
            }
        }
        if (!found) throw std::runtime_error("parent has singleton outside planes");

        std::array<int, last_rank> coordinates{};
        Relations explanation{};
        while (common) {
            const int i = __builtin_ctzll(common);
            common &= common - 1;
            int value = points[i];
            Bits used = Bits{1} << i;
            while (value && coordinates[top(value)]) {
                const int k = top(value);
                value ^= coordinates[k];
                used ^= explanation[k];
            }
            if (value) {
                coordinates[top(value)] = value;
                explanation[top(value)] = used;
            } else {
                add_to_basis(relations, used);
            }
        }
    }
    return relations;
}

// Keep a maximum-weight kernel. Among tied kernels, retain those with maximum
// sum of pairwise products of the weights in its two-element fibers.
bool preferred_kernel(const Row& row, const std::vector<int>& points, int kernel) {
    auto score = [&](int direction) {
        int total = 0;
        for (int p : points) total += row[p] * row[p ^ direction];
        return total;
    };
    const int current = score(kernel);
    for (int p : points)
        if (p && p != kernel && row[p] == row[kernel] && score(p) > current) return false;
    return true;
}

struct Fiber {
    int point;
    int original_index;
    int low;
    int high;
    int offset;
    int mass;
    Bits packed(int split) const { return ((Bits{1} << split) - 1) << offset; }
};

class Refinements {
public:
    Refinements(const Row& parent, bool terminal_rank, Classes& output)
        : parent_(parent), terminal_rank_(terminal_rank), output_(output),
          size_(static_cast<int>(parent.size())), rank_(top(size_)),
          points_(support(parent)), child_(2 * size_) {}

    std::uint64_t run() {
        if (!parent_[0]) return 0;
        if (terminal_rank_ && parent_[0] > 5) return 0;
        if (rank_ && *std::max_element(parent_.begin() + 1, parent_.end()) > 2 * parent_[0])
            return 0;

        relations_ = singleton_relations(parent_, points_);
        for (int bit = 0; bit < rank_; ++bit) {
            Bits equation = 0;
            for (int i = 0; i < static_cast<int>(points_.size()); ++i)
                if ((points_[i] >> bit) & 1) equation |= Bits{1} << i;
            add_to_basis(relations_, equation);
        }
        prepare_words();
        const int lower = terminal_rank_ ? parent_[0] : 1;
        const int upper = std::min<int>(parent_[0], maximum_weight);
        for (kernel_weight_ = lower; kernel_weight_ <= upper; ++kernel_weight_)
            if (prepare_fibers()) search(0, fixed_word_, fixed_weight_, 0);
        return refinements_;
    }

private:
    void prepare_words() {
        for (int u = 1; u < size_; ++u) {
            Bits word = 0;
            int offset = 0;
            for (int x : points_) {
                if (parity(x & u)) word |= ((Bits{1} << parent_[x]) - 1) << offset;
                offset += parent_[x];
            }
            words_.push_back(word);
        }
        std::sort(words_.begin(), words_.end(),
                  [](Bits a, Bits b) { return weight(a) > weight(b); });
    }

    bool prepare_fibers() {
        variables_.clear();
        int offset = 0;
        for (int i = 0; i < static_cast<int>(points_.size()); ++i) {
            const int x = points_[i], count = parent_[x];
            const int lower = x ? std::max(0, count - kernel_weight_) : kernel_weight_;
            const int upper = x ? std::min(count, kernel_weight_) : kernel_weight_;
            if (lower > upper) return false;
            variables_.push_back({x, i, lower, upper, offset, count});
            offset += count;
        }
        // By adding an old codeword, orient the splits at an independent family
        // of nonzero points. Prefer the smallest intervals for these choices.
        std::sort(variables_.begin(), variables_.end(), [](const Fiber& a, const Fiber& b) {
            return std::pair{a.high - a.low, a.point} < std::pair{b.high - b.low, b.point};
        });
        std::array<int, last_rank> basis{};
        for (auto& fiber : variables_)
            if (add_to_basis(basis, fiber.point)) fiber.high = std::min(fiber.high, fiber.mass / 2);

        fixed_word_ = 0;
        fixed_weight_ = 0;
        Bits fixed_parity = 0;
        auto bound = std::remove_if(variables_.begin(), variables_.end(), [&](const Fiber& fiber) {
            if (fiber.low != fiber.high) return false;
            set_split(fiber, fiber.low);
            fixed_word_ |= fiber.packed(fiber.low);
            fixed_weight_ += fiber.low;
            if (fiber.low & 1) fixed_parity |= Bits{1} << fiber.original_index;
            return true;
        });
        variables_.erase(bound, variables_.end());
        std::reverse(variables_.begin(), variables_.end());

        equations_.fill(0);
        for (Bits relation : relations_) {
            Bits equation = parity(relation & fixed_parity);
            for (int j = 0; j < static_cast<int>(variables_.size()); ++j)
                if ((relation >> variables_[j].original_index) & 1)
                    equation |= Bits{1} << (j + 1);
            add_to_basis(equations_, equation);
        }
        if (equations_[0]) return false;
        min_addition_[variables_.size()] = 0;
        for (int j = static_cast<int>(variables_.size()) - 1; j >= 0; --j)
            min_addition_[j] = min_addition_[j + 1] + variables_[j].low;
        return true;
    }

    void set_split(const Fiber& fiber, int value) {
        child_[fiber.point] = fiber.mass - value;
        child_[fiber.point + size_] = value;
    }

    void search(int j, Bits word, int current_weight, Bits chosen_parity) {
        if (current_weight + min_addition_[j] > maximum_weight) return;
        if (j == static_cast<int>(variables_.size())) {
            if (current_weight == 0 || (current_weight & 3)) return;
            for (Bits other : words_) {
                const int next = weight(word ^ other);
                if (next == 0 || next > maximum_weight) return;
            }
            const auto points = support(child_);
            if (!singleton_planes(child_, points) || !preferred_kernel(child_, points, size_))
                return;
            ++refinements_;
            output_.try_emplace(canonical_key(child_, false), child_);
            return;
        }
        const Fiber& fiber = variables_[j];
        const Bits equation = equations_[j + 1];
        const int step = equation ? 2 : 1;
        const int required = parity(equation & (chosen_parity | 1));
        int lower = fiber.low;
        if (equation && ((lower & 1) != required)) ++lower;
        for (int value = lower; value <= fiber.high; value += step) {
            set_split(fiber, value);
            search(j + 1, word | fiber.packed(value), current_weight + value,
                   chosen_parity | (static_cast<Bits>(value & 1) << (j + 1)));
        }
    }

    const Row& parent_;
    bool terminal_rank_;
    Classes& output_;
    int size_, rank_, kernel_weight_ = 0;
    std::vector<int> points_;
    Row child_;
    std::vector<Fiber> variables_;
    std::vector<Bits> words_;
    Relations relations_{};
    std::array<Bits, mass + 1> equations_{};
    std::array<int, mass + 1> min_addition_{};
    Bits fixed_word_ = 0;
    int fixed_weight_ = 0;
    std::uint64_t refinements_ = 0;
};

bool terminal(const Row& row) {
    return !row[0] && *std::max_element(row.begin(), row.end()) <= 5;
}

void write_rows(std::ostream& out, const std::vector<Row>& rows) {
    for (const auto& row : rows) {
        out << static_cast<int>(row[0]);
        for (std::size_t j = 1; j < row.size(); ++j) out << ' ' << static_cast<int>(row[j]);
        out << '\n';
    }
    if (!out) throw std::runtime_error("write failed");
}

std::vector<Row> read_rows(const std::string& filename, int rank) {
    std::ifstream in(filename);
    if (!in) throw std::runtime_error("cannot open " + filename);
    std::vector<Row> rows;
    for (int first; in >> first;) {
        Row row(1 << rank);
        for (int j = 0; j < (1 << rank); ++j) {
            int value = first;
            if ((j && !(in >> value)) || value < 0 || value > mass)
                throw std::runtime_error("malformed row in " + filename);
            row[j] = value;
        }
        if (std::accumulate(row.begin(), row.end(), 0) != mass)
            throw std::runtime_error("wrong mass in " + filename);
        rows.push_back(std::move(row));
    }
    if (!in.eof()) throw std::runtime_error("noninteger entry in " + filename);
    return rows;
}

void generate(const std::string& directory, int workers, int start, int end, bool prune_last) {
    std::vector<Row> rows = start > 1
        ? read_rows(directory + "/level-" + std::to_string(start - 1) + ".txt", start - 1)
        : std::vector<Row>{Row{mass}};
    for (int rank = start; rank <= end; ++rank) {
        const auto started = std::chrono::steady_clock::now();
        std::atomic<std::size_t> next{0};
        std::vector<Classes> shards(workers);
        std::vector<std::uint64_t> tally(workers);
        std::vector<std::thread> threads;
        for (int worker = 0; worker < workers; ++worker) threads.emplace_back([&, worker] {
            for (std::size_t task; (task = next++) < rows.size();)
                tally[worker] += Refinements(rows[task], prune_last && rank == last_rank,
                                            shards[worker]).run();
        });
        for (auto& thread : threads) thread.join();
        Classes merged;
        for (auto& part : shards) merged.merge(part);
        rows.clear();
        std::vector<Row> eligible;
        int heavy = 0;
        for (auto& [key, row] : merged) {
            if (terminal(row)) {
                eligible.push_back(row);
                heavy += share_heavy_line(row);
            }
            rows.push_back(std::move(row));
        }
        std::sort(rows.begin(), rows.end());
        std::sort(eligible.begin(), eligible.end());
        std::ofstream level_file(directory + "/level-" + std::to_string(rank) + ".txt");
        write_rows(level_file, rows);
        std::ofstream eligible_file(directory + "/types-" + std::to_string(rank) + ".txt");
        write_rows(eligible_file, eligible);
        const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
        std::cout << "rank " << rank << ": retained_lifts="
                  << std::accumulate(tally.begin(), tally.end(), std::uint64_t{0})
                  << " prefix_classes=" << rows.size() << " terminal_types=" << eligible.size()
                  << " heavy=" << heavy << " seconds=" << seconds << std::endl;
    }
}

Classes checked_keys(const std::vector<Row>& rows) {
    Classes keys;
    for (const Row& row : rows) {
        const auto weights = form_weights(row);
        if (!terminal(row) || !singleton_planes(row, support(row)) ||
            std::any_of(weights.begin() + 1, weights.end(), [](int w) {
                return w <= 0 || w > maximum_weight || (w & 3);
            }))
            throw std::runtime_error("invalid terminal row");
        keys.try_emplace(canonical_key(row, true), row);
    }
    return keys;
}

void compare(const std::string& directory, int rank, const std::string& archive) {
    const auto generated = read_rows(directory + "/types-" + std::to_string(rank) + ".txt", rank);
    const auto original = read_rows(archive, rank);
    const auto generated_keys = checked_keys(generated);
    const auto original_keys = checked_keys(original);
    int missing = 0, extra = 0, heavy = 0;
    for (const auto& [key, row] : original_keys) missing += !generated_keys.count(key);
    for (const auto& [key, row] : generated_keys) {
        extra += !original_keys.count(key);
        heavy += share_heavy_line(row);
    }
    const auto generated_duplicates = generated.size() - generated_keys.size();
    const auto archived_duplicates = original.size() - original_keys.size();
    std::cout << "rank " << rank << ": generated=" << generated_keys.size()
              << " archived=" << original_keys.size()
              << " generated_duplicates=" << generated_duplicates
              << " archived_duplicates=" << archived_duplicates
              << " missing=" << missing << " extra=" << extra << " heavy=" << heavy << '\n';
    if (generated_duplicates || archived_duplicates || missing || extra)
        throw std::runtime_error("classification mismatch");
}
} // namespace

int main(int argc, char** argv) {
    try {
        if (argc == 5 && std::string(argv[1]) == "compare") {
            const int rank = std::stoi(argv[3]);
            if (rank < 1 || rank > last_rank) throw std::runtime_error("rank must be 1 through 7");
            compare(argv[2], rank, argv[4]);
        } else if (argc == 6 && std::string(argv[1]) == "generate") {
            const int workers = std::stoi(argv[3]);
            const int start = std::stoi(argv[4]), end = std::stoi(argv[5]);
            if (workers <= 0 || start < 1 || start > end || end > last_rank)
                throw std::runtime_error("invalid thread count or rank range");
            generate(argv[2], workers, start, end, true);
        } else {
            throw std::runtime_error("usage: point_types generate DIR THREADS START END or "
                                     "point_types compare DIR RANK ARCHIVE_TEXT");
        }
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
