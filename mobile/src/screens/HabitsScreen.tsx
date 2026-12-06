import { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { ApiError, Habit, Task, listHabits, listTasks, updateTask } from "../api";
import { habitOccursOn, localISO, persianWeekdayIndex, repeatsOnWeekday } from "../dates";
import { Lang, StringKey, WEEKDAY_LETTERS, otherLang, t } from "../i18n";
import { useTheme } from "../theme";

type Props = {
  token: string;
  lang: Lang;
  setLang: (lang: Lang) => void;
  /** Called on HTTP 401: the token expired or was revoked, so return to sign-in. */
  onUnauthorized: () => void;
};

function shortTime(value: string | null): string {
  return value ? value.slice(0, 5) : "";
}

type RowProps = {
  habit: Habit;
  task: Task | undefined;
  todayIdx: number;
  lang: Lang;
  busy: boolean;
  onToggle: (task: Task) => void;
};

function HabitRow({ habit, task, todayIdx, lang, busy, onToggle }: RowProps) {
  const theme = useTheme();
  const done = task?.status === "done";
  return (
    <View style={[styles.card, { backgroundColor: theme.card, borderColor: theme.border }]}>
      <View style={styles.rowMain}>
        <View style={styles.weekStrip}>
          {WEEKDAY_LETTERS[lang].map((letter, idx) => (
            <Text
              key={idx}
              style={[
                styles.weekLetter,
                idx === todayIdx && styles.weekToday,
                repeatsOnWeekday(habit, idx) ? { color: theme.primary } : { color: theme.faint },
                idx === todayIdx && { textDecorationLine: "underline" },
              ]}
            >
              {letter}
            </Text>
          ))}
        </View>
        <View style={styles.rowText}>
          <Text style={[styles.habitTitle, { color: theme.text }]}>{habit.title}</Text>
          <Text style={[styles.habitMeta, { color: theme.faint }]}>
            {shortTime(habit.start_time)}
            {shortTime(habit.start_time) && shortTime(habit.end_time) ? "–" : ""}
            {shortTime(habit.end_time)}
          </Text>
          {!task ? (
            <Text style={[styles.habitMeta, { color: theme.faint }]}>{t(lang, "notGenerated")}</Text>
          ) : null}
        </View>
      </View>
      {task ? (
        <Pressable
          style={[
            styles.circle,
            { borderColor: done ? theme.primary : theme.border, opacity: busy ? 0.5 : 1 },
          ]}
          onPress={() => onToggle(task)}
          disabled={busy}
        >
          {done ? <Text style={{ color: theme.primary, fontWeight: "700" }}>✓</Text> : null}
        </Pressable>
      ) : (
        <View style={[styles.circle, { borderColor: theme.border }]}>
          <Text style={{ color: theme.faint }}>–</Text>
        </View>
      )}
    </View>
  );
}

export default function HabitsScreen({ token, lang, setLang, onUnauthorized }: Props) {
  const theme = useTheme();
  const rtl = lang === "fa";
  const [habits, setHabits] = useState<Habit[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<StringKey | null>(null);
  const [busyIds, setBusyIds] = useState<number[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Listing today's tasks also makes the server generate today's habit occurrences.
      const [allHabits, todayTasks] = await Promise.all([
        listHabits(token),
        listTasks(token, { date: localISO() }),
      ]);
      setHabits(allHabits.filter((habit) => habit.active));
      setTasks(todayTasks.filter((task) => task.habit != null));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized();
        return;
      }
      setError(err instanceof ApiError && err.status === 0 ? "networkError" : "loadFailed");
    } finally {
      setLoading(false);
    }
  }, [token, onUnauthorized]);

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
    } catch (err) {
      setTasks((prev) =>
        prev.map((item) => (item.id === task.id ? { ...item, status: task.status } : item)),
      );
      if (err instanceof ApiError && err.status === 401) onUnauthorized();
    } finally {
      setBusyIds((prev) => prev.filter((id) => id !== task.id));
    }
  }

  const now = new Date();
  const todayIdx = persianWeekdayIndex(now);
  // An empty weekday list means "every day" on the server; daily habits used to be
  // filed under "other habits" with no way to tick them.
  const scheduled = habits.filter((habit) => habitOccursOn(habit, now));
  const others = habits.filter((habit) => !habitOccursOn(habit, now));
  const taskFor = (habit: Habit): Task | undefined =>
    tasks.find((task) => task.habit === habit.id);
  const doneCount = scheduled.filter((habit) => taskFor(habit)?.status === "done").length;

  return (
    <ScrollView
      style={[styles.flex, { backgroundColor: theme.bg }]}
      contentContainerStyle={styles.list}
      refreshControl={
        <RefreshControl refreshing={loading} onRefresh={load} tintColor={theme.primary} />
      }
    >
      <View style={styles.header}>
        <View style={styles.headerText}>
          <Text style={[styles.title, { color: theme.text }]}>{t(lang, "habits")}</Text>
          <Text style={[styles.count, { color: theme.faint }]}>
            {doneCount}/{scheduled.length}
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
      </View>

      {error ? <Text style={styles.errorText}>{t(lang, error)}</Text> : null}

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={theme.primary} />
          <Text style={[styles.faintText, { color: theme.faint }]}>{t(lang, "loading")}</Text>
        </View>
      ) : habits.length === 0 ? (
        <Text style={[styles.empty, { color: theme.faint }]}>{t(lang, "emptyHabits")}</Text>
      ) : (
        <>
          {scheduled.length > 0 ? (
            <Text style={[styles.section, { color: theme.faint }]}>{t(lang, "habitsToday")}</Text>
          ) : null}
          {scheduled.map((habit) => (
            <HabitRow
              key={habit.id}
              habit={habit}
              task={taskFor(habit)}
              todayIdx={todayIdx}
              lang={lang}
              busy={taskFor(habit) ? busyIds.includes(taskFor(habit)!.id) : false}
              onToggle={toggle}
            />
          ))}
          {others.length > 0 ? (
            <Text style={[styles.section, { color: theme.faint }]}>{t(lang, "habitsOther")}</Text>
          ) : null}
          {others.map((habit) => (
            <HabitRow
              key={habit.id}
              habit={habit}
              task={undefined}
              todayIdx={todayIdx}
              lang={lang}
              busy={false}
              onToggle={toggle}
            />
          ))}
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  list: { padding: 16, paddingBottom: 32, gap: 8 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    marginBottom: 8,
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
  errorText: { color: "#c2452d", fontSize: 13, paddingBottom: 8 },
  center: { alignItems: "center", justifyContent: "center", gap: 10, paddingVertical: 48 },
  faintText: { fontSize: 13 },
  section: { fontSize: 13, fontWeight: "600", marginTop: 8 },
  card: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    borderWidth: 1,
    borderRadius: 14,
    padding: 14,
  },
  rowMain: { flex: 1, gap: 8 },
  weekStrip: { flexDirection: "row", gap: 8 },
  weekLetter: { fontSize: 12, fontWeight: "600", width: 18, textAlign: "center" },
  weekToday: { fontWeight: "800" },
  rowText: { gap: 2 },
  habitTitle: { fontSize: 15, fontWeight: "600" },
  habitMeta: { fontSize: 12 },
  circle: {
    width: 26,
    height: 26,
    borderRadius: 13,
    borderWidth: 2,
    alignItems: "center",
    justifyContent: "center",
  },
  empty: { textAlign: "center", marginTop: 48, fontSize: 14 },
});
