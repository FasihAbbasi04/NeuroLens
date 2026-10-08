import Ionicons from "@expo/vector-icons/Ionicons";
import type { ComponentProps } from "react";
import { Pressable, StyleSheet, Text, View, type ViewStyle } from "react-native";

import { MIN_TOUCH, colors, radius, shadow, type } from "../lib/theme";

type IconName = ComponentProps<typeof Ionicons>["name"];

interface Props {
  label: string;
  onPress: () => void;
  variant?: "primary" | "secondary" | "ghost";
  icon?: IconName;
  disabled?: boolean;
  style?: ViewStyle;
}

export function Button({ label, onPress, variant = "primary", icon, disabled, style }: Props) {
  const fg = variant === "primary" ? "#fff" : colors.accent;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ disabled }}
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [
        styles.base,
        variant === "primary" && styles.primary,
        variant === "secondary" && styles.secondary,
        variant === "ghost" && styles.ghost,
        disabled && styles.disabled,
        pressed && !disabled && { transform: [{ scale: 0.98 }], opacity: 0.92 },
        style,
      ]}
    >
      <View style={styles.inner}>
        <Text style={[styles.label, { color: fg }]}>{label}</Text>
        {icon && <Ionicons name={icon} size={20} color={fg} />}
      </View>
    </Pressable>
  );
}

export function Chip({ label, selected, onPress }: { label: string; selected: boolean; onPress: () => void }) {
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[styles.chip, selected && styles.chipOn]}
    >
      <Text style={[styles.chipLabel, selected && { color: "#fff", fontWeight: "600" }]}>{label}</Text>
    </Pressable>
  );
}

/** A round tinted badge holding an icon, used for list items and section headers. */
export function IconBadge({ name, color = colors.accent, bg = colors.accentSoft, size = 40 }: { name: IconName; color?: string; bg?: string; size?: number }) {
  return (
    <View style={{ width: size, height: size, borderRadius: size / 2, backgroundColor: bg, alignItems: "center", justifyContent: "center" }}>
      <Ionicons name={name} size={size * 0.5} color={color} />
    </View>
  );
}

const styles = StyleSheet.create({
  base: { minHeight: MIN_TOUCH, borderRadius: radius.md, paddingHorizontal: 22, alignItems: "center", justifyContent: "center" },
  inner: { flexDirection: "row", alignItems: "center", gap: 8 },
  primary: { backgroundColor: colors.accent, ...shadow, shadowColor: colors.accent, shadowOpacity: 0.25 },
  secondary: { backgroundColor: colors.accentSoft },
  ghost: { backgroundColor: "transparent" },
  disabled: { opacity: 0.4 },
  label: { fontSize: type.body, fontWeight: "700" },
  chip: {
    minHeight: 46, paddingHorizontal: 18, borderRadius: radius.pill, borderWidth: 1.5, borderColor: colors.line,
    backgroundColor: colors.card, justifyContent: "center",
  },
  chipOn: { backgroundColor: colors.accent, borderColor: colors.accent },
  chipLabel: { fontSize: type.small + 1, color: colors.ink },
});
