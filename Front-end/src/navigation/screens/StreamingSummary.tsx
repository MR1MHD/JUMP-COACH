import React from "react";
import {
  View,
  StyleSheet,
  TouchableOpacity,
  Modal,
  ScrollView,
} from "react-native";
import { Text } from "@react-navigation/elements";
import { useNavigation } from "@react-navigation/native";

type Scores = {
  overall_score: number | null;
  shot_accuracy: number | null;
  elbow_alignment: number | null;
  follow_through: number | null;
  total_shots: number;
};

type SummaryData = {
  duration: string;
  scores: Scores | null;
};

type Props = {
  visible: boolean;
  data: SummaryData;
  onClose: () => void;
};

function formatScore(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${Math.round(value)}%`;
}

function getScoreColor(value: number | null | undefined): string {
  if (value === null || value === undefined) return COLORS.grey;
  if (value >= 80) return COLORS.green;
  if (value >= 60) return COLORS.orange;
  return COLORS.red;
}

export function StreamingSummary({ visible, data, onClose }: Props) {
  const navigation = useNavigation();
  const scores = data.scores;
  const hasScores = scores !== null && scores !== undefined;
  const totalShots = scores?.total_shots ?? 0;

  return (
    <Modal
      visible={visible}
      animationType="slide"
      transparent={true}
      onRequestClose={onClose}
    >
      <View style={styles.overlay}>
        <View style={styles.sheet}>
          {/* Header */}
          <View style={styles.header}>
            <View style={styles.handle} />
            <Text style={styles.title}>Session Summary</Text>
            <Text style={styles.subtitle}>
              {totalShots > 0
                ? `${totalShots} shot${totalShots !== 1 ? "s" : ""} analyzed`
                : "No shots detected"}
            </Text>
          </View>

          <ScrollView showsVerticalScrollIndicator={false}>
            {/* Duration Card */}
            <View style={styles.card}>
              <Text style={styles.cardLabel}>SESSION DURATION</Text>
              <Text style={styles.cardValue}>{data.duration}</Text>
            </View>

            {/* Overall Score */}
            <View style={styles.card}>
              <Text style={styles.cardLabel}>OVERALL SCORE</Text>
              {hasScores ? (
                <Text
                  style={[
                    styles.cardValue,
                    { color: getScoreColor(scores.overall_score) },
                  ]}
                >
                  {formatScore(scores.overall_score)}
                </Text>
              ) : (
                <Text style={styles.cardValuePlaceholder}>
                  No shots detected
                </Text>
              )}
            </View>

            {/* Shot Accuracy */}
            <View style={styles.card}>
              <Text style={styles.cardLabel}>SHOT ACCURACY</Text>
              {hasScores ? (
                <Text
                  style={[
                    styles.cardValue,
                    { color: getScoreColor(scores.shot_accuracy) },
                  ]}
                >
                  {formatScore(scores.shot_accuracy)}
                </Text>
              ) : (
                <Text style={styles.cardValuePlaceholder}>
                  No shots detected
                </Text>
              )}
            </View>

            {/* Elbow Alignment */}
            <View style={styles.card}>
              <Text style={styles.cardLabel}>ELBOW ALIGNMENT</Text>
              {hasScores ? (
                <Text
                  style={[
                    styles.cardValue,
                    { color: getScoreColor(scores.elbow_alignment) },
                  ]}
                >
                  {formatScore(scores.elbow_alignment)}
                </Text>
              ) : (
                <Text style={styles.cardValuePlaceholder}>
                  No shots detected
                </Text>
              )}
            </View>

            {/* Follow Through */}
            <View style={styles.card}>
              <Text style={styles.cardLabel}>FOLLOW THROUGH</Text>
              {hasScores ? (
                <Text
                  style={[
                    styles.cardValue,
                    { color: getScoreColor(scores.follow_through) },
                  ]}
                >
                  {formatScore(scores.follow_through)}
                </Text>
              ) : (
                <Text style={styles.cardValuePlaceholder}>
                  No shots detected
                </Text>
              )}
            </View>
          </ScrollView>

          {/* Buttons */}
          <TouchableOpacity
            style={styles.primaryButton}
            onPress={() => navigation.goBack()}
          >
            <Text style={styles.primaryButtonText}>Back to Dashboard</Text>
          </TouchableOpacity>

          <TouchableOpacity style={styles.secondaryButton} onPress={onClose}>
            <Text style={styles.secondaryButtonText}>New Session</Text>
          </TouchableOpacity>
        </View>
      </View>
    </Modal>
  );
}

const COLORS = {
  primary: "#00a4d3",
  bg: "#f2f9fc",
  white: "#fff",
  dark: "#1A1A1A",
  grey: "#707070",
  lightGrey: "#E0E0E0",
  green: "#2ecc71",
  orange: "#f39c12",
  red: "#e74c3c",
};

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.6)",
    justifyContent: "flex-end",
  },
  sheet: {
    backgroundColor: COLORS.white,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    padding: 24,
    paddingBottom: 40,
    maxHeight: "85%",
  },
  handle: {
    width: 40,
    height: 4,
    backgroundColor: COLORS.lightGrey,
    borderRadius: 4,
    alignSelf: "center",
    marginBottom: 16,
  },
  header: {
    marginBottom: 20,
  },
  title: {
    fontSize: 26,
    fontWeight: "800",
    color: COLORS.dark,
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: COLORS.grey,
  },
  card: {
    backgroundColor: COLORS.bg,
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
  },
  cardLabel: {
    fontSize: 11,
    fontWeight: "700",
    color: COLORS.primary,
    letterSpacing: 1,
    textTransform: "uppercase",
    marginBottom: 6,
  },
  cardValue: {
    fontSize: 22,
    fontWeight: "700",
    color: COLORS.dark,
  },
  cardValuePlaceholder: {
    fontSize: 16,
    color: COLORS.grey,
  },
  primaryButton: {
    backgroundColor: COLORS.primary,
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: "center",
    marginTop: 20,
  },
  primaryButtonText: {
    color: COLORS.white,
    fontSize: 16,
    fontWeight: "700",
  },
  secondaryButton: {
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: "center",
    marginTop: 10,
    borderWidth: 1.5,
    borderColor: COLORS.primary,
  },
  secondaryButtonText: {
    color: COLORS.primary,
    fontSize: 16,
    fontWeight: "600",
  },
});