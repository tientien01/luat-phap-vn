import "@fontsource/be-vietnam-pro/vietnamese-400.css";
import "@fontsource/be-vietnam-pro/vietnamese-500.css";
import "@fontsource/be-vietnam-pro/vietnamese-600.css";
import "@fontsource/be-vietnam-pro/latin-400.css";
import "@fontsource/be-vietnam-pro/latin-500.css";
import "@fontsource/be-vietnam-pro/latin-600.css";
import "@fontsource/noto-serif/vietnamese-400.css";
import "@fontsource/noto-serif/latin-400.css";
import { StrictMode, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

// dev-only page with every state (plan M6b step 4); dropped from the build
const Playground = import.meta.env.DEV ? lazy(() => import("./Playground")) : null;

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    {Playground && location.pathname === "/playground" ? (
      <Suspense>
        <Playground />
      </Suspense>
    ) : (
      <App />
    )}
  </StrictMode>,
);
