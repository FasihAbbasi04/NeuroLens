import { router } from "expo-router";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, Text, View } from "react-native";

import { Button } from "../components/Button";
import { H2, P, Screen } from "../components/Screen";
import { api } from "../lib/api";
import { useSession } from "../lib/session";
import { colors, space, type } from "../lib/theme";
import type { ClockResult, DiseaseResult } from "../lib/types";

const LEVEL_STYLE = {
  Low: { fg: colors.low, bg: colors.lowBg, text: "No strong signs were found in your drawings." },
  Moderate: { fg: colors.moderate, bg: colors.moderateBg, text: "Some signs were found. Consider talking to a doctor." },
  Elevated: { fg: colors.elevated, bg: colors.elevatedBg, text: "Several signs were found. Please see a doctor for a proper check-up." },
  Inconclusive: { fg: colors.ink2, bg: colors.line, text: "We could not reach a reliable result from these drawings." },
} as const;

function ResultCard({ title, r }: { title: string; r: DiseaseResult | null }) {
  if (!r) {
    return (
      <View style={styles.card}>
        <H2>{title}</H2>
        <P muted>Not assessed: the tasks for this check were skipped.</P>
      </View>
    );
  }
  const s = LEVEL_STYLE[r.level];
  return (
    <View style={styles.card} accessible accessibilityLabel={`${title}: ${r.level}`}>
      <View style={styles.cardHead}>
        <H2>{title}</H2>
        <View style={[styles.pill, { backgroundColor: s.bg }]}><Text style={[styles.pillText, { color: s.fg }]}>{r.level}</Text></View>
      </View>
      <P>{s.text}</P>
      <Text style={styles.meta}>Screening score {Math.round(r.probability * 100)} / 100 (flag at {Math.round(r.threshold * 100)})</Text>
      {r.notes?.map((n, i) => <Text key={i} style={styles.note}>{n}</Text>)}
      {r.by_task && r.by_task.length > 0 && <Text style={styles.why}>How each activity contributed</Text>}
      {r.by_task?.map((t) => (
        <View key={t.task} style={styles.bio}>
          <View style={[styles.dot, { backgroundColor: t.effect === "raises risk" ? colors.elevated : colors.low }]} />
          <Text style={styles.bioText}>{t.summary}</Text>
        </View>
      ))}
      <Text style={styles.why}>What influenced this result</Text>
      {r.top_biomarkers.map((b) => (
        <View key={b.feature} style={styles.bio}>
          <View style={[styles.dot, { backgroundColor: b.effect === "raises risk" ? colors.elevated : colors.low }]} />
          <Text style={styles.bioText}>{b.summary}</Text>
        </View>
      ))}
      {r.note && <Text style={styles.note}>{r.note}</Text>}
    </View>
  );
}

function ClockCard({ c }: { c: ClockResult | null | undefined }) {
  if (!c) return null;
  if (!c.available || c.score == null) {
    return (
      <View style={styles.card}>
        <H2>Clock drawing</H2>
        <P muted>{c.note ?? "The clock score is not available."}</P>
      </View>
    );
  }
  const tone = c.score >= 4 ? LEVEL_STYLE.Low : c.score === 3 ? LEVEL_STYLE.Moderate : LEVEL_STYLE.Elevated;
  return (
    <View style={styles.card} accessible accessibilityLabel={`Clock drawing score ${c.score} out of 5`}>
      <View style={styles.cardHead}>
        <H2>Clock drawing</H2>
        <View style={[styles.pill, { backgroundColor: tone.bg }]}><Text style={[styles.pillText, { color: tone.fg }]}>{c.score} / 5</Text></View>
      </View>
      <P>{c.label}</P>
      <Text style={styles.meta}>{c.summary}</Text>
    </View>
  );
}

export default function Results() {
  const { settings, sessionId, report, setReport, reset, completed } = useSession();
  const [error, setError] = useState<string | null>(null);

  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (report || !sessionId) return;
    let cancelled = false;
    api.analyze(settings.apiUrl, sessionId)
      .then((res) => { if (!cancelled) setReport(res); })
      .catch((e: Error) => { if (!cancelled) setError(e.message); });
    return () => { cancelled = true; };
  }, [report, sessionId, settings.apiUrl, setReport, attempt]);

  if (!report) {
    return (
      <Screen>
        {error ? (
          <>
            <P>{error}</P>
            <Button label="Try again" onPress={() => { setError(null); setAttempt((n) => n + 1); }} />
          </>
        ) : (
          <View style={styles.center}>
            <ActivityIndicator size="large" color={colors.accent} />
            <P muted>Analysing {completed.length} drawings…</P>
          </View>
        )}
      </Screen>
    );
  }

  return (
    <Screen>
      <ResultCard title="Parkinson's signs" r={report.parkinsons} />
      <ResultCard title="Alzheimer's signs" r={report.alzheimers} />
      <ClockCard c={report.clock_drawing} />
      <View style={styles.disclaimer}><Text style={styles.disclaimerText}>{report.disclaimer}</Text></View>
      <Text style={styles.meta}>Session {report.session_id.slice(0, 8)}</Text>
      <Button label="Start a new screening" variant="secondary" onPress={() => { reset(); router.replace("/"); }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: space.md },
  card: { backgroundColor: colors.card, borderRadius: 16, padding: space.md, gap: space.sm, borderWidth: 1, borderColor: colors.line },
  cardHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: space.sm },
  pill: { paddingHorizontal: 14, paddingVertical: 6, borderRadius: 999 },
  pillText: { fontSize: type.small + 1, fontWeight: "700" },
  meta: { fontSize: type.small, color: colors.muted },
  why: { fontSize: type.small + 1, fontWeight: "700", color: colors.ink2, marginTop: space.xs },
  bio: { flexDirection: "row", gap: space.sm, alignItems: "flex-start" },
  dot: { width: 10, height: 10, borderRadius: 5, marginTop: 8 },
  bioText: { flex: 1, fontSize: type.small + 1, lineHeight: 23, color: colors.ink },
  note: { fontSize: type.small, color: colors.moderate },
  disclaimer: { backgroundColor: colors.accentSoft, borderRadius: 12, padding: space.md },
  disclaimerText: { fontSize: type.small + 1, lineHeight: 23, color: colors.ink },
});
