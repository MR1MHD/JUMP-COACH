import { useNavigation } from "@react-navigation/native";
import { View, Text, TouchableOpacity } from "react-native";
import {useCameraPermissions, CameraView} from "expo-camera";
import { styles } from "../styles/RecordForm";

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

