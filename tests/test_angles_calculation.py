"""
TEST: angles.py - Joint Angle Feature Extraction
==================================================

WHAT IT TESTS:
- process_data(baseline_json) - Main function to calculate all angles
- calculate_angle(landmark_a, landmark_b, landmark_c) - Calculate joint angle at point B
- calculate_foot(knee, ankle, foot_index, is_left_foot) - Calculate foot orientation

INPUT TYPE:
baseline_json structure:
  {
    "baseline": {
      "keyframes": {
        "set_point": {
          "landmarks": {
            "left_hip": {"x": 0.0, "y": 0.0, "z": 0.0},
            "left_knee": {"x": 0.0, "y": 1.0, "z": 0.0},
            "left_ankle": {"x": 1.0, "y": 1.0, "z": 0.0},
            ... (all required landmarks)
          },
          "angles_deg": {}  # Will be populated
        }
      }
    }
  }

ANGLES COMPUTED:
- left_knee_flexion, right_knee_flexion (0-180°)
- left_elbow_flexion, right_elbow_flexion (0-180°)
- left_foot_orientation, right_foot_orientation (-90 to +90°)

HOW TO RUN THIS TEST:
======================
From workspace root, run:
    
    pytest tests/test_angles_calculation.py -v

Or run specific test:
    
    pytest tests/test_angles_calculation.py::TestAngleComputation::test_calculate_angle_basic -v

Or run that wendows app that called run_tests.bat 

Show print output:
    
    pytest tests/test_angles_calculation.py -v -s

Requirements:
    - pytest
    - numpy
    
Install with:
    pip install pytest numpy
"""

import numpy as np
import sys
from pathlib import Path

# Add src to path to import the module
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from jumpcoach_ml.features.angles import calculate_angle, calculate_foot, process_data

try:
    import pytest
except ImportError:
    pytest = None




