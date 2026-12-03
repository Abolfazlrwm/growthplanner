// Expo entry point. Registering the root component this way (instead of the
// classic AppEntry) keeps TypeScript the source of truth and lets us opt into
// right-to-left layout before anything renders — the UI is Persian-first.
import { I18nManager } from "react-native";
import { registerRootComponent } from "expo";

I18nManager.allowRTL(true);
I18nManager.forceRTL(true);

import App from "./App";

registerRootComponent(App);
