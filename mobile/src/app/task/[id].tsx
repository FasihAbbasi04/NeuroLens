import { router, Stack, useLocalSearchParams } from "expo-router";
import { useEffect, useRef, useState } from "react";
import { ActivityIndicator, PixelRatio, Platform, StyleSheet, Text, useWindowDimensions, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { Button } from "../../components/Button";
import { DrawingCanvas, MemoryShapes, type CanvasHandle } from "../../components/DrawingCanvas";
import { P } from "../../components/Screen";
import { api } from "../../lib/api";
import { templateScale } from "../../lib/geometry";
import { useSession } from "../../lib/session";
import { colors, space, type } from "../../lib/theme";
import type { TaskId } from "../../lib/types";

type Phase = "intro" | "view" | "draw" | "sending" | "retry";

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

  return (
    <SafeAreaView style={styles.safe} edges={["bottom", "left", "right"]}>
      <Stack.Screen options={{ title }} />
      <View style={styles.progress}><View style={[styles.progressFill, { width: `${(idx / tasks.length) * 100}%` }]} /></View>

      {phase === "intro" && (
        <View style={styles.pad}>
          <Text style={styles.instruction}>{task.instruction}</Text>
          <P muted>About {task.minutes} minute{task.minutes > 1 ? "s" : ""}. Rest your hand on the table if it helps. Go at your normal pace.</P>
          <View style={{ flex: 1 }} />
          <Button label={task.template.type === "shapes" ? "Show me the shapes" : "I'm ready"}
            onPress={startTask} />
          <Button label="Skip this task" variant="ghost" onPress={goNext} />
        </View>
      )}

      {phase === "view" && (
        <View style={styles.pad}>
          <Text style={styles.instruction}>Remember these shapes and where they are.</Text>
          <MemoryShapes mmPerDp={settings.mmPerDp} width={canvasW} height={canvasH} />
          <Text style={styles.countdown}>{countdown} s</Text>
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
                <Button label="Done" style={{ flex: 2 }} disabled={strokes === 0 || phase === "retry"} onPress={submit} />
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
  progress: { height: 6, backgroundColor: colors.line },
  progressFill: { height: 6, backgroundColor: colors.accent },
  instruction: { fontSize: type.heading, lineHeight: 30, fontWeight: "600", color: colors.ink },
  hint: { fontSize: type.small + 1, lineHeight: 22, color: colors.ink2 },
  countdown: { fontSize: 40, fontWeight: "700", color: colors.accent, textAlign: "center" },
  actions: { flexDirection: "row", gap: space.sm },
  issues: { backgroundColor: colors.moderateBg, borderRadius: 12, padding: space.sm, gap: 4 },
  issueText: { color: colors.moderate, fontSize: type.small + 1 },
});
