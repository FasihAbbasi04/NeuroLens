import { Link, router, Stack } from "expo-router";
import { useState } from "react";
import { Image, Pressable, StyleSheet, Text, View } from "react-native";

import { Button } from "../components/Button";
import { H1, P, Screen } from "../components/Screen";
import { useSession } from "../lib/session";
import { colors, space, type } from "../lib/theme";

export default function Welcome() {
  const { reset, tasks } = useSession();
  const [agreed, setAgreed] = useState(false);
  const minutes = tasks.reduce((m, t) => m + t.minutes, 0);

  return (
    <Screen>
      <Stack.Screen options={{
        headerTitle: () => <Image source={require("../../assets/logo.png")} style={styles.logo} resizeMode="contain" accessibilityLabel="NeuroLens" />,
        headerRight: () => <Link href="/settings" style={styles.link}>Settings</Link>,
      }} />
      <H1>{"Check your drawing for early signs of Parkinson's and Alzheimer's"}</H1>
      <P muted>
        You will do {tasks.length} short drawing tasks, about {minutes} minutes in total. NeuroLens measures how you move,
        such as speed, smoothness and pauses, and explains what it found.
      </P>

      <View style={styles.box}>
        <Text style={styles.boxTitle}>Before you start</Text>
        <P>• This is a research screening tool. It does not diagnose any disease.</P>
        <P>• Your drawings are stored with a random ID. We do not ask for your name.</P>
        <P>• You can stop at any time.</P>
        <P>• If a result says Moderate or Elevated, please talk to a doctor.</P>
      </View>

      <Pressable
        accessibilityRole="checkbox"
        accessibilityState={{ checked: agreed }}
        onPress={() => setAgreed((a) => !a)}
        style={styles.consent}
      >
        <View style={[styles.check, agreed && styles.checkOn]}>{agreed && <Text style={styles.tick}>✓</Text>}</View>
        <Text style={styles.consentText}>
          I understand this is not a diagnosis, and I agree that my anonymous drawings can be used for this research project.
        </Text>
      </Pressable>

      <View style={{ flex: 1 }} />
      <Button label="Start" disabled={!agreed} onPress={() => { reset(); router.push("/profile"); }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  logo: { width: 150, height: 42 },
  link: { color: colors.accent, fontSize: type.small + 1, fontWeight: "600", paddingHorizontal: space.md, paddingVertical: space.sm },
  box: { backgroundColor: colors.card, borderRadius: 16, padding: space.md, gap: space.xs, borderWidth: 1, borderColor: colors.line },
  boxTitle: { fontSize: type.body, fontWeight: "700", color: colors.ink, marginBottom: 2 },
  consent: { flexDirection: "row", gap: space.sm, alignItems: "flex-start", paddingVertical: space.xs },
  check: { width: 32, height: 32, borderRadius: 8, borderWidth: 2, borderColor: colors.accent, alignItems: "center", justifyContent: "center", marginTop: 2 },
  checkOn: { backgroundColor: colors.accent },
  tick: { color: "#fff", fontSize: 20, fontWeight: "700" },
  consentText: { flex: 1, fontSize: type.small + 1, lineHeight: 24, color: colors.ink },
});
