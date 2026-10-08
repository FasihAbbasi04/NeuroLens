import { router } from "expo-router";
import { useMemo, useState } from "react";
import { ActivityIndicator, PanResponder, PixelRatio, StyleSheet, Text, useWindowDimensions, View } from "react-native";

import Ionicons from "@expo/vector-icons/Ionicons";

import { Button } from "../components/Button";
import { P, Screen } from "../components/Screen";
import { api } from "../lib/api";
import { CARD_SHORT_MM } from "../lib/geometry";
import { useSession } from "../lib/session";
import { colors, space, type } from "../lib/theme";

/** Box width when a drag starts; a plain object so gesture callbacks can update it. */
class DragAnchor {
  private w = 0;
  set(w: number) { this.w = w; }
  get() { return this.w; }
}

// Height of the on-screen box relative to its width: a band for the card's short edge, not the whole card.
const BOX_RATIO = 0.62;

export default function Calibrate() {
  const { settings, saveSettings, profile, setSessionId, refreshTasks, tasks } = useSession();
  const { width: screenW } = useWindowDimensions();
  const maxW = screenW - 2 * space.md - 26;          // room for the drag handle
  const [boxW, setBoxW] = useState(() => Math.min(maxW, CARD_SHORT_MM / settings.mmPerDp));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [anchor] = useState(() => new DragAnchor());
  const drag = useMemo(() => PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onPanResponderGrant: () => anchor.set(boxW),
    onPanResponderMove: (_, g) => setBoxW(Math.max(150, Math.min(maxW, anchor.get() + g.dx))),
  }), [boxW, maxW, anchor]);

  const start = async (useCalibration: boolean) => {
    setBusy(true);
    setError(null);
    try {
      if (useCalibration) await saveSettings({ mmPerDp: CARD_SHORT_MM / boxW, calibrated: true });
      await refreshTasks();
      const { session_id } = await api.createSession(settings.apiUrl, profile);
      setSessionId(session_id);
      router.replace({ pathname: "/task/[id]", params: { id: tasks[0].id } });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <Screen>
      <Text style={styles.stepLabel}>STEP 2 OF 2</Text>
      <P>
        {"Hold any bank card or your CNIC upright, flat against the screen. Drag the handle until the box is exactly as " +
          "wide as the card's short edge. This lets NeuroLens measure your drawing in millimetres on any phone."}
      </P>
      <View style={[styles.card, { width: boxW, height: boxW * BOX_RATIO }]}>
        <Ionicons name="card-outline" size={34} color={colors.accent} />
        <Text style={styles.cardText}>{"Card's short edge"}</Text>
        <View style={styles.handle} {...drag.panHandlers}><Ionicons name="swap-horizontal" size={26} color="#fff" /></View>
      </View>
      <View style={styles.fine}>
        <Button label="−" variant="secondary" onPress={() => setBoxW((w) => Math.max(150, w - 1))} style={styles.step} />
        <Text style={styles.readout}>{((boxW * 25.4) / CARD_SHORT_MM * PixelRatio.get()).toFixed(0)} dpi</Text>
        <Button label="+" variant="secondary" onPress={() => setBoxW((w) => Math.min(maxW, w + 1))} style={styles.step} />
      </View>

      {error && <Text style={styles.error}>{error}</Text>}
      <View style={{ flex: 1 }} />
      {busy ? <ActivityIndicator size="large" color={colors.accent} /> : (
        <>
          <Button label="It matches — start the tasks" icon="arrow-forward" onPress={() => start(true)} />
          <Button label="I don't have a card — skip" variant="ghost" onPress={() => start(false)} />
        </>
      )}
    </Screen>
  );
}

const styles = StyleSheet.create({
  stepLabel: { fontSize: 13, fontWeight: "800", letterSpacing: 1.5, color: colors.accent },
  card: {
    borderWidth: 3, borderColor: colors.accent, borderRadius: 16, backgroundColor: colors.accentSoft, borderStyle: "dashed",
    justifyContent: "center", alignItems: "center", gap: 6,
  },
  cardText: { color: colors.accent, fontSize: type.small, fontWeight: "600" },
  handle: {
    position: "absolute", right: -22, top: "50%", marginTop: -26, width: 52, height: 52, borderRadius: 26,
    backgroundColor: colors.accent, alignItems: "center", justifyContent: "center",
    shadowColor: colors.accent, shadowOpacity: 0.35, shadowRadius: 10, shadowOffset: { width: 0, height: 4 }, elevation: 4,
  },
  fine: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.md },
  step: { width: 64 },
  readout: { fontSize: type.small, color: colors.muted, minWidth: 80, textAlign: "center" },
  error: { color: colors.elevated, fontSize: type.small + 1 },
});
