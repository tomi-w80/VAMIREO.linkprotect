import React from "react";
import {createRoot} from "react-dom/client";
import {QueryClient, QueryClientProvider} from "@tanstack/react-query";
import App from "./App";
import Workspace from "./workspace";
import "./style.css";

const queryClient = new QueryClient({defaultOptions:{queries:{retry:false,refetchOnWindowFocus:false,gcTime:0},mutations:{retry:false}}});
createRoot(document.getElementById("root")!).render(
  <React.StrictMode><QueryClientProvider client={queryClient}>{window.location.pathname.startsWith("/app")?<Workspace/>:<App/>}</QueryClientProvider></React.StrictMode>
);
