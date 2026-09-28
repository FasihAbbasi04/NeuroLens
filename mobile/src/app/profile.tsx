import { router } from "expo-router";
import { StyleSheet, View } from "react-native";

import { Button, Chip } from "../components/Button";
import { H2, P, Screen } from "../components/Screen";
import { useSession } from "../lib/session";
import { space } from "../lib/theme";
import type { Profile } from "../lib/types";

const AGE: NonNullable<Profile["age_band"]>[] = ["<40", "40-49", "50-59", "60-69", "70-79", "80+"];
const SEX: [NonNullable<Profile["sex"]>, string][] = [["F", "Female"], ["M", "Male"], ["other", "Other"], ["prefer_not", "Prefer not to say"]];
const HAND: [NonNullable<Profile["dominant_hand"]>, string][] = [["right", "Right"], ["left", "Left"]];
const INPUT: [NonNullable<Profile["input"]>, string][] = [["finger", "My finger"], ["stylus", "A stylus pen"]];

export default function ProfileScreen() {
  const { profile, setProfile, settings } = useSession();
  const set = (patch: Partial<Profile>) => setProfile({ ...profile, ...patch });

  return (
    <Screen>
      <P muted>This helps compare your drawing with people like you. All questions are optional.</P>

      <H2>Age</H2>
      <View style={styles.row}>{AGE.map((a) => <Chip key={a} label={a} selected={profile.age_band === a} onPress={() => set({ age_band: a })} />)}</View>

      <H2>Sex</H2>
      <View style={styles.row}>{SEX.map(([v, l]) => <Chip key={v} label={l} selected={profile.sex === v} onPress={() => set({ sex: v })} />)}</View>

      <H2>Which hand do you write with?</H2>
      <View style={styles.row}>{HAND.map(([v, l]) => <Chip key={v} label={l} selected={profile.dominant_hand === v} onPress={() => set({ dominant_hand: v })} />)}</View>

      <H2>What will you draw with?</H2>
      <View style={styles.row}>{INPUT.map(([v, l]) => <Chip key={v} label={l} selected={profile.input === v} onPress={() => set({ input: v })} />)}</View>
      <P muted>Use your writing hand for every task.</P>

      <View style={{ flex: 1 }} />
      <Button label="Continue" onPress={() => router.push("/calibrate")} />
      {settings.calibrated && <P muted style={{ textAlign: "center" }}>Screen size already checked on this phone.</P>}
    </Screen>
  );
}

const styles = StyleSheet.create({ row: { flexDirection: "row", flexWrap: "wrap", gap: space.sm } });
