# Build and Troubleshooting Log

## Issue 1: Ceres 2.2 incompatibility

Environment: Ubuntu 24.04, ROS 2 Jazzy.

The initial VINS-Fusion build failed because
Ceres 2.2 removed the LocalParameterization API.

Proposed solution: Build Ceres 2.1.0 separately
without replacing the system installation.

## Issue 2: Missing CXSparse header

Ceres 2.1 compilation stopped at 47%.

Error: fatal error: cs.h: No such file or directory

Proposed solution: Disable CXSparse and SuiteSparse
and enable Eigen sparse linear algebra.

Status: Awaiting rebuild verification.

## Resolution: Ceres Solver compatibility

Successfully compiled and installed Ceres 2.1.0
separately from the system Ceres installation.

Disabled CXSparse and SuiteSparse and enabled
Eigen sparse linear algebra.

Installation path:
~/robotics_deps/ceres-install

## Issue 3: ROS 2 Jazzy cv_bridge compatibility

Error:
fatal error: cv_bridge/cv_bridge.h: No such file or directory

Cause:
The implementation references an older cv_bridge header.

Solution:
Replaced cv_bridge/cv_bridge.h with cv_bridge/cv_bridge.hpp.

## Build Result

VINS-Fusion compiled successfully using ROS 2 Jazzy
and the local Ceres 2.1.0 installation.

Final incremental build duration: 2 minutes 29 seconds.

## Issue 4 - Initial MH03 trajectory divergence

### Experimental setup

- Dataset: EuRoC MH_03_medium
- Sensor configuration: Monocular + IMU
- ROS distribution: Jazzy
- Playback rate: 0.5x
- Camera messages: 2700
- IMU messages: 27008

### Observations

Successfully recorded and extracted 2144 unique
odometry poses with no duplicate timestamps.

- Estimated trajectory duration: 131.85 seconds
- First apparent speed above 10 m/s: 4.2 seconds
- Maximum odometry timestamp gap: 0.85 seconds
- Final estimated displacement: approximately 399 km

The trajectory exhibited severe estimator divergence.

### Investigation

Initial IMU measurements and camera timestamps were
compared against the original EuRoC CSV files and
matched the inspected samples.

Source inspection revealed that failureDetection()
immediately returns false, disabling failure recovery.

The initial cause of divergence remains under investigation.
Run 1 is retained as a failed experimental baseline.

## Experiment 3 - Increased solver time budget

### Hypothesis

A limited optimization time budget may contribute
to estimator instability inside VirtualBox.

### Configuration

- Dataset: EuRoC MH_03_medium
- Playback rate: 0.2x
- RViz: Disabled
- Configured solver budget: 0.10 seconds
- Maximum iterations: 8

### Observations

Estimated displacement remained plausible until
approximately 24.5 seconds of monitored sensor time.

At 26.5 seconds, estimated displacement reached
573.720 metres, indicating severe divergence.

### Conclusion

Increasing the configured optimization time budget
did not prevent divergence in this experiment.

Further investigation will focus on solver diagnostics,
thread synchronization and IMU integration.
