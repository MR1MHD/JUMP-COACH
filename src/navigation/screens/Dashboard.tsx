import { Text } from "@react-navigation/elements";
import {
  StyleSheet,
  View,
  TouchableOpacity,
  Image,
  ActivityIndicator,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useNavigation } from "@react-navigation/native";
import * as ImagePicker from "expo-image-picker";
import { signOut } from "firebase/auth";
import { useState } from "react";
import { auth, db, storage } from "../../../firebaseConfig";
import { ref, uploadBytesResumable, getDownloadURL } from "firebase/storage";
import { collection, addDoc, serverTimestamp } from "firebase/firestore";

export function Dashboard() {
  const navigate = useNavigation();
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");

  /**
   * pickVideo function
   * Source: https://docs.expo.dev/tutorial/image-picker/
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const pickVideo = async () => {
    try {
      const permission =
        await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!permission.granted) {
        alert("Please allow access to your media library to upload a video.");
        return;
      }

      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ImagePicker.MediaTypeOptions.Videos,
        allowsEditing: true,
        quality: 0.5,
      });

      if (result.canceled) return;

      const uri = result.assets?.[0]?.uri;
      if (!uri) {
        alert("Could not load the selected video.");
        return;
      }

      await uploadVideo(uri);
    } catch (err) {
      console.error("Video picker error:", err);
      alert("Something went wrong while selecting your video.");
    }
  };

  /**
   * UploadVideo function
   * Logic generated with assistance from Gemini AI.
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const uploadVideo = async (uriVid: string) => {
    const user = auth.currentUser;
    if (!user) {
      alert("You must be logged in!");
      return;
    }

    setLoading(true);
    setStatusMessage("Preparing video…");

    try {
      const response = await fetch(uriVid);
      if (!response.ok) throw new Error("Could not read video file.");
      //const blob = await response.blob();

      const filename = `videos/${user.uid}/${Date.now()}.mp4`;
      //const storageRef = ref(storage, filename);

      // setStatusMessage("Uploading to cloud…");

      // const uploadTask = await uploadBytesResumable(storageRef, blob);
      // const downloadURL = await getDownloadURL(uploadTask.ref);

      // setStatusMessage("Saving upload info…");

      // await addDoc(collection(db, "uploads"), {
      //   userId: user.uid,
      //   videoUrl: downloadURL,
      //   createdAt: serverTimestamp(),
      //   type: "form_check",
      // });

      setStatusMessage("Sending to analysis server…");

      const formdata = new FormData();
      formdata.append("file", {
        uri: uriVid,
        name: filename,
        type: "video/mp4",
      } as any);

      const res = await fetch(
        "http://10.144.112.123:7999/api/v1/baselines/create",
        {
          method: "POST",
          body: formdata,
        },
      );

      if (!res.ok) throw new Error("Backend rejected the upload.");

      const data = await res.json();
      console.log("Backend response:", data);

      alert("Upload Successful!");
    } catch (error: any) {
      console.error("Upload error:", error);

      if (error.message.includes("Network")) {
        alert("Network error. Please check your connection and try again.");
      } else if (error.message.includes("read video")) {
        alert("Could not read the selected video file.");
      } else if (error.message.includes("Backend")) {
        alert("The server could not process your video. Try again later.");
      } else {
        alert("Upload failed. Please try again.");
      }
    } finally {
      setLoading(false);
      setStatusMessage("");
    }
  };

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
          <Text style={styles.username}>{auth.currentUser?.email}</Text>
        </View>
      </View>

      <Text style={styles.title}>Dashboard</Text>

      <TouchableOpacity
        style={[styles.primaryButton, loading && styles.disabledButton]}
        onPress={() => navigate.navigate("BestFormVideoUpload")}
        disabled={loading}
      >
        <Text style={styles.primaryButtonText}>Start New Live Session</Text>
      </TouchableOpacity>

      <View style={styles.spacerMd} />

      <TouchableOpacity
        style={[styles.primaryButton, loading && styles.disabledButton]}
        onPress={() => navigate.navigate("VideoUploadScreen")}
        disabled={loading}
      >
        {loading ? (
          <View style={styles.loadingRow}>
            <ActivityIndicator color={COLORS.white} />
            <Text style={styles.loadingText}>
              {statusMessage || "Uploading…"}
            </Text>
          </View>
        ) : (
          <Text style={styles.primaryButtonText}>
            Upload Best Shooting Form Video
          </Text>
        )}
      </TouchableOpacity>

      <View style={styles.spacerLg} />

      <Text style={styles.title}>Recent Uploads</Text>

      <View style={styles.recentUploadsBox}>
        <Text style={styles.recentUploadsText}>No recent uploads</Text>
      </View>

      <View style={styles.spacerLg} />

      <TouchableOpacity
        style={styles.secondaryButton}
        onPress={() => signOut(auth)}
      >
        <Text style={styles.primaryButtonText}>Logout</Text>
      </TouchableOpacity>
    </SafeAreaView>
  );
}

const COLORS = {
  primary: "#00a4d3",
  textDark: "#444",
  bgLight: "#f4f9fc",
  white: "#fff",
  danger: "#ff4d4d",
};

const SPACING = {
  sm: 10,
  md: 20,
  lg: 40,
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 32,
    paddingTop: 50,
    backgroundColor: COLORS.white,
  },

  profileContainer: {
    flexDirection: "row",
    alignItems: "center",
    padding: 18,
    backgroundColor: COLORS.bgLight,
    borderRadius: 16,
    marginBottom: 28,
    shadowColor: "#000",
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 4,
  },

  avatar: {
    width: 60,
    height: 60,
    borderRadius: 30,
    marginRight: 18,
    borderWidth: 2,
    borderColor: COLORS.primary,
  },

  welcomeText: {
    fontSize: 15,
    color: COLORS.textDark,
  },

  username: {
    fontSize: 14,
    fontWeight: "700",
  },

  title: {
    fontSize: 28,
    fontWeight: "700",
    marginBottom: 18,
  },

  primaryButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: "center",
    minHeight: 56,
    shadowColor: COLORS.primary,
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },

  primaryButtonText: {
    color: COLORS.white,
    fontSize: 17,
    fontWeight: "600",
  },

  disabledButton: {
    opacity: 0.6,
  },

  loadingRow: {
    flexDirection: "row",
    alignItems: "center",
  },

  loadingText: {
    color: COLORS.white,
    marginLeft: 10,
    fontSize: 16,
  },

  spacerMd: {
    height: SPACING.md,
  },

  spacerLg: {
    height: SPACING.lg,
  },

  recentUploadsBox: {
    height: 150,
    backgroundColor: COLORS.bgLight,
    borderRadius: 16,
    justifyContent: "center",
    alignItems: "center",
    shadowColor: "#000",
    shadowOpacity: 0.05,
    shadowRadius: 6,
    elevation: 2,
  },

  recentUploadsText: {
    color: COLORS.textDark,
    fontSize: 15,
  },

  secondaryButton: {
    backgroundColor: COLORS.danger,
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: "center",
    shadowColor: COLORS.danger,
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },
});