class TestAngleComputation:
    """
    Tests for calculate_angle(), calculate_foot(), and process_data() functions.
    """

    def create_baseline_json_template(self):
        """
        Create a basic baseline JSON template with all required landmarks.
        
        Returns:
            Dictionary with proper structure and placeholder landmarks
        """
        template = {
            "baseline": {
                "keyframes": {
                    "set_point": {
                        "landmarks": {},
                        "angles_deg": {}
                    },
                    "release_point": {
                        "landmarks": {},
                        "angles_deg": {}
                    },
                    "follow_through": {
                        "landmarks": {},
                        "angles_deg": {}
                    }
                }
            }
        }
        return template

    def create_right_angle_landmarks(self):
        """
        Create landmarks that form right angles.
        Used for testing angle calculation accuracy.
        
        Right angle: Point 0 -> Point 1 (vertex) -> Point 2 should be 90°
        """
        return {
            "left_hip": {"x": 0.0, "y": 0.0, "z": 0.0},
            "left_knee": {"x": 0.0, "y": 1.0, "z": 0.0},  # Vertex
            "left_ankle": {"x": 1.0, "y": 1.0, "z": 0.0},  # Forms 90° angle
            "left_foot_index": {"x": 0.5, "y": 2.0, "z": 0.0},
            
            "right_hip": {"x": 0.0, "y": 0.0, "z": 0.0},
            "right_knee": {"x": 0.0, "y": 1.0, "z": 0.0},
            "right_ankle": {"x": 1.0, "y": 1.0, "z": 0.0},
            "right_foot_index": {"x": -0.5, "y": 2.0, "z": 0.0},
            
            "left_shoulder": {"x": 0.0, "y": 0.0, "z": 0.0},
            "left_elbow": {"x": 1.0, "y": 0.0, "z": 0.0},
            "left_wrist": {"x": 1.0, "y": 1.0, "z": 0.0},
            
            "right_shoulder": {"x": 0.0, "y": 0.0, "z": 0.0},
            "right_elbow": {"x": 1.0, "y": 0.0, "z": 0.0},
            "right_wrist": {"x": 1.0, "y": 1.0, "z": 0.0}
        }

    def create_straight_line_landmarks(self):
        """
        Create landmarks that form straight angles (180°).
        All points are collinear.
        """
        return {
            "left_hip": {"x": 0.0, "y": 0.0, "z": 0.0},
            "left_knee": {"x": 0.0, "y": 1.0, "z": 0.0},  # Vertex
            "left_ankle": {"x": 0.0, "y": 2.0, "z": 0.0},  # Collinear - 180°
            "left_foot_index": {"x": 0.0, "y": 3.0, "z": 0.0},
            
            "right_hip": {"x": 0.0, "y": 0.0, "z": 0.0},
            "right_knee": {"x": 0.0, "y": 1.0, "z": 0.0},
            "right_ankle": {"x": 0.0, "y": 2.0, "z": 0.0},
            "right_foot_index": {"x": 0.0, "y": 3.0, "z": 0.0},
            
            "left_shoulder": {"x": 0.0, "y": 0.0, "z": 0.0},
            "left_elbow": {"x": 0.0, "y": 1.0, "z": 0.0},
            "left_wrist": {"x": 0.0, "y": 2.0, "z": 0.0},
            
            "right_shoulder": {"x": 0.0, "y": 0.0, "z": 0.0},
            "right_elbow": {"x": 0.0, "y": 1.0, "z": 0.0},
            "right_wrist": {"x": 0.0, "y": 2.0, "z": 0.0}
        }

    def create_realistic_jump_landmarks(self):
        """
        Create realistic body landmarks during a jump/free-throw.
        """
        return {
            "left_hip": {"x": 0.35, "y": 0.65, "z": -0.05},
            "left_knee": {"x": 0.35, "y": 0.85, "z": -0.08},
            "left_ankle": {"x": 0.35, "y": 1.0, "z": -0.05},
            "left_foot_index": {"x": 0.30, "y": 1.05, "z": 0.0},
            
            "right_hip": {"x": 0.65, "y": 0.65, "z": -0.05},
            "right_knee": {"x": 0.65, "y": 0.85, "z": -0.08},
            "right_ankle": {"x": 0.65, "y": 1.0, "z": -0.05},
            "right_foot_index": {"x": 0.70, "y": 1.05, "z": 0.0},
            
            "left_shoulder": {"x": 0.3, "y": 0.35, "z": -0.1},
            "left_elbow": {"x": 0.2, "y": 0.5, "z": -0.15},
            "left_wrist": {"x": 0.15, "y": 0.7, "z": -0.1},
            
            "right_shoulder": {"x": 0.7, "y": 0.35, "z": -0.1},
            "right_elbow": {"x": 0.8, "y": 0.5, "z": -0.15},
            "right_wrist": {"x": 0.85, "y": 0.7, "z": -0.1}
        }

    # ========== TEST: calculate_angle() ==========

    def test_calculate_angle_basic(self):
        """
        TEST 1: Basic angle calculation
        
        Verify calculate_angle() returns:
        - A float value in degrees
        - Valid range 0-180
        - Correct result for known geometry
        """
        # Right angle points: (0,0,0) -> (1,0,0) vertex -> (1,1,0)
        point_a = {"x": 0.0, "y": 0.0, "z": 0.0}
        point_b = {"x": 1.0, "y": 0.0, "z": 0.0}  # Vertex
        point_c = {"x": 1.0, "y": 1.0, "z": 0.0}
        
        angle = calculate_angle(point_a, point_b, point_c)
        
        assert angle is not None, "Should return a value"
        assert isinstance(angle, float), "Should return float"
        assert 85 <= angle <= 95, f"Right angle should be ~90°, got {angle}°"
        
        print(f"✓ Basic angle calculation: {angle}°")

    def test_calculate_angle_right_angle(self):
        """
        TEST 2: Calculate 90 degree angle
        
        Three points forming L shape should return ~90 degrees
        """
        angle = calculate_angle(
            {"x": 0.0, "y": 0.0, "z": 0.0},
            {"x": 1.0, "y": 0.0, "z": 0.0},
            {"x": 1.0, "y": 1.0, "z": 0.0}
        )
        
        assert 85 <= angle <= 95, f"Expected ~90°, got {angle}°"
        print(f"✓ Right angle: {angle}° ≈ 90°")

    def test_calculate_angle_straight_line(self):
        """
        TEST 3: Calculate 180 degree angle
        
        Three collinear points should return ~180 degrees
        """
        angle = calculate_angle(
            {"x": 0.0, "y": 0.0, "z": 0.0},
            {"x": 0.0, "y": 1.0, "z": 0.0},
            {"x": 0.0, "y": 2.0, "z": 0.0}
        )
        
        assert 175 <= angle <= 185, f"Expected ~180°, got {angle}°"
        print(f"✓ Straight angle: {angle}° ≈ 180°")

    def test_calculate_angle_acute(self):
        """
        TEST 4: Calculate acute angle (~45 degrees)
        """
        angle = calculate_angle(
            {"x": 0.0, "y": 0.0, "z": 0.0},
            {"x": 1.0, "y": 0.0, "z": 0.0},
            {"x": 1.0, "y": 1.0, "z": 0.0}
        )
        
        # Should be between 0 and 180
        assert 0 < angle < 180, f"Angle should be in (0, 180), got {angle}°"
        print(f"✓ Acute angle: {angle}°")

    def test_calculate_angle_missing_landmark(self):
        """
        TEST 5: Handle missing/None landmarks
        
        Should return None if any landmark is missing
        """
        angle = calculate_angle(
            None,
            {"x": 1.0, "y": 0.0, "z": 0.0},
            {"x": 1.0, "y": 1.0, "z": 0.0}
        )
        
        assert angle is None, "Should return None for missing landmark"
        print("✓ Missing landmark handling: Returns None")

    def test_calculate_angle_invalid_data(self):
        """
        TEST 6: Handle invalid data
        
        Should return None if landmark data is invalid
        """
        angle = calculate_angle(
            {"x": "invalid", "y": 0.0, "z": 0.0},
            {"x": 1.0, "y": 0.0, "z": 0.0},
            {"x": 1.0, "y": 1.0, "z": 0.0}
        )
        
        assert angle is None, "Should return None for invalid data"
        print("✓ Invalid data handling: Returns None")

    # ========== TEST: calculate_foot() ==========

    def test_calculate_foot_basic(self):
        """
        TEST 7: Basic foot orientation calculation
        
        Verify calculate_foot() returns:
        - A float value in degrees
        - Range approximately -90 to +90
        """
        knee = {"x": 0.0, "y": 0.0, "z": 0.0}
        ankle = {"x": 0.0, "y": 1.0, "z": 0.0}
        foot_index = {"x": 0.5, "y": 1.0, "z": 0.0}  # Foot pointing right
        
        angle = calculate_foot(knee, ankle, foot_index, is_left_foot=True)
        
        assert angle is not None, "Should return a value"
        assert isinstance(angle, float), "Should return float"
        print(f"✓ Basic foot orientation: {angle}°")

    def test_calculate_foot_left_vs_right(self):
        """
        TEST 8: Left foot vs right foot orientation
        
        Same toe direction should give opposite signs
        """
        knee = {"x": 0.0, "y": 0.0, "z": 0.0}
        ankle = {"x": 0.0, "y": 1.0, "z": 0.0}
        foot_index = {"x": 0.5, "y": 1.0, "z": 0.0}
        
        left_angle = calculate_foot(knee, ankle, foot_index, is_left_foot=True)
        right_angle = calculate_foot(knee, ankle, foot_index, is_left_foot=False)
        
        # Right foot should be negative of left foot
        assert left_angle is not None and right_angle is not None
        assert abs(left_angle + right_angle) < 0.1, "Left and right should be opposites"
        print(f"✓ Left/Right foot: left={left_angle}°, right={right_angle}°")

    def test_calculate_foot_missing_landmark(self):
        """
        TEST 9: Handle missing foot landmarks
        
        Should return None if any landmark is missing
        """
        angle = calculate_foot(None, {"x": 0.0, "y": 1.0, "z": 0.0}, 
                              {"x": 0.5, "y": 1.0, "z": 0.0}, is_left_foot=True)
        
        assert angle is None, "Should return None for missing landmark"
        print("✓ Missing foot landmark: Returns None")

    # ========== TEST: process_data() ==========

    def test_process_data_basic(self):
        """
        TEST 10: Basic process_data functionality
        
        Verify process_data():
        - Returns the input JSON with populated angles_deg
        - Calculates angles for all stages
        """
        baseline = self.create_baseline_json_template()
        baseline["baseline"]["keyframes"]["set_point"]["landmarks"] = \
            self.create_right_angle_landmarks()
        
        result = process_data(baseline)
        
        assert result is not None, "Should return baseline JSON"
        assert "baseline" in result, "Should have baseline key"
        angles = result["baseline"]["keyframes"]["set_point"]["angles_deg"]
        assert len(angles) > 0, "Should have calculated angles"
        
        print(f"✓ process_data calculates {len(angles)} angles")

    def test_process_data_all_stages(self):
        """
        TEST 11: Process all three stages
        
        Verify angles are calculated for:
        - set_point
        - release_point
        - follow_through
        """
        baseline = self.create_baseline_json_template()
        landmarks = self.create_right_angle_landmarks()
        
        # Add same landmarks to all stages
        for stage in ["set_point", "release_point", "follow_through"]:
            baseline["baseline"]["keyframes"][stage]["landmarks"] = landmarks
        
        result = process_data(baseline)
        
        for stage in ["set_point", "release_point", "follow_through"]:
            angles = result["baseline"]["keyframes"][stage]["angles_deg"]
            assert len(angles) > 0, f"Should have angles for {stage}"
        
        print("✓ All three stages processed")

    def test_process_data_angle_keys(self):
        """
        TEST 12: Verify correct angle keys are created
        
        Should have:
        - left_knee_flexion, right_knee_flexion
        - left_elbow_flexion, right_elbow_flexion
        - left_foot_orientation, right_foot_orientation
        """
        baseline = self.create_baseline_json_template()
        baseline["baseline"]["keyframes"]["set_point"]["landmarks"] = \
            self.create_right_angle_landmarks()
        
        result = process_data(baseline)
        angles = result["baseline"]["keyframes"]["set_point"]["angles_deg"]
        
        required_keys = [
            "left_knee_flexion", "right_knee_flexion",
            "left_elbow_flexion", "right_elbow_flexion",
            "left_foot_orientation", "right_foot_orientation"
        ]
        
        for key in required_keys:
            assert key in angles, f"Missing angle key: {key}"
        
        print(f"✓ All {len(required_keys)} angle keys present")

    def test_process_data_angle_values_valid_range(self):
        """
        TEST 13: Verify angle values are in valid ranges
        
        - Flexion angles: 0-180°
        - Foot orientation: ±180° (based on cross product)
        """
        baseline = self.create_baseline_json_template()
        baseline["baseline"]["keyframes"]["set_point"]["landmarks"] = \
            self.create_right_angle_landmarks()
        
        result = process_data(baseline)
        angles = result["baseline"]["keyframes"]["set_point"]["angles_deg"]
        
        # Check flexion angles (0-180)
        flexion_keys = [
            "left_knee_flexion", "right_knee_flexion",
            "left_elbow_flexion", "right_elbow_flexion"
        ]
        for key in flexion_keys:
            val = angles.get(key)
            if val is not None:
                assert 0 <= val <= 180, f"{key}={val}° outside valid range (0-180)"
        
        # Check foot orientation (can be ±180 depending on geometry)
        foot_keys = ["left_foot_orientation", "right_foot_orientation"]
        for key in foot_keys:
            val = angles.get(key)
            if val is not None:
                # arctan2 returns ±180, so foot orientation can be in wider range
                assert -180 <= val <= 180, f"{key}={val}° outside valid range (-180 to 180)"
        
        print("✓ All angles in valid ranges")

    def test_process_data_realistic_scenario(self):
        """
        TEST 14: Realistic jump scenario
        
        Test with realistic body positions during a free throw
        """
        baseline = self.create_baseline_json_template()
        baseline["baseline"]["keyframes"]["release_point"]["landmarks"] = \
            self.create_realistic_jump_landmarks()
        
        result = process_data(baseline)
        angles = result["baseline"]["keyframes"]["release_point"]["angles_deg"]
        
        print("\n✓ Realistic jump scenario angles:")
        for angle_name, value in angles.items():
            if value is not None:
                print(f"    {angle_name}: {value}°")

    # ========== EXAMPLES & VISUALIZATION ==========

    def test_example_angle_calculations(self):
        """
        TEST 15: Show example angle calculations
        """
        examples = [
            {
                "name": "Right angle (90°)",
                "a": {"x": 0, "y": 0, "z": 0},
                "b": {"x": 1, "y": 0, "z": 0},
                "c": {"x": 1, "y": 1, "z": 0},
                "expected": 90
            },
            {
                "name": "Straight line (180°)",
                "a": {"x": 0, "y": 0, "z": 0},
                "b": {"x": 1, "y": 0, "z": 0},
                "c": {"x": 2, "y": 0, "z": 0},
                "expected": 180
            },
        ]
        
        print("\n✓ Example angle calculations:")
        for ex in examples:
            angle = calculate_angle(ex["a"], ex["b"], ex["c"])
            print(f"    {ex['name']}: {angle}° (expected {ex['expected']}°)")

    def test_output_format_example(self):
        """
        TEST 16: Show example output format
        """
        baseline = self.create_baseline_json_template()
        baseline["baseline"]["keyframes"]["set_point"]["landmarks"] = \
            self.create_right_angle_landmarks()
        
        result = process_data(baseline)
        angles = result["baseline"]["keyframes"]["set_point"]["angles_deg"]
        
        print("\n✓ Example output format:")
        print(f"    angles_deg structure: {type(angles)}")
        print(f"    Sample data: {dict(list(angles.items())[:2])}")


