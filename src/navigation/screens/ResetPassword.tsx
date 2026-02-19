import { Button, Text } from '@react-navigation/elements';
import { StyleSheet, View, Image, TextInput, TouchableOpacity } from 'react-native';
import { Checkbox } from 'expo-checkbox'
import { useState } from 'react'




export function ResetPassword() {
    
    const [step, setStep] = useState(1);
  
    return (
    <View style={styles.container}>
        <Text style={styles.resetTitle}>Reset Password</Text>
        
        

        <View style={styles.form}>
            <Text style={styles.forgotText}>Forgot Password?</Text>
            <Text style={styles.emailText}>Enter your email to receive reset code</Text>
            <TextInput placeholder="example@email.com" placeholderTextColor="grey" style={styles.emailInput}></TextInput>
            
            <TextInput placeholder="Password" placeholderTextColor="grey" style={styles.emPassInput}></TextInput>
            <Text style={styles.emPassText}>Confirm Password</Text>
            <TextInput placeholder="Password" placeholderTextColor="grey" style={styles.emPassInput}></TextInput>

            


            
            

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
  resetTitle: {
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
  emailInput: {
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