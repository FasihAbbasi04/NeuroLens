import type { GestureResponderEvent } from "react-native";

import type { Point } from "./types";

/**
 * Records raw touch samples for one drawing task.
 * Points are [x_mm, y_mm, t_ms, pen]: millimetres from the canvas top-left, milliseconds since the
 * first touch (from the OS event timestamp), pen 1 while touching and 0 at each lift.
 */
export class StrokeRecorder {
  points: Point[] = [];
  paths: string[] = [];        // SVG path per stroke, in screen points, for display only
  strokes = 0;
  private origin = { x: 0, y: 0 };      // canvas top-left in window coordinates
  private frame: number | null = null;  // pending requestAnimationFrame for redraw
  private t0: number | null = null;
  private shownAt = 0;
  private firstTouchAt: number | null = null;

  setOrigin(x: number, y: number) {
    this.origin = { x, y };
  }

  /** Coalesce redraws to one per animation frame. */
  scheduleRedraw(draw: (paths: string[]) => void) {
    if (this.frame != null) return;
    this.frame = requestAnimationFrame(() => {
      this.frame = null;
      draw(this.paths.slice());
    });
  }

  markShown(now: number) {
    this.shownAt = now;
  }

  private sample(e: GestureResponderEvent, pen: 0 | 1, mmPerDp: number) {
    const ne = e.nativeEvent;
    const xDp = ne.pageX - this.origin.x;
    const yDp = ne.pageY - this.origin.y;
    const ts = typeof ne.timestamp === "number" && ne.timestamp > 0 ? ne.timestamp : Date.now();
    if (this.t0 == null) this.t0 = ts;
    this.points.push([xDp * mmPerDp, yDp * mmPerDp, ts - this.t0, pen]);
    return { xDp, yDp };
  }

  begin(e: GestureResponderEvent, mmPerDp: number) {
    if (this.firstTouchAt == null) this.firstTouchAt = Date.now();
    const { xDp, yDp } = this.sample(e, 1, mmPerDp);
    this.paths.push(`M${xDp.toFixed(1)},${yDp.toFixed(1)}`);
  }

  move(e: GestureResponderEvent, mmPerDp: number) {
    const { xDp, yDp } = this.sample(e, 1, mmPerDp);
    this.paths[this.paths.length - 1] += ` L${xDp.toFixed(1)},${yDp.toFixed(1)}`;
  }

  end(e: GestureResponderEvent, mmPerDp: number) {
    this.sample(e, 0, mmPerDp);
    this.strokes += 1;
  }

  firstTouchLatencyMs(): number | null {
    return this.firstTouchAt == null ? null : this.firstTouchAt - this.shownAt;
  }

  reset(now: number) {
    this.points = [];
    this.paths = [];
    this.strokes = 0;
    this.t0 = null;
    this.firstTouchAt = null;
    this.shownAt = now;
  }
}
