import React from "react";
import ReactDOM from "react-dom/client";
import "@wix/design-system/styles.global.css";
import { WixDesignSystemProvider } from "@wix/design-system";
import "./styles/responsive.css";
import { App } from "./App";

const isMobileViewport =
  typeof window !== "undefined" && window.innerWidth < 600;

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <WixDesignSystemProvider
      features={{ newColorsBranding: true }}
      mobile={isMobileViewport}
    >
      <App />
    </WixDesignSystemProvider>
  </React.StrictMode>
);
