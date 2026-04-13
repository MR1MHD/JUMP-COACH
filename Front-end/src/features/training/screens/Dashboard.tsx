import { Text } from "@react-navigation/elements";
import {
  View,
  TouchableOpacity,
  Image,
  ActivityIndicator,
  ScrollView,
  Alert,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useNavigation } from "@react-navigation/native";
import * as ImagePicker from "expo-image-picker";
import * as VideoThumbnails from "expo-video-thumbnails";
import FontAwesome6 from "@expo/vector-icons/FontAwesome6";
import { signOut } from "firebase/auth";
import { useEffect, useState, useCallback } from "react";
import { useFocusEffect } from "@react-navigation/native";
import { auth, db, storage } from "../../../config/firebaseConfig";
import {
  ref,
  uploadBytesResumable,
  getDownloadURL,
  deleteObject,
} from "firebase/storage";
import {
  collection,
  addDoc,
  serverTimestamp,
  getDocs,
  where,
  orderBy,
  limit,
  query,
  deleteDoc,
  doc,
  Timestamp,
} from "firebase/firestore";
import { API_ENDPOINTS } from "../../../config/apiConfig";
import { styles, COLORS } from "../styles/Dashboard";

type RecentUpload = {
  id: string;
  createdAt: Date | null;
  videoUrl?: string;
  storagePath?: string;
};

