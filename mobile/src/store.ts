// The auth token and the chosen UI language live in AsyncStorage so the app
// opens straight into the plan after the first sign-in.
import AsyncStorage from "@react-native-async-storage/async-storage";

const TOKEN_KEY = "growthplanner.token";
const LANG_KEY = "growthplanner.lang";

export const saveToken = (token: string) => AsyncStorage.setItem(TOKEN_KEY, token);
export const loadToken = () => AsyncStorage.getItem(TOKEN_KEY);
export const clearToken = () => AsyncStorage.removeItem(TOKEN_KEY);

export const saveLang = (lang: string) => AsyncStorage.setItem(LANG_KEY, lang);
export const loadLang = () => AsyncStorage.getItem(LANG_KEY);
