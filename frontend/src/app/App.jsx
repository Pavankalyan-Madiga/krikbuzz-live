import { RouterProvider } from "react-router-dom";

import { AuthProvider } from "../features/auth/context/AuthContext";
import { ThemeProvider } from "../context/ThemeContext";

import { router } from "./router";

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;