export function Dashboard() {
  const navigate = useNavigation();
  const [loading, setLoading] = useState(false);
  const [refreshingUploads, setRefreshingUploads] = useState(false);
  const [deletingUploadId, setDeletingUploadId] = useState<string | null>(null);
  const [uploadingBackendId, setUploadingBackendId] = useState<string | null>(
    null,
  );
  const [statusMessage, setStatusMessage] = useState("");
  const [recentUploads, setRecentUploads] = useState<RecentUpload[]>([]);
  const [uploadThumbnails, setUploadThumbnails] = useState<
    Record<string, string>
  >({});

  const formatUploadTime = (value: Date | null) => {
    if (!value) return "Upload time unavailable";

    return new Intl.DateTimeFormat("en-CA", {
      hour: "numeric",
      minute: "2-digit",
      month: "short",
      day: "numeric",
    }).format(value);
  };

  const fetchRecentUploads = async (showLoader = true) => {
    if (!auth.currentUser?.uid) return;

    if (showLoader) setRefreshingUploads(true);

    try {
      const snapshot = await getDocs(
        query(
          collection(db, "uploads"),
          where("userId", "==", auth.currentUser.uid),
          orderBy("createdAt", "desc"),
          limit(5),
        ),
      );

      const uploads: RecentUpload[] = snapshot.docs.map((uploadDoc) => {
        const data = uploadDoc.data() as {
          createdAt?: { toDate?: () => Date };
          videoUrl?: string;
          storagePath?: string;
        };

        return {
          id: uploadDoc.id,
          createdAt: data.createdAt?.toDate?.() ?? null,
          videoUrl: data.videoUrl,
          storagePath: data.storagePath,
        };
      });

      setRecentUploads(uploads);
    } catch (error) {
      console.error("Fetch recent uploads error:", error);
      Alert.alert("Refresh failed", "Could not load recent uploads.");
    } finally {
      if (showLoader) setRefreshingUploads(false);
    }
  };

  useEffect(() => {
    fetchRecentUploads();
  }, []);

  // Refresh when returning from VideoUploadScreen - with delay for backend processing
  useFocusEffect(
    useCallback(() => {
      const timer = setTimeout(() => {
        fetchRecentUploads();
      }, 3000); // 3 second delay for backend

      return () => clearTimeout(timer);
    }, []),
  );

  useEffect(() => {
    const createThumbnails = async () => {
      const nextThumbnails: Record<string, string> = {};

      await Promise.all(
        recentUploads.map(async (upload) => {
          if (!upload.videoUrl) return;

          try {
            const { uri } = await VideoThumbnails.getThumbnailAsync(
              upload.videoUrl,
              {
                time: 1000,
              },
            );
            nextThumbnails[upload.id] = uri;
          } catch (error) {
            console.warn(
              "Thumbnail generation failed for upload",
              upload.id,
              error,
            );
          }
        }),
      );

      setUploadThumbnails(nextThumbnails);
    };

    createThumbnails();
  }, [recentUploads]);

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
        storagePath: filename,
        createdAt: serverTimestamp(),
        type: "form_check",
      });

      await fetchRecentUploads(false);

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

  const deleteUpload = async (upload: RecentUpload) => {
    if (!upload.id) return;

    setDeletingUploadId(upload.id);

    try {
      if (upload.storagePath || upload.videoUrl) {
        await deleteObject(
          ref(storage, upload.storagePath || upload.videoUrl || ""),
        );
      }

      await deleteDoc(doc(db, "uploads", upload.id));
      setRecentUploads((current) =>
        current.filter((item) => item.id !== upload.id),
      );
    } catch (error) {
      console.error("Delete upload error:", error);
      Alert.alert("Delete failed", "Could not delete this upload.");
    } finally {
      setDeletingUploadId(null);
    }
  };

  const confirmDeleteUpload = (upload: RecentUpload) => {
    Alert.alert(
      "Delete upload",
      "Remove this upload from your recent history?",
      [
        { text: "Cancel", style: "cancel" },
        {
          text: "Delete",
          style: "destructive",
          onPress: () => deleteUpload(upload),
        },
      ],
    );
  };

  const uploadExistingToBackend = async (upload: RecentUpload) => {
    if (!upload.videoUrl || !auth.currentUser?.uid) {
      Alert.alert("Upload failed", "No video is available for this upload.");
      return;
    }

    setUploadingBackendId(upload.id);

    try {
      const response = await fetch(upload.videoUrl);
      if (!response.ok) {
        throw new Error("Could not read uploaded video.");
      }
      const blob = await response.blob();

      const formdata = new FormData();
      formdata.append("file", {
        uri: `${upload.videoUrl}`,
        name: `${auth.currentUser.uid}_${Timestamp.now().seconds}.mp4`,
        type: "video/mp4",
      } as any);
      formdata.append("uid", auth.currentUser.uid);

      const backendResponse = await fetch(API_ENDPOINTS.BASELINES_CREATE, {
        method: "POST",
        body: formdata,
      });

      if (!backendResponse.ok) {
        throw new Error("Backend rejected the upload.");
      }

      Alert.alert("Success", "Upload sent to backend.");
    } catch (error) {
      console.error("Upload existing to backend error:", error);
      Alert.alert("Upload failed", "Could not upload this video to backend.");
    } finally {
      setUploadingBackendId(null);
    }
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
          disabled={
            loading || deletingUploadId !== null || uploadingBackendId !== null
          }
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

        <View style={styles.sectionHeader}>
          <View>
            <Text style={styles.title}>Recent Uploads</Text>
            <Text style={styles.sectionCaption}>
              Latest baseline uploads from your account
            </Text>
          </View>
        </View>

        <View style={styles.recentUploadsBox}>
          {recentUploads.length === 0 ? (
            <View style={styles.emptyStateCard}>
              <Text style={styles.emptyStateTitle}>No recent uploads yet</Text>
              <Text style={styles.emptyStateText}>
                Upload a shooting form video and it will appear here with its
                upload time.
              </Text>
            </View>
          ) : (
            recentUploads.map((upload, index) => {
              const isDeleting = deletingUploadId === upload.id;
              const isUploadingBackend = uploadingBackendId === upload.id;

              return (
                <View
                  key={upload.id}
                  style={[
                    styles.uploadCard,
                    index === recentUploads.length - 1 && styles.uploadCardLast,
                  ]}
                >
                  <View style={styles.thumbnailWrap}>
                    {uploadThumbnails[upload.id] ? (
                      <Image
                        source={{ uri: uploadThumbnails[upload.id] }}
                        style={styles.uploadThumbnail}
                      />
                    ) : (
                      <View style={styles.thumbnailPlaceholder}>
                        <ActivityIndicator
                          size="small"
                          color={COLORS.primaryDark}
                        />
                      </View>
                    )}
                  </View>

                  <View style={styles.uploadTimeBlock}>
                    <Text style={styles.uploadLabel}>Upload time</Text>
                    <Text style={styles.uploadTimeValue}>
                      {formatUploadTime(upload.createdAt)}
                    </Text>
                  </View>

                  <View style={styles.cardActions}>
                    <TouchableOpacity
                      style={[
                        styles.iconActionButton,
                        isUploadingBackend && styles.disabledButton,
                      ]}
                      onPress={() => uploadExistingToBackend(upload)}
                      disabled={
                        isUploadingBackend ||
                        isDeleting ||
                        loading ||
                        refreshingUploads ||
                        !upload.videoUrl
                      }
                    >
                      {isUploadingBackend ? (
                        <ActivityIndicator
                          size="small"
                          color={COLORS.primaryDark}
                        />
                      ) : (
                        <FontAwesome6
                          name="cloud-arrow-up"
                          size={14}
                          color={COLORS.primaryDark}
                        />
                      )}
                    </TouchableOpacity>

                    <TouchableOpacity
                      style={[
                        styles.iconDeleteButton,
                        isDeleting && styles.disabledButton,
                      ]}
                      onPress={() => confirmDeleteUpload(upload)}
                      disabled={
                        isDeleting ||
                        isUploadingBackend ||
                        loading ||
                        refreshingUploads
                      }
                    >
                      {isDeleting ? (
                        <ActivityIndicator size="small" color={COLORS.danger} />
                      ) : (
                        <FontAwesome6
                          name="trash"
                          size={13}
                          color={COLORS.danger}
                        />
                      )}
                    </TouchableOpacity>
                  </View>
                </View>
              );
            })
          )}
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
