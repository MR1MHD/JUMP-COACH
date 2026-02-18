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