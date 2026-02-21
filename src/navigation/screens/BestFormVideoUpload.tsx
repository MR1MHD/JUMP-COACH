import { CameraView, CameraType, useCameraPermissions } from "expo-camera";
import { useState, useRef, useEffect } from "react";
import {
  Pressable,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
  Animated,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { SafeAreaView } from "react-native-safe-area-context";
import FontAwesome6 from "@expo/vector-icons/FontAwesome6";

export function BestFormVideoUpload() {
  const [facing, setFacing] = useState<CameraType>("front");
  const [permission, requestPermission] = useCameraPermissions();
  const navigation = useNavigation();
  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);

  const ref = useRef<CameraView>(null);

  // Animation value for pulsing record button
  const pulse = useRef(new Animated.Value(1)).current;

  // Timer logic
  useEffect(() => {
    let interval: NodeJS.Timeout | null = null;

    if (recording) {
      interval = setInterval(() => {
        setSeconds((s) => s + 1);
      }, 1000);
    } else {
      setSeconds(0);
      if (interval) clearInterval(interval);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [recording]);

  // Pulsing animation
  useEffect(() => {
    if (recording) {
      Animated.loop(
        Animated.sequence([
          Animated.timing(pulse, {
            toValue: 1.15,
            duration: 600,
            useNativeDriver: true,
          }),
          Animated.timing(pulse, {
            toValue: 1,
            duration: 600,
            useNativeDriver: true,
          }),
        ]),
      ).start();
    } else {
      pulse.setValue(1);
    }
  }, [recording]);

  if (!permission) return <View />;

  if (!permission.granted) {
    return (
      <View style={styles.permissionContainer}>
        <Text style={styles.permissionText}>
          We need your permission to show the camera
        </Text>

        <TouchableOpacity
          style={styles.primaryButton}
          onPress={requestPermission}
        >
          <Text style={styles.primaryButtonText}>Grant Permission</Text>
        </TouchableOpacity>

        <Text
          style={[styles.backToDashboardText, { marginTop: 30 }]}
          onPress={() => navigation.goBack()}
        >
          Back to Dashboard
        </Text>
      </View>
    );
  }

  function toggleCameraFacing() {
    setFacing((current) => (current === "back" ? "front" : "back"));
  }

  function formatTime(totalSeconds: number) {
    const m = Math.floor(totalSeconds / 60)
      .toString()
      .padStart(2, "0");
    const s = (totalSeconds % 60).toString().padStart(2, "0");
    return `${m}:${s}`;
  }

  function timer() {
    return (
      <View style={styles.timerContainer}>
        <View style={styles.redDot} />
        <Text style={styles.timerText}>{formatTime(seconds)}</Text>
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <CameraView
        style={styles.camera}
        facing={facing}
        ref={ref}
        mute={true}
        responsiveOrientationWhenOrientationLocked={false}
        videoQuality="720p"
        ratio="16:9"
        mode="video"
      />

      {timer()}

      {/* Floating Button Bar */}
      <View style={styles.controls}>
        {/* BACK BUTTON */}
        <Pressable
          onPress={() => navigation.goBack()}
          disabled={recording}
          style={recording ? styles.PressableDisabled : null}
        >
          <FontAwesome6 name="xmark" size={32} color="white" />
        </Pressable>

        {/* RECORD BUTTON (animated) */}
        <Animated.View style={{ transform: [{ scale: pulse }] }}>
          <TouchableOpacity
            style={styles.recordButton}
            onPress={() => setRecording((r) => !r)}
          >
            <View
              style={[
                styles.recordInnerCircle,
                recording && styles.recordInnerCircleActive,
              ]}
            />
          </TouchableOpacity>
        </Animated.View>

        {/* FLIP BUTTON */}
        <Pressable
          onPress={toggleCameraFacing}
          disabled={recording}
          style={recording ? styles.PressableDisabled : null}
        >
          <FontAwesome6 name="camera-rotate" size={32} color="white" />
        </Pressable>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  /* Main container */
  container: {
    flex: 1,
    backgroundColor: "black",
  },

  camera: {
    flex: 1,
  },

  /* Permission screen */
  permissionContainer: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: 40,
    backgroundColor: "white",
  },

  permissionText: {
    textAlign: "center",
    fontSize: 16,
    marginBottom: 20,
  },

  /* Floating controls */
  controls: {
    position: "absolute",
    bottom: 60,
    width: "100%",
    flexDirection: "row",
    justifyContent: "space-evenly",
    alignItems: "center",
  },

  /* Circular red record button */
  recordButton: {
    width: 75,
    height: 75,
    borderRadius: 75,
    backgroundColor: "white",
    justifyContent: "center",
    alignItems: "center",
  },

  recordInnerCircle: {
    width: 55,
    height: 55,
    borderRadius: 55,
    backgroundColor: "red",
  },

  recordInnerCircleActive: {
    width: 35,
    height: 35,
    borderRadius: 8,
    backgroundColor: "red",
  },

  PressableDisabled: {
    opacity: 0.5,
  },

  /* Permission button */
  primaryButton: {
    backgroundColor: "#00a4d3",
    paddingVertical: 14,
    paddingHorizontal: 30,
    borderRadius: 10,
  },

  primaryButtonText: {
    color: "white",
    fontSize: 16,
    fontWeight: "600",
  },

  backToDashboardText: {
    color: "#00a4d3",
    fontSize: 12,
    textDecorationLine: "underline",
  },

  /* Timer */
  timerContainer: {
    position: "absolute",
    top: 40,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "rgba(0,0,0,0.6)",
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
  },

  redDot: {
    width: 10,
    height: 10,
    borderRadius: 10,
    backgroundColor: "red",
    marginRight: 8,
  },

  timerText: {
    color: "white",
    fontSize: 18,
    fontWeight: "600",
  },
});
