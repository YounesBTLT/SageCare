import { createRoot } from "react-dom/client";
import { Feedback } from "./components/common/Feedback";
import App from "./app/App";
import "./styles/index.css";

try {
  const theme = localStorage.getItem("sagecare.theme");
  document.documentElement.classList.toggle(
    "dark",
    theme === "dark" ||
      (!theme && matchMedia("(prefers-color-scheme: dark)").matches),
  );
} catch {
  /* Le thème clair reste disponible sans stockage local. */
}

createRoot(document.getElementById("root")!).render(
  <>
    <App />
    <Feedback />
  </>,
);
