import React, { useState } from "react";
import {
  View,
  Image,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  Alert,
  ScrollView,
  ActivityIndicator,
  Platform,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { Text } from "@react-navigation/elements";
import { sendPasswordResetEmail } from "@firebase/auth";
import { auth } from "../../../config/firebaseConfig";
import { styles } from "../styles/ResetPassword";

export function ResetPassword() {
  const [email, setEmail] = useState("");
  const [loading, setLoading] = useState(false);
  const navigation = useNavigation();

  const validateEmail = () => {
    if (!email.trim()) {
      Alert.alert("Missing Email", "Please enter your email address.");
      return false;
    }
    if (!email.includes("@") || !email.includes(".")) {
      Alert.alert("Invalid Email", "Please enter a valid email address.");
      return false;
    }
    return true;
  };

  /**
   * handleReset function
   * Source: https://github.com/thebase666/Setup-Firebase-Auth-In-React-Native-Expo-2026-/blob/main/app/login.tsx
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const handleReset = async () => {
    if (loading) return;
    if (!validateEmail()) return;

    setLoading(true);

    try {
      await sendPasswordResetEmail(auth, email.trim());
      Alert.alert(
        "Email Sent",
        "A password reset link has been sent to your email, please check the SPAM box.",
      );
      navigation.goBack();
    } catch (error: any) {
      let message = "Something went wrong. Please try again.";

      if (error.code === "auth/user-not-found") {
        message = "No account found with this email.";
      } else if (error.code === "auth/invalid-email") {
        message = "This email address is invalid.";
      } else if (error.code === "auth/too-many-requests") {
        message =
          "Too many attempts. Please wait a moment before trying again.";
      }

      Alert.alert("Reset Failed", message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.container}
      behavior={Platform.OS === "android" ? "padding" : "height"}
    >
      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
      >
        {/* Header Section */}
        <View style={styles.header}>
          <Image
            source={require("../../../../img/Jump.png")}
            style={styles.logo}
          />
          <Text style={styles.logoText}>JumpCoach</Text>
        </View>

        <View style={styles.welcomeSection}>
          <Text style={styles.signInText}>Reset Password</Text>
          <Text style={styles.hiText}>
            Enter your email and we'll send you a reset link.
          </Text>
        </View>

        {/* Form Section */}
        <View style={styles.form}>
          <View style={styles.inputGroup}>
            <Text style={styles.label}>Email</Text>
            <TextInput
              placeholder="you@example.com"
              style={styles.input}
              value={email}
              onChangeText={setEmail}
              keyboardType="email-address"
              autoCapitalize="none"
              autoCorrect={false}
              placeholderTextColor="#B0B0B0"
            />
          </View>

          <TouchableOpacity
            style={[styles.loginButton, loading && styles.disabledButton]}
            onPress={handleReset}
            disabled={loading}
            activeOpacity={0.8}
          >
            {loading ? (
              <ActivityIndicator color="white" />
            ) : (
              <Text style={styles.loginButtonText}>Send Reset Link</Text>
            )}
          </TouchableOpacity>

          <View style={styles.linksRow}>
            <View style={styles.signUpContainer}>
              <Text style={styles.noAccountText}>Remember your password? </Text>
              <TouchableOpacity onPress={() => navigation.goBack()}>
                <Text style={styles.signUpLinkText}>Back to Sign In</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

