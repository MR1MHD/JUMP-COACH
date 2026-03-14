import { Text } from "@react-navigation/elements";
// Added ActivityIndicator for the loading animation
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
import { auth } from "../../../firebaseConfig";
//import { ref, uploadBytesResumable, getDownloadURL } from "firebase/storage";
//import { collection, addDoc, serverTimestamp } from "firebase/firestore";

export function Dashboard() {
  const navigate = useNavigation();
  const [loading, setLoading] = useState(false);

  /**
   * pickVideo function
   * Source: https://docs.expo.dev/tutorial/image-picker/
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const pickVideo = async () => {
    let result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Videos,
      allowsEditing: true,
      quality: 0.5,
    });

    if (!result.canceled) {
      const uri = result.assets[0].uri;
      await uploadVideo(uri);

      console.log(result.assets[0].uri);
    }
  };

  /**
   * UploadVideo function
   * Logic generated with assistance from Gemini AI.
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const uploadVideo = async (uriVid: string) => {
    // const user = auth.currentUser;
    // if (!user) return alert("You must be logged in!");

    setLoading(true); // Start loading animation

    try {
      // const response = await fetch(uriVid);
      // const blob = await response.blob();

      // const filename = `videos/${user.uid}/${Date.now()}.mp4`;
      // const storageRef = ref(storage, filename);
      // const uploadTask = await uploadBytesResumable(storageRef, blob);

      // const downloadURL = await getDownloadURL(uploadTask.ref);

      // await addDoc(collection(db, "uploads"), {
      //   userId: user.uid,
      //   videoUrl: downloadURL,
      //   createdAt: serverTimestamp(),
      //   type: "form_check",
      // });

      const formdata = new FormData();
      formdata.append("file", {
        uri: uriVid,
        name: `upload_${Date.now()}.mp4`, // or parse from uriVid
        type: "video/mp4",
      } as any);

      const res = await fetch(
        "http://192.168.31.89:7999/api/v1/build_baseline",
        {
          method: "POST",
          body: formdata,
        },
      );
      const data = await res.json();
      console.log("Backend response:", data);

      alert("Upload Successful!");
    } catch (error) {
      console.error(error);
      alert("Upload failed");
    } finally {
      setLoading(false); // Stop loading animation regardless of result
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

      {/* Upload button with conditional Loading Animation */}
      <TouchableOpacity
        style={[styles.primaryButton, loading && styles.disabledButton]}
        onPress={pickVideo}
        disabled={loading}
      >
        {loading ? (
          <ActivityIndicator color={COLORS.white} />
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
    fontSize: 13,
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
    justifyContent: "center", // Ensures spinner stays centered
    minHeight: 55, // Prevents height jump when switching to spinner
  },

  primaryButtonText: {
    color: COLORS.white,
    fontSize: 16,
    fontWeight: "600",
  },

  // Style to visually indicate the button is inactive
  disabledButton: {
    opacity: 0.7,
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
  secondaryButton: {
    backgroundColor: "red",
    paddingVertical: 16,
    borderRadius: 10,
    alignItems: "center",
  },
});
