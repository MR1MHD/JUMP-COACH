import { Text } from "@react-navigation/elements";
import { StyleSheet, View, TouchableOpacity, Image } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useNavigation } from "@react-navigation/native";
import * as ImagePicker from 'expo-image-picker';

const pickVideo = async () => {
  let result = await ImagePicker.launchImageLibraryAsync({
    mediaTypes: ImagePicker.MediaTypeOptions.Videos, // Restrict to videos
    allowsEditing: true,
    quality: 0.5,
  });

  if (!result.canceled) {
    // Use the URI of the selected video
    console.log(result.assets[0].uri);
  }
};

export function Dashboard() {
  const navigate = useNavigation();

  return (
    <SafeAreaView style={styles.container}>
      {/* Profile Container */}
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

      {/*SPACER*/}
      <View style={{ height: 20 }} />

      <TouchableOpacity
        style={styles.primaryButton}
        onPress={() => pickVideo()}
      >
        <Text style={styles.primaryButtonText}>
          Upload Best Shooting Form Video
        </Text>
      </TouchableOpacity>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 40,
    paddingTop: 60,
    backgroundColor: "white",
  },

  /* Profile Container */
  profileContainer: {
    flexDirection: "row",
    alignItems: "center",
    padding: 15,
    backgroundColor: "#f2f9fc", // soft blue-tinted white
    borderRadius: 14,
    marginBottom: 30,

    // subtle shadow
    shadowColor: "#000",
    shadowOpacity: 0.06,
    shadowRadius: 6,
    shadowOffset: { width: 0, height: 3 },
    elevation: 2,
  },

  avatar: {
    width: 55,
    height: 55,
    borderRadius: 30,
    marginRight: 15,
    borderWidth: 2,
    borderColor: "#00a4d3",
  },

  welcomeText: {
    fontSize: 14,
    color: "#555",
  },

  username: {
    fontSize: 18,
    fontWeight: "700",
  },

  title: {
    fontSize: 26,
    fontWeight: "700",
    marginBottom: 40,
  },

  primaryButton: {
    backgroundColor: "#00a4d3",
    paddingVertical: 16,
    borderRadius: 10,
    alignItems: "center",
  },

  primaryButtonText: {
    color: "white",
    fontSize: 16,
    fontWeight: "600",
  },
});
