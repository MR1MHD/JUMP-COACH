<<<<<<< HEAD:Front-end/src/navigation/screens/CreateAccount.tsx
<<<<<<< HEAD:Front-end/src/navigation/screens/CreateAccount.tsx
import { Button, Text } from '@react-navigation/elements';
import { StyleSheet, View, Image, TextInput, TouchableOpacity } from 'react-native';
import { Checkbox } from 'expo-checkbox'
import { useState } from 'react'




export function CreateAccount() {
    const [isChecked, setChecked] = useState(false);

  return (
    <View style={styles.container}>
        <Text style={styles.signUpText}>Sign Up</Text>
        
        

        <View style={styles.form}>
            <Text style={styles.emPassText}>Email</Text>
            <TextInput placeholder="example@email.com" placeholderTextColor="grey" style={styles.emPassInput}></TextInput>
            <Text style={styles.emPassText}>Password</Text>
            <TextInput placeholder="Password" placeholderTextColor="grey" style={styles.emPassInput}></TextInput>
            <Text style={styles.emPassText}>Confirm Password</Text>
            <TextInput placeholder="Password" placeholderTextColor="grey" style={styles.emPassInput}></TextInput>

            <View style={styles.checkboxContainer}>
                <Checkbox style={styles.checkbox} value={isChecked} onValueChange={setChecked} />
                    <View style={styles.text}>
                        <Text style={styles.normalText}>I agree to the </Text> 
                        <TouchableOpacity>
                            <Text style={styles.linkText}>Terms of Services</Text> 
                        </TouchableOpacity>
                        <Text style={styles.normalText}>and </Text>
                        <TouchableOpacity>
                            <Text style={styles.linkText}>Privacy Policy</Text> 
                        </TouchableOpacity> 
                        <Text style={styles.normalText}>.</Text>
                    </View>
            </View>


            <TouchableOpacity style={[styles.signUpButton, !isChecked && styles.signUpButtonDisabled]} disabled={!isChecked}>
                <Text style={styles.signUpButtonText}>Sign Up</Text> 
            </TouchableOpacity>
            

            <View style={styles.linksRow}>
                <Text style={styles.haveAccText}>Have an account?  </Text> 
                <TouchableOpacity>
                    <Text style={styles.signInText}>Sign In</Text> 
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
  signUpText: {
    fontSize: 30,
    fontWeight: 600,
    color: 'black',
    marginBottom: 40,
  },
  form: {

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
  signUpButton: {
    backgroundColor: '#00a4d3',
    paddingVertical: 14,
    alignItems: 'center',
    borderRadius: 8,
  },
  signUpButtonText: {
    color: 'white',
    fontSize: 15,
  },
  checkboxContainer: {
    flexDirection: 'row',
    paddingVertical: 8,
    marginBottom: 10,
  },
  text: {
    flex: 1,
    flexDirection: 'row',
    flexWrap: 'wrap',
    flexShrink: 1,
  },
  normalText: {
    color: 'grey',
    fontSize: 16,
    flexShrink: 1,
  },
  linkText: {
    color: '#00a4d3',
    fontSize: 16,
    flexShrink: 1,
  },
  linksRow: {
    flexDirection: 'row',
    justifyContent: 'center',
    marginTop: 24,
    paddingVertical: 8,
  },
  haveAccText: {
    color: 'grey',
    fontSize: 16,
  },
  signInText: {
    color: '#00a4d3',
    fontSize: 16,
  },
  checkbox: {
    marginRight: 10,
  },
  signUpButtonDisabled: {
    backgroundColor: 'grey',
    opacity: 0.6,
  }


  
});
=======
import React, { useState } from "react";
=======
import React, { useState, useRef } from "react";
>>>>>>> JumpCoachApp/master:src/navigation/screens/CreateAccount.tsx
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

<<<<<<<< HEAD:Front-end/src/navigation/screens/CreateAccount.tsx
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
    marginBottom: 32,
  },
  logo: {
    width: 110,
    height: 110,
    borderRadius: 22,
    shadowOpacity: 0.3,
    shadowRadius: 5,
    shadowColor: COLORS.primary,
    elevation: 5,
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
  signUpHeader: {
    fontSize: 32,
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

  checkboxContainer: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 22,
    marginTop: 5,
  },
  checkbox: {
    width: 20,
    height: 20,
    marginRight: 10,
    borderRadius: 4,
  },
  termsWrapper: {
    flexDirection: "row",
    flexWrap: "wrap",
    flex: 1,
  },
  normalText: {
    color: COLORS.textLight,
    fontSize: 14,
  },
  linkText: {
    color: COLORS.primary,
    fontSize: 14,
    fontWeight: "600",
  },

  signUpButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    alignItems: "center",
    borderRadius: 12,
    shadowColor: COLORS.primary,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 5,
  },
  disabledButton: {
    opacity: 0.6,
    elevation: 0,
  },
  signUpButtonText: {
    color: COLORS.white,
    fontSize: 18,
    fontWeight: "700",
  },

  linksRow: {
    marginTop: 30,
    alignItems: "center",
  },
  footerContainer: {
    flexDirection: "row",
  },
  alreadyText: {
    color: COLORS.textLight,
    fontSize: 15,
  },
  signInLinkText: {
    color: COLORS.primary,
    fontSize: 15,
    fontWeight: "700",
  },
});
>>>>>>> JumpCoachApp/master:src/navigation/screens/CreateAccount.tsx
========
>>>>>>>> JumpCoachApp/master:src/features/auth/screens/CreateAccount.tsx
