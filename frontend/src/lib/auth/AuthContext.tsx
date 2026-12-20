import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { useQueryClient } from "@tanstack/react-query";
import { authApi } from "@/lib/api/endpoints";
import type { LoginResponse, UserResponse } from "@/lib/api/types";
import { clearToken, getToken, setToken } from "@/lib/auth/tokenStorage";
import {
  clearStoredUser,
  getStoredUser,
  setStoredUser,
} from "@/lib/auth/sessionUserStorage";
import {
  clearStoredInstitutionName,
  getStoredInstitutionName,
  setStoredInstitutionName,
} from "@/lib/auth/sessionInstitutionStorage";
import { onUnauthorized } from "@/lib/auth/sessionEvents";

interface Registration {
  token: string;
  username: string;
  password: string;
}

interface AuthContextValue {
  user: UserResponse | null;
  institutionName: string | null;
  isAuthenticated: boolean;
  login: (username: string, password: string) => Promise<UserResponse>;
  register: (registration: Registration) => Promise<UserResponse>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

function initialUser(): UserResponse | null {
  return getToken() ? getStoredUser() : null;
}

export function AuthProvider({ children }: { children: ReactNode }): ReactNode {
  const [user, setUser] = useState<UserResponse | null>(initialUser);
  const [institutionName, setInstitutionName] = useState<string | null>(
    getStoredInstitutionName
  );
  const queryClient = useQueryClient();

  const startSession = useCallback((response: LoginResponse): UserResponse => {
    setToken(response.token);
    setStoredUser(response.user);
    setStoredInstitutionName(response.institution_name);
    setUser(response.user);
    setInstitutionName(response.institution_name);
    return response.user;
  }, []);

  const login = useCallback(
    async (username: string, password: string): Promise<UserResponse> =>
      startSession(await authApi.login({ username, password })),
    [startSession]
  );

  const register = useCallback(
    async (registration: Registration): Promise<UserResponse> => {
      const response = await authApi.acceptInvitation(registration);
      queryClient.clear();
      return startSession(response);
    },
    [queryClient, startSession]
  );

  useEffect(() => {
    return onUnauthorized(() => {
      clearToken();
      clearStoredUser();
      clearStoredInstitutionName();
      setUser(null);
      setInstitutionName(null);
      queryClient.clear();
    });
  }, [queryClient]);

  const logout = useCallback(async (): Promise<void> => {
    try {
      await authApi.logout();
    } finally {
      clearToken();
      clearStoredUser();
      clearStoredInstitutionName();
      setUser(null);
      setInstitutionName(null);
      queryClient.clear();
    }
  }, [queryClient]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      institutionName,
      isAuthenticated: user !== null,
      login,
      register,
      logout,
    }),
    [user, institutionName, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (context === null) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
