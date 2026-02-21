import { CameraView, CameraType, useCameraPermissions } from "expo-camera";
import { useState } from "react";
import { StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { useNavigation } from "@react-navigation/native";

export function BestFormVideoUpload() {
  const [facing, setFacing] = useState<CameraType>("back");
  const [permission, requestPermission] = useCameraPermissions();
  const navigation = useNavigation();

  if (!permission) {
    return <View />;
  }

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
      </View>
    );
  }

  function toggleCameraFacing() {
    setFacing((current) => (current === "back" ? "front" : "back"));
  }

  return (
    <View style={styles.container}>
      <CameraView style={styles.camera} facing={facing} />

      {/* Floating Button Bar */}
      <View style={styles.controls}>
        {/* BACK BUTTON (left) */}
        <TouchableOpacity
          style={styles.controlButton}
          onPress={() => navigation.goBack()}
        >
          <Text style={styles.controlButtonText}>Back</Text>
        </TouchableOpacity>

        {/* RECORD BUTTON (center) */}
        <TouchableOpacity style={styles.controlButton}>
          <Text style={styles.controlButtonText}>Record</Text>
        </TouchableOpacity>

        {/* FLIP BUTTON (right) */}
        <TouchableOpacity
          style={styles.controlButton}
          onPress={toggleCameraFacing}
        >
          <Text style={styles.controlButtonText}>Flip</Text>
        </TouchableOpacity>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  /* Main container */
  container: {
    flex: 1,
    backgroundColor: "black",
  },

  /* Camera fills the screen */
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
    bottom: 40,
    width: "100%",
    flexDirection: "row",
    justifyContent: "space-evenly",
    paddingHorizontal: 20,
  },

  controlButton: {
    backgroundColor: "#00a4d3",
    paddingVertical: 14,
    paddingHorizontal: 22,
    borderRadius: 30,
    shadowColor: "#000",
    shadowOpacity: 0.2,
    shadowRadius: 6,
    shadowOffset: { width: 0, height: 3 },
    elevation: 4,
  },

  controlButtonText: {
    color: "white",
    fontSize: 16,
    fontWeight: "600",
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
});
