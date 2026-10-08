import { router, Stack, useLocalSearchParams } from "expo-router";
import { useEffect, useRef, useState } from "react";
import { ActivityIndicator, PixelRatio, Platform, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import Ionicons from "@expo/vector-icons/Ionicons";

import { Button, IconBadge } from "../../components/Button";
import { Card } from "../../components/Card";
import { DrawingCanvas, MemoryShapes, type CanvasHandle } from "../../components/DrawingCanvas";
import { P } from "../../components/Screen";
import { api } from "../../lib/api";
import { templateScale } from "../../lib/geometry";
import { useSession } from "../../lib/session";
import { colors, space, type } from "../../lib/theme";
import type { TaskId } from "../../lib/types";

type Phase = "intro" | "view" | "draw" | "sending" | "retry";

const TASK_ICON: Record<TaskId, React.ComponentProps<typeof Ionicons>["name"]> = {
  spiral: "aperture-outline", wave: "pulse-outline", lines: "reorder-three-outline",
  lines_repeat: "swap-horizontal-outline", clock: "time-outline", memory: "shapes-outline",
};

export default function TaskScreen() {
  const { id } = useLocalSearchParams<{ id: TaskId }>();
  // A fresh runner per task, so every task starts from its intro with empty state.
  return <TaskRunner key={id} id={id} />;
}

function TaskRunner({ id }: { id: TaskId }) {
  const { tasks, settings, sessionId, markCompleted, profile } = useSession();
  const { width: sw, height: sh } = useWindowDimensions();
  const idx = tasks.findIndex((t) => t.id === id);
  const task = tasks[idx];
  const [phase, setPhase] = useState<Phase>("intro");
  const [issues, setIssues] = useState<string[]>([]);
  const [strokes, setStrokes] = useState(0);
  const [countdown, setCountdown] = useState(0);
  const canvas = useRef<CanvasHandle>(null);

  const canvasW = sw - 2 * space.md;
  // The vertical wave (114 mm tall in ParkinsonHW) gets as much height as the screen allows.
  const canvasH = task?.template.type === "vertical_wave" ? sh - 250 : Math.min(canvasW * 1.15, sh - 300);

  // Memory task: count down while the shapes are shown, then hide them.
  useEffect(() => {
    if (phase !== "view") return;
    const timer = setInterval(() => setCountdown((c) => Math.max(c - 1, 0)), 1000);
    return () => clearInterval(timer);
  }, [phase]);
  useEffect(() => {
    if (phase === "view" && countdown === 0) {
      const t = setTimeout(() => setPhase("draw"), 0);
      return () => clearTimeout(t);
    }
  }, [phase, countdown]);

  const startTask = () => {
    if (task.template.type === "shapes") {
      setCountdown(task.template.view_seconds);
      setPhase("view");
    } else {
      setPhase("draw");
    }
  };

  if (!task || !sessionId) {
    return (
      <SafeAreaView style={styles.safe}>
        <View style={styles.pad}>
          <P>This session has ended. Please start again.</P>
          <Button label="Back to start" onPress={() => router.replace("/")} />
        </View>
      </SafeAreaView>
    );
  }

  const goNext = () => {
    const next = tasks[idx + 1];
    if (next) router.replace({ pathname: "/task/[id]", params: { id: next.id } });
    else router.replace("/results");
  };

  const submit = async () => {
    const pts = canvas.current?.points() ?? [];
    setPhase("sending");
    try {
      const q = await api.uploadTask(settings.apiUrl, sessionId, task.id, {
        points: pts,
        t_task_start_ms: 0,
        device: {
          model: `${Platform.OS} ${Platform.Version}`,
          os: Platform.OS,
          screen_px: [Math.round(sw * PixelRatio.get()), Math.round(sh * PixelRatio.get())],
          dpi: [PixelRatio.get() * 25.4 / settings.mmPerDp, PixelRatio.get() * 25.4 / settings.mmPerDp],
          input: profile.input ?? "finger",
        },
        events: [
          { type: "first_touch_latency_ms", value: canvas.current?.firstTouchLatencyMs() ?? null },
          { type: "calibrated", value: settings.calibrated },
          { type: "mm_per_dp", value: settings.mmPerDp },
          { type: "canvas_mm", value: [canvasW * settings.mmPerDp, canvasH * settings.mmPerDp] },
          { type: "template_scale", value: templateScale(task.template, canvasW * settings.mmPerDp, canvasH * settings.mmPerDp) },
        ],
      });
      if (q.accepted) {
        markCompleted(task.id);
        goNext();
      } else {
        setIssues(q.issues);
        setPhase("retry");
      }
    } catch (e) {
      setIssues([(e as Error).message]);
      setPhase("retry");
    }
  };

  const title = `${idx + 1} of ${tasks.length}: ${task.title}`;
  const isPD = task.model === "PD";
  const tagColor = isPD ? colors.accent : colors.stroke;
  const tagBg = isPD ? colors.accentSoft : colors.blueSoft;

  return (
    <SafeAreaView style={styles.safe} edges={["bottom", "left", "right"]}>
      <Stack.Screen options={{ title }} />
      <View style={styles.progress}>
        {tasks.map((t, k) => (
          <View key={t.id} style={[styles.seg, k < idx && styles.segDone, k === idx && styles.segNow]} />
        ))}
      </View>

      {phase === "intro" && (
        <View style={styles.pad}>
          <Card style={{ alignItems: "flex-start", gap: space.md, padding: space.lg }}>
            <View style={styles.introHead}>
              <IconBadge name={TASK_ICON[task.id]} size={64} color={tagColor} bg={tagBg} />
              <View style={[styles.tag, { backgroundColor: tagBg }]}>
                <Text style={[styles.tagText, { color: tagColor }]}>{isPD ? "Parkinson's task" : "Alzheimer's task"}</Text>
              </View>
            </View>
            <Text style={styles.taskTitle}>{task.title}</Text>
            <Text style={styles.instruction}>{task.instruction}</Text>
            <View style={styles.meta}>
              <Ionicons name="time-outline" size={18} color={colors.ink2} />
              <Text style={styles.metaText}>About {task.minutes} minute{task.minutes > 1 ? "s" : ""}</Text>
            </View>
          </Card>
          <View style={styles.tip}>
            <Ionicons name="bulb-outline" size={20} color={colors.moderate} />
            <Text style={styles.tipText}>Rest your hand on the table if it helps. Go at your normal pace.</Text>
          </View>
          <View style={{ flex: 1 }} />
          <Button label={task.template.type === "shapes" ? "Show me the shapes" : "I'm ready"} icon="arrow-forward"
            onPress={startTask} />
          <Button label="Skip this task" variant="ghost" onPress={goNext} />
        </View>
      )}

      {phase === "view" && (
        <View style={styles.pad}>
          <Text style={styles.instruction}>Remember these shapes and where they are.</Text>
          <MemoryShapes mmPerDp={settings.mmPerDp} width={canvasW} height={canvasH} />
          <View style={styles.timer}>
            <Ionicons name="hourglass-outline" size={22} color={colors.accent} />
            <Text style={styles.countdown}>{countdown} s</Text>
          </View>
        </View>
      )}

      {(phase === "draw" || phase === "sending" || phase === "retry") && (
        <View style={styles.pad}>
          <Text style={styles.hint} numberOfLines={3}>{task.instruction}</Text>
          <DrawingCanvas
            key={`${task.id}-${phase === "draw" ? "d" : "x"}`}
            ref={canvas}
            template={task.template}
            mmPerDp={settings.mmPerDp}
            width={canvasW}
            height={canvasH}
            showTemplate={task.template.type !== "shapes"}
            onStrokeEnd={setStrokes}
          />
          {phase === "retry" && (
            <View style={styles.issues}>
              {issues.map((m, i) => <Text key={i} style={styles.issueText}>{m}</Text>)}
            </View>
          )}
          <View style={styles.actions}>
            {phase === "sending" ? <ActivityIndicator size="large" color={colors.accent} style={{ flex: 1 }} /> : (
              <>
                <Button label={phase === "retry" ? "Try again" : "Clear"} variant="secondary" style={{ flex: 1 }}
                  onPress={() => { canvas.current?.clear(); setStrokes(0); setPhase("draw"); }} />
                <Button label="Done" icon="checkmark" style={{ flex: 2 }} disabled={strokes === 0 || phase === "retry"} onPress={submit} />
              </>
            )}
          </View>
        </View>
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.bg },
  pad: { flex: 1, padding: space.md, gap: space.md },
  progress: { flexDirection: "row", gap: 5, paddingHorizontal: space.md, paddingTop: 4, paddingBottom: 2 },
  seg: { flex: 1, height: 6, borderRadius: 3, backgroundColor: colors.line },
  segDone: { backgroundColor: colors.accent },
  segNow: { backgroundColor: "#7FB8B3" },
  introHead: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", alignSelf: "stretch" },
  tag: { borderRadius: 999, paddingHorizontal: 12, paddingVertical: 6 },
  tagText: { fontSize: 13, fontWeight: "700" },
  taskTitle: { fontSize: type.title, fontWeight: "800", color: colors.ink, letterSpacing: -0.3 },
  meta: { flexDirection: "row", alignItems: "center", gap: 6 },
  metaText: { fontSize: type.small, color: colors.ink2 },
  tip: { flexDirection: "row", gap: space.sm, alignItems: "center", backgroundColor: colors.moderateBg, borderRadius: 14, padding: space.md },
  tipText: { flex: 1, fontSize: type.small + 1, lineHeight: 22, color: colors.ink },
  timer: { flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 8, alignSelf: "center", backgroundColor: colors.accentSoft, borderRadius: 999, paddingHorizontal: 22, paddingVertical: 8 },
  instruction: { fontSize: type.body, lineHeight: 26, fontWeight: "500", color: colors.ink },
  hint: { fontSize: type.small + 1, lineHeight: 22, color: colors.ink2 },
  countdown: { fontSize: 30, fontWeight: "800", color: colors.accent, textAlign: "center" },
  actions: { flexDirection: "row", gap: space.sm },
  issues: { backgroundColor: colors.moderateBg, borderRadius: 12, padding: space.sm, gap: 4 },
  issueText: { color: colors.moderate, fontSize: type.small + 1 },
});
