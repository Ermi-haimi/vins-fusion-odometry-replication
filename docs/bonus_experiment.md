# Bonus Task 5 - Smartphone Visual-Inertial Odometry

## Device and calibration
- Device: Samsung Galaxy S23 Ultra
- Application: OpenCamera Sensors
- Camera resolution: 1280 x 720
- Checkerboard calibration views: 111
- RMS reprojection error: 0.484948 pixels

## Dataset
- Camera frames: 1483
- Camera duration: 49.435 seconds
- Synchronized IMU samples: 10398
- IMU sampling rate: 209.15 Hz

## Experiment 1
- Configuration: Monocular camera + IMU
- Environment: Ubuntu 24.04, WSL2, ROS 2 Jazzy
- Playback rate: 0.2x
- Estimated poses: 1243
- Estimated trajectory duration: 41.435 seconds
- Maximum displacement: 606.880 m
- Endpoint displacement: 606.880 m
- Estimated path length: 1661.165 m

## Observations
The estimator successfully generated a trajectory, but
the estimated positions diverged significantly.

The endpoint displacement is inconsistent with the
closed-loop walking experiment and indicates estimation
failure.

Camera-IMU extrinsic calibration, temporal synchronization
and monocular estimation instability are possible factors.
The precise cause has not yet been confirmed.

## Final comparison of all three runs

The first two runs used the same original recording, with online extrinsic refinement in run 1 and a fixed initial guess in run 2. Run 3 used a separate rectangular closed-loop recording, with distance estimated only. All three runs diverged.

| Run | Poses | Estimated duration (s) | Maximum displacement (m) | Endpoint displacement (m) |
|---|---:|---:|---:|---:|
| S23_walk1 | 1243 | 41.435 | 606.880 | 606.880 |
| S23_walk2 | 1243 | 41.435 | 803.465 | 803.465 |
| S23_walk3 | 1796 | 59.835 | 761.206 | 756.255 |

Run 3 contained 2,108 camera frames over 70.269 s and 14,817 synchronized IMU samples at 209.976 Hz. Maximum IMU gap was 23.120 ms and median accelerometer norm was 9.870 m/s^2. The estimator published for 59.835 s. The endpoint separation is not an ATE or a measured walking distance. The repeated recording did not resolve the instability. No single failure cause has been verified.

The benchmark stereo result was successful; the smartphone estimations were not. The report and recordings preserve the observed results, including divergence.
