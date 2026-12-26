
## Relative Pose Error (RPE)

Evaluation performed using EVO with a one-metre
distance interval, all matching pairs, translation
error and no global alignment.

| Metric | Value (m) |
|---|---:|
| RMSE | 0.050777 |
| Mean | 0.045156 |
| Median | 0.040944 |
| Minimum | 0.000938 |
| Maximum | 0.129309 |
| Standard deviation | 0.023221 |

## Comparison with published results

Reference: Qin et al. (2019), Table I, page 5.
Dataset: EuRoC MH_03_medium.
Sensor configuration: Stereo + IMU.

| Measurement | Value |
|---|---:|
| Published RMSE | 0.230000 m |
| Replicated RMSE | 0.441540 m |
| Absolute difference | 0.211540 m |
| Relative increase | 91.97% |

The estimated trajectory exhibits lower local
relative motion error than global positional error,
consistent with accumulated odometry drift.

Potential contributors to the difference include
implementation changes, computational constraints
and evaluation protocol differences. Their individual
effects have not been isolated experimentally.
