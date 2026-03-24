import { useRef, useState } from "react";
import {
  View,
  StyleSheet,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  Text,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import { useNavigation } from "@react-navigation/native";
import { CameraView, useCameraPermissions, useMicrophonePermissions } from "expo-camera";
import { useVideoPlayer, VideoView } from "expo-video";
import FontAwesome6 from "@expo/vector-icons/FontAwesome6";
import { auth } from "../../../firebaseConfig";
import * as ImagePicker from "expo-image-picker";

const API_BASE = "http://192.168.2.121:7999";

type ScreenState = "preview" | "recording" | "review";

export function VideoUploadScreen() {
  const navigation = useNavigation();
  const cameraRef = useRef<CameraView>(null);

  const [cameraPermission, requestCameraPermission] = useCameraPermissions();
  const [micPermission, requestMicPermission] = useMicrophonePermissions();

  const [screenState, setScreenState] = useState<ScreenState>("preview");
  const [recordedUri, setRecordedUri] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const player = useVideoPlayer(null, (p) => {
    p.loop = true;
  });

  const goToReview = (uri: string) => {
    setRecordedUri(uri);
    player.replace(uri);
    player.loop = true;
    player.play();
    setScreenState("review");
  };

  const ensurePermissions = async (): Promise<boolean> => {
    const cam = cameraPermission?.granted || (await requestCameraPermission()).granted;
    const mic = micPermission?.granted || (await requestMicPermission()).granted;
    if (!cam || !mic) {
      Alert.alert("Permissions Required", "Camera and microphone access are needed to record.");
      return false;
    }
    return true;
  };

  const startRecording = async () => {
    if (!(await ensurePermissions())) return;
    if (!cameraRef.current) return;

    setErrorMessage(null);
    setStatusMessage(null);
    setScreenState("recording");

    try {
      const result = await cameraRef.current.recordAsync({ maxDuration: 60 });
      if (result?.uri) {
        const normalizedUri = result.uri.startsWith("file://")
          ? result.uri
          : `file://${result.uri}`;
        goToReview(normalizedUri);
      } else {
        setErrorMessage("Recording failed. No video was captured.");
        setScreenState("preview");
      }
    } catch (err) {
      console.error("Recording error:", err);
      setErrorMessage("Recording failed. Please try again.");
      setScreenState("preview");
    }
  };

  const stopRecording = () => {
    cameraRef.current?.stopRecording();
  };

  const discardVideo = () => {
    player.pause();
    setRecordedUri(null);
    setErrorMessage(null);
    setStatusMessage(null);
    setScreenState("preview");
  };

  const uploadVideo = async () => {
    if (!recordedUri) return;
    const user = auth.currentUser;
    if (!user) {
      Alert.alert("Not logged in", "You must be logged in to upload.");
      return;
    }

    setLoading(true);
    setStatusMessage("Preparing video…");

    try {
      const response = await fetch(recordedUri);
      if (!response.ok) throw new Error("read video");

      setStatusMessage("Sending to analysis server…");

      const filename = `videos/${user.uid}/${Date.now()}.mp4`;
      const formdata = new FormData();
      formdata.append("file", {
        uri: recordedUri,
        name: filename,
        type: "video/mp4",
      } as any);
      formdata.append("uid", user.uid);

      const res = await fetch(`${API_BASE}/api/v1/baselines/create`, {
        method: "POST",
        body: formdata,
      });

      if (!res.ok) {
        const errorBody = await res.text();
        console.error("Error body:", errorBody);
        throw new Error("Backend rejected the upload.");
      }

      const data = await res.json();
      console.log("Backend response:", data);

      Alert.alert("Success", "Your video was uploaded successfully!", [
        { text: "OK", onPress: () => navigation.goBack() },
      ]);
    } catch (error: any) {
      console.error("Upload error:", error);
      if (error.message.includes("Network")) {
        setErrorMessage("Network error. Check your connection.");
      } else if (error.message.includes("read video")) {
        setErrorMessage("Could not read the video file.");
      } else if (error.message.includes("Backend")) {
        setErrorMessage("Server could not process your video.");
      } else {
        setErrorMessage("Upload failed. Please try again.");
      }
    } finally {
      setLoading(false);
      setStatusMessage(null);
    }
  };

  const pickFromLibrary = async () => {
    const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!permission.granted) {
      Alert.alert("Permission Required", "Allow access to your media library.");
      return;
    }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ImagePicker.MediaTypeOptions.Videos,
      allowsEditing: false,
      quality: 1,
    });
    if (result.canceled) return;
    const uri = result.assets?.[0]?.uri;
    if (!uri) return;

    const normalizedUri = uri.startsWith("file://") ? uri : `file://${uri}`;
    goToReview(normalizedUri);
  };

  const isRecording = screenState === "recording";
  const isReview = screenState === "review";

  return (
    <SafeAreaView style={styles.container}>

      {isReview && recordedUri ? (
        <VideoView
          player={player}
          style={styles.camera}
          contentFit="cover"
          nativeControls={false}
        />
      ) : (
        <CameraView ref={cameraRef} style={styles.camera} mode="video" facing="back" />
      )}

      {(statusMessage || errorMessage) && (
        <View style={[styles.banner, errorMessage ? styles.bannerError : styles.bannerInfo]}>
          {loading && !errorMessage && (
            <ActivityIndicator size="small" color="white" style={{ marginRight: 8 }} />
          )}
          <Text style={styles.bannerText}>{errorMessage || statusMessage}</Text>
        </View>
      )}

      <View style={styles.controls}>

        
        <TouchableOpacity
          onPress={isReview ? discardVideo : () => navigation.goBack()}
          disabled={loading}
          style={loading ? styles.disabled : styles.sideButton}
        >
          <FontAwesome6 name={isReview ? "trash" : "xmark"} size={26} color="white" />
          <Text style={styles.label}>{isReview ? "Discard" : "Close"}</Text>
        </TouchableOpacity>

        
        {isReview ? (
          <TouchableOpacity
            style={styles.recordButton}
            onPress={uploadVideo}
            disabled={loading}
          >
            <FontAwesome6 name="paper-plane" size={28} color={loading ? "grey" : "white"} />
          </TouchableOpacity>
        ) : (
          <TouchableOpacity
            style={styles.recordButton}
            onPress={isRecording ? stopRecording : startRecording}
            disabled={loading}
          >
            <View style={[styles.recordInner, isRecording && styles.recordInnerActive]} />
          </TouchableOpacity>
        )}

        
        {isReview ? (
          <View style={styles.sideButton} />
        ) : (
          <TouchableOpacity
            onPress={pickFromLibrary}
            disabled={isRecording}
            style={isRecording ? styles.disabled : styles.sideButton}
          >
            <FontAwesome6 name="photo-film" size={24} color="white" />
            <Text style={styles.label}>Library</Text>
          </TouchableOpacity>
        )}

      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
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
});
