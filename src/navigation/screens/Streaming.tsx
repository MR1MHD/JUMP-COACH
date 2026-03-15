import { useState, useRef, useEffect, } from "react";
import {
  Pressable,
  StyleSheet,
  Text,
  TouchableOpacity,
  View,
  Animated,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { SafeAreaView } from "react-native-safe-area-context";
import FontAwesome6 from "@expo/vector-icons/FontAwesome6";
import {
  RTCPeerConnection,
  RTCSessionDescription,
  RTCView,
  mediaDevices,
  registerGlobals,
  MediaStreamTrack,
} from "react-native-webrtc";
import Tts from 'react-native-tts'; 
import { StreamingSummary } from "./StreamingSummary";

registerGlobals();

const API_BASE = "http://192.168.2.121:7999";


export function LiveStreaming() {
  const [facing, setFacing] = useState<"user" | "environment">("environment");
  const navigation = useNavigation();
  
  // pleas note that the summary screen is currently triggered immediately 
  // after starting the stream for testing purposes.
  // just switch from false to true .
  const [streaming, setStreaming] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [localStream, setLocalStream] = useState<any>(null);

  const feedbackChannelRef = useRef<any>(null);
  const pcRef = useRef<RTCPeerConnection | null>(null);
  const localStreamRef = useRef<any>(null);
  const [showSummary, setShowSummary] = useState(false);
  const [latestFeedback, setLatestFeedback] = useState("");

  const initializeCamera = async () => {
  try {
    console.log("Initializing camera preview...");
    const stream = await mediaDevices.getUserMedia({
      audio: false,
      video: {
        frameRate: 30,
        facingMode: facing,
        width: 720,
        height: 1280,
      },
    });
    localStreamRef.current = stream;
    setLocalStream(stream);
    console.log("Camera preview ready.");
  } catch (error) {
    console.error("Camera init failed:", error);
  }
  };


  useEffect(() => {

    // Initialize TTS for Android
    Tts.setDefaultLanguage('en-US');
    Tts.setDefaultRate(0.5);  // change voice speed here
    Tts.setDefaultPitch(1.0);

    // Check TTS engine status
    Tts.getInitStatus().then(() => {
      console.log('TTS engine ready');
    }).catch((err) => {
      if (err.code === 'no_engine') {
        console.log('No TTS engine');
        Tts.requestInstallEngine();
      }
    });

    // TTS event listeners
    Tts.addEventListener('tts-finish', (event) => {
      console.log('TTS finished:', event);
    });
    Tts.addEventListener('tts-error', (event) => {
      console.log('TTS error:', event);
    });

    initializeCamera();

    return () => {
      Tts.removeAllListeners('tts-finish');
      Tts.removeAllListeners('tts-error');
      Tts.stop();
    };
  }, []);

  // Parse function
  const extractFeedbackText = (message: any): string => {
  console.log('Input:', JSON.stringify(message));
  
  try {
    
    let input = typeof message === 'string' ? message : JSON.stringify(message);
    
    // for now extract everything inside [] brackets
    let bracketMatch = input.match(/\[(.*?)\]/s);
    if (bracketMatch) {
      let bracketText = bracketMatch[1];
      console.log('BRACKETS FOUND:', bracketText);
      
      // from brackets, extract quoted text ""
      let quoteMatch = bracketText.match(/"([^"]*)"/g);
      if (quoteMatch) {
        let finalText = quoteMatch.map(q => q.replace(/"/g, '')).join(' ');
        console.log('FINAL QUOTES:', finalText);
        return finalText;
      }
      
      // If no quotes in brackets, return brackets content
      return bracketText;
    }
    
    return input.trim();
    
  } catch (error) {
    console.error('Extract error:', error);
    return 'Feedback unavailable';
  }
};

  // speak feedback
  const speakFeedback = (data: any) => {
    try {
      const fullMessage = data.content || data.message || data.text || JSON.stringify(data);
      const textToSpeak = extractFeedbackText(fullMessage);
      
      if (Date.now() - (window as any).lastFeedbackTime < 2000) {
      return; 
    }
    (window as any).lastFeedbackTime = Date.now();
    
    console.log('Speaking:', textToSpeak);
    setLatestFeedback(textToSpeak);

      Tts.stop();
      Tts.speak(textToSpeak);
    } catch (error) {
      console.error('Speech error:', error);
    }
  };
  
  useEffect(() => {
    let interval: NodeJS.Timeout | null = null;

    if (streaming) {
    // Clear any existing interval first
    if (interval) clearInterval(interval);
    interval = setInterval(() => {
      setSeconds((s) => s + 1);
    }, 1000);
  } else {
    setSeconds(0);
  }

  return () => {
    if (interval) clearInterval(interval);
  };
  }, [streaming]);

  const pulse = useRef(new Animated.Value(1)).current;
  useEffect(() => {
    let animation: Animated.CompositeAnimation | null = null;

    if (streaming) {

      pulse.stopAnimation();

      Animated.loop(
        Animated.sequence([
          Animated.timing(pulse, {
            toValue: 1.15,
            duration: 600,
            useNativeDriver: true,
          }),
          Animated.timing(pulse, {
            toValue: 1,
            duration: 600,
            useNativeDriver: true,
          }),
        ]),
      ).start();
    } else {
      pulse.stopAnimation();
      pulse.setValue(1);
    }

  }, [streaming]);

  const waitForIceGatheringComplete = async (
    pc: RTCPeerConnection,
    timeoutMs: number = 10000,
  ): Promise<void> => {
    const startedAt = Date.now();

    while (pc.iceGatheringState !== "complete") {
      if (Date.now() - startedAt > timeoutMs) {
        throw new Error("Timed out waiting for ICE gathering to complete.");
      }

      await new Promise((resolve) => setTimeout(resolve, 100));
    }
  };

  const stopStreaming = async () => {
  try {
    
    setStreaming(false);  
    setLatestFeedback("");
    setShowSummary(true); 
    Tts.stop();
    
    
    if (localStreamRef.current) {
      localStreamRef.current.getTracks().forEach((track: MediaStreamTrack) => {
        track.stop();
      });
      localStreamRef.current = null;
      setLocalStream(null);
    }
    
    if (pcRef.current) {
      pcRef.current.getSenders().forEach((sender) => {
        try { sender.track?.stop(); } catch {}
      });
      pcRef.current.close();
      pcRef.current = null;
    }

    
    setTimeout(async () => {
      try {
        console.log("Restarting camera...");
        await initializeCamera();
      } catch (e) {
        console.log("Camera restart failed");
        setTimeout(initializeCamera, 1000);
      }
    }, 100);

  } catch (error) {
    console.warn("Stop failed:", error);
  }
};

  const startStreaming = async () => {
    try {
      
      if (!localStreamRef.current) {
         throw new Error("No camera stream available. Check permissions.");
      }
      
      const pc = new RTCPeerConnection({
        iceServers: [],
      });

      pcRef.current = pc;

      (pc as any).oniceconnectionstatechange = () => {
        console.log("ICE connection state:", pc.iceConnectionState);
      };

      (pc as any).onconnectionstatechange = () => {
        console.log("Peer connection state:", pc.connectionState);
      };

      (pc as any).onsignalingstatechange = () => {
        console.log("Signaling state:", pc.signalingState);
      };

      (pc as any).onicegatheringstatechange = () => {
        console.log("ICE gathering state changed:", pc.iceGatheringState);
      };

      localStreamRef.current.getTracks().forEach((track: MediaStreamTrack) => {
        console.log("Adding local track:", track.kind);
        pc.addTrack(track, localStreamRef.current);
      });

      // Create feedback data channel
      const feedbackChannel = pc.createDataChannel("feedback");
      feedbackChannelRef.current = feedbackChannel;

      (feedbackChannel as any).onopen = () => {
        console.log("Feedback data channel opened");
      };
      (feedbackChannel as any).onclose = () => {
        console.log("Feedback data channel closed");
      };
      (feedbackChannel as any).onerror = (error: any) => {
        console.error("Feedback data channel error:", error);
      };
      (feedbackChannel as any).onmessage = (event: any) => {
        const data = JSON.parse(event.data);
        console.log("Received message from backend:", data);
      };


      (feedbackChannel as any).onmessage = (event: any) => {
        try {
          const data = typeof event.data === 'string' ? JSON.parse(event.data) : event.data;
          console.log("Received feedback from backend:", data);
          
          // tts playback
          speakFeedback(data);
          
        } catch (error) {
          console.error("Error parsing feedback:", error, event.data);
        }
      };


      console.log("Creating WebRTC offer...");
      const offer = await pc.createOffer();
      await pc.setLocalDescription(offer);

      console.log("Waiting for ICE gathering to complete...");
      await waitForIceGatheringComplete(pc);

      if (!pc.localDescription) {
        throw new Error("Local description is null after setLocalDescription.");
      }

      const payload = {
        sdp: pc.localDescription.sdp,
        type: pc.localDescription.type,
      };

      console.log("Sending offer to backend:", `${API_BASE}/api/v1/offer`);
      console.log("Offer type:", payload.type);
      console.log("Offer SDP length:", payload.sdp?.length ?? 0);

      const res = await fetch(`${API_BASE}/api/v1/offer`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      console.log("Offer response status:", res.status);

      if (!res.ok) {
        const errorText = await res.text();
        console.warn("Offer request failed:", errorText);
        throw new Error(`Offer request failed with status ${res.status}`);
      }

      const answer = await res.json();

      console.log("Received answer from backend.");
      console.log("Answer type:", answer.type);
      console.log("Answer SDP length:", answer.sdp?.length ?? 0);

      await pc.setRemoteDescription(
        new RTCSessionDescription({
          sdp: answer.sdp,
          type: answer.type,
        }),
      );

      console.log("Remote description applied successfully.");
      setStreaming(true);
      console.log("WebRTC streaming started successfully.");
    } catch (error) {
      console.warn("Failed to start WebRTC streaming:", error);
      stopStreaming();
    }
  };

  const toggleStreaming = async () => {
    if (streaming) {
      stopStreaming();
    } else {
      await startStreaming();
    }
  };

  function toggleCameraFacing() {
    if (streaming) return;
    setFacing((current) =>
      current === "environment" ? "user" : "environment",
    );
  }

  function formatTime(totalSeconds: number) {
    const m = Math.floor(totalSeconds / 60)
      .toString()
      .padStart(2, "0");
    const s = (totalSeconds % 60).toString().padStart(2, "0");
    return `${m}:${s}`;
  }

  function timer() {
    return (
      <View style={styles.timerContainer}>
        <View style={styles.redDot} />
        <Text style={styles.timerText}>{formatTime(seconds)}</Text>
      </View>
    );
  }

  useEffect(() => {
    return () => {
      stopStreaming();
    };
  }, []);

  return (
    <SafeAreaView style={styles.container}>
      {localStream ? (
        <RTCView
          streamURL={localStream.toURL()}
          style={styles.camera}
          objectFit="cover"
          mirror={facing === "user"}
        />
      ) : (
        <View style={styles.camera} />
      )}

      {timer()}

      <View style={styles.controls}>
        <Pressable 
          android_disableSound={true}
          onPress={() => navigation.goBack()}
          disabled={streaming}
          style={streaming ? styles.PressableDisabled : null}
        >
          <FontAwesome6 name="xmark" size={32} color="white" />
        </Pressable>

        <Animated.View style={{ transform: [{ scale: pulse }] }}>
          <Pressable android_disableSound={true}> 
            <TouchableOpacity
              style={styles.recordButton}
              onPress={toggleStreaming}
            >
              <View
                style={[
                  styles.recordInnerCircle,
                  streaming && styles.recordInnerCircleActive,
                ]}
              />
            </TouchableOpacity>
          </Pressable>
        </Animated.View>

        <Pressable
          onPress={toggleCameraFacing}
          disabled={streaming}
          style={streaming ? styles.PressableDisabled : null}
        >
          <FontAwesome6 name="camera-rotate" size={32} color="white" />
        </Pressable>
      </View>

      <StreamingSummary
        visible={showSummary}
        data={{ duration: formatTime(seconds) }}
        onClose={() => setShowSummary(false)}
      />       
      
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "black",
  },

  camera: {
    flex: 1,
    backgroundColor: "black",
  },

  controls: {
    position: "absolute",
    bottom: 60,
    width: "100%",
    flexDirection: "row",
    justifyContent: "space-evenly",
    alignItems: "center",
  },

  recordButton: {
    width: 75,
    height: 75,
    borderRadius: 75,
    backgroundColor: "white",
    justifyContent: "center",
    alignItems: "center",
  },

  recordInnerCircle: {
    width: 55,
    height: 55,
    borderRadius: 55,
    backgroundColor: "red",
  },

  recordInnerCircleActive: {
    width: 35,
    height: 35,
    borderRadius: 8,
    backgroundColor: "red",
  },

  PressableDisabled: {
    opacity: 0.5,
  },

  timerContainer: {
    position: "absolute",
    top: 40,
    alignSelf: "center",
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "rgba(0,0,0,0.6)",
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
  },

  redDot: {
    width: 10,
    height: 10,
    borderRadius: 10,
    backgroundColor: "red",
    marginRight: 8,
  },

  timerText: {
    color: "white",
    fontSize: 18,
    fontWeight: "600",
  },
});
