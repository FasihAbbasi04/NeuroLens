import { router } from "expo-router";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, Text, View } from "react-native";

import { Button } from "../components/Button";
import { HeatmapRow } from "../components/Heatmap";
import { H2, P, Screen } from "../components/Screen";
import { api } from "../lib/api";
import { useSession } from "../lib/session";
import { colors, space, type } from "../lib/theme";
import type { ClockResult, DiseaseResult, MemoryResult } from "../lib/types";

const LEVEL_STYLE = {
  Low: { fg: colors.low, bg: colors.lowBg, text: "No strong signs were found in your drawings." },
  Moderate: { fg: colors.moderate, bg: colors.moderateBg, text: "Some signs were found. Consider talking to a doctor." },
  Elevated: { fg: colors.elevated, bg: colors.elevatedBg, text: "Several signs were found. Please see a doctor for a proper check-up." },
  Inconclusive: { fg: colors.ink2, bg: colors.line, text: "We could not reach a reliable result from these drawings." },
} as const;

function ResultCard({ title, r, children }: { title: string; r: DiseaseResult | null; children?: React.ReactNode }) {
  if (!r) {
    return (
      <View style={styles.card}>
        <H2>{title}</H2>
        <P muted>Not assessed: the tasks for this check were skipped.</P>
        {children}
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
          <Text style={styles.bioText}>{b.summary}{b.additional ? <Text style={styles.meta}>  (additional measure)</Text> : null}</Text>
        </View>
      ))}
      <HeatmapRow maps={r.heatmaps} />
      {r.note && <Text style={styles.note}>{r.note}</Text>}
      {children}
    </View>
  );
}

const MEMORY_NAMES: Record<string, string> = {
  shape_recall_accuracy: "Shapes remembered",
  spatial_position_accuracy: "Shapes in the right place",
  proportion_accuracy: "Shapes the right size",
  completion_ratio: "Shapes attempted",
};

function Flag({ on }: { on: boolean }) {
  return <View style={[styles.dot, { backgroundColor: on ? colors.elevated : colors.low }]} />;
}

function ClockSection({ c }: { c: ClockResult | null | undefined }) {
  if (!c) return null;
  if (!c.available || c.score == null) return <P muted>{c.note ?? "The clock score is not available."}</P>;
  return (
    <View style={styles.sub} accessible accessibilityLabel={`Clock score ${c.score} out of 5`}>
      <View style={styles.cardHead}>
        <Text style={styles.subTitle}>Clock drawing</Text>
        <Text style={styles.subScore}>{c.score} / 5</Text>
      </View>
      <Text style={styles.meta}>{c.summary}</Text>
      {c.features?.map((f) => (
        <View key={f.feature} style={styles.bio}>
          <Flag on={f.flag} />
          <Text style={styles.bioText}>
            {f.name}: {f.value ?? "not measured"}
            <Text style={styles.meta}>  healthy {f.healthy_range[0]}–{f.healthy_range[1]}</Text>
          </Text>
        </View>
      ))}
    </View>
  );
}

function MemorySection({ m }: { m: MemoryResult | null | undefined }) {
  if (!m) return null;
  return (
    <View style={styles.sub} accessible accessibilityLabel={`Memory score ${Math.round(m.score)} out of 100`}>
      <View style={styles.cardHead}>
        <Text style={styles.subTitle}>Shape memory</Text>
        <Text style={styles.subScore}>{Math.round(m.score)} / 100</Text>
      </View>
      {Object.entries(m.features).map(([k, v]) => (
        <View key={k} style={styles.bio}>
          <Flag on={m.flags.includes(k)} />
          <Text style={styles.bioText}>
            {MEMORY_NAMES[k] ?? k}: {Math.round(v * 100)}%
            <Text style={styles.meta}>  expected ≥ {Math.round(m.thresholds[k] * 100)}%</Text>
          </Text>
        </View>
      ))}
      <Text style={styles.meta}>{m.note}</Text>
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
      <ResultCard title="Alzheimer's signs" r={report.alzheimers}>
        <ClockSection c={report.clock_score} />
        <MemorySection m={report.memory_score} />
      </ResultCard>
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
  sub: { borderTopWidth: 1, borderTopColor: colors.line, paddingTop: space.sm, marginTop: space.xs, gap: space.xs },
  subTitle: { fontSize: type.small + 2, fontWeight: "700", color: colors.ink },
  subScore: { fontSize: type.small + 2, fontWeight: "700", color: colors.accent },
  note: { fontSize: type.small, color: colors.moderate },
  disclaimer: { backgroundColor: colors.accentSoft, borderRadius: 12, padding: space.md },
  disclaimerText: { fontSize: type.small + 1, lineHeight: 23, color: colors.ink },
});
