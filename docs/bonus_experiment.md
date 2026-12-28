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
