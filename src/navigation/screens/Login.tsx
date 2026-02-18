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
        <Text style={styles.emPassText}>Email</Text>

        <View style={styles.form}>
            
            <TextInput placeholder="Email" style={styles.emPassInput}></TextInput>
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
  signUpContainer: {
    flexDirection: 'row',
    alignSelf: 'center',
    marginTop: 24,
  },
  signUpText: {
    color: '#00a4d3',
    fontSize: 16,
  }
  
});