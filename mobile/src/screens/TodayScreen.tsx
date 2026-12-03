import { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  FlatList,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { ApiError, Task, createTask, listTasks, updateTask } from "../api";
import { Lang, StringKey, otherLang, t } from "../i18n";
import { clearToken } from "../store";
import { useTheme } from "../theme";

type Props = {
  token: string;
  lang: Lang;
  setLang: (lang: Lang) => void;
  onLogout: () => void;
};

/** Local-date ISO string (YYYY-MM-DD), avoiding the UTC day-shift. */
function localISO(): string {
  const now = new Date();
  const shifted = new Date(now.getTime() - now.getTimezoneOffset() * 60000);
  return shifted.toISOString().slice(0, 10);
}

export default function TodayScreen({ token, lang, setLang, onLogout }: Props) {
  const theme = useTheme();
  const rtl = lang === "fa";
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<StringKey | null>(null);
  const [newTitle, setNewTitle] = useState("");
  const [busyIds, setBusyIds] = useState<number[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const all = await listTasks(token);
      const today = localISO();
      setTasks(all.filter((task) => task.date === today));
    } catch (err) {
      setError(err instanceof ApiError && err.status === 0 ? "networkError" : "loadFailed");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    load();
  }, [load]);

  async function toggle(task: Task) {
    if (busyIds.includes(task.id)) return;
    const done = task.status === "done";
    const next = done ? "todo" : "done";
    setTasks((prev) =>
      prev.map((item) => (item.id === task.id ? { ...item, status: next } : item)),
    );
    setBusyIds((prev) => [...prev, task.id]);
    try {
      await updateTask(token, task.id, { status: next });
    } catch {
      setTasks((prev) =>
        prev.map((item) => (item.id === task.id ? { ...item, status: task.status } : item)),
      );
    } finally {
      setBusyIds((prev) => prev.filter((id) => id !== task.id));
    }
  }

  async function add() {
    const title = newTitle.trim();
    if (!title) return;
    try {
      const created = await createTask(token, { title, date: localISO() });
      setTasks((prev) => [created, ...prev]);
      setNewTitle("");
    } catch (err) {
      setError(err instanceof ApiError && err.status === 0 ? "networkError" : "addFailed");
    }
  }

  async function logout() {
    await clearToken();
    onLogout();
  }

  const align = rtl ? "right" : "left";
  const doneCount = tasks.filter((task) => task.status === "done").length;

  return (
    <View style={[styles.flex, { backgroundColor: theme.bg }]}>
      <View style={[styles.header, { borderBottomColor: theme.border }]}>
        <View style={styles.headerText}>
          <Text style={[styles.title, { color: theme.text }]}>{t(lang, "today")}</Text>
          <Text style={[styles.count, { color: theme.faint }]}>
            {doneCount}/{tasks.length} {t(lang, "taskCount")}
          </Text>
        </View>
        <Pressable
          style={[styles.langBtn, { borderColor: theme.border }]}
          onPress={() => setLang(otherLang(lang))}
        >
          <Text style={[styles.langText, { color: theme.primary }]}>
            {rtl ? "English" : "فارسی"}
          </Text>
        </Pressable>
        <Pressable style={styles.logoutBtn} onPress={logout}>
          <Text style={[styles.logoutText, { color: "#c2452d" }]}>{t(lang, "logout")}</Text>
        </Pressable>
      </View>

      <View style={styles.addRow}>
        <TextInput
          style={[styles.addInput, { borderColor: theme.border, color: theme.text, backgroundColor: theme.card, textAlign: align }]}
          placeholder={t(lang, "addPlaceholder")}
          placeholderTextColor={theme.faint}
          value={newTitle}
          onChangeText={setNewTitle}
          onSubmitEditing={add}
        />
        <Pressable
          style={[styles.addBtn, { backgroundColor: theme.primary, opacity: newTitle.trim() ? 1 : 0.5 }]}
          onPress={add}
        >
          <Text style={[styles.addBtnText, { color: theme.primaryText }]}>{t(lang, "add")}</Text>
        </Pressable>
      </View>

      {error ? <Text style={styles.errorText}>{t(lang, error)}</Text> : null}

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={theme.primary} />
          <Text style={[styles.faintText, { color: theme.faint }]}>{t(lang, "loading")}</Text>
        </View>
      ) : (
        <FlatList
          data={tasks}
          keyExtractor={(item) => String(item.id)}
          contentContainerStyle={styles.list}
          renderItem={({ item }) => (
            <View style={[styles.card, { backgroundColor: theme.card, borderColor: theme.border }]}>
              <Pressable
                style={[
                  styles.circle,
                  { borderColor: item.status === "done" ? theme.primary : theme.border },
                ]}
                onPress={() => toggle(item)}
                disabled={busyIds.includes(item.id)}
              >
                {item.status === "done" ? (
                  <Text style={{ color: theme.primary, fontWeight: "700" }}>✓</Text>
                ) : null}
              </Pressable>
              <Text
                style={[
                  styles.taskTitle,
                  { color: item.status === "done" ? theme.faint : theme.text },
                  item.status === "done" && styles.done,
                ]}
              >
                {item.title}
              </Text>
            </View>
          )}
          ListEmptyComponent={
            <Text style={[styles.empty, { color: theme.faint }]}>{t(lang, "emptyDay")}</Text>
          }
          refreshControl={
            <RefreshControl refreshing={loading} onRefresh={load} tintColor={theme.primary} />
          }
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    padding: 16,
    borderBottomWidth: 1,
  },
  headerText: { flex: 1, gap: 2 },
  title: { fontSize: 24, fontWeight: "700" },
  count: { fontSize: 12 },
  langBtn: {
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  langText: { fontSize: 12, fontWeight: "600" },
  logoutBtn: { paddingHorizontal: 6 },
  logoutText: { fontSize: 13, fontWeight: "600" },
  addRow: { flexDirection: "row", gap: 8, padding: 16 },
  addInput: {
    flex: 1,
    borderWidth: 1,
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 10,
    fontSize: 15,
  },
  addBtn: {
    borderRadius: 12,
    paddingHorizontal: 18,
    alignItems: "center",
    justifyContent: "center",
  },
  addBtnText: { fontSize: 14, fontWeight: "700" },
  errorText: { color: "#c2452d", fontSize: 13, paddingHorizontal: 16, paddingBottom: 8 },
  center: { flex: 1, alignItems: "center", justifyContent: "center", gap: 10 },
  faintText: { fontSize: 13 },
  list: { padding: 16, paddingTop: 4, gap: 8 },
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderRadius: 14,
    padding: 14,
  },
  circle: {
    width: 26,
    height: 26,
    borderRadius: 13,
    borderWidth: 2,
    alignItems: "center",
    justifyContent: "center",
  },
  taskTitle: { flex: 1, fontSize: 15 },
  done: { textDecorationLine: "line-through" },
  empty: { textAlign: "center", marginTop: 48, fontSize: 14 },
});
