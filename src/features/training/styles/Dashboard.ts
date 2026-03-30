import { StyleSheet } from "react-native";

export const COLORS = {
  primary: "#00a4d3",
  textDark: "#444",
  bgLight: "#f4f9fc",
  white: "#fff",
  danger: "#ff4d4d",
};

export const SPACING = {
  sm: 10,
  md: 20,
  lg: 40,
};

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 30,
    paddingTop: 25,
    backgroundColor: COLORS.white,
  },

  scrollContent: {
    flexGrow: 1,
    justifyContent: "center",
  },

  profileContainer: {
    flexDirection: "row",
    alignItems: "center",
    padding: 12,
    backgroundColor: COLORS.bgLight,
    borderRadius: 16,
    marginTop: 10,
    marginBottom: 25,
    marginLeft: 5,
    marginRight: 5,
    shadowColor: "#000",
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 4,
  },

  avatar: {
    width: 60,
    height: 60,
    borderRadius: 30,
    marginRight: 12,
    borderWidth: 2,
    borderColor: COLORS.primary,
  },

  welcomeText: {
    fontSize: 15,
    color: COLORS.textDark,
  },

  username: {
    fontSize: 14,
    fontWeight: "700",
  },

  title: {
    fontSize: 28,
    fontWeight: "700",
    marginBottom: 18,
  },

  primaryButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: "center",
    minHeight: 56,
    shadowColor: COLORS.primary,
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },

  primaryButtonText: {
    color: COLORS.white,
    fontSize: 17,
    fontWeight: "600",
  },

  disabledButton: {
    opacity: 0.6,
  },

  loadingRow: {
    flexDirection: "row",
    alignItems: "center",
  },

  loadingText: {
    color: COLORS.white,
    marginLeft: 10,
    fontSize: 16,
  },

  spacerMd: {
    height: SPACING.md,
  },

  spacerLg: {
    height: SPACING.lg,
  },

  subtitle: {
    fontSize: 12,
    color: COLORS.textDark,
    marginBottom: 12,
  },
  recentUploadsBox: {
    height: 150,
    backgroundColor: COLORS.bgLight,
    borderRadius: 16,
    justifyContent: "center",
    alignItems: "center",
    shadowColor: "#000",
    shadowOpacity: 0.05,
    shadowRadius: 6,
    elevation: 2,
  },

  recentUploadsText: {
    color: COLORS.textDark,
    fontSize: 15,
  },

  secondaryButton: {
    backgroundColor: COLORS.danger,
    paddingVertical: 16,
    marginBottom: 30,
    borderRadius: 12,
    alignItems: "center",
    shadowColor: COLORS.danger,
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },
});
