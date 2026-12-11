# Results of the three k-means local-optimality schemes

All numbers are means over the shared random initialisations of one dataset.  `WCSS` is the within-cluster sum of squares (lower is better); `gain` is the mean improvement over Lloyd's algorithm in percent.


## synth-2d-hard

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 307.4320 | 8.9492 | 0.000 | 12.2 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.0013 | 0.0552 | 0.0923 | 0.3695 | 0.0084 | nan |
| D-LO | 306.2264 | 9.0108 | 0.392 | 21.6 | 4.6 | 3.6 | 0.0 | 0 | 4.6 | 0.0172 | 0.0549 | 0.0933 | 0.3713 | -0.0008 | 0.0038 |
| Min-D-LO | 306.2362 | 9.0091 | 0.389 | 21.2 | 4.2 | 3.2 | 0.0 | 0 | 4.2 | 0.0148 | 0.0547 | 0.0930 | 0.3713 | -0.0006 | 0.0042 |
| BPS-2PLS | 303.6990 | 7.8587 | 1.214 | 12.2 | 29.3 | 28.0 | 1.3 | 8 | 30.6 | 0.0334 | 0.0549 | 0.0932 | 0.3683 | -0.0008 | 0.0000 |

## synth-10d-hard

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 4694.8088 | 24.3611 | 0.000 | 19.4 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.0024 | 0.0615 | 0.1194 | 0.3002 | 0.0063 | nan |
| D-LO | 4667.2503 | 17.4654 | 0.587 | 110.6 | 55.8 | 54.8 | 0.0 | 0 | 55.8 | 0.0699 | 0.0600 | 0.1173 | 0.2943 | -0.0003 | 0.0013 |
| Min-D-LO | 4670.8092 | 17.6067 | 0.511 | 91.6 | 45.2 | 44.2 | 0.0 | 0 | 45.2 | 0.0500 | 0.0618 | 0.1203 | 0.2962 | -0.0002 | 0.0009 |
| BPS-2PLS | 4665.3714 | 16.5026 | 0.627 | 19.4 | 124.3 | 120.7 | 3.6 | 1572 | 127.9 | 0.1878 | 0.0613 | 0.1193 | 0.2958 | -0.0003 | 0.0000 |

## synth-aniso-hard

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 5624.4311 | 36.4404 | 0.000 | 18.5 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.0042 | 0.0480 | 0.0864 | 0.3047 | 0.0054 | nan |
| D-LO | 5596.8808 | 29.5424 | 0.490 | 57.0 | 18.0 | 17.0 | 0.0 | 0 | 18.0 | 0.0612 | 0.0477 | 0.0878 | 0.3010 | -0.0003 | 0.0016 |
| Min-D-LO | 5596.9387 | 26.6122 | 0.489 | 54.9 | 18.2 | 17.2 | 0.0 | 0 | 18.2 | 0.0552 | 0.0478 | 0.0880 | 0.3007 | -0.0002 | 0.0018 |
| BPS-2PLS | 5590.4031 | 26.5876 | 0.605 | 18.5 | 97.7 | 94.8 | 2.9 | 366 | 100.6 | 0.1770 | 0.0493 | 0.0903 | 0.3030 | -0.0006 | 0.0000 |

## synth-unbalanced

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 3165.5537 | 25.2371 | 0.000 | 26.7 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.0054 | 0.1720 | 0.2205 | 0.5001 | 0.0017 | nan |
| D-LO | 3157.2984 | 24.3229 | 0.261 | 48.9 | 6.5 | 5.5 | 0.0 | 0 | 6.5 | 0.0355 | 0.1699 | 0.2173 | 0.5009 | -0.0003 | 0.0003 |
| Min-D-LO | 3157.3329 | 24.3243 | 0.260 | 48.9 | 6.9 | 5.9 | 0.0 | 0 | 6.9 | 0.0336 | 0.1698 | 0.2173 | 0.5011 | -0.0003 | 0.0003 |
| BPS-2PLS | 3157.3848 | 24.4620 | 0.258 | 26.7 | 56.2 | 55.0 | 1.2 | 22 | 57.4 | 0.0666 | 0.1691 | 0.2173 | 0.5010 | -0.0004 | 0.0000 |

## Yale

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 3333.7500 | 32.6212 | 0.000 | 6.3 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.0262 | 0.1816 | 0.4646 | 0.5042 | 0.3288 | nan |
| D-LO | 3207.8199 | 27.4473 | 3.777 | 54.7 | 39.9 | 38.9 | 0.0 | 0 | 39.9 | 0.4225 | 0.2187 | 0.4980 | 0.5242 | -0.0056 | 0.1303 |
| Min-D-LO | 3203.9281 | 18.8776 | 3.894 | 42.1 | 31.3 | 30.3 | 0.0 | 0 | 31.3 | 0.3313 | 0.2146 | 0.4926 | 0.5242 | -0.0068 | 0.0451 |
| BPS-2PLS | 3190.7425 | 14.5825 | 4.290 | 6.3 | 44.6 | 42.2 | 2.4 | 6241 | 47.0 | 0.5278 | 0.2126 | 0.4936 | 0.5236 | -0.0058 | 0.0000 |

