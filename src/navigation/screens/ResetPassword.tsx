import React, { useState } from "react";
import {
  StyleSheet,
  View,
  Image,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  Alert,
  ScrollView,
  ActivityIndicator,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { Text } from "@react-navigation/elements";
import { sendPasswordResetEmail } from "@firebase/auth";
import { auth } from "../../../firebaseConfig";

export function ResetPassword() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const navigation = useNavigation();

  /**
   * handleReset function
   * Source: https://github.com/thebase666/Setup-Firebase-Auth-In-React-Native-Expo-2026-/blob/main/app/login.tsx
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const handleReset = async () => {
    if (!email) return Alert.alert("Error", "Please provide your email.");

    setLoading(true);
    try {
      await sendPasswordResetEmail(auth, email);
    } catch (error: any) {
      Alert.alert("Alert", error.message);
    } finally {
      setLoading(true);
      setTimeout(() => setLoading(false), 2000);
      navigation.goBack();
    }
  };

  return (
    <KeyboardAvoidingView style={styles.container}>
      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
      >
        {/* Header Section */}
        <View style={styles.header}>
          <Image
            source={require("../../../img/Jump.png")}
            style={styles.logo}
          />
          <Text style={styles.logoText}>JumpCoach</Text>
        </View>

        <View style={styles.welcomeSection}>
          <Text style={styles.signInText}>Reset Password</Text>
          <Text style={styles.hiText}>
            Enter your email to receive a reset link
          </Text>
        </View>

        {/* Form Section */}
        <View style={styles.form}>
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Email</Text>
            <TextInput
              placeholder="example@email.com"
              style={styles.input}
              value={email}
              onChangeText={setEmail}
              keyboardType="email-address"
              autoCapitalize="none"
            />
          </View>

          <TouchableOpacity
            style={[styles.loginButton, loading && styles.disabledButton]}
            onPress={handleReset}
            disabled={loading}
          >
            {loading ? (
              <ActivityIndicator color="white" />
            ) : (
              <Text style={styles.loginButtonText}>Send Reset Link</Text>
            )}
          </TouchableOpacity>

          <View style={styles.linksRow}>
            <View style={styles.signUpContainer}>
              <Text style={styles.noAccountText}>
                Remembered your password?{" "}
              </Text>
              <TouchableOpacity
                onPress={() => {
                  navigation.goBack();
                }}
              >
                <Text style={styles.signUpLinkText}>Back to Sign In</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

// Styles are kept identical to your LoginScreen for consistency
const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "white",
  },
  scrollContent: {
    paddingHorizontal: 30,
    paddingTop: 60,
    paddingBottom: 40,
  },
  header: {
    alignItems: "center",
    marginBottom: 40,
  },
  logo: {
    width: 100,
    height: 100,
    borderRadius: 20,
  },
  logoText: {
    fontSize: 22,
    fontWeight: "700",
    color: "#555",
    marginTop: 10,
  },
  welcomeSection: {
    marginBottom: 30,
  },
  signInText: {
    fontSize: 32,
    fontWeight: "800",
    color: "#1A1A1A",
    marginBottom: 8,
  },
  hiText: {
    fontSize: 16,
    color: "#707070",
  },
  form: {
    width: "100%",
  },
  inputGroup: {
    marginBottom: 20,
  },
  label: {
    fontSize: 14,
    fontWeight: "700",
    color: "#00a4d3",
    marginBottom: 8,
    textTransform: "uppercase",
    letterSpacing: 1,
  },
  input: {
    height: 45,
    borderBottomWidth: 1.5,
    borderBottomColor: "#E0E0E0",
    fontSize: 16,
    color: "#333",
    paddingVertical: 5,
  },
  loginButton: {
    backgroundColor: "#00a4d3",
    paddingVertical: 16,
    alignItems: "center",
    borderRadius: 12,
    marginTop: 20,
    shadowColor: "#00a4d3",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 5,
    elevation: 5,
  },
  disabledButton: {
    backgroundColor: "#A0D8E8",
  },
  loginButtonText: {
    color: "white",
    fontSize: 18,
    fontWeight: "700",
  },
  linksRow: {
    marginTop: 25,
    alignItems: "center",
  },
  signUpContainer: {
    flexDirection: "row",
  },
  noAccountText: {
    color: "#707070",
    fontSize: 15,
  },
  signUpLinkText: {
    color: "#00a4d3",
    fontSize: 15,
    fontWeight: "700",
  },
});
