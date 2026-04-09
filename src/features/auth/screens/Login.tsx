<<<<<<< HEAD:Front-end/src/navigation/screens/Login.tsx
<<<<<<< HEAD:Front-end/src/navigation/screens/Login.tsx
import { Button, Text } from '@react-navigation/elements';
import { StyleSheet, View, Image, TextInput, TouchableOpacity } from 'react-native';




export function LoginScreen() {
  return (
    <View style={styles.container}>
        <Image 
            source={require('../../../img/Jump.png')}
            style={styles.logo}
        />
        <Text style={styles.logoText}>JumpCoach</Text>

        <Text style={styles.signInText}>Sign In</Text>
        <Text style={styles.hiText}>Hi there! Nice to see you again</Text>
        

        <View style={styles.form}>
            <Text style={styles.emPassText}>Email</Text>
            <TextInput placeholder="example@email.com" style={styles.emPassInput}></TextInput>
            <Text style={styles.emPassText}>Password</Text>
            <TextInput placeholder="Password" style={styles.emPassInput}></TextInput>
            <TouchableOpacity style={styles.loginButton}>
                <Text style={styles.loginText}>Sign In</Text> 
            </TouchableOpacity>
            
            <View style={styles.linksRow}>
                <TouchableOpacity>
                    <Text style={styles.forgotText}>Forgot Password?</Text> 
                </TouchableOpacity>
                <TouchableOpacity>
                    <Text style={styles.signUpText}>Sign Up</Text> 
                </TouchableOpacity>
            </View>
      
        </View>
    </View>
  );
}



const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 60,
    paddingTop: 150,
    backgroundColor: 'white',
  },
  logo: {
    width: 120,
    height: 120,
    borderRadius: 8,
    alignSelf: 'center',
  },
  logoText: {
    fontSize: 20,
    fontWeight: 600,
    color: 'grey',
    alignSelf: 'center',
    marginBottom: 40,
  },
  form: {

  },
  signInText: {
    fontSize: 30,
    fontWeight: 600,
    color: 'black',
    marginBottom: 10,
  },
  hiText: {
    fontSize: 15,
    fontWeight: 600,
    color: 'grey',
    marginBottom: 20,
  },
  emPassText: {
    fontSize: 15,
    fontWeight: 600,
    color: '#00a4d3',
  },
  emPassInput: {
    height: 35,
    borderWidth: 0,
    borderBottomWidth: 1,
    borderBottomColor: 'grey',
    marginBottom: 20,
  },
  loginButton: {
    backgroundColor: '#00a4d3',
    paddingVertical: 14,
    alignItems: 'center',
    borderRadius: 8,
  },
  loginText: {
    color: 'white',
    fontSize: 15,
  },
  linksRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginTop: 24,
    paddingVertical: 8,
  },
  forgotText: {
    color: 'grey',
    fontSize: 16,
  },
  signUpText: {
    color: '#00a4d3',
    fontSize: 16,
  }
  
});
=======
import React, { useState } from "react";
=======
import React, { useState, useRef } from "react";
>>>>>>> JumpCoachApp/master:src/navigation/screens/Login.tsx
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

<<<<<<<< HEAD:Front-end/src/navigation/screens/Login.tsx
const COLORS = {
  primary: "#00a4d3",
  textDark: "#333",
  textLight: "#707070",
  border: "#E0E0E0",
  white: "#fff",
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.white,
  },
  scrollContent: {
    paddingHorizontal: 30,
    paddingTop: 60,
    paddingBottom: 60,
  },

  header: {
    alignItems: "center",
    marginBottom: 40,
  },
  logo: {
    width: 110,
    height: 110,
    borderRadius: 22,
  },
  logoText: {
    fontSize: 24,
    fontWeight: "700",
    color: COLORS.textDark,
    marginTop: 12,
  },

  welcomeSection: {
    marginBottom: 30,
  },
  signInText: {
    fontSize: 34,
    fontWeight: "800",
    color: COLORS.textDark,
    marginBottom: 6,
  },
  hiText: {
    fontSize: 16,
    color: COLORS.textLight,
  },

  form: {
    width: "100%",
  },
  inputGroup: {
    marginBottom: 22,
  },
  label: {
    fontSize: 14,
    fontWeight: "700",
    color: COLORS.primary,
    marginBottom: 8,
    letterSpacing: 0.5,
  },
  input: {
    height: 48,
    borderBottomWidth: 1.5,
    borderBottomColor: COLORS.border,
    fontSize: 16,
    color: COLORS.textDark,
  },

  loginButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    alignItems: "center",
    borderRadius: 12,
    marginTop: 25,
    shadowColor: COLORS.primary,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 5,
  },
  disabledButton: {
    opacity: 0.6,
  },
  loginButtonText: {
    color: COLORS.white,
    fontSize: 18,
    fontWeight: "700",
  },

  linksRow: {
    marginTop: 30,
    alignItems: "center",
  },
  forgotText: {
    color: COLORS.textLight,
    fontSize: 14,
    marginBottom: 18,
    textDecorationLine: "underline",
  },
  signUpContainer: {
    flexDirection: "row",
  },
  noAccountText: {
    color: COLORS.textLight,
    fontSize: 15,
  },
  signUpLinkText: {
    color: COLORS.primary,
    fontSize: 15,
    fontWeight: "700",
  },
});
>>>>>>> JumpCoachApp/master:src/navigation/screens/Login.tsx
========
>>>>>>>> JumpCoachApp/master:src/features/auth/screens/Login.tsx
