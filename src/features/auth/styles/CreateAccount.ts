import { StyleSheet } from "react-native";

const COLORS = {
  primary: "#00a4d3",
  textDark: "#333",
  textLight: "#707070",
  border: "#E0E0E0",
  white: "#fff",
};

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.white,
  },
  scrollContent: {
    paddingHorizontal: 30,
    paddingTop: 60,
    paddingBottom: 60,
  },

  header: {
    alignItems: "center",
    marginBottom: 32,
  },
  logo: {
    width: 110,
    height: 110,
    borderRadius: 22,
    shadowOpacity: 0.3,
    shadowRadius: 5,
    shadowColor: COLORS.primary,
    elevation: 5,
  },
  logoText: {
    fontSize: 24,
    fontWeight: "700",
    color: COLORS.textDark,
    marginTop: 12,
  },

  welcomeSection: {
    marginBottom: 30,
  },
  signUpHeader: {
    fontSize: 32,
    fontWeight: "800",
    color: COLORS.textDark,
    marginBottom: 6,
  },
  hiText: {
    fontSize: 16,
    color: COLORS.textLight,
  },

  form: {
    width: "100%",
  },
  inputGroup: {
    marginBottom: 22,
  },
  label: {
    fontSize: 14,
    fontWeight: "700",
    color: COLORS.primary,
    marginBottom: 8,
    letterSpacing: 0.5,
  },
  input: {
    height: 48,
    borderBottomWidth: 1.5,
    borderBottomColor: COLORS.border,
    fontSize: 16,
    color: COLORS.textDark,
  },

  checkboxContainer: {
    flexDirection: "row",
    alignItems: "center",
    marginBottom: 22,
    marginTop: 5,
  },
  checkbox: {
    width: 20,
    height: 20,
    marginRight: 10,
    borderRadius: 4,
  },
  termsWrapper: {
    flexDirection: "row",
    flexWrap: "wrap",
    flex: 1,
  },
  normalText: {
    color: COLORS.textLight,
    fontSize: 14,
  },
  linkText: {
    color: COLORS.primary,
    fontSize: 14,
    fontWeight: "600",
  },

  signUpButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    alignItems: "center",
    borderRadius: 12,
    shadowColor: COLORS.primary,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 5,
  },
  disabledButton: {
    opacity: 0.6,
    elevation: 0,
  },
  signUpButtonText: {
    color: COLORS.white,
    fontSize: 18,
    fontWeight: "700",
  },

  linksRow: {
    marginTop: 30,
    alignItems: "center",
  },
  footerContainer: {
    flexDirection: "row",
  },
  alreadyText: {
    color: COLORS.textLight,
    fontSize: 15,
  },
  signInLinkText: {
    color: COLORS.primary,
    fontSize: 15,
    fontWeight: "700",
  },
});
