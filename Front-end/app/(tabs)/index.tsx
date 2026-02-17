import { Image, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

export default function DashboardScreen() {
  return (
    <SafeAreaView style={styles.container} edges={["top"]}>
      {/* Profile and welcome */}
      <View style={styles.profileRow}>
        <Image
          source={require("@/assets/images/human.avif")}
          style={styles.avatar}
          resizeMode="cover"
        />
        <View>
          <Text style={styles.welcome}>Welcome User </Text>
          <Text style={styles.subWelcome}>Ready for a new session?</Text>
          <Text style={styles.subWelcome}>If not , be ready then </Text>
        </View>
      </View>

      {/* Dashboard title */}
      <Text style={styles.dashboardTitle}>Dashboard</Text>

      {/* Start session button */}
      <TouchableOpacity style={styles.startButton} activeOpacity={0.8}>
        <Text style={styles.plusIcon}>+</Text>
        <Text style={styles.startButtonText}>Start a new session</Text>
      </TouchableOpacity>

      {/* Recent uploads */}
      <Text style={styles.sectionTitle}>Recent uploads</Text>
      <View style={styles.grid}>
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <View key={i} style={styles.placeholder}>
            <View style={styles.xLine} />
            <View style={[styles.xLine, styles.xLineRotate]} />
          </View>
        ))}
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#fff",
    paddingHorizontal: 20,
  },
  profileRow: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 28,
  },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: "#ddd",
    marginRight: 12,
  },
  welcome: {
    fontSize: 18,
    fontWeight: "600",
    color: "#000",
  },
  subWelcome: {
    fontSize: 14,
    color: "#666",
    marginTop: 2,
  },
  dashboardTitle: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#000",
    marginBottom: 20,
  },
  startButton: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#7EC8E3",
    paddingVertical: 14,
    paddingHorizontal: 20,
    borderRadius: 10,
    marginBottom: 28,
  },
  plusIcon: {
    fontSize: 20,
    fontWeight: "600",
    color: "#fff",
    marginRight: 8,
  },
  startButtonText: {
    fontSize: 16,
    fontWeight: "600",
    color: "#fff",
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "600",
    color: "#000",
    marginBottom: 12,
  },
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
  },
  placeholder: {
    width: "31%",
    aspectRatio: 1,
    marginBottom: 12,
    backgroundColor: "#e8e8e8",
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
  },
  xLine: {
    position: "absolute",
    width: "140%",
    height: 2,
    backgroundColor: "#bbb",
    transform: [{ rotate: "45deg" }],
  },
  xLineRotate: {
    transform: [{ rotate: "-90deg" }],
  },
});
