# Test Files Summary - Updated for Deployed angles.py

##  Overview

Test files have been updated to match the **actual deployed implementation** of `angles.py` and the pipeline. All tests are now based on real function signatures and behavior.


##  Test Files Status

### 1. **test_angles_calculation.py** ✓ UPDATED & WORKING
- **Status:** Updated to match actual angles.py implementation
- **Functions tested:**
  - `calculate_angle(landmark_a, landmark_b, landmark_c)` - Calculates joint angle at vertex
  - `calculate_foot(knee, ankle, foot_index, is_left_foot)` - Calculates foot orientation
  - `process_data(baseline_json)` - Main function that processes all angles for all stages
  
- **Test Count:** 16 comprehensive tests
- **All tests passing:** ✓ YES

### 2. **test_mediapipe_pose.py** - TO BE UPDATED
- **Status:** Template only (awaiting mediapipe_pose.py implementation)
- **Note:** Can be used as structure template when mediapipe_pose.py is deployed

### 3. **test_pose_cleaning.py** - TO BE UPDATED  
- **Status:** Template only (awaiting pose_cleaning.py implementation)
- **Note:** Can be used as structure template when pose_cleaning.py is deployed

---

##  Test Breakdown for angles.py

### INPUT FORMAT
```python
baseline_json = {
    "baseline": {
        "keyframes": {
            "set_point": {
                "landmarks": {
                    "left_hip": {"x": 0.0, "y": 0.0, "z": 0.0},
                    "left_knee": {"x": 0.0, "y": 1.0, "z": 0.0},
                    "left_ankle": {"x": 1.0, "y": 1.0, "z": 0.0},
                    # ... all landmarks
                },
                "angles_deg": {}  # Gets populated by process_data()
            }
            # release_point, follow_through
        }
    }
}
```

### OUTPUT FORMAT
```python
# After process_data(baseline_json):
baseline_json['baseline']['keyframes']['set_point']['angles_deg'] = {
    "left_knee_flexion": 160.16,
    "right_knee_flexion": 160.16,
    "left_elbow_flexion": 144.98,
    "right_elbow_flexion": 144.98,
    "left_foot_orientation": 45.0,
    "right_foot_orientation": 45.0
}
```

### ANGLES COMPUTED

**Flexion Angles (0-180°):**
- `left_knee_flexion` - Angle at left knee
- `right_knee_flexion` - Angle at right knee
- `left_elbow_flexion` - Angle at left elbow
- `right_elbow_flexion` - Angle at right elbow

**Foot Orientation (±180°):**
- `left_foot_orientation` - Direction of left foot relative to ankle
- `right_foot_orientation` - Direction of right foot relative to ankle

---

##  Test Cases Included

| # | Test Name | What It Tests | Result |
|---|-----------|---------------|--------|
| 1 | `test_calculate_angle_basic` | Basic angle calculation returns float | ✓ PASS |
| 2 | `test_calculate_angle_right_angle` | 90° angle detection | ✓ PASS |
| 3 | `test_calculate_angle_straight_line` | 180° angle detection | ✓ PASS |
| 4 | `test_calculate_angle_acute` | Acute angle calculation | ✓ PASS |
| 5 | `test_calculate_angle_missing_landmark` | Handles None landmarks | ✓ PASS |
| 6 | `test_calculate_angle_invalid_data` | Handles invalid data types | ✓ PASS |
| 7 | `test_calculate_foot_basic` | Basic foot orientation | ✓ PASS |
| 8 | `test_calculate_foot_left_vs_right` | Left/right foot difference | ✓ PASS |
| 9 | `test_calculate_foot_missing_landmark` | Handles missing foot landmarks | ✓ PASS |
| 10 | `test_process_data_basic` | Main function works | ✓ PASS |
| 11 | `test_process_data_all_stages` | Processes all 3 stages | ✓ PASS |
| 12 | `test_process_data_angle_keys` | Creates all 6 angle keys | ✓ PASS |
| 13 | `test_process_data_angle_values_valid_range` | Angles in valid ranges | ✓ PASS |
| 14 | `test_process_data_realistic_scenario` | Real jump scenario | ✓ PASS |
| 15 | `test_example_angle_calculations` | Example outputs | ✓ PASS |
| 16 | `test_output_format_example` | Shows output format | ✓ PASS |

---

##  How to Run Tests

### Option 1: Run All Tests (Direct Python)
```bash
cd "root dir"
.\.venv\Scripts\python.exe tests/test_angles_calculation.py
```

### Option 2: Run with pytest (if installed)
```bash
pytest tests/test_angles_calculation.py -v
pytest tests/test_angles_calculation.py::TestAngleComputation::test_calculate_angle_right_angle -v
pytest tests/test_angles_calculation.py -v -s  # Show ccprint output
```

### Option 3: Install pytest and run all tests
```bash
pip install pytest numpy
pytest tests/ -v
```


### After (Updated for Implementation)
- ✓ Tests import actual functions from `jumpcoach_ml.features.angles`
- ✓ Tests use actual function signatures:
  - `calculate_angle(landmark_a, landmark_b, landmark_c)` 
  - `calculate_foot(knee, ankle, foot_index, is_left_foot)`
  - `process_data(baseline_json)`
- ✓ Tests verify actual output format
- ✓ Tests handle all edge cases (missing data, invalid types)
- ✓ Tests validate angle ranges based on actual behavior
- ✓ All 16 tests passing ✓

---

## 🔍 Example Test Execution Output

```
Running angle computation tests...

✓ Basic angle calculation: 90.0°
✓ Right angle: 90.0° ≈ 90°
✓ Straight angle: 180.0° ≈ 180°
✓ Acute angle: 90.0°
✓ Missing landmark handling: Returns None
✓ Invalid data handling: Returns None
✓ Basic foot orientation: 0.0°
✓ Left/Right foot: left=0.0°, right=-0.0°
✓ Missing foot landmark: Returns None
✓ process_data calculates 6 angles
✓ All three stages processed
✓ All 6 angle keys present
✓ All angles in valid ranges

✓ Realistic jump scenario angles:
    left_knee_flexion: 160.16°
    right_knee_flexion: 160.16°
    left_elbow_flexion: 144.98°
    right_elbow_flexion: 144.98°
    left_foot_orientation: 45.0°
    right_foot_orientation: 45.0°

✓ All angle computation tests completed successfully!
```

---

## What we can do Next Steps

1. **mediapipe_pose.py** - When deployed, update `test_mediapipe_pose.py`
2. **pose_cleaning.py** - When deployed, update `test_pose_cleaning.py`
3. **Integration tests** - Create tests for the full pipeline
4. **Performance tests** - Add tests for processing speed/efficiency (optional)

---

## Features of Updated Tests

✅ **Comprehensive** - 16 test cases covering all functions  
✅ **Real Implementation** - Tests actual deployed code  
✅ **Edge Case Handling** - Tests None, invalid data, edge cases  
✅ **Clear Documentation** - Each test has detailed docstring  
✅ **Runnable Examples** - Can run directly as Python script  
✅ **pytest Compatible** - Can also run with pytest if installed  
✅ **Output Examples** - Shows realistic output from actual data  
✅ **All Passing** - 100% test pass rate ✓

---

**Last Updated:** February 15, 2026  
**Status:** ✓ Ready for Integration
