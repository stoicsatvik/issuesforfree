# DeepEval #4348 — tandem repeat preprocessing

Upstream: https://github.com/confident-ai/deepeval/issues/4348

Research prototype, not an upstream PR. Preserve longest-first, left-to-right deletion semantics and minimum phrase length two. Final approach: collision-free integer token IDs, unique-word fast path, native paired prefix/suffix filtering, exact memcmp and memmove.

Prior recorded results: 100,000 equivalence cases, zero discrepancies; 11/11 4,000-word workload medians below 10 ms; worst 6.228 ms. These are historical local measurements, not independently reproduced CI results. Authentic speech and upstream integration remain pending. Native compilation is a portability concern. The reported upstream 6,140 ms baseline was measured in a different environment.

| Workload | Native ms | Previous integer-index ms |
|---|---:|---:|
| GPL prose | 3.647 | 5.109 |
| Injected repeat | 3.387 | 5.833 |
| Distinct | 0.432 | 1.460 |
| Alternating | 0.517 | 4.895 |
| Single word | 0.450 | 5.234 |
| Random vocabulary 2 | 6.228 | 1863.618 |
| Random vocabulary 5 | 3.270 | 369.167 |
| Random vocabulary 10 | 3.258 | 71.133 |
| Random vocabulary 20 | 3.434 | 17.348 |
| Random vocabulary 50 | 3.195 | 4.298 |
| Random vocabulary 100 | 3.171 | 3.251 |

Build on Linux: `cc -O3 -shared -fPIC d013.c -o d013.so`.
