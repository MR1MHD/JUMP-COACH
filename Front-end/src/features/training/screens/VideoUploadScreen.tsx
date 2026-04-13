import { useRef, useState, useEffect } from "react";
import {
  View,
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
import { auth, db, storage } from "../../../config/firebaseConfig";
import * as ImagePicker from "expo-image-picker";
import { API_ENDPOINTS } from "../../../config/apiConfig";
import { styles } from "../styles/VideoUploadScreen";
import { showEditor, isValidFile } from "react-native-video-trim";
import NativeVideoTrim from "react-native-video-trim";
import type { Spec } from "react-native-video-trim";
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

type ScreenState = "preview" | "recording" | "review";

export function VideoUploadScreen() {
  const navigation = useNavigation();
  const cameraRef = useRef<CameraView>(null);

  const [cameraPermission, requestCameraPermission] = useCameraPermissions();
  const [micPermission, requestMicPermission] = useMicrophonePermissions();

  const [screenState, setScreenState] = useState<ScreenState>("preview");
  const [recordedUri, setRecordedUri] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [isTrimming, setIsTrimming] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [cameraFacing, setCameraFacing] = useState<"front" | "back">("back");
  const [seconds, setSeconds] = useState(0);
  const secondsRef = useRef(0);

  const player = useVideoPlayer(null, (p) => {
    p.loop = true;
  });

  const isRecording = screenState === "recording";
  const isReview = screenState === "review";

  useEffect(() => {
    secondsRef.current = seconds;
  }, [seconds]);

  useEffect(() => {
    let interval: NodeJS.Timeout | null = null;

    if (isRecording) {
      interval = setInterval(() => {
        setSeconds((s) => s + 1);
      }, 1000);
    } else {
      setSeconds(0);
    }

    return () => {
      if (interval) clearInterval(interval);
    };
  }, [isRecording]);


  function formatTime(totalSeconds: number) {
    const m = Math.floor(totalSeconds / 60).toString().padStart(2, "0");
    const s = (totalSeconds % 60).toString().padStart(2, "0");
    return `${m}:${s}`;
  }


  function timer() {
    return (
      <View style={styles.timerContainer}>
        <View style={styles.redDot} />
        <Text style={styles.timerText}>
          {isRecording
            ? formatTime(seconds)
            : "00:00"}
        </Text>
      </View>
    );
  }

  useEffect(() => {
    const listeners: Array<{ remove: () => void }> = [];

    listeners.push(
      (NativeVideoTrim as unknown as Spec).onFinishTrimming(({ outputPath }) => {
        const uri = outputPath.startsWith("file://")
          ? outputPath
          : `file://${outputPath}`;
        setIsTrimming(false);
        setRecordedUri(uri);
        player.replace(uri);
        player.loop = true;
        player.play();
        setScreenState("review");
      })
    );

    listeners.push(
      (NativeVideoTrim as unknown as Spec).onCancelTrimming(() => {
        setIsTrimming(false);
        player.play();
      })
    );

    listeners.push(
      (NativeVideoTrim as unknown as Spec).onCancel(() => {
        setIsTrimming(false);
        player.play();
      })
    );

    listeners.push(
      (NativeVideoTrim as unknown as Spec).onError(() => {
        setIsTrimming(false);
        setErrorMessage("Trimming failed. Please try again.");
        player.play();
      })
    );

    return () => listeners.forEach((l) => l.remove());
  }, [player]);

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


  const trimVideo = async () => {
    if (!recordedUri) return;

    const valid = await isValidFile(recordedUri);
    if (!valid) {
      setErrorMessage("Cannot trim this video file.");
      return;
    }

    player.pause();
    setIsTrimming(true);
    setErrorMessage(null);

    showEditor(recordedUri, {
      maxDuration: 10 * 1000,
      minDuration: 1 * 1000,
      enableCancelDialog: false,
      saveToPhoto: false,
      openShareSheetOnFinish: false,
      closeWhenFinish: true,
      headerText: "Trim Video",
      cancelButtonText: "Cancel",
      saveButtonText: "Done",
    });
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
      // Read the recorded video into a blob
      const response = await fetch(recordedUri);
      if (!response.ok) throw new Error("read video");
      const blob = await response.blob();

      const filename = `videos/${user.uid}/${Date.now()}.mp4`;

      // Upload blob to Firebase Storage
      setStatusMessage("Uploading to storage…");
      const storageRef = ref(storage, filename);
      const uploadTask = await uploadBytesResumable(storageRef, blob);
      const downloadURL = await getDownloadURL(uploadTask.ref);

      // Send to backend API in parallel
      setStatusMessage("Sending to analysis server…");
      const formdata = new FormData();
      formdata.append("file", {
        uri: recordedUri,
        name: filename,
        type: "video/mp4",
      } as any);
      formdata.append("uid", user.uid);

      const res = await fetch(API_ENDPOINTS.BASELINES_CREATE, {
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

      // Save metadata to Firestore
      setStatusMessage("Saving upload info…");
      await addDoc(collection(db, "uploads"), {
        userId: user.uid,
        videoUrl: downloadURL,
        storagePath: filename,
        createdAt: serverTimestamp(),
        type: "form_check",
      });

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

  const toggleCameraFacing = () => {
    if (!isRecording) {
      setCameraFacing((current) => (current === "back" ? "front" : "back"));
    }
  };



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
        <CameraView ref={cameraRef} style={styles.camera} mode="video" facing={cameraFacing} />
      )}
      {timer()}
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
          disabled={loading || isTrimming}
          style={loading || isTrimming ? styles.disabled : styles.sideButton}
        >
          <FontAwesome6 name={isReview ? "trash" : "xmark"} size={26} color="white" />
          <Text style={styles.label}>{isReview ? "Discard" : "Close"}</Text>
        </TouchableOpacity>

        {isReview ? (
          <TouchableOpacity
            onPress={uploadVideo}
            disabled={loading || isTrimming}
            style={loading || isTrimming ? styles.disabled : styles.sideButton}
          >
            {loading ? (
              <ActivityIndicator color="white" />
            ) : (
              <FontAwesome6 iconStyle="solid" name="paper-plane" size={24} color="white" />
            )}
            <Text style={styles.label}>Send</Text>
          </TouchableOpacity>
        ) : (
          <TouchableOpacity
            onPress={isRecording ? stopRecording : startRecording}
            style={styles.recordButton}
            disabled={loading || isTrimming}
          >
            <View
              style={[
                styles.recordInner,
                isRecording && styles.recordInnerActive,
              ]}
            />
          </TouchableOpacity>
        )}

        {isReview ? (
          <TouchableOpacity
            onPress={trimVideo}
            disabled={loading || isTrimming}
            style={loading || isTrimming ? styles.disabled : styles.sideButton}
          >
            {isTrimming ? (
              <ActivityIndicator size="small" color="white" />
            ) : (
              <FontAwesome6 name="scissors" size={24} color="white" />
            )}
            <Text style={styles.label}>Trim</Text>
          </TouchableOpacity>
        ) : (
          <View style={styles.sideButtonContainer}>
            <TouchableOpacity
              onPress={toggleCameraFacing}
              disabled={isRecording || loading}
              style={isRecording || loading ? styles.disabled : styles.sideButton}
            >
              <FontAwesome6 name="camera-rotate" size={24} color="white" />
              <Text style={styles.label}>Flip</Text>
            </TouchableOpacity>
            <TouchableOpacity
              onPress={pickFromLibrary}
              disabled={isRecording}
              style={isRecording ? styles.disabled : styles.sideButton}
            >
              <FontAwesome6 name="photo-film" size={24} color="white" />
              <Text style={styles.label}>Library</Text>
            </TouchableOpacity>
          </View>
        )}
      </View>
    </SafeAreaView>
  );
}