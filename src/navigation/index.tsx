import React from "react";
import { HeaderButton, Text } from "@react-navigation/elements";
import {
  createStaticNavigation,
  StaticParamList,
} from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";

import { LoginScreen } from "../features/auth/screens/Login";
import { CreateAccount } from "../features/auth/screens/CreateAccount";
import { Dashboard } from "../features/training/screens/Dashboard";
import { ResetPassword } from "../features/auth/screens/ResetPassword";
import { LiveStreaming } from "../features/training/screens/Streaming";
import { Profile } from "./screens/Profile";
import { Settings } from "./screens/Settings";
import { NotFound } from "./screens/NotFound";
import { VideoUploadScreen } from "../features/training/screens/VideoUploadScreen";

const authScreens = {
  LoginScreen: {
    screen: LoginScreen,
    options: {
      title: "Login",
      headerShown: false,
    },
  },
  CreateAccount: {
    screen: CreateAccount,
    options: {
      title: "Create Account",
      headerShown: false,
      animation: "slide_from_bottom" as const,
    },
  },
  ResetPassword: {
    screen: ResetPassword,
    options: {
      title: "Reset Password",
      headerShown: false,
    },
  },
};

const appScreens = {
  Dashboard: {
    screen: Dashboard,
    options: {
      title: "Dashboard",
      headerShown: false,
    },
  },
  BestFormVideoUpload: {
    screen: LiveStreaming,
    options: {
      title: "Analysis",
      headerShown: false,
    },
  },
  VideoUploadScreen: {
    screen: VideoUploadScreen,
    options: {
      title: "Video Upload",
      headerShown: false,
    },
  },
  Profile: {
    screen: Profile,
    options: { title: "My Profile" }
  },
  Settings: {
    screen: Settings,
    options: ({ navigation }: any) => ({
      presentation: "modal" as const,
      headerRight: () => (
        <HeaderButton onPress={navigation.goBack}>
          <Text>Close</Text>
        </HeaderButton>
      ),
    }),
  },
};

export function Navigation({ isLoggedIn, onReady, linking }: { 
  isLoggedIn: boolean; 
  onReady?: () => void; 
  linking?: any 
}) {
  
  const RootStack = createNativeStackNavigator({
    screens: {
      ...(isLoggedIn ? appScreens : authScreens),
      // NotFound is always available just in case
      NotFound: {
        screen: NotFound,
        options: { title: "404", headerShown: false },
        linking: { path: "*" },
      },
    },
  });

  const StaticNavigation = createStaticNavigation(RootStack);

  return <StaticNavigation onReady={onReady} linking={linking} />;
}

type RootStackParamList = StaticParamList<any>;

declare global {
  namespace ReactNavigation {
    interface RootParamList extends RootStackParamList {}
  }
}