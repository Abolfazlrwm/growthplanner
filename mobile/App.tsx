import { useCallback, useEffect, useState } from "react";
import { StatusBar } from "expo-status-bar";
import {
  ActivityIndicator,
  SafeAreaView,
  StyleSheet,
  View,
} from "react-native";
import LoginScreen from "./src/screens/LoginScreen";
import TodayScreen from "./src/screens/TodayScreen";
import { loadLang, loadToken } from "./src/store";
import { Lang } from "./src/i18n";
import { useTheme } from "./src/theme";

export default function App() {
  const theme = useTheme();
  const [booting, setBooting] = useState(true);
  const [token, setToken] = useState<string | null>(null);
  const [lang, setLang] = useState<Lang>("fa");

  useEffect(() => {
    (async () => {
      const [storedToken, storedLang] = await Promise.all([loadToken(), loadLang()]);
      if (storedLang === "fa" || storedLang === "en") setLang(storedLang);
      if (storedToken) setToken(storedToken);
      setBooting(false);
    })();
  }, []);

  const onLoggedIn = useCallback((next: string) => setToken(next), []);
  const onLogout = useCallback(() => setToken(null), []);

  return (
    <SafeAreaView style={[styles.root, { backgroundColor: theme.bg }]}>
      <StatusBar style="auto" />
      {booting ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color={theme.primary} />
        </View>
      ) : token ? (
        <TodayScreen token={token} lang={lang} setLang={setLang} onLogout={onLogout} />
      ) : (
        <LoginScreen lang={lang} setLang={setLang} onLoggedIn={onLoggedIn} />
      )}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  center: { flex: 1, alignItems: "center", justifyContent: "center" },
});
