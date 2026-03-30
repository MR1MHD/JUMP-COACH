import { Text } from "@react-navigation/elements";
import {
  View,
  TouchableOpacity,
  Image,
  ActivityIndicator,
  ScrollView,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useNavigation } from "@react-navigation/native";
import * as ImagePicker from "expo-image-picker";
import { signOut } from "firebase/auth";
import { useState } from "react";
import { auth, db, storage } from "../../../config/firebaseConfig";
import { ref, uploadBytesResumable, getDownloadURL } from "firebase/storage";
import {
  collection,
  addDoc,
  serverTimestamp,
  getDocs,
  where,
  orderBy,
  limit,
  query,
} from "firebase/firestore";
import { API_ENDPOINTS } from "../../../config/apiConfig";
import { styles, COLORS } from "../styles/Dashboard";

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
      const filename = `videos/${user.uid}/${Date.now()}.mp4`;

      const response = await fetch(uriVid);
      if (!response.ok) {
        throw new Error("Could not read video file.");
      }
      const blob = await response.blob();

      const storageRef = ref(storage, filename);

      const formdata = new FormData();
      formdata.append("file", {
        uri: uriVid,
        name: filename,
        type: "video/mp4",
      } as any);
      formdata.append("uid", user.uid);

      setStatusMessage("Uploading…");

      const [uploadTask, backendRes] = await Promise.all([
        uploadBytesResumable(storageRef, blob),
        fetch(API_ENDPOINTS.BASELINES_CREATE, {
          method: "POST",
          body: formdata,
        }),
      ]);

      if (!backendRes.ok) {
        throw new Error("Backend rejected the upload.");
      }

      const [downloadURL, data] = await Promise.all([
        getDownloadURL(uploadTask.ref),
        backendRes.json(),
      ]);

      console.log("Backend response:", data);

      setStatusMessage("Saving upload info…");

      await addDoc(collection(db, "uploads"), {
        userId: user.uid,
        videoUrl: downloadURL,
        createdAt: serverTimestamp(),
        type: "form_check",
      });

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

  const fetchRecentUploads = async () => {
    const getUrls = await getDocs(
      query(
        collection(db, "uploads"),
        where("userId", "==", auth.currentUser?.uid),
        orderBy("createdAt", "desc"),
        limit(5),
      ),
    );
    const urls = getUrls.docs.map((doc) => doc.data().videoUrl);
    console.log("Recent uploads:", urls);
  };

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
      >
        {/* Profile */}
        <View style={styles.profileContainer}>
          <Image
            source={require("../../../../img/Jump.png")}
            style={styles.avatar}
          />
          <View>
            <Text style={styles.welcomeText}>Welcome back,</Text>
            <Text style={styles.username}>{auth.currentUser?.email}</Text>
          </View>
        </View>

        <Text style={styles.title}>Dashboard</Text>

        <Text style={styles.subtitle}>
          1. Upload or Record your best shooting form video
        </Text>
        <TouchableOpacity
          style={[styles.primaryButton, loading && styles.disabledButton]}
          onPress={() => navigate.navigate("VideoUploadScreen")}
          disabled={loading}
        >
          <Text style={styles.primaryButtonText}>Record Shooting Form</Text>
        </TouchableOpacity>

        <View style={styles.spacerMd} />

        <TouchableOpacity
          style={[styles.primaryButton, loading && styles.disabledButton]}
          onPress={pickVideo}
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

        <View style={styles.spacerMd} />

        <Text style={styles.subtitle}>
          2. Start a live session and get real-time feedback
        </Text>

        <TouchableOpacity
          style={[styles.primaryButton, loading && styles.disabledButton]}
          onPress={() => navigate.navigate("BestFormVideoUpload")}
          disabled={loading}
        >
          <Text style={styles.primaryButtonText}>Start New Live Session</Text>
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
      </ScrollView>
    </SafeAreaView>
  );
}
