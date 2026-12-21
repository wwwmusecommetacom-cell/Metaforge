# Workspace-steering ablation (GWT-4)

20 paired seeds, 40 generations, bell-curve task. Specialist modules bid for the global workspace each generation; the broadcast winner biases operator choice in the next generation.

| Seed | Steered | Unsteered |
|---|---|---|
| 0 | 0.9839 | 0.9914 |
| 1 | 0.981 | 0.9726 |
| 2 | 0.9819 | 0.9627 |
| 3 | 0.9308 | 0.9884 |
| 4 | 0.9754 | 0.9745 |
| 5 | 0.9766 | 0.9794 |
| 6 | 0.9583 | 0.9377 |
| 7 | 0.9864 | 0.9774 |
| 8 | 0.9875 | 0.9653 |
| 9 | 0.9829 | 0.9928 |
| 10 | 0.9839 | 0.9723 |
| 11 | 0.9864 | 0.9152 |
| 12 | 0.9863 | 0.9114 |
| 13 | 0.9861 | 0.973 |
| 14 | 0.9557 | 0.9674 |
| 15 | 0.9872 | 0.9874 |
| 16 | 0.9853 | 0.941 |
| 17 | 0.9872 | 0.9879 |
| 18 | 0.9897 | 0.9875 |
| 19 | 0.9921 | 0.9921 |

Mean steered: **0.9792**  
Mean unsteered: **0.9689**  
Mean difference: **+0.0104** — workspace steering helped.
Median difference: **+0.0053**; per-seed **11W / 5L / 4T**.

Reported as measured. This tests whether workspace steering helps the search; it is not evidence for or against consciousness.
