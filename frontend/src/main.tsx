import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import App from "./App";
import "./index.css";

/** DOM element ID hosting the mounted React application root. */
const ROOT_ELEMENT_ID = "root";

const rootElement = document.getElementById(ROOT_ELEMENT_ID);
if (!rootElement) {
  throw new Error(`Unable to mount HawaSaathi: element #${ROOT_ELEMENT_ID} not found.`);
}

createRoot(rootElement).render(
  <StrictMode>
    <App />
  </StrictMode>
);
