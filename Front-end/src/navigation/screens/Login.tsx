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
import {
  StyleSheet,
  View,
  Image,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  ScrollView,
  ActivityIndicator,
  Alert,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { Text } from "@react-navigation/elements";
import { signInWithEmailAndPassword } from "firebase/auth";
import { auth } from "../../../firebaseConfig";

export function LoginScreen() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const navigation = useNavigation();

  /**
   * handleLogin function
   * Source: https://github.com/thebase666/Setup-Firebase-Auth-In-React-Native-Expo-2026-/blob/main/app/login.tsx
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const handleLogin = async () => {
    if (!email || !password)
      return Alert.alert("Error", "Please fill in all the fields.");

    setLoading(true);
    try {
      await signInWithEmailAndPassword(auth, email, password);
      Alert.alert("Welcome", `Hi ${password}!`);
    } catch (error: any) {
      Alert.alert("Login Failed", error.message);
    }
    //Hello123
    //Tele123
  };

  return (
    <KeyboardAvoidingView style={styles.container}>
      <ScrollView
        showsVerticalScrollIndicator={false}
        contentContainerStyle={styles.scrollContent}
      >
        <View style={styles.header}>
          <Image
            source={require("../../../img/Jump.png")}
            style={styles.logo}
          />
          <Text style={styles.logoText}>JumpCoach</Text>
        </View>

        <View style={styles.welcomeSection}>
          <Text style={styles.signInText}>Sign In</Text>
          <Text style={styles.hiText}>Hi there! Nice to see you again</Text>
        </View>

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
              autoCorrect={false}
            />
          </View>

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Password</Text>
            <TextInput
              placeholder="Password"
              style={styles.input}
              value={password}
              onChangeText={setPassword}
              secureTextEntry
            />
          </View>

          <TouchableOpacity style={[styles.loginButton]} onPress={handleLogin}>
            <Text style={styles.loginButtonText}>Sign In</Text>
          </TouchableOpacity>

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
  forgotText: {
    color: "#707070",
    fontSize: 14,
    marginBottom: 15,
    textDecorationLine: "underline",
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
>>>>>>> JumpCoachApp/master:src/navigation/screens/Login.tsx
