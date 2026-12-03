// Colours echo the web app: the same green primary and an automatic light/dark
// pair driven by the OS setting.
import { useColorScheme } from "react-native";

export type Theme = {
  bg: string;
  card: string;
  text: string;
  faint: string;
  primary: string;
  primaryText: string;
  border: string;
};

const LIGHT: Theme = {
  bg: "#f5f7f6",
  card: "#ffffff",
  text: "#1c2b27",
  faint: "#6b7f78",
  primary: "#2f6d5f",
  primaryText: "#ffffff",
  border: "#dfe7e4",
};

const DARK: Theme = {
  bg: "#101f1c",
  card: "#17261f",
  text: "#e8efec",
  faint: "#8aa39b",
  primary: "#5aab90",
  primaryText: "#0c1713",
  border: "#223832",
};

export const useTheme = (): Theme => useColorScheme() === "dark" ? DARK : LIGHT;
