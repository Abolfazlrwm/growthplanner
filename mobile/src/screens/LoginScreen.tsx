import { useState } from "react";
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";
import { ApiError, login } from "../api";
import { Lang, StringKey, otherLang, t } from "../i18n";
import { saveLang, saveToken } from "../store";
import { useTheme } from "../theme";

type Props = {
  lang: Lang;
  setLang: (lang: Lang) => void;
  onLoggedIn: (token: string) => void;
};

export default function LoginScreen({ lang, setLang, onLoggedIn }: Props) {
  const theme = useTheme();
  const rtl = lang === "fa";
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<StringKey | null>(null);

  async function submit() {
    if (busy || !username.trim() || !password) return;
    setBusy(true);
    setError(null);
    try {
      const token = await login(username.trim(), password);
      await saveToken(token);
      await saveLang(lang);
      onLoggedIn(token);
    } catch (err) {
      const status = err instanceof ApiError ? err.status : 0;
      setError(status === 0 ? "networkError" : "loginFailed");
    } finally {
      setBusy(false);
    }
  }

  const align = rtl ? "right" : "left";

  return (
    <KeyboardAvoidingView
      style={[styles.flex, { backgroundColor: theme.bg }]}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <View style={styles.inner}>
        <Pressable
          style={[styles.langBtn, { borderColor: theme.border }]}
          onPress={() => setLang(otherLang(lang))}
        >
          <Text style={[styles.langText, { color: theme.primary }]}>
            {rtl ? "English" : "فارسی"}
          </Text>
        </Pressable>

        <Text style={[styles.title, { color: theme.text }]}>{t(lang, "loginTitle")}</Text>

        <TextInput
          style={[styles.input, { borderColor: theme.border, color: theme.text, backgroundColor: theme.card, textAlign: align }]}
          placeholder={t(lang, "username")}
          placeholderTextColor={theme.faint}
          autoCapitalize="none"
          autoCorrect={false}
          value={username}
          onChangeText={setUsername}
        />
        <TextInput
          style={[styles.input, { borderColor: theme.border, color: theme.text, backgroundColor: theme.card, textAlign: align }]}
          placeholder={t(lang, "password")}
          placeholderTextColor={theme.faint}
          secureTextEntry
          value={password}
          onChangeText={setPassword}
        />

        {error ? <Text style={styles.errorText}>{t(lang, error)}</Text> : null}

        <Pressable
          style={[styles.submit, { backgroundColor: theme.primary, opacity: busy ? 0.6 : 1 }]}
          onPress={submit}
          disabled={busy}
        >
          {busy ? (
            <ActivityIndicator color={theme.primaryText} />
          ) : (
            <Text style={[styles.submitText, { color: theme.primaryText }]}>{t(lang, "login")}</Text>
          )}
        </Pressable>

        <Pressable
          style={[styles.google, { borderColor: theme.border }]}
          disabled
        >
          <Text style={[styles.googleText, { color: theme.faint }]}>{t(lang, "googleSoon")}</Text>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  inner: { flex: 1, justifyContent: "center", padding: 24, gap: 12 },
  langBtn: {
    alignSelf: "flex-start",
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 6,
  },
  langText: { fontSize: 13, fontWeight: "600" },
  title: { fontSize: 26, fontWeight: "700", marginTop: 8, marginBottom: 8 },
  input: {
    borderWidth: 1,
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 15,
  },
  errorText: { color: "#c2452d", fontSize: 13 },
  submit: {
    borderRadius: 12,
    paddingVertical: 14,
    alignItems: "center",
    marginTop: 4,
  },
  submitText: { fontSize: 16, fontWeight: "700" },
  google: {
    borderWidth: 1,
    borderRadius: 12,
    paddingVertical: 14,
    alignItems: "center",
    marginTop: 4,
  },
  googleText: { fontSize: 13 },
});
