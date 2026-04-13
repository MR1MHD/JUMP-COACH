import React, { useState, useRef } from "react";
import {
  View,
  Image,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  ScrollView,
  ActivityIndicator,
  Alert,
  Platform,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { Text } from "@react-navigation/elements";
import { signInWithEmailAndPassword } from "firebase/auth";
import { auth } from "../../../config/firebaseConfig";
import { styles } from "../styles/Login";

export function LoginScreen() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const navigation = useNavigation();

  const scrollRef = useRef<ScrollView>(null);

  const scrollToInput = (reactNode: any) => {
    scrollRef.current?.scrollTo(reactNode);
  };

  const validateFields = () => {
    if (!email.trim() || !password.trim()) {
      Alert.alert("Missing Information", "Please fill in all fields.");
      return false;
    }
    if (!email.includes("@") || !email.includes(".")) {
      Alert.alert("Invalid Email", "Please enter a valid email address.");
      return false;
    }
    return true;
  };

  /**
   * handleLogin function
   * Source: https://github.com/thebase666/Setup-Firebase-Auth-In-React-Native-Expo-2026-/blob/main/app/login.tsx
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const handleLogin = async () => {
    if (loading) return;
    if (!validateFields()) return;

    setLoading(true);

    try {
      await signInWithEmailAndPassword(auth, email.trim(), password.trim());
      Alert.alert(
        "Welcome Back!",
        "You have successfully signed in."
      );
    } catch (error: any) {
      let message = "email or password is wrong,try again ";


      // if (error.code === "auth/user-not-found") {
      //   message = "No account found with this email.";
      // } else if (error.code === "auth/wrong-password") {
      //   message = "Incorrect password. Please try again.";
      // } else if (error.code === "auth/invalid-email") {
      //   message = "This email address is invalid.";
      // } else if (error.code === "auth/too-many-requests") {
      //   message =
      //     "Too many failed attempts. Please wait a moment before trying again.";
      // }

      Alert.alert("Login Failed", message);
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
        ref={scrollRef}
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
      >
        {/* Logo */}
        <View style={styles.header}>
          <Image
            source={require("../../../../img/Jump.png")}
            style={styles.logo}
          />
          <Text style={styles.logoText}>JumpCoach</Text>
        </View>

        {/* Welcome */}
        <View style={styles.welcomeSection}>
          <Text style={styles.signInText}>Sign In</Text>
          <Text style={styles.hiText}>
            Welcome back! Let’s get you logged in.
          </Text>
        </View>

        {/* Form */}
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
              onFocus={(e) => scrollToInput(e.target)}
            />
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Password</Text>
            <TextInput
              placeholder="••••••••"
              style={styles.input}
              value={password}
              onChangeText={setPassword}
              secureTextEntry
              placeholderTextColor="#B0B0B0"
              onFocus={(e) => scrollToInput(e.target)}
            />
          </View>

          {/* Login Button */}
          <TouchableOpacity
            style={[styles.loginButton, loading && styles.disabledButton]}
            onPress={handleLogin}
            disabled={loading}
            activeOpacity={0.8}
          >
            {loading ? (
              <ActivityIndicator color="white" />
            ) : (
              <Text style={styles.loginButtonText}>Sign In</Text>
            )}
          </TouchableOpacity>

          {/* Links */}
          <View style={styles.linksRow}>
            <TouchableOpacity
              onPress={() => navigation.navigate("ResetPassword")}
            >
              <Text style={styles.forgotText}>Forgot Password?</Text>
            </TouchableOpacity>

            <View style={styles.signUpContainer}>
              <Text style={styles.noAccountText}>New here? </Text>
              <TouchableOpacity
                onPress={() => navigation.navigate("CreateAccount")}
              >
                <Text style={styles.signUpLinkText}>Sign Up!</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

