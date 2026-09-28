import AsyncStorage from "@react-native-async-storage/async-storage";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { api } from "./api";
import { DEFAULT_MM_PER_DP } from "./geometry";
import { FALLBACK_TASKS } from "./tasks";
import type { Profile, Report, Task, TaskId } from "./types";

const KEY_SETTINGS = "neurolens.settings.v1";
export const DEFAULT_API_URL = "http://192.168.1.10:8000";

interface Settings {
  apiUrl: string;
  mmPerDp: number;
  calibrated: boolean;
}

interface SessionState {
  settings: Settings;
  saveSettings: (s: Partial<Settings>) => Promise<void>;
  tasks: Task[];
  refreshTasks: () => Promise<boolean>;
  profile: Profile;
  setProfile: (p: Profile) => void;
  sessionId: string | null;
  setSessionId: (id: string | null) => void;
  completed: TaskId[];
  markCompleted: (id: TaskId) => void;
  report: Report | null;
  setReport: (r: Report | null) => void;
  reset: () => void;
}

const Ctx = createContext<SessionState | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<Settings>({ apiUrl: DEFAULT_API_URL, mmPerDp: DEFAULT_MM_PER_DP, calibrated: false });
  const [tasks, setTasks] = useState<Task[]>(FALLBACK_TASKS);
  const [profile, setProfile] = useState<Profile>({ input: "finger" });
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [completed, setCompleted] = useState<TaskId[]>([]);
  const [report, setReport] = useState<Report | null>(null);

  useEffect(() => {
    AsyncStorage.getItem(KEY_SETTINGS)
      .then((raw) => raw && setSettings((s) => ({ ...s, ...JSON.parse(raw) })))
      .catch(() => {});
  }, []);

  const saveSettings = useCallback(async (patch: Partial<Settings>) => {
    const next = { ...settings, ...patch };
    setSettings(next);
    await AsyncStorage.setItem(KEY_SETTINGS, JSON.stringify(next)).catch(() => {});
  }, [settings]);

  const refreshTasks = useCallback(async () => {
    try {
      const { tasks: t } = await api.tasks(settings.apiUrl);
      setTasks([...t].sort((a, b) => a.order - b.order));
      return true;
    } catch {
      return false;
    }
  }, [settings.apiUrl]);

  const markCompleted = useCallback((id: TaskId) => setCompleted((c) => (c.includes(id) ? c : [...c, id])), []);
  const reset = useCallback(() => {
    setSessionId(null);
    setCompleted([]);
    setReport(null);
  }, []);

  const value = useMemo(() => ({
    settings, saveSettings, tasks, refreshTasks, profile, setProfile, sessionId, setSessionId,
    completed, markCompleted, report, setReport, reset,
  }), [settings, saveSettings, tasks, refreshTasks, profile, sessionId, completed, markCompleted, report, reset]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useSession() {
  const v = useContext(Ctx);
  if (!v) throw new Error("useSession must be used inside SessionProvider");
  return v;
}
