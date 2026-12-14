import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./brand.css";
import "./styles.css";
import App from "./App";
import { ThemeProvider } from "./ThemeProvider";
import { resolveTheme, themeStorageKey } from "./theme-preference";
const root = document.getElementById("root");
if (!root) throw new Error("Application root is missing");
const initialTheme = resolveTheme(
  window.localStorage.getItem(themeStorageKey),
  window.matchMedia("(prefers-color-scheme: dark)").matches,
);
document.documentElement.dataset.theme = initialTheme;
document.documentElement.style.colorScheme = initialTheme;
createRoot(root).render(
  <StrictMode>
    <ThemeProvider initialTheme={initialTheme}>
      <App />
    </ThemeProvider>
  </StrictMode>,
);
