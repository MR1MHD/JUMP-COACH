import { StyleSheet } from "react-native";

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "black",
  },

  camera: {
    flex: 1,
    backgroundColor: "black",
  },

  cameraPlaceholder: {
    flex: 1,
    backgroundColor: "black",
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: 24,
  },

  placeholderText: {
    color: "rgba(255,255,255,0.7)",
    fontSize: 16,
    textAlign: "center",
  },

  controls: {
    position: "absolute",
    bottom: 40,
    width: "100%",
    flexDirection: "row",
    justifyContent: "space-evenly",
    alignItems: "center",
  },

  controlButton: {
    alignItems: "center",
    justifyContent: "center",
  },

  controlLabel: {
    color: "white",
    fontSize: 12,
    marginTop: 6,
  },

  recordButton: {
    width: 80,
    height: 80,
    borderRadius: 80,
    backgroundColor: "white",
    justifyContent: "center",
    alignItems: "center",
    borderWidth: 3,
    borderColor: "rgba(255,255,255,0.6)",
  },

  recordButtonConnecting: {
    borderColor: "#ffcc00",
  },

  recordInnerCircle: {
    width: 56,
    height: 56,
    borderRadius: 56,
    backgroundColor: "red",
  },

  recordInnerCircleActive: {
    width: 36,
    height: 36,
    borderRadius: 10,
    backgroundColor: "red",
  },

  recordLabel: {
    color: "white",
    fontSize: 13,
    textAlign: "center",
    marginTop: 8,
  },

  pressableDisabled: {
    opacity: 0.4,
    alignItems: "center",
  },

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

  statusBanner: {
    position: "absolute",
    top: 90,
    alignSelf: "center",
    paddingHorizontal: 14,
    paddingVertical: 6,
    borderRadius: 8,
  },

  statusBannerInfo: {
    backgroundColor: "rgba(0,0,0,0.6)",
  },

  statusBannerError: {
    backgroundColor: "rgba(255,0,0,0.7)",
  },

  statusBannerText: {
    color: "white",
    fontSize: 13,
  },
});
