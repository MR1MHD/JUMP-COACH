import { useNavigation } from "@react-navigation/native";
import { View, Text, StyleSheet, TouchableOpacity } from "react-native";
import { registerGlobals } from "react-native-webrtc";
import {useCameraPermissions, Camera, CameraView} from "expo-camera";

const API_BASE = "http://10.144.113.194:7999";

const startRecording = async () => {}

export function RecordForm() {
  const navigate = useNavigation();
  const [hasPermission, requestPermission] = useCameraPermissions();
    if (!hasPermission) {
        return (
            <View style={styles.container}>
                <Text style={styles.title}>Camera Permission Required</Text>
                <TouchableOpacity style={styles.button} onPress={requestPermission}>
                    <Text style={styles.buttonText}>Grant Permission</Text>
                </TouchableOpacity>
            </View>
        );
    }
    return (
        <View style={styles.container}>
            <CameraView style={styles.cameraView} />
            <TouchableOpacity style={styles.button} onPress={() => startRecording()}>
                <Text style={styles.buttonText}>Start Streaming</Text>
            </TouchableOpacity>
        </View>
    );
}

const styles = StyleSheet.create({
    container: {
        flex: 1,
        justifyContent: "center",
        alignItems: "center",
        backgroundColor: "#f5f5f5",
    },
    title: {
        fontSize: 24,
        fontWeight: "bold",
        marginBottom: 20,
    },
    button: {
        backgroundColor: "#007bff",
        paddingVertical: 10,
        paddingHorizontal: 20,
        borderRadius: 5,
    },
    buttonText: {
        color: "#fff",
        fontSize: 16,
        fontWeight: "bold",
    },
    cameraView: {
        flex: 1,
    },

});