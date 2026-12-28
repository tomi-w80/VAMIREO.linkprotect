import React from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { registerPwa } from "./pwa";
import { Root } from "./Root";
import { watchDeviceTheme } from "./shell/theme";
import "../shared/tokens.css";
import "../shared/base.css";
import "./app.css";

watchDeviceTheme();
registerPwa();
const client = new QueryClient({
  defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false }, mutations: { retry: false } },
});
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={client}>
      <BrowserRouter basename="/app">
        <Root />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
