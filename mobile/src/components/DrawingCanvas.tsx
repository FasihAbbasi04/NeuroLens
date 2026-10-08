import { forwardRef, useCallback, useEffect, useImperativeHandle, useMemo, useRef, useState } from "react";
import { PanResponder, StyleSheet, View } from "react-native";
import Svg, { Circle, Path, Polyline, Rect } from "react-native-svg";

import { memoryShapes, templateDots, templatePaths, templateScale } from "../lib/geometry";
import { StrokeRecorder } from "../lib/recorder";
import { colors } from "../lib/theme";
import type { Point, Template } from "../lib/types";

export interface CanvasHandle {
  /** Raw samples in mm and ms since the first touch; pen 0 marks a lift. */
  points: () => Point[];
  /** Milliseconds between the canvas appearing and the first touch (planning time). */
  firstTouchLatencyMs: () => number | null;
  clear: () => void;
  strokeCount: () => number;
}

interface Props {
  template: Template;
  mmPerDp: number;
  width: number;
  height: number;
  showTemplate?: boolean;
  onStrokeEnd?: (strokes: number) => void;
}

export const DrawingCanvas = forwardRef<CanvasHandle, Props>(function DrawingCanvas(
  { template, mmPerDp, width, height, showTemplate = true, onStrokeEnd },
  ref,
) {
  const [rec] = useState(() => new StrokeRecorder());
  const [paths, setPaths] = useState<string[]>([]);
  const viewRef = useRef<View>(null);

  useEffect(() => { rec.markShown(Date.now()); }, [rec]);

  const redraw = useCallback(() => rec.scheduleRedraw(setPaths), [rec]);

  const responder = useMemo(() => PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: () => true,
    onPanResponderTerminationRequest: () => false,
    onPanResponderGrant: (e) => { rec.begin(e, mmPerDp); redraw(); },
    onPanResponderMove: (e) => { rec.move(e, mmPerDp); redraw(); },
    onPanResponderRelease: (e) => { rec.end(e, mmPerDp); onStrokeEnd?.(rec.strokes); },
    onPanResponderTerminate: (e) => { rec.end(e, mmPerDp); onStrokeEnd?.(rec.strokes); },
  }), [rec, mmPerDp, redraw, onStrokeEnd]);

  useImperativeHandle(ref, () => ({
    points: () => rec.points.slice(),
    firstTouchLatencyMs: () => rec.firstTouchLatencyMs(),
    clear: () => { rec.reset(Date.now()); setPaths([]); },
    strokeCount: () => rec.strokes,
  }), [rec]);

  const onLayout = () => {
    viewRef.current?.measureInWindow((x, y) => rec.setOrigin(x, y));
  };

  // Template geometry: mm around the canvas centre -> dp.
  const cx = width / 2, cy = height / 2;
  const scale = templateScale(template, width * mmPerDp, height * mmPerDp);
  const toDp = (v: number) => (v * scale) / mmPerDp;
  const lines = showTemplate ? templatePaths(template) : [];
  const dots = showTemplate ? templateDots(template) : [];

  return (
    <View ref={viewRef} onLayout={onLayout} style={[styles.canvas, { width, height }]} {...responder.panHandlers}>
      <Svg width={width} height={height} pointerEvents="none">
        {lines.map((poly, i) => (
          <Polyline key={i} points={poly.map((p) => `${cx + toDp(p.x)},${cy + toDp(p.y)}`).join(" ")}
            fill="none" stroke={colors.template} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" />
        ))}
        {dots.map((d, i) => <Circle key={`d${i}`} cx={cx + toDp(d.x)} cy={cy + toDp(d.y)} r={9} fill={colors.ink2} />)}
        {paths.map((d, i) => (
          <Path key={`s${i}`} d={d} fill="none" stroke={colors.stroke} strokeWidth={3.5} strokeLinecap="round" strokeLinejoin="round" />
        ))}
      </Svg>
    </View>
  );
});

/** The five shapes shown during the memory task's viewing phase. */
export function MemoryShapes({ mmPerDp, width, height }: { mmPerDp: number; width: number; height: number }) {
  const cx = width / 2, cy = height / 2;
  const d = (v: number) => v / mmPerDp;
  return (
    <View style={[styles.canvas, { width, height }]}>
      <Svg width={width} height={height}>
        {memoryShapes().map((s, i) => {
          const x = cx + d(s.x), y = cy + d(s.y), r = d(s.size) / 2;
          const common = { fill: "none", stroke: colors.ink, strokeWidth: 3 } as const;
          switch (s.kind) {
            case "circle": return <Circle key={i} {...common} cx={x} cy={y} r={r} />;
            case "square": return <Rect key={i} {...common} x={x - r} y={y - r} width={2 * r} height={2 * r} />;
            case "triangle": return <Polyline key={i} {...common} points={`${x},${y - r} ${x + r},${y + r} ${x - r},${y + r} ${x},${y - r}`} />;
            case "diamond": return <Polyline key={i} {...common} points={`${x},${y - r} ${x + r},${y} ${x},${y + r} ${x - r},${y} ${x},${y - r}`} />;
            default: return <Path key={i} {...common} d={`M${x - r},${y} L${x + r},${y} M${x},${y - r} L${x},${y + r}`} />;
          }
        })}
      </Svg>
    </View>
  );
}

const styles = StyleSheet.create({
  canvas: {
    backgroundColor: "#FFFFFF",
    borderRadius: 20,
    borderWidth: 1,
    borderColor: "#E2E9EB",
    overflow: "hidden",
    alignSelf: "center",
    shadowColor: "#15222B", shadowOpacity: 0.07, shadowRadius: 14, shadowOffset: { width: 0, height: 6 }, elevation: 3,
  },
});
