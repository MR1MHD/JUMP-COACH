import { StyleSheet } from "react-native";

export const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: "black" },
  camera: { flex: 1 },

  banner: {
    position: "absolute",
    top: 60,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 8,
  },
  bannerInfo: { backgroundColor: "rgba(0,0,0,0.6)" },
  bannerError: { backgroundColor: "rgba(255,0,0,0.7)" },
  bannerText: { color: "white", fontSize: 13 },

  controls: {
    position: "absolute",
    bottom: 40,
    width: "100%",
    flexDirection: "row",
    justifyContent: "space-evenly",
    alignItems: "center",
  },
  sideButton: { width: 56, alignItems: "center" },
  sideButtonContainer: { flexDirection: "column", alignItems: "center", gap: 12 },
  disabled: { width: 56, alignItems: "center", opacity: 0.4 },
  label: { color: "white", fontSize: 12, marginTop: 6 },

  recordButton: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: "white",
    justifyContent: "center",
    alignItems: "center",
    borderWidth: 3,
    borderColor: "rgba(255,255,255,0.5)",
  },
  recordInner: { width: 56, height: 56, borderRadius: 28, backgroundColor: "red" },
  recordInnerActive: { width: 32, height: 32, borderRadius: 8 },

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
