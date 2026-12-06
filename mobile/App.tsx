import { useCallback, useEffect, useState } from "react";
import { StatusBar } from "expo-status-bar";
import {
  ActivityIndicator,
  Pressable,
  SafeAreaView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import LoginScreen from "./src/screens/LoginScreen";
import TodayScreen from "./src/screens/TodayScreen";
import HabitsScreen from "./src/screens/HabitsScreen";
import { revokeToken } from "./src/api";
import { clearToken, loadLang, loadToken } from "./src/store";
import { Lang, t } from "./src/i18n";
import { useTheme } from "./src/theme";

type TabKey = "today" | "habits";

export default function App() {
  const theme = useTheme();
  const [booting, setBooting] = useState(true);
  const [token, setToken] = useState<string | null>(null);
  const [lang, setLang] = useState<Lang>("fa");
  const [tab, setTab] = useState<TabKey>("today");

  useEffect(() => {
    (async () => {
      const [storedToken, storedLang] = await Promise.all([loadToken(), loadLang()]);
      if (storedLang === "fa" || storedLang === "en") setLang(storedLang);
      if (storedToken) setToken(storedToken);
      setBooting(false);
    })();
  }, []);

  const onLoggedIn = useCallback((next: string) => setToken(next), []);
  // Explicit sign-out revokes the token on the server; a 401 means it is already dead
  // (expired, revoked, password changed), so only the local copy needs clearing.
  const onLogout = useCallback(async () => {
    if (token) await revokeToken(token);
    await clearToken();
    setToken(null);
  }, [token]);
  const onUnauthorized = useCallback(async () => {
    await clearToken();
    setToken(null);
  }, []);

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: theme.bg }]}>
      <StatusBar style="auto" />
      {booting ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={theme.primary} />
        </View>
      ) : token ? (
        <>
          <View style={styles.screen}>
            {tab === "today" ? (
              <TodayScreen
                token={token}
                lang={lang}
                setLang={setLang}
                onLogout={onLogout}
                onUnauthorized={onUnauthorized}
              />
            ) : (
              <HabitsScreen token={token} lang={lang} setLang={setLang} onUnauthorized={onUnauthorized} />
            )}
          </View>
          <View style={[styles.tabbar, { backgroundColor: theme.card, borderTopColor: theme.border }]}>
            {(["today", "habits"] as TabKey[]).map((key) => (
              <Pressable key={key} style={styles.tabBtn} onPress={() => setTab(key)}>
                <Text
                  style={[
                    styles.tabText,
                    { color: tab === key ? theme.primary : theme.faint },
                    tab === key && styles.tabActive,
                  ]}
                >
                  {t(lang, key === "today" ? "todayTab" : "habits")}
                </Text>
              </Pressable>
            ))}
          </View>
        </>
      ) : (
        <LoginScreen lang={lang} setLang={setLang} onLoggedIn={onLoggedIn} />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
  screen: { flex: 1 },
  tabbar: { flexDirection: "row", borderTopWidth: 1 },
  tabBtn: { flex: 1, alignItems: "center", paddingVertical: 12 },
  tabText: { fontSize: 14, fontWeight: "600" },
  tabActive: { fontSize: 14, fontWeight: "700" },
});
