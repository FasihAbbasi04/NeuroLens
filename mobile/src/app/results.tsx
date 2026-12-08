import { router } from "expo-router";
import { useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";

import Ionicons from "@expo/vector-icons/Ionicons";

import { Button, IconBadge } from "../components/Button";
import { LogoMark } from "../components/LogoMark";
import { HeatmapRow } from "../components/Heatmap";
import { H2, P, Screen } from "../components/Screen";
import { api } from "../lib/api";
import { useSession } from "../lib/session";
import { colors, radius, shadow, space, type } from "../lib/theme";
import type { ClockResult, DiseaseResult, MemoryResult } from "../lib/types";

const LEVEL_STYLE = {
  Low: { fg: colors.low, bg: colors.lowBg, text: "No strong signs were found in your drawings." },
  Moderate: { fg: colors.moderate, bg: colors.moderateBg, text: "Some signs were found. Consider talking to a doctor." },
  Elevated: { fg: colors.elevated, bg: colors.elevatedBg, text: "Several signs were found. Please see a doctor for a proper check-up." },
  Inconclusive: { fg: colors.ink2, bg: colors.line, text: "We could not reach a reliable result from these drawings." },
} as const;

type IconName = React.ComponentProps<typeof Ionicons>["name"];

/** Where the screening score sits on 0-100, with a marker at the screening cut-off. */
function ScoreBar({ p, thr, color }: { p: number; thr: number; color: string }) {
  return (
    <View style={styles.bar} accessibilityLabel={`Screening score ${Math.round(p * 100)} of 100, cut-off ${Math.round(thr * 100)}`}>
      <View style={[styles.barFill, { width: `${Math.max(3, p * 100)}%`, backgroundColor: color }]} />
      <View style={[styles.barMark, { left: `${thr * 100}%` }]} />
    </View>
  );
}

function SectionHead({ icon, text }: { icon: IconName; text: string }) {
  return (
    <View style={styles.secHead}>
      <Ionicons name={icon} size={18} color={colors.ink2} />
      <Text style={styles.why}>{text}</Text>
    </View>
  );
}

function SummaryTile({ label, r, icon }: { label: string; r: DiseaseResult | null; icon: IconName }) {
  const s = r ? LEVEL_STYLE[r.level] : null;
  return (
    <View style={[styles.tile, s && { backgroundColor: s.bg, borderColor: s.bg }]}>
      <Ionicons name={icon} size={22} color={s ? s.fg : colors.muted} />
      <Text style={styles.tileLabel}>{label}</Text>
      <Text style={[styles.tileLevel, { color: s ? s.fg : colors.muted }]}>{r ? r.level : "Skipped"}</Text>
    </View>
  );
}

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
  const isPD = r.disease === "PD";
  return (
    <View style={styles.card} accessible accessibilityLabel={`${title}: ${r.level}`}>
      <View style={styles.cardHead}>
        <View style={styles.titleRow}>
          <IconBadge name={isPD ? "pulse" : "bulb-outline"} color={isPD ? colors.accent : colors.stroke} bg={isPD ? colors.accentSoft : colors.blueSoft} />
          <H2>{title}</H2>
        </View>
        <View style={[styles.pill, { backgroundColor: s.bg }]}><Text style={[styles.pillText, { color: s.fg }]}>{r.level}</Text></View>
      </View>
      <P>{s.text}</P>
      {r.level_reasons?.map((t, i) => (
        <View key={i} style={styles.bio}>
          <Flag on />
          <Text style={styles.bioText}>{t}</Text>
        </View>
      ))}
      {r.level_note && <Text style={styles.meta}>{r.level_note}</Text>}
      <ScoreBar p={r.probability} thr={r.threshold} color={s.fg} />
      <Text style={styles.meta}>
        {r.model_level ? "Timing model score" : "Screening score"} {Math.round(r.probability * 100)} / 100 · alert level {Math.round(r.threshold * 100)}
      </Text>
      {r.components && (
        <Text style={styles.meta}>
          Hybrid model: explainable features {Math.round(r.components.ensemble * 100)} / 100 · deep movement model{" "}
          {Math.round(r.components.deep * 100)} / 100
        </Text>
      )}
      {r.notes?.map((n, i) => <Text key={i} style={styles.note}>{n}</Text>)}
      {r.by_task && r.by_task.length > 0 && <SectionHead icon="git-branch-outline" text="How each activity contributed" />}
      {r.by_task?.map((t) => {
        const up = t.effect === "raises risk";
        return (
          <View key={t.task} style={styles.shareRow} accessible accessibilityLabel={t.summary}>
            <Text style={styles.shareLabel}>{t.task.replace(" drawing", "").replace(/^./, (c) => c.toUpperCase())}</Text>
            <View style={styles.shareTrack}>
              <View style={[styles.shareFill, { width: `${Math.max(4, t.share_pct)}%`, backgroundColor: up ? colors.elevated : colors.low }]} />
            </View>
            <Text style={[styles.sharePct, { color: up ? colors.elevated : colors.low }]}>{up ? "▲" : "▼"} {t.share_pct}%</Text>
          </View>
        );
      })}
      {r.by_task && r.by_task.length > 0 && <Text style={styles.meta}>▲ raised the score · ▼ lowered it · % = share of the explanation</Text>}
      <SectionHead icon="list-outline" text="What influenced this result" />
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

/** One clear action, based on the more serious of the two results. */
function NextStep({ pd, ad }: { pd: DiseaseResult | null; ad: DiseaseResult | null }) {
  const levels = [pd?.level, ad?.level];
  const [icon, title, text]: [IconName, string, string] = levels.includes("Elevated")
    ? ["medkit-outline", "What to do next", "Please book a check-up with a neurologist and show them this report. Only a doctor can make a diagnosis."]
    : levels.includes("Moderate")
      ? ["calendar-outline", "What to do next", "Some signs were found. Mention this report at your next doctor's visit, or repeat the test in a few weeks."]
      : levels.includes("Inconclusive")
        ? ["refresh-outline", "What to do next", "Some drawings were unusual (for example drawn with a mouse or with many finger lifts). Please repeat them slowly with one finger."]
        : ["checkmark-circle-outline", "What to do next", "No strong signs were found. If you or your family notice changes, repeat the test in 6\u201312 months."];
  return (
    <View style={styles.next}>
      <Ionicons name={icon} size={24} color={colors.accent} />
      <View style={{ flex: 1, gap: 2 }}>
        <Text style={styles.subTitle}>{title}</Text>
        <Text style={styles.bioText}>{text}</Text>
      </View>
    </View>
  );
}

function fmtSec(s: number | null | undefined) {
  return s == null ? "–" : `${s < 10 ? s.toFixed(1) : Math.round(s)} s`;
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
      {c.timing && (
        <Text style={styles.bioText}>
          Timing: {fmtSec(c.timing.total_completion_time)} to draw
          {c.timing.pre_execution_pause != null ? `, ${fmtSec(c.timing.pre_execution_pause)} before starting` : ""}
          {c.timing.mid_task_pauses != null ? `, ${c.timing.mid_task_pauses} pause${c.timing.mid_task_pauses === 1 ? "" : "s"} over 2 s` : ""}
          <Text style={styles.meta}>  (speed and pauses feed the Alzheimer&apos;s timing model above)</Text>
        </Text>
      )}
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
            <LogoMark size={140} animate />
            <P muted>Analysing {completed.length} drawings…</P>
          </View>
        )}
      </Screen>
    );
  }

  return (
    <Screen>
      <View style={styles.summary}>
        <SummaryTile label="Parkinson's" r={report.parkinsons} icon="pulse" />
        <SummaryTile label="Alzheimer's" r={report.alzheimers} icon="bulb-outline" />
      </View>
      <NextStep pd={report.parkinsons} ad={report.alzheimers} />
      <ResultCard title="Parkinson's signs" r={report.parkinsons} />
      <ResultCard title="Alzheimer's signs" r={report.alzheimers}>
        <ClockSection c={report.clock_score} />
        <MemorySection m={report.memory_score} />
      </ResultCard>
      <View style={styles.disclaimer}>
        <Ionicons name="information-circle-outline" size={22} color={colors.accent} />
        <Text style={styles.disclaimerText}>{report.disclaimer}</Text>
      </View>
      <Text style={styles.meta}>Session {report.session_id.slice(0, 8)}</Text>
      <Button label="Start a new screening" icon="refresh" variant="secondary" onPress={() => { reset(); router.replace("/"); }} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: space.md },
  card: { backgroundColor: colors.card, borderRadius: radius.lg, padding: space.md, gap: space.sm, borderWidth: 1, borderColor: "#E7EDEF", ...shadow },
  titleRow: { flexDirection: "row", alignItems: "center", gap: space.sm, flex: 1 },
  summary: { flexDirection: "row", gap: space.sm },
  tile: { flex: 1, borderRadius: radius.lg, padding: space.md, gap: 4, backgroundColor: colors.card, borderWidth: 1, borderColor: "#E7EDEF" },
  tileLabel: { fontSize: type.small, color: colors.ink2, fontWeight: "600" },
  tileLevel: { fontSize: type.heading, fontWeight: "800" },
  bar: { height: 10, borderRadius: 5, backgroundColor: colors.line, marginTop: 2 },
  barFill: { height: 10, borderRadius: 5 },
  barMark: { position: "absolute", top: -4, width: 3, height: 18, borderRadius: 2, backgroundColor: colors.ink, marginLeft: -1 },
  secHead: { flexDirection: "row", alignItems: "center", gap: 6, marginTop: space.xs },
  cardHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: space.sm },
  pill: { paddingHorizontal: 14, paddingVertical: 6, borderRadius: 999 },
  pillText: { fontSize: type.small + 1, fontWeight: "700" },
  meta: { fontSize: type.small, color: colors.muted },
  why: { fontSize: type.small + 1, fontWeight: "700", color: colors.ink2 },
  bio: { flexDirection: "row", gap: space.sm, alignItems: "flex-start" },
  dot: { width: 10, height: 10, borderRadius: 5, marginTop: 8 },
  bioText: { flex: 1, fontSize: type.small + 1, lineHeight: 23, color: colors.ink },
  sub: { borderTopWidth: 1, borderTopColor: colors.line, paddingTop: space.sm, marginTop: space.xs, gap: space.xs },
  subTitle: { fontSize: type.small + 2, fontWeight: "700", color: colors.ink },
  subScore: { fontSize: type.small + 2, fontWeight: "700", color: colors.accent },
  note: { fontSize: type.small, color: colors.moderate },
  shareRow: { flexDirection: "row", alignItems: "center", gap: space.sm },
  shareLabel: { width: 118, fontSize: type.small + 1, fontWeight: "600", color: colors.ink },
  shareTrack: { flex: 1, height: 10, borderRadius: 5, backgroundColor: colors.line },
  shareFill: { height: 10, borderRadius: 5 },
  sharePct: { width: 58, textAlign: "right", fontSize: type.small + 1, fontWeight: "700" },
  next: { flexDirection: "row", gap: space.sm, backgroundColor: colors.card, borderRadius: radius.lg, padding: space.md, borderWidth: 1, borderColor: colors.accent, ...shadow },
  disclaimer: { flexDirection: "row", gap: space.sm, backgroundColor: colors.accentSoft, borderRadius: radius.md, padding: space.md },
  disclaimerText: { flex: 1, fontSize: type.small + 1, lineHeight: 23, color: colors.ink },
});
