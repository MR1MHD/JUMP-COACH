import { initializeApp } from "firebase/app";
import { getAuth, getReactNativePersistence, initializeAuth} from "firebase/auth";
import { getFirestore } from "firebase/firestore";
import { getStorage } from "firebase/storage";
import AsyncStorage from '@react-native-async-storage/async-storage';

// TODO: Add SDKs for Firebase products that you want to use
// https://firebase.google.com/docs/web/setup#available-libraries

const firebaseConfig = {
  apiKey: "AIzaSyA6mTnUK165_q_lNCV3EyxYj4X5dn6ui2E",
  authDomain: "jumpcoachapp.firebaseapp.com",
  projectId: "jumpcoachapp",
  storageBucket: "jumpcoachapp.firebasestorage.app",
  messagingSenderId: "184399787266",
  appId: "1:184399787266:web:b8c29ea1f3d7dc71f2fe1b",
};

// Initialize Firebase
export const app = initializeApp(firebaseConfig);

// Initialize Firebase Authentication and get a reference to the service
export const auth = initializeAuth(app, {
  persistence: getReactNativePersistence(AsyncStorage),
});
export const db = getFirestore(app, "jumpcoachdb");
export const storage = getStorage(app);