## ORL

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 2911.4530 | 70.7110 | 0.000 | 9.6 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.1017 | 0.3667 | 0.7420 | 0.6098 | 0.1559 | nan |
| D-LO | 2754.7789 | 34.1652 | 5.381 | 105.1 | 69.3 | 68.3 | 0.0 | 0 | 69.3 | 2.1708 | 0.4203 | 0.7759 | 0.6450 | -0.0012 | 0.1428 |
| Min-D-LO | 2743.2050 | 39.1422 | 5.779 | 98.9 | 67.8 | 66.8 | 0.0 | 0 | 67.8 | 1.9814 | 0.4183 | 0.7750 | 0.6382 | -0.0014 | 0.1059 |
| BPS-2PLS | 2699.9595 | 34.6543 | 7.264 | 9.6 | 128.9 | 120.1 | 8.8 | 46856 | 137.7 | 5.6713 | 0.4255 | 0.7777 | 0.6397 | -0.0011 | 0.0000 |

## USPS-1000

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 22316.2700 | 134.2706 | 0.000 | 21.3 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.1086 | 0.2852 | 0.4496 | 0.5121 | 0.0043 | nan |
| D-LO | 22227.9656 | 84.8125 | 0.396 | 120.7 | 65.4 | 64.4 | 0.0 | 0 | 65.4 | 0.9873 | 0.2984 | 0.4628 | 0.5265 | -0.0001 | 0.0008 |
| Min-D-LO | 22211.2212 | 67.4469 | 0.471 | 113.4 | 61.4 | 60.4 | 0.0 | 0 | 61.4 | 0.9397 | 0.2921 | 0.4560 | 0.5220 | -0.0001 | 0.0007 |
| BPS-2PLS | 22200.6670 | 57.2042 | 0.518 | 21.3 | 164.3 | 161.1 | 3.2 | 4767 | 167.5 | 1.1838 | 0.2946 | 0.4581 | 0.5238 | -0.0001 | 0.0000 |

## COIL20

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 33196.7405 | 1306.6319 | 0.000 | 21.9 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.5970 | 0.5434 | 0.7624 | 0.7308 | 0.0083 | nan |
| D-LO | 32957.5676 | 1155.9264 | 0.720 | 64.0 | 23.3 | 22.3 | 0.0 | 0 | 23.3 | 2.3704 | 0.5520 | 0.7688 | 0.7369 | -0.0002 | 0.0013 |
| Min-D-LO | 32964.2519 | 1159.1602 | 0.700 | 60.6 | 21.4 | 20.4 | 0.0 | 0 | 21.4 | 2.2740 | 0.5509 | 0.7672 | 0.7372 | -0.0002 | 0.0020 |
| BPS-2PLS | 32775.1383 | 1161.4755 | 1.270 | 21.9 | 113.1 | 110.0 | 3.1 | 1245 | 116.2 | 4.0201 | 0.5625 | 0.7714 | 0.7369 | -0.0004 | 0.0000 |

## MNIST-2000

| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | 2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | residual 1-pt [%] | residual 2-pt [%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Lloyd | 76607.1014 | 216.7456 | 0.000 | 33.4 | 0.0 | 0.0 | 0.0 | 0 | 0.0 | 0.7112 | 0.3343 | 0.4748 | 0.5581 | 0.0007 | nan |
| D-LO | 76584.9157 | 215.4401 | 0.029 | 80.1 | 32.5 | 31.5 | 0.0 | 0 | 32.5 | 2.3684 | 0.3373 | 0.4770 | 0.5596 | -0.0000 | 0.0001 |
| Min-D-LO | 76586.2889 | 218.7490 | 0.027 | 72.9 | 30.6 | 29.6 | 0.0 | 0 | 30.6 | 2.2207 | 0.3376 | 0.4778 | 0.5610 | -0.0000 | 0.0001 |
| BPS-2PLS | 76511.8746 | 165.9864 | 0.124 | 33.4 | 114.2 | 111.9 | 2.3 | 3200 | 116.5 | 3.6969 | 0.3391 | 0.4787 | 0.5619 | -0.0000 | 0.0000 |

## Agreement between the final partitions (first initialisation)

| dataset | method A | method B | ARI | NMI | #labels changed |
|---|---|---|---|---|---|
| synth-2d-hard | Lloyd | D-LO | 0.7710 | 0.7922 | 38 |
| synth-2d-hard | Lloyd | Min-D-LO | 0.7710 | 0.7922 | 38 |
| synth-2d-hard | Lloyd | BPS-2PLS | 0.7710 | 0.7922 | 38 |
| synth-2d-hard | D-LO | Min-D-LO | 1.0000 | 1.0000 | 0 |
| synth-2d-hard | D-LO | BPS-2PLS | 1.0000 | 1.0000 | 0 |
| synth-2d-hard | Min-D-LO | BPS-2PLS | 1.0000 | 1.0000 | 0 |
| synth-10d-hard | Lloyd | D-LO | 0.4550 | 0.5284 | 186 |
| synth-10d-hard | Lloyd | Min-D-LO | 0.5858 | 0.6442 | 135 |
| synth-10d-hard | Lloyd | BPS-2PLS | 0.5242 | 0.5663 | 153 |
| synth-10d-hard | D-LO | Min-D-LO | 0.5975 | 0.6509 | 127 |
| synth-10d-hard | D-LO | BPS-2PLS | 0.5969 | 0.6466 | 132 |
| synth-10d-hard | Min-D-LO | BPS-2PLS | 0.5863 | 0.6367 | 139 |
| synth-aniso-hard | Lloyd | D-LO | 0.9734 | 0.9635 | 7 |
| synth-aniso-hard | Lloyd | Min-D-LO | 0.9734 | 0.9635 | 7 |
| synth-aniso-hard | Lloyd | BPS-2PLS | 0.8923 | 0.8857 | 28 |
| synth-aniso-hard | D-LO | Min-D-LO | 1.0000 | 1.0000 | 0 |
| synth-aniso-hard | D-LO | BPS-2PLS | 0.9178 | 0.9165 | 21 |
| synth-aniso-hard | Min-D-LO | BPS-2PLS | 0.9178 | 0.9165 | 21 |
| synth-unbalanced | Lloyd | D-LO | 0.9418 | 0.9210 | 17 |
| synth-unbalanced | Lloyd | Min-D-LO | 0.9418 | 0.9210 | 17 |
| synth-unbalanced | Lloyd | BPS-2PLS | 0.9418 | 0.9210 | 17 |
| synth-unbalanced | D-LO | Min-D-LO | 1.0000 | 1.0000 | 0 |
| synth-unbalanced | D-LO | BPS-2PLS | 1.0000 | 1.0000 | 0 |
| synth-unbalanced | Min-D-LO | BPS-2PLS | 1.0000 | 1.0000 | 0 |
| Yale | Lloyd | D-LO | 0.5962 | 0.7700 | 42 |
| Yale | Lloyd | Min-D-LO | 0.5701 | 0.7957 | 40 |
| Yale | Lloyd | BPS-2PLS | 0.4688 | 0.7454 | 48 |
| Yale | D-LO | Min-D-LO | 0.6219 | 0.8081 | 44 |
| Yale | D-LO | BPS-2PLS | 0.6554 | 0.8170 | 43 |
| Yale | Min-D-LO | BPS-2PLS | 0.8366 | 0.9207 | 12 |
| ORL | Lloyd | D-LO | 0.7698 | 0.8874 | 68 |
| ORL | Lloyd | Min-D-LO | 0.7341 | 0.8789 | 83 |
| ORL | Lloyd | BPS-2PLS | 0.7041 | 0.8648 | 93 |
| ORL | D-LO | Min-D-LO | 0.8384 | 0.9246 | 64 |
| ORL | D-LO | BPS-2PLS | 0.8034 | 0.9090 | 73 |
| ORL | Min-D-LO | BPS-2PLS | 0.9504 | 0.9753 | 13 |
| USPS-1000 | Lloyd | D-LO | 0.7614 | 0.8042 | 121 |
| USPS-1000 | Lloyd | Min-D-LO | 0.8905 | 0.8936 | 52 |
| USPS-1000 | Lloyd | BPS-2PLS | 0.7405 | 0.7898 | 133 |
| USPS-1000 | D-LO | Min-D-LO | 0.8323 | 0.8728 | 84 |
| USPS-1000 | D-LO | BPS-2PLS | 0.9648 | 0.9646 | 15 |
| USPS-1000 | Min-D-LO | BPS-2PLS | 0.8246 | 0.8682 | 89 |
| COIL20 | Lloyd | D-LO | 0.8330 | 0.9221 | 131 |
| COIL20 | Lloyd | Min-D-LO | 0.8330 | 0.9221 | 131 |
| COIL20 | Lloyd | BPS-2PLS | 0.8035 | 0.9016 | 171 |
| COIL20 | D-LO | Min-D-LO | 1.0000 | 1.0000 | 0 |
| COIL20 | D-LO | BPS-2PLS | 0.9584 | 0.9666 | 50 |
| COIL20 | Min-D-LO | BPS-2PLS | 0.9584 | 0.9666 | 50 |
| MNIST-2000 | Lloyd | D-LO | 0.9648 | 0.9597 | 34 |
| MNIST-2000 | Lloyd | Min-D-LO | 0.9648 | 0.9597 | 34 |
| MNIST-2000 | Lloyd | BPS-2PLS | 0.9068 | 0.9111 | 87 |
| MNIST-2000 | D-LO | Min-D-LO | 1.0000 | 1.0000 | 0 |
| MNIST-2000 | D-LO | BPS-2PLS | 0.9396 | 0.9470 | 54 |
| MNIST-2000 | Min-D-LO | BPS-2PLS | 0.9396 | 0.9470 | 54 |
