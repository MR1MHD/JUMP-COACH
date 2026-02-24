import { createBottomTabNavigator } from "@react-navigation/bottom-tabs";
import { HeaderButton, Text } from "@react-navigation/elements";
import {
  createStaticNavigation,
  StaticParamList,
} from "@react-navigation/native";
import { createNativeStackNavigator } from "@react-navigation/native-stack";
import { Image } from "react-native";
import bell from "../assets/bell.png";
import newspaper from "../assets/newspaper.png";
import { Home } from "./screens/Home";
import { Profile } from "./screens/Profile";
import { Settings } from "./screens/Settings";
import { Updates } from "./screens/Updates";
import { NotFound } from "./screens/NotFound";
import { LoginScreen } from "./screens/Login";
import { CreateAccount } from "./screens/CreateAccount";
import { Dashboard } from "./screens/Dashboard";
import { ResetPassword } from "./screens/ResetPassword";
import { BestFormVideoUpload } from "./screens/BestFormVideoUpload";

const RootStack = createNativeStackNavigator({
  screens: {
    HomeTabs: {
      screen: CreateAccount,
      options: {
        title: "Home",
        headerShown: false,
        orientation: "portrait",
      },
    },
    Dashboard: {
      screen: Dashboard,
      options: {
        title: "Dashboard",
        headerShown: false,
        orientation: "portrait",
      },
    },
    LoginScreen: {
      screen: LoginScreen,
      options: {
        title: "Login",
        headerShown: false,
        orientation: "portrait",
      },
    },
    ResetPassword: {
      screen: ResetPassword,
      options: {
        title: "Reset Password",
        headerShown: false,
        orientation: "portrait",
      },
    },
    BestFormVideoUpload: {
      screen: BestFormVideoUpload,
      options: {
        title: "Best Form Video Upload",
        headerShown: false,
        orientation: "portrait",
      },
    },
    Profile: {
      screen: Profile,
      linking: {
        path: ":user(@[a-zA-Z0-9-_]+)",
        parse: {
          user: (value) => value.replace(/^@/, ""),
        },
        stringify: {
          user: (value) => `@${value}`,
        },
      },
    },
    Settings: {
      screen: Settings,
      options: ({ navigation }) => ({
        presentation: "modal",
        orientation: "portrait",
        headerRight: () => (
          <HeaderButton onPress={navigation.goBack}>
            <Text>Close</Text>
          </HeaderButton>
        ),
      }),
    },
    NotFound: {
      screen: NotFound,
      options: {
        title: "404",
        headerShown: false,
        orientation: "portrait",
      },
      linking: {
        path: "*",
      },
    },
    CreateAccount: {
      screen: CreateAccount,
      options: {
        title: "Create Account",
        headerShown: false,
        animation: "slide_from_bottom",
        orientation: "portrait",
      },
    },
  },
});

export const Navigation = createStaticNavigation(RootStack);

type RootStackParamList = StaticParamList<typeof RootStack>;

declare global {
  namespace ReactNavigation {
    interface RootParamList extends RootStackParamList {}
  }
}
