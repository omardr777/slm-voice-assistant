import { createContext, useContext, useState, type ReactNode } from "react";
import * as authApi from "../api/auth";
import { TOKEN_STORAGE_KEY } from "../api/client";

interface AuthContextValue {
  token: string | null;
  email: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const EMAIL_KEY = "bankco_email";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [email, setEmail] = useState<string | null>(() => localStorage.getItem(EMAIL_KEY));

  function persist(newToken: string, newEmail: string) {
    // Written to localStorage synchronously (not via useEffect) so that any
    // child component's own mount-time fetch — which reads the token
    // straight from localStorage — always sees it, regardless of React's
    // child-before-parent effect ordering.
    localStorage.setItem(TOKEN_STORAGE_KEY, newToken);
    localStorage.setItem(EMAIL_KEY, newEmail);
    setToken(newToken);
    setEmail(newEmail);
  }

  async function login(loginEmail: string, password: string) {
    const result = await authApi.login(loginEmail, password);
    persist(result.access_token, loginEmail);
  }

  async function register(registerEmail: string, password: string) {
    const result = await authApi.register(registerEmail, password);
    persist(result.access_token, registerEmail);
  }

  function logout() {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(EMAIL_KEY);
    setToken(null);
    setEmail(null);
  }

  return (
    <AuthContext.Provider value={{ token, email, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
