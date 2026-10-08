import Ionicons from "@expo/vector-icons/Ionicons";
import { Link, router, Stack } from "expo-router";
import { useCallback, useState } from "react";
import { Animated, Pressable, StyleSheet, Text, View } from "react-native";

import { Button, IconBadge } from "../components/Button";
import { Card } from "../components/Card";
import { LogoMark, Wordmark } from "../components/LogoMark";
import { Screen } from "../components/Screen";
import { useSession } from "../lib/session";
import { colors, radius, space, type } from "../lib/theme";

/** The animated intro plays once per app launch, not every time the user comes back to this screen. */
const introState = { played: false };

export default function Welcome() {
  const { reset, tasks } = useSession();
  const [agreed, setAgreed] = useState(false);
  const [intro, setIntro] = useState(() => !introState.played);
  const [fade] = useState(() => new Animated.Value(introState.played ? 1 : 0));
  const minutes = tasks.reduce((m, t) => m + t.minutes, 0);

  const finishIntro = useCallback(() => {
    introState.played = true;
    setTimeout(() => {
      setIntro(false);
      Animated.timing(fade, { toValue: 1, duration: 450, useNativeDriver: true }).start();
    }, 650);
  }, [fade]);

  if (intro) {
    return (
      <View style={styles.intro}>
        <Stack.Screen options={{ headerShown: false }} />
        <LogoMark size={180} animate onDone={finishIntro} />
        <Wordmark size={40} />
        <Text style={styles.tagline}>Early signs, visible in a drawing</Text>
      </View>
    );
  }

  return (
    <Screen>
      <Stack.Screen options={{
        headerShown: true,
        headerTitle: "",
        headerRight: () => (
          <Link href="/settings" accessibilityLabel="Settings" style={styles.settings}>
            <Ionicons name="settings-outline" size={24} color={colors.ink2} />
          </Link>
        ),
      }} />
      <Animated.View style={{ opacity: fade, gap: space.md, flex: 1 }}>
        <View style={styles.hero}>
          <LogoMark size={92} />
          <View style={{ flex: 1, gap: 2 }}>
            <Wordmark size={30} />
            <Text style={styles.heroSub}>{"Parkinson's & Alzheimer's screening"}</Text>
          </View>
        </View>

        <Text style={styles.h1}>Check your drawing for early signs</Text>
        <Text style={styles.lead}>
          Draw a few simple shapes with your finger. NeuroLens measures how you move, such as speed, smoothness and
          pauses, and explains what it found.
        </Text>

        <View style={styles.facts}>
          <Fact icon="brush-outline" text={`${tasks.length} drawings`} />
          <Fact icon="time-outline" text={`~${minutes} min`} />
          <Fact icon="lock-closed-outline" text="Private" />
        </View>

        <Card>
          <Text style={styles.cardTitle}>Before you start</Text>
          <Row icon="medkit-outline" text="A research screening tool. It does not diagnose any disease." />
          <Row icon="finger-print-outline" text="Stored with a random ID. We never ask for your name." />
          <Row icon="hand-left-outline" text="You can stop at any time." />
          <Row icon="chatbubbles-outline" text="If a result says Moderate or Elevated, please talk to a doctor." />
        </Card>

        <Pressable
          accessibilityRole="checkbox"
          accessibilityState={{ checked: agreed }}
          onPress={() => setAgreed((a) => !a)}
          style={[styles.consent, agreed && styles.consentOn]}
        >
          <View style={[styles.check, agreed && styles.checkOn]}>
            {agreed && <Ionicons name="checkmark" size={20} color="#fff" />}
          </View>
          <Text style={styles.consentText}>
            I understand this is not a diagnosis, and I agree that my anonymous drawings can be used for this research project.
          </Text>
        </Pressable>

        <View style={{ flex: 1 }} />
        <Button label="Start" icon="arrow-forward" disabled={!agreed} onPress={() => { reset(); router.push("/profile"); }} />
      </Animated.View>
    </Screen>
  );
}

function Fact({ icon, text }: { icon: React.ComponentProps<typeof Ionicons>["name"]; text: string }) {
  return (
    <View style={styles.fact}>
      <Ionicons name={icon} size={18} color={colors.accent} />
      <Text style={styles.factText}>{text}</Text>
    </View>
  );
}

function Row({ icon, text }: { icon: React.ComponentProps<typeof Ionicons>["name"]; text: string }) {
  return (
    <View style={styles.row}>
      <IconBadge name={icon} size={34} />
      <Text style={styles.rowText}>{text}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  intro: { flex: 1, backgroundColor: "#FFFFFF", alignItems: "center", justifyContent: "center", gap: 10 },
  tagline: { fontSize: type.small + 1, color: colors.ink2, marginTop: 4 },
  settings: { padding: space.sm, marginRight: space.xs },
  hero: { flexDirection: "row", alignItems: "center", gap: space.md, backgroundColor: colors.hero, borderRadius: radius.lg, padding: space.md },
  heroSub: { fontSize: type.small, color: colors.ink2 },
  h1: { fontSize: type.title, fontWeight: "800", color: colors.ink, letterSpacing: -0.3, lineHeight: 34 },
  lead: { fontSize: type.body - 1, lineHeight: 26, color: colors.ink2 },
  facts: { flexDirection: "row", gap: space.sm, flexWrap: "wrap" },
  fact: { flexDirection: "row", alignItems: "center", gap: 6, backgroundColor: colors.card, borderRadius: radius.pill, paddingHorizontal: 14, paddingVertical: 8, borderWidth: 1, borderColor: colors.line },
  factText: { fontSize: type.small, fontWeight: "600", color: colors.ink },
  cardTitle: { fontSize: type.body, fontWeight: "800", color: colors.ink, marginBottom: 2 },
  row: { flexDirection: "row", alignItems: "center", gap: space.sm },
  rowText: { flex: 1, fontSize: type.small + 1, lineHeight: 22, color: colors.ink },
  consent: { flexDirection: "row", gap: space.sm, alignItems: "flex-start", padding: space.md, borderRadius: radius.md, borderWidth: 1.5, borderColor: colors.line, backgroundColor: colors.card },
  consentOn: { borderColor: colors.accent, backgroundColor: colors.accentSoft },
  check: { width: 30, height: 30, borderRadius: 8, borderWidth: 2, borderColor: colors.accent, alignItems: "center", justifyContent: "center", marginTop: 1 },
  checkOn: { backgroundColor: colors.accent },
  consentText: { flex: 1, fontSize: type.small + 1, lineHeight: 23, color: colors.ink },
});
