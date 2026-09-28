import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { SessionProvider } from "../lib/session";
import { colors } from "../lib/theme";

export default function RootLayout() {
  return (
    <SafeAreaProvider>
      <SessionProvider>
        <StatusBar style="dark" />
        <Stack
          screenOptions={{
            headerStyle: { backgroundColor: colors.bg },
            headerTintColor: colors.ink,
            headerTitleStyle: { fontWeight: "700" },
            contentStyle: { backgroundColor: colors.bg },
            headerShadowVisible: false,
          }}
        >
          <Stack.Screen name="index" options={{ title: "NeuroLens" }} />
          <Stack.Screen name="profile" options={{ title: "About you" }} />
          <Stack.Screen name="calibrate" options={{ title: "Screen size check" }} />
          <Stack.Screen name="task/[id]" options={{ title: "Task", gestureEnabled: false }} />
          <Stack.Screen name="results" options={{ title: "Your results", headerBackVisible: false, gestureEnabled: false }} />
          <Stack.Screen name="settings" options={{ title: "Settings" }} />
        </Stack>
      </SessionProvider>
    </SafeAreaProvider>
  );
}
