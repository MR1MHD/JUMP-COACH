import React, { useState } from 'react';
import { 
  StyleSheet, View, Image, TextInput, TouchableOpacity, 
  KeyboardAvoidingView, Platform, ScrollView, ActivityIndicator
} from 'react-native';
import { useNavigation } from "@react-navigation/native";
import { Text } from '@react-navigation/elements';
import { navigate } from 'expo-router/build/global-state/routing';

export function LoginScreen() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigation();

  const handleLogin = () => {
    setLoading(true);
    // Add your Firebase logic here!
    console.log("Attempting login for:", email);
    
    // Simulate a delay for UX
    setTimeout(() => setLoading(false), 2000);
  };

  return (
    <KeyboardAvoidingView 
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      style={styles.container}
    >
      <ScrollView showsVerticalScrollIndicator={false} contentContainerStyle={styles.scrollContent}>
        
        {/* Header Section */}
        <View style={styles.header}>
          <Image 
            source={require('../../../img/Jump.png')}
            style={styles.logo}
          />
          <Text style={styles.logoText}>JumpCoach</Text>
        </View>

        <View style={styles.welcomeSection}>
          <Text style={styles.signInText}>Sign In</Text>
          <Text style={styles.hiText}>Hi there! Nice to see you again</Text>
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
              placeholder="Password" 
              style={styles.input}
              value={password}
              onChangeText={setPassword}
              secureTextEntry // Hides password characters
            />
          </View>

          <TouchableOpacity 
            style={[styles.loginButton, loading && styles.disabledButton]} 
            onPress={handleLogin}
            disabled={loading}
          >
            {loading ? (
              <ActivityIndicator color="white" />
            ) : (
              <Text style={styles.loginButtonText}>Sign In</Text>
            )}
          </TouchableOpacity>
          
          <View style={styles.linksRow}>
            <TouchableOpacity onPress={() => console.log("Forgot Password")}>
              <Text style={styles.forgotText}>Forgot Password?</Text> 
            </TouchableOpacity>
            
            <View style={styles.signUpContainer}>
              <Text style={styles.noAccountText}>New here? </Text>
              <TouchableOpacity onPress={() => {navigate.navigate("CreateAccount")}}>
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
    backgroundColor: 'white',
  },
  scrollContent: {
    paddingHorizontal: 30, // Increased for better readability
    paddingTop: 60,
    paddingBottom: 40,
  },
  header: {
    alignItems: 'center',
    marginBottom: 40,
  },
  logo: {
    width: 100,
    height: 100,
    borderRadius: 20,
  },
  logoText: {
    fontSize: 22,
    fontWeight: '700',
    color: '#555',
    marginTop: 10,
  },
  welcomeSection: {
    marginBottom: 30,
  },
  signInText: {
    fontSize: 32,
    fontWeight: '800',
    color: '#1A1A1A',
    marginBottom: 8,
  },
  hiText: {
    fontSize: 16,
    color: '#707070',
  },
  form: {
    width: '100%',
  },
  inputGroup: {
    marginBottom: 20,
  },
  label: {
    fontSize: 14,
    fontWeight: '700',
    color: '#00a4d3',
    marginBottom: 8,
    textTransform: 'uppercase',
    letterSpacing: 1,
  },
  input: {
    height: 45,
    borderBottomWidth: 1.5,
    borderBottomColor: '#E0E0E0',
    fontSize: 16,
    color: '#333',
    paddingVertical: 5,
  },
  loginButton: {
    backgroundColor: '#00a4d3',
    paddingVertical: 16,
    alignItems: 'center',
    borderRadius: 12,
    marginTop: 20,
    shadowColor: '#00a4d3',
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.3,
    shadowRadius: 5,
    elevation: 5, // For Android shadow
  },
  disabledButton: {
    backgroundColor: '#A0D8E8',
  },
  loginButtonText: {
    color: 'white',
    fontSize: 18,
    fontWeight: '700',
  },
  linksRow: {
    marginTop: 25,
    alignItems: 'center',
  },
  forgotText: {
    color: '#707070',
    fontSize: 14,
    marginBottom: 15,
  },
  signUpContainer: {
    flexDirection: 'row',
  },
  noAccountText: {
    color: '#707070',
    fontSize: 15,
  },
  signUpLinkText: {
    color: '#00a4d3',
    fontSize: 15,
    fontWeight: '700',
  }
});