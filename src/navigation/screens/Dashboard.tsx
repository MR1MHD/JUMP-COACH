import { Text } from "@react-navigation/elements";
import { StyleSheet, View, TouchableOpacity, Image } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useNavigation } from "@react-navigation/native";
import * as ImagePicker from "expo-image-picker";

const pickVideo = async () => {
  let result = await ImagePicker.launchImageLibraryAsync({
    mediaTypes: ImagePicker.MediaTypeOptions.Videos,
    allowsEditing: true,
    quality: 0.5,
  });

  if (!result.canceled) {
    console.log(result.assets[0].uri);
  }
};

export function Dashboard() {
  const navigate = useNavigation();

  return (
    <SafeAreaView style={styles.container}>
      {/* Profile */}
      <View style={styles.profileContainer}>
        <Image
          source={require("../../../img/Jump.png")}
          style={styles.avatar}
        />
        <View>
          <Text style={styles.welcomeText}>Welcome back,</Text>
          <Text style={styles.username}>User</Text>
        </View>
      </View>

      <Text style={styles.title}>Dashboard</Text>

      <TouchableOpacity
        style={styles.primaryButton}
        onPress={() => navigate.navigate("BestFormVideoUpload")}
      >
        <Text style={styles.primaryButtonText}>Start New Live Session</Text>
      </TouchableOpacity>

      <View style={styles.spacerMd} />

      <TouchableOpacity style={styles.primaryButton} onPress={pickVideo}>
        <Text style={styles.primaryButtonText}>
          Upload Best Shooting Form Video
        </Text>
      </TouchableOpacity>

      <View style={styles.spacerLg} />

      <Text style={styles.title}>Recent Uploads</Text>

      <View style={styles.recentUploadsBox}>
        <Text style={styles.recentUploadsText}>No recent uploads</Text>
      </View>
    </SafeAreaView>
  );
}

const COLORS = {
  primary: "#00a4d3",
  textDark: "#555",
  bgLight: "#f2f9fc",
  white: "#fff",
};

const SPACING = {
  sm: 10,
  md: 20,
  lg: 40,
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 40,
    paddingTop: 60,
    backgroundColor: COLORS.white,
  },

  /* Profile */
  profileContainer: {
    flexDirection: "row",
    alignItems: "center",
    padding: 15,
    backgroundColor: COLORS.bgLight,
    borderRadius: 14,
    marginBottom: 30,
    shadowColor: "#000",
    shadowOpacity: 0.06,
    shadowRadius: 6,
    elevation: 3,
  },

  avatar: {
    width: 55,
    height: 55,
    borderRadius: 30,
    marginRight: 15,
    borderWidth: 2,
    borderColor: COLORS.primary,
  },

  welcomeText: {
    fontSize: 14,
    color: COLORS.textDark,
  },

  username: {
    fontSize: 18,
    fontWeight: "700",
  },

  /* Titles */
  title: {
    fontSize: 26,
    fontWeight: "700",
    marginBottom: 20,
  },

  /* Buttons */
  primaryButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    borderRadius: 10,
    alignItems: "center",
  },

  primaryButtonText: {
    color: COLORS.white,
    fontSize: 16,
    fontWeight: "600",
  },

  /* Spacing utilities */
  spacerMd: {
    height: SPACING.md,
  },
  spacerLg: {
    height: SPACING.lg,
  },

  /* Recent uploads box */
  recentUploadsBox: {
    height: 150,
    backgroundColor: COLORS.bgLight,
    borderRadius: 14,
    justifyContent: "center",
    alignItems: "center",
  },

  recentUploadsText: {
    color: COLORS.textDark,
  },
});
