import React, { useState, useEffect } from "react";
import { onAuthStateChanged, User } from "firebase/auth";
import { auth } from "../firebaseConfig";
import { Navigation } from "./navigation";
import * as SplashScreen from "expo-splash-screen";
/**
 * Persistence Logic
 * * Logic generated with assistance from Gemini AI.
 * Integrated and modified by: Florent
 * Date: February 2026
 */
export function App() {
  const [initializing, setInitializing] = useState(true);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    // This listener provides the persistence logic
    const unsubscribe = onAuthStateChanged(auth, (user) => {
      setUser(user);
      if (initializing) setInitializing(false);
    });

    return unsubscribe;
  }, []);

  if (initializing) return null;

  return (
    <Navigation isLoggedIn={!!user} onReady={() => SplashScreen.hideAsync()} />
  );
}
