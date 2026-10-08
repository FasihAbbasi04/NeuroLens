import type Ionicons from "@expo/vector-icons/Ionicons";
import { router } from "expo-router";
import type { ComponentProps, ReactNode } from "react";
import { StyleSheet, Text, View } from "react-native";

import { Button, Chip, IconBadge } from "../components/Button";
import { Card } from "../components/Card";
import { Screen } from "../components/Screen";
import { useSession } from "../lib/session";
import { colors, space, type } from "../lib/theme";
import type { Profile } from "../lib/types";

const AGE: NonNullable<Profile["age_band"]>[] = ["<40", "40-49", "50-59", "60-69", "70-79", "80+"];
const SEX: [NonNullable<Profile["sex"]>, string][] = [["F", "Female"], ["M", "Male"], ["other", "Other"], ["prefer_not", "Prefer not to say"]];
const HAND: [NonNullable<Profile["dominant_hand"]>, string][] = [["right", "Right"], ["left", "Left"]];
const INPUT: [NonNullable<Profile["input"]>, string][] = [["finger", "My finger"], ["stylus", "A stylus pen"]];

function Section({ icon, title, children }: { icon: ComponentProps<typeof Ionicons>["name"]; title: string; children: ReactNode }) {
  return (
    <Card>
      <View style={styles.head}>
        <IconBadge name={icon} size={34} />
        <Text style={styles.title}>{title}</Text>
      </View>
      <View style={styles.row}>{children}</View>
    </Card>
  );
}

export default function ProfileScreen() {
  const { profile, setProfile, settings } = useSession();
  const set = (patch: Partial<Profile>) => setProfile({ ...profile, ...patch });

  return (
    <Screen>
      <Text style={styles.step}>STEP 1 OF 2</Text>
      <Text style={styles.lead}>This helps compare your drawing with people like you. All questions are optional.</Text>

      <Section icon="calendar-outline" title="Age">
        {AGE.map((a) => <Chip key={a} label={a} selected={profile.age_band === a} onPress={() => set({ age_band: a })} />)}
      </Section>
      <Section icon="person-outline" title="Sex">
        {SEX.map(([v, l]) => <Chip key={v} label={l} selected={profile.sex === v} onPress={() => set({ sex: v })} />)}
      </Section>
      <Section icon="hand-right-outline" title="Which hand do you write with?">
        {HAND.map(([v, l]) => <Chip key={v} label={l} selected={profile.dominant_hand === v} onPress={() => set({ dominant_hand: v })} />)}
      </Section>
      <Section icon="brush-outline" title="What will you draw with?">
        {INPUT.map(([v, l]) => <Chip key={v} label={l} selected={profile.input === v} onPress={() => set({ input: v })} />)}
      </Section>
      <Text style={styles.note}>Use your writing hand for every task.</Text>

      <View style={{ flex: 1 }} />
      <Button label="Continue" icon="arrow-forward" onPress={() => router.push("/calibrate")} />
      {settings.calibrated && <Text style={[styles.note, { textAlign: "center" }]}>Screen size already checked on this phone.</Text>}
    </Screen>
  );
}

const styles = StyleSheet.create({
  step: { fontSize: 13, fontWeight: "800", letterSpacing: 1.5, color: colors.accent },
  lead: { fontSize: type.body - 1, lineHeight: 25, color: colors.ink2 },
  head: { flexDirection: "row", alignItems: "center", gap: space.sm },
  title: { fontSize: type.body, fontWeight: "700", color: colors.ink, flex: 1 },
  row: { flexDirection: "row", flexWrap: "wrap", gap: space.sm },
  note: { fontSize: type.small, color: colors.ink2 },
});
