import React, { useState, useEffect } from "react";
import { onAuthStateChanged, User } from "firebase/auth";
import { auth } from "./config/firebaseConfig";
import { Navigation } from "./misc";
import * as SplashScreen from "expo-splash-screen";

/**
 * Persistence Logic
 * Logic generated with assistance from Gemini AI.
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
      if (initializing) {
        setInitializing(false);
      }
    });

    if (initializing) {
      SplashScreen.preventAutoHideAsync();
      SplashScreen.setOptions({ duration: 3000 });
    }

    const logoutTimer = setTimeout(() => {
      if (user) {
        auth.signOut();
      }
    }, 18000000); // 5 hours

    return () => {
      unsubscribe();
      clearTimeout(logoutTimer);
    };
  }, []);

  if (initializing) return null;

  return (
    <Navigation isLoggedIn={!!user} onReady={() => SplashScreen.hideAsync()} />
  );
}
