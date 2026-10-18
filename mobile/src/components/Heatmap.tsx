import { StyleSheet, Text, View } from "react-native";
import Svg, { Circle, Line } from "react-native-svg";

import { colors, space, type } from "../lib/theme";
import type { HeatmapData } from "../lib/types";

const TASK_TITLES: Record<string, string> = {
  spiral: "Spiral", wave: "Wave", lines_repeat: "Back-and-forth line", clock: "Clock",
};

/** Blend from the calm template grey to the alert red as intensity goes 0 -> 1. */
function heat(i: number): string {
  const a = [0x9a, 0xa5, 0xb1], b = [0xd1, 0x43, 0x43];
  const c = a.map((v, k) => Math.round(v + (b[k] - v) * Math.min(1, Math.max(0, i))));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}

/** The user's own drawing, coloured where the risk-raising signs were found; circles mark pauses. */
export function Heatmap({ h, size = 150 }: { h: HeatmapData; size?: number }) {
  if (h.points.length < 2) return null;
  const xs = h.points.map((p) => p[0]), ys = h.points.map((p) => p[1]);
  const minX = Math.min(...xs), minY = Math.min(...ys);
  const span = Math.max(Math.max(...xs) - minX, Math.max(...ys) - minY, 1);
  const pad = 8, k = (size - 2 * pad) / span;
  const X = (x: number) => pad + (x - minX) * k, Y = (y: number) => pad + (y - minY) * k;
  const segs = [], glow = [];
  for (let i = 1; i < h.points.length; i++) {
    const p = h.points[i - 1], q = h.points[i];
    if (p[3] !== q[3]) continue;                      // different strokes: do not join
    const deep = Math.max(p[4] ?? 0, q[4] ?? 0);     // hybrid model: where the deep network reacted
    if (deep > 0.5) glow.push(<Line key={`g${i}`} x1={X(p[0])} y1={Y(p[1])} x2={X(q[0])} y2={Y(q[1])}
      stroke={colors.stroke} strokeOpacity={0.25 + 0.35 * deep} strokeWidth={9} strokeLinecap="round" />);
    segs.push(<Line key={i} x1={X(p[0])} y1={Y(p[1])} x2={X(q[0])} y2={Y(q[1])}
      stroke={heat(Math.max(p[2], q[2]))} strokeWidth={q[2] > 0.5 ? 3.5 : 2} strokeLinecap="round" />);
  }
  return (
    <View style={styles.tile} accessible accessibilityLabel={`${TASK_TITLES[h.task] ?? h.task}: ${Math.round(h.hot_share * 100)}% highlighted`}>
      <Svg width={size} height={size}>
        {glow}
        {segs}
        {h.pauses.map((p, i) => (
          <Circle key={`p${i}`} cx={X(p[0])} cy={Y(p[1])} r={Math.min(10, 3 + p[2] * 2)} fill="none" stroke={colors.moderate} strokeWidth={2} />
        ))}
      </Svg>
      <Text style={styles.caption}>{TASK_TITLES[h.task] ?? h.task}</Text>
    </View>
  );
}

export function HeatmapRow({ maps }: { maps?: HeatmapData[] }) {
  if (!maps?.length) return null;
  return (
    <View style={{ gap: space.xs }}>
      <Text style={styles.why}>Where in your drawings</Text>
      <View style={styles.row}>{maps.map((h) => <Heatmap key={h.task} h={h} />)}</View>
      <Text style={styles.legend}>
        Red: parts of the line behind the signs that raised the estimate. Orange circles: pauses.
        {maps.some((h) => h.deep_share != null) ? " Blue shading: where the deep movement model reacted most." : ""}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: "row", flexWrap: "wrap", gap: space.sm },
  tile: { alignItems: "center", backgroundColor: "#FFFFFF", borderRadius: 12, borderWidth: 1, borderColor: colors.line },
  caption: { fontSize: type.small, color: colors.ink2, paddingBottom: 6 },
  why: { fontSize: type.small + 1, fontWeight: "700", color: colors.ink2, marginTop: space.xs },
  legend: { fontSize: type.small, color: colors.muted },
});
