// Calm clinical palette, large type and big touch targets for older users.
export const colors = {
  bg: "#F4F7F7",
  card: "#FFFFFF",
  ink: "#15222B",
  ink2: "#4A5863",
  muted: "#7A8791",
  line: "#D8E0E3",
  accent: "#0E6B66",
  accentSoft: "#E1F1EF",
  template: "#B9C7CC",
  stroke: "#1F4E9C",
  low: "#2E7D4F",
  lowBg: "#E3F3E9",
  moderate: "#9A6212",
  moderateBg: "#FBF0DC",
  elevated: "#B23A3A",
  elevatedBg: "#FBE6E4",
  blueSoft: "#E6EDF8",
  hero: "#EAF4F2",
};

export const radius = { sm: 10, md: 16, lg: 22, pill: 999 };

/** Soft card shadow (iOS/web) with matching Android elevation. */
export const shadow = {
  shadowColor: "#15222B",
  shadowOpacity: 0.08,
  shadowRadius: 14,
  shadowOffset: { width: 0, height: 6 },
  elevation: 3,
} as const;

export const type = {
  title: 28,
  heading: 22,
  body: 18,
  small: 15,
};

export const space = { xs: 6, sm: 10, md: 16, lg: 24, xl: 32 };

export const MIN_TOUCH = 52;
