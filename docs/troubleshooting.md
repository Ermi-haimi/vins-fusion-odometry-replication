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
