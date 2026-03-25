import { StyleSheet } from 'react-native';

export const COLORS = {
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
    marginBottom: 40,
  },
  logo: {
    width: 110,
    height: 110,
    borderRadius: 22,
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
  signInText: {
    fontSize: 34,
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

  loginButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    alignItems: "center",
    borderRadius: 12,
    marginTop: 25,
    shadowColor: COLORS.primary,
    shadowOffset: { width: 0, height: 4 },
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 5,
  },
  disabledButton: {
    opacity: 0.6,
  },
  loginButtonText: {
    color: COLORS.white,
    fontSize: 18,
    fontWeight: "700",
  },

  linksRow: {
    marginTop: 30,
    alignItems: "center",
  },
  forgotText: {
    color: COLORS.textLight,
    fontSize: 14,
    marginBottom: 18,
    textDecorationLine: "underline",
  },
  signUpContainer: {
    flexDirection: "row",
  },
  noAccountText: {
    color: COLORS.textLight,
    fontSize: 15,
  },
  signUpLinkText: {
    color: COLORS.primary,
    fontSize: 15,
    fontWeight: "700",
  },
});
