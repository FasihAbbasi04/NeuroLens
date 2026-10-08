import { useEffect, useState } from "react";
import { Animated, Easing, StyleSheet, Text, View } from "react-native";
import Svg, { Circle, Path } from "react-native-svg";

import { MARK } from "../lib/logoPaths";
import { colors } from "../lib/theme";

const ACircle = Animated.createAnimatedComponent(Circle);
const APath = Animated.createAnimatedComponent(Path);
const L = MARK.lengths;

/**
 * The NeuroLens mark: a lens whose hand-drawn spiral leaves through the rim and branches like a neuron.
 * With `animate`, it draws itself (ring, spiral, handle, branches, nodes) in about 1.8 s, then calls `onDone`.
 */
export function LogoMark({ size = 96, animate = false, onDone }: { size?: number; animate?: boolean; onDone?: () => void }) {
  const [p] = useState(() => new Animated.Value(animate ? 0 : 1));

  useEffect(() => {
    if (!animate) return;
    const anim = Animated.timing(p, { toValue: 1, duration: 1800, easing: Easing.inOut(Easing.cubic), useNativeDriver: false });
    anim.start(({ finished }) => { if (finished) onDone?.(); });
    return () => anim.stop();
  }, [animate, p, onDone]);

  const draw = (from: number, to: number, length: number) =>
    p.interpolate({ inputRange: [from, to], outputRange: [length, 0], extrapolate: "clamp" });
  const fade = (from: number, to: number) => p.interpolate({ inputRange: [from, to], outputRange: [0, 1], extrapolate: "clamp" });

  return (
    <Svg width={size} height={size} viewBox="0 0 220 220" accessibilityLabel="NeuroLens logo">
      <ACircle cx={MARK.lens.cx} cy={MARK.lens.cy} r={MARK.lens.r} fill={colors.accentSoft} opacity={fade(0, 0.15)} />
      <APath d={MARK.spiral} fill="none" stroke={colors.stroke} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round"
        strokeDasharray={`${L.spiral} ${L.spiral}`} strokeDashoffset={draw(0.3, 0.8, L.spiral)} />
      <ACircle cx={MARK.lens.cx} cy={MARK.lens.cy} r={MARK.lens.r} fill="none" stroke={colors.accent} strokeWidth={11}
        strokeDasharray={`${L.ring} ${L.ring}`} strokeDashoffset={draw(0.05, 0.45, L.ring)}
        transform={`rotate(-90 ${MARK.lens.cx} ${MARK.lens.cy})`} />
      <APath d={MARK.glint} fill="none" stroke="#FFFFFF" strokeWidth={6} strokeLinecap="round" opacity={fade(0.92, 1)} />
      <APath d={MARK.handle} stroke={colors.accent} strokeWidth={15} strokeLinecap="round"
        strokeDasharray={`${L.handle} ${L.handle}`} strokeDashoffset={draw(0.75, 0.86, L.handle)} />
      {MARK.branches.map((d, i) => (
        <APath key={d} d={d} stroke={colors.accent} strokeWidth={6} strokeLinecap="round"
          strokeDasharray={`${L.branch} ${L.branch}`} strokeDashoffset={draw(0.84 + i * 0.02, 0.94 + i * 0.02, L.branch)} />
      ))}
      {MARK.nodes.map(([cx, cy], i) => (
        <ACircle key={`n${i}`} cx={cx} cy={cy} r={7} fill={colors.stroke} opacity={fade(0.9 + i * 0.02, 0.96 + i * 0.02)} />
      ))}
    </Svg>
  );
}

/** "NeuroLens" wordmark in the brand colours. */
export function Wordmark({ size = 28 }: { size?: number }) {
  return (
    <Text style={[styles.word, { fontSize: size }]} accessibilityRole="header">
      Neuro<Text style={{ color: colors.accent }}>Lens</Text>
    </Text>
  );
}

/** Mark and wordmark side by side, for headers. */
export function Brand({ size = 34 }: { size?: number }) {
  return (
    <View style={styles.brand}>
      <LogoMark size={size} />
      <Wordmark size={size * 0.6} />
    </View>
  );
}

const styles = StyleSheet.create({
  word: { fontWeight: "800", color: colors.ink, letterSpacing: -0.5 },
  brand: { flexDirection: "row", alignItems: "center", gap: 8 },
});
