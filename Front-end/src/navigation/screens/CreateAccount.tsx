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
import {
  StyleSheet,
  View,
  Image,
  TextInput,
  Alert,
  TouchableOpacity,
  KeyboardAvoidingView,
  ScrollView,
  ActivityIndicator,
} from "react-native";
import { useNavigation } from "@react-navigation/native";
import { Text } from "@react-navigation/elements";
import { Checkbox } from "expo-checkbox";
import { auth } from "../../../firebaseConfig";
import { createUserWithEmailAndPassword } from "@firebase/auth";

export function CreateAccount() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isChecked, setChecked] = useState(false);
  const [loading, setLoading] = useState(false);
  const navigate = useNavigation();

    /**
   * handleSignUp function
   * Source: https://github.com/thebase666/Setup-Firebase-Auth-In-React-Native-Expo-2026-/blob/main/app/login.tsx
   * Integrated and modified by: Florent
   * Date: February 2026
   */
  const handleSignUp = async () => {
    if (!email || !password)
      return Alert.alert("Error", "Please fill in all the fields.");

    setLoading(true);
    try {
      await createUserWithEmailAndPassword(auth, email, password);
    } catch (error: any) {
      Alert.alert("Account Creation Failed", error.message);
    } finally {
      setLoading(true);
      setTimeout(() => setLoading(false), 2000);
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
          <Text style={styles.signUpHeader}>Sign Up</Text>
          <Text style={styles.hiText}>
            Start improving your shooting skills!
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

          <View style={styles.inputGroup}>
            <Text style={styles.label}>Password</Text>
            <TextInput
              placeholder="Create a password"
              style={styles.input}
              value={password}
              onChangeText={setPassword}
              secureTextEntry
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

          <TouchableOpacity
            style={[
              styles.signUpButton,
              (!isChecked || loading) && styles.disabledButton,
            ]}
            onPress={handleSignUp}
            disabled={!isChecked || loading}
          >
            {loading ? (
              <ActivityIndicator color="white" />
            ) : (
              <Text style={styles.signUpButtonText}>Create Account</Text>
            )}
          </TouchableOpacity>

          <View style={styles.linksRow}>
            <View style={styles.footerContainer}>
              <Text style={styles.alreadyText}>Already have an account? </Text>
              <TouchableOpacity
                onPress={() => {
                  navigate.navigate("LoginScreen");
                }}
              >
                <Text style={styles.signInLinkText}>Sign In!</Text>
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
    marginBottom: 32,
  },
  logo: {
    width: 60,
    height: 60,
    borderRadius: 50,
    shadowOpacity: 0.3,
    shadowRadius: 5,
    shadowColor: "#00a4d3",
    elevation: 5,
  },
  logoText: {
    fontSize: 16,
    fontWeight: "700",
    color: "#555",
    marginTop: 8,
  },
  welcomeSection: {
    marginBottom: 30,
  },
  signUpHeader: {
    fontSize: 30,
    fontWeight: "800",
    color: "#1A1A1A",
    marginBottom: 8,
  },
  hiText: {
    fontSize: 14,
    color: "#707070",
  },
  form: {
    width: "100%",
  },
  inputGroup: {
    marginBottom: 20,
  },
  label: {
    fontSize: 12,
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
  checkboxContainer: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 20,
    marginTop: 5,
  },
  checkbox: {
    width: 18,
    height: 18,
    marginRight: 10,
    borderRadius: 4,
  },
  termsWrapper: {
    flexDirection: "row",
    flexWrap: "wrap",
    flex: 1,
  },
  normalText: {
    color: "#707070",
    fontSize: 14,
  },
  linkText: {
    color: "#00a4d3",
    fontSize: 14,
    fontWeight: "600",
  },
  signUpButton: {
    backgroundColor: "#00a4d3",
    paddingVertical: 16,
    alignItems: "center",
    borderRadius: 12,
    shadowColor: "#00a4d3",
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 5,
    elevation: 5,
  },
  disabledButton: {
    backgroundColor: "#A0D8E8",
    elevation: 0,
    shadowOpacity: 0,
  },
  signUpButtonText: {
    color: "white",
    fontSize: 18,
    fontWeight: "700",
  },
  linksRow: {
    marginTop: 25,
    alignItems: "center",
  },
  footerContainer: {
    flexDirection: "row",
  },
  alreadyText: {
    color: "#707070",
    fontSize: 15,
  },
  signInLinkText: {
    color: "#00a4d3",
    fontSize: 15,
    fontWeight: "700",
  },
});
>>>>>>> JumpCoachApp/master:src/navigation/screens/CreateAccount.tsx