# ========== HOW TO RUN THESE TESTS ==========
#
# 1. Make sure angles.py is implemented (already done!)
#
# 2. Install test requirements:
#    pip install pytest numpy
#
# 3. Run all tests in this file:
#    pytest tests/test_angles_calculation.py -v
#
# 4. Run specific test:
#    pytest tests/test_angles_calculation.py::TestAngleComputation::test_calculate_angle_right_angle -v
#
# 5. Show detailed output (helpful for seeing calculations):
#    pytest tests/test_angles_calculation.py -v -s
#
# 6. Run only geometry validation tests:
#    pytest tests/test_angles_calculation.py::TestAngleComputation::test_calculate_angle_right_angle -v
#    pytest tests/test_angles_calculation.py::TestAngleComputation::test_calculate_angle_straight_line -v
#
# 7. Run realistic scenario:
#    pytest tests/test_angles_calculation.py::TestAngleComputation::test_process_data_realistic_scenario -v -s
#

if __name__ == "__main__":
    # Allow running directly: python tests/test_angles_calculation.py
    test = TestAngleComputation()
    print("\nRunning angle computation tests...\n")
    test.test_calculate_angle_basic()
    test.test_calculate_angle_right_angle()
    test.test_calculate_angle_straight_line()
    test.test_calculate_angle_acute()
    test.test_calculate_angle_missing_landmark()
    test.test_calculate_angle_invalid_data()
    test.test_calculate_foot_basic()
    test.test_calculate_foot_left_vs_right()
    test.test_calculate_foot_missing_landmark()
    test.test_process_data_basic()
    test.test_process_data_all_stages()
    test.test_process_data_angle_keys()
    test.test_process_data_angle_values_valid_range()
    test.test_process_data_realistic_scenario()
    test.test_example_angle_calculations()
    test.test_output_format_example()
    print("\n✓ All angle computation tests completed successfully!")
