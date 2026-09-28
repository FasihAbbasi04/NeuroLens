import { useState } from "react";
import { StyleSheet, Text, TextInput } from "react-native";

import { Button } from "../components/Button";
import { H2, P, Screen } from "../components/Screen";
import { api } from "../lib/api";
import { DEFAULT_MM_PER_DP } from "../lib/geometry";
import { useSession } from "../lib/session";
import { colors, space, type } from "../lib/theme";

export default function Settings() {
  const { settings, saveSettings } = useSession();
  const [url, setUrl] = useState(settings.apiUrl);
  const [status, setStatus] = useState<{ ok: boolean; msg: string } | null>(null);

  const test = async () => {
    setStatus(null);
    await saveSettings({ apiUrl: url.trim() });
    try {
      await api.health(url.trim());
      setStatus({ ok: true, msg: "Connected to the NeuroLens server." });
    } catch (e) {
      setStatus({ ok: false, msg: (e as Error).message });
    }
  };

  return (
    <Screen>
      <H2>Server address</H2>
      <P muted>
        On the computer running the API, find its Wi-Fi IP address (ipconfig) and start the server with
        --host 0.0.0.0. Example: http://192.168.1.10:8000
      </P>
      <TextInput
        value={url}
        onChangeText={setUrl}
        autoCapitalize="none"
        autoCorrect={false}
        keyboardType="url"
        style={styles.input}
        accessibilityLabel="Server address"
      />
      <Button label="Save and test connection" onPress={test} />
      {status && <Text style={{ color: status.ok ? colors.low : colors.elevated, fontSize: type.small + 1 }}>{status.msg}</Text>}

      <H2>Screen size</H2>
      <P muted>
        {settings.calibrated
          ? `Calibrated: 1 mm = ${(1 / settings.mmPerDp).toFixed(2)} screen points.`
          : "Not calibrated yet. You will be asked before the tasks."}
      </P>
      <Button label="Reset screen calibration" variant="secondary"
        onPress={() => saveSettings({ calibrated: false, mmPerDp: DEFAULT_MM_PER_DP })} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  input: {
    minHeight: 52, borderRadius: 12, borderWidth: 1.5, borderColor: colors.line, backgroundColor: colors.card,
    paddingHorizontal: space.md, fontSize: type.body, color: colors.ink,
  },
});
