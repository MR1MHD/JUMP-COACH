import { StyleSheet } from "react-native";

export const COLORS = {
  primary: "#00a4d3",
  primaryDark: "#0677a6",
  ink: "#10212f",
  textDark: "#444",
  bgLight: "#f4f9fc",
  card: "#eef7fb",
  border: "#d7eaf3",
  white: "#fff",
  danger: "#ff4d4d",
};

export const SPACING = {
  sm: 10,
  md: 14,
  lg: 22,
};

export const styles = StyleSheet.create({
  container: {
    flex: 1,
    paddingHorizontal: 28,
    paddingTop: 14,
    backgroundColor: "#f8fcff",
  },

  scrollContent: {
    paddingBottom: 20,
  },

  profileContainer: {
    flexDirection: "row",
    alignItems: "center",
    padding: 10,
    backgroundColor: COLORS.bgLight,
    borderRadius: 16,
    marginTop: 6,
    marginBottom: 14,
    marginRight: 3,
    marginLeft: 3,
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
    fontSize: 24,
    fontWeight: "700",
    color: COLORS.ink,
    marginBottom: 12,
  },

  primaryButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 13,
    borderRadius: 12,
    alignItems: "center",
    minHeight: 48,
    shadowColor: COLORS.primary,
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },

  primaryButtonText: {
    color: COLORS.white,
    fontSize: 16,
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
    fontSize: 14,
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
    marginBottom: 8,
  },

  sectionHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 12,
  },

  sectionCaption: {
    fontSize: 12,
    color: "#6b8190",
    marginTop: -6,
    marginBottom: 10,
  },

  refreshButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: COLORS.white,
    alignItems: "center",
    justifyContent: "center",
  },

  recentUploadsBox: {
    backgroundColor: COLORS.card,
    borderRadius: 24,
    padding: 12,
    shadowColor: "#000",
    shadowOpacity: 0.05,
    shadowRadius: 6,
    elevation: 2,
  },

  recentUploadsText: {
    color: COLORS.textDark,
    fontSize: 15,
  },

  emptyStateCard: {
    borderRadius: 18,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: COLORS.white,
    paddingVertical: 28,
    paddingHorizontal: 20,
    alignItems: "center",
  },

  emptyStateTitle: {
    color: COLORS.ink,
    fontSize: 18,
    fontWeight: "700",
    marginBottom: 8,
  },

  emptyStateText: {
    color: "#627786",
    fontSize: 14,
    lineHeight: 20,
    textAlign: "center",
  },

  uploadCard: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    borderRadius: 14,
    backgroundColor: COLORS.white,
    borderWidth: 1,
    borderColor: COLORS.border,
    paddingVertical: 10,
    paddingHorizontal: 10,
    marginBottom: 8,
  },

  uploadCardLast: {
    marginBottom: 0,
  },

  thumbnailWrap: {
    marginRight: 10,
  },

  uploadThumbnail: {
    width: 56,
    height: 56,
    borderRadius: 10,
    backgroundColor: "#dceef7",
  },

  thumbnailPlaceholder: {
    width: 56,
    height: 56,
    borderRadius: 10,
    backgroundColor: "#e8f4fa",
    alignItems: "center",
    justifyContent: "center",
  },

  uploadTimeBlock: {
    flex: 1,
    paddingRight: 10,
  },

  uploadLabel: {
    color: "#6d8492",
    fontSize: 11,
    textTransform: "uppercase",
    letterSpacing: 0.8,
    marginBottom: 4,
  },

  uploadTimeValue: {
    color: COLORS.ink,
    fontSize: 12,
    fontWeight: "700",
  },

  cardActions: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },

  iconActionButton: {
    width: 34,
    height: 34,
    borderRadius: 17,
    borderWidth: 1,
    borderColor: COLORS.border,
    backgroundColor: "#ecf7fc",
    alignItems: "center",
    justifyContent: "center",
  },

  iconDeleteButton: {
    width: 34,
    height: 34,
    borderRadius: 17,
    backgroundColor: "#fff2f2",
    alignItems: "center",
    justifyContent: "center",
  },

  secondaryButton: {
    backgroundColor: COLORS.danger,
    paddingVertical: 13,
    marginBottom: 12,
    borderRadius: 12,
    alignItems: "center",
    shadowColor: COLORS.danger,
    shadowOpacity: 0.25,
    shadowRadius: 6,
    elevation: 3,
  },
});
