import React, { useState, useRef } from "react";
import {
  View,
  Image,
  TextInput,
  Alert,
  TouchableOpacity,
  KeyboardAvoidingView,
  ScrollView,
  ActivityIndicator,
  Platform,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { Text } from "@react-navigation/elements";
import Checkbox from "expo-checkbox";
import { auth } from "../../../config/firebaseConfig";
import { createUserWithEmailAndPassword } from "@firebase/auth";
import { styles } from "../styles/CreateAccount";

export function CreateAccount() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isChecked, setChecked] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigation = useNavigation();

  const scrollRef = useRef<ScrollView>(null);

  const scrollToInput = (reactNode: any) => {
    scrollRef.current?.scrollTo(reactNode);
  };

  const validateFields = () => {
    if (!email.trim() || !password.trim() || !confirmPassword.trim()) {
      Alert.alert("Missing Information", "Please fill in all fields.");
      return false;
    }
    if (!email.includes("@") || !email.includes(".")) {
      Alert.alert("Invalid Email", "Please enter a valid email address.");
      return false;
    }
    if (password.length < 6) {
      Alert.alert("Weak Password", "Password must be at least 6 characters.");
      return false;
    }
    if (password !== confirmPassword) {
      Alert.alert("Password Mismatch", "Passwords do not match.");
      return false;
    }
    if (!isChecked) {
      Alert.alert("Terms Required", "You must accept the Terms & Privacy Policy.");
      return false;
    }
    return true;
  };

  const handleSignUp = async () => {
    if (loading) return;
    if (!validateFields()) return;

    setLoading(true);

    try {
      await createUserWithEmailAndPassword(auth, email.trim(), password.trim());
      Alert.alert("Account Created", "Your account has been successfully created.");
      navigation.navigate("LoginScreen");
    } catch (error: any) {
      let message = "Something went wrong. Please try again.";

      if (error.code === "auth/email-already-in-use") {
        message = "This email is already registered.";
      } else if (error.code === "auth/invalid-email") {
        message = "This email address is invalid.";
      } else if (error.code === "auth/weak-password") {
        message = "Your password is too weak.";
      }

      Alert.alert("Sign Up Failed", message);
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
        {/* Header Section */}
        <View style={styles.header}>
          <Image
            source={require("../../../../img/Jump.png")}
            style={styles.logo}
          />
          <Text style={styles.logoText}>JumpCoach</Text>
        </View>

        <View style={styles.welcomeSection}>
          <Text style={styles.signUpHeader}>Create Account</Text>
          <Text style={styles.hiText}>Start improving your shooting skills!</Text>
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
              onFocus={(e) => scrollToInput(e.target)}
            />
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Password</Text>
            <TextInput
              placeholder="Create a password"
              style={styles.input}
              value={password}
              onChangeText={setPassword}
              secureTextEntry
              placeholderTextColor="#B0B0B0"
              onFocus={(e) => scrollToInput(e.target)}
            />
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Confirm Password</Text>
            <TextInput
              placeholder="Repeat password"
              style={styles.input}
              value={confirmPassword}
              onChangeText={setConfirmPassword}
              secureTextEntry
              placeholderTextColor="#B0B0B0"
              onFocus={(e) => scrollToInput(e.target)}
            />
          </View>

          {/* Terms Checkbox */}
          <View style={styles.checkboxContainer}>
            <Checkbox
              style={styles.checkbox}
              value={isChecked}
              onValueChange={setChecked}
              color={isChecked ? "#00a4d3" : undefined}
            />
            <View style={styles.termsWrapper}>
              <Text style={styles.normalText}>I agree to the </Text>
              <TouchableOpacity>
                <Text style={styles.linkText}>Terms</Text>
              </TouchableOpacity>
              <Text style={styles.normalText}> & </Text>
              <TouchableOpacity>
                <Text style={styles.linkText}>Privacy Policy</Text>
              </TouchableOpacity>
            </View>
          </View>

          {/* Sign Up Button */}
          <TouchableOpacity
            style={[
              styles.signUpButton,
              (!isChecked || loading) && styles.disabledButton,
            ]}
            onPress={handleSignUp}
            disabled={!isChecked || loading}
            activeOpacity={0.8}
          >
            {loading ? (
              <ActivityIndicator color="white" />
            ) : (
              <Text style={styles.signUpButtonText}>Create Account</Text>
            )}
          </TouchableOpacity>

          {/* Footer */}
          <View style={styles.linksRow}>
            <View style={styles.footerContainer}>
              <Text style={styles.alreadyText}>Already have an account? </Text>
              <TouchableOpacity onPress={() => navigation.navigate("LoginScreen")}>
                <Text style={styles.signInLinkText}>Sign In!</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

