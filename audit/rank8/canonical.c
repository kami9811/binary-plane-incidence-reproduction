/* Exact GL(d,2) keys for weighted point sets. Requires configured nauty 2.9. */
#include <string.h>
#include "nauty.h"

#define AMBIENT 256
#define VERTICES (AMBIENT + 35)
#define WORDS SETWORDSNEEDED(VERTICES)
#define COLORS 72

int canonical(const unsigned char *input, int size, unsigned char *output)
{
    int points[35], point_count = 0;
    int weights[AMBIENT] = {0};
    for (int p = 0; p < size; ++p) {
        if (!input[p]) continue;
        if (point_count == 35 || input[p] > 35) return 1;
        points[point_count++] = p;
        for (int f = 1; f < size; ++f)
            if (__builtin_parity(f & p)) weights[f] += input[p];
    }
    int vertices = point_count + size - 1;
    int stride = SETWORDSNEEDED(vertices);
    graph original[VERTICES * WORDS], result[VERTICES * WORDS];
    int color[VERTICES], lab[VERTICES], ptn[VERTICES];
    int orbits[VERTICES], counts[COLORS] = {0}, offsets[COLORS] = {0};
    EMPTYGRAPH(original, stride, vertices);
    for (int i = 0; i < point_count; ++i) {
        color[i] = input[points[i]];
        for (int f = 1; f < size; ++f)
            if (__builtin_parity(f & points[i]))
                ADDONEEDGE(original, i, point_count + f - 1, stride);
    }
    for (int f = 1; f < size; ++f) {
        if (weights[f] > 35) return 2;
        color[point_count + f - 1] = 36 + weights[f];
    }
    for (int i = 0; i < vertices; ++i) ++counts[color[i]];
    for (int c = 1; c < COLORS; ++c) offsets[c] = offsets[c - 1] + counts[c - 1];
    for (int i = 0; i < vertices; ++i) lab[offsets[color[i]]++] = i;
    for (int i = 0; i + 1 < vertices; ++i) ptn[i] = (color[lab[i]] == color[lab[i + 1]]);
    ptn[vertices - 1] = 0;

    DEFAULTOPTIONS_GRAPH(options);
    options.defaultptn = FALSE;
    options.getcanon = TRUE;
    statsblk stats;
    densenauty(original, lab, ptn, orbits, &options, &stats, stride, vertices, result);
    if (stats.errstatus) return 3;

    /* Greedily choose the lexically first spanning basis of canonical point
       vertices. Materialize its coordinates, yielding the actual multiset. */
    int span[AMBIENT] = {0}, coordinates[AMBIENT] = {0}, count = 1;
    memset(output, 0, size);
    for (int i = 0; i < point_count; ++i) {
        int p = points[lab[i]];
        if (p && !coordinates[p]) {
            for (int j = 0; j < count; ++j) {
                int q = span[j] ^ p;
                span[count + j] = q;
                coordinates[q] = count + j;
            }
            count *= 2;
        }
        output[coordinates[p]] = input[p];
    }
    return count != size;
}
