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
import type { InstitutionOption, LoginResponse, UserResponse } from "@/lib/api/types";
import { clearToken, getToken, setToken } from "@/lib/auth/tokenStorage";
import {
  clearStoredUser,
  getStoredUser,
  setStoredUser,
} from "@/lib/auth/sessionUserStorage";
import {
  clearStoredInstitutionName,
  getStoredActiveInstitutionId,
  getStoredInstitutionName,
  onInstitutionSwitchedInAnotherTab,
  setStoredActiveInstitutionId,
  setStoredInstitutionName,
} from "@/lib/auth/sessionInstitutionStorage";
import { onUnauthorized } from "@/lib/auth/sessionEvents";

interface AuthContextValue {
  user: UserResponse | null;
  institutionName: string | null;
  activeInstitutionId: string | null;
  isAuthenticated: boolean;
  switchInstitution: (institutionId: string) => Promise<void>;
  adoptInstitution: (institution: InstitutionOption) => void;
  login: (username: string, password: string) => Promise<UserResponse>;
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
  const [activeInstitutionId, setActiveInstitutionId] = useState<string | null>(
    getStoredActiveInstitutionId
  );
  const queryClient = useQueryClient();

  const rememberInstitution = useCallback(
    (id: string | null, name: string | null): void => {
      setStoredActiveInstitutionId(id);
      setStoredInstitutionName(name);
      setActiveInstitutionId(id);
      setInstitutionName(name);
    },
    []
  );

  const forgetInstitution = useCallback((): void => {
    clearStoredInstitutionName();
    setStoredActiveInstitutionId(null);
    setInstitutionName(null);
    setActiveInstitutionId(null);
  }, []);

  const login = useCallback(
    async (username: string, password: string): Promise<UserResponse> => {
      const response: LoginResponse = await authApi.login({ username, password });
      setToken(response.token);
      setStoredUser(response.user);
      setUser(response.user);
      rememberInstitution(response.user.institution_id, response.institution_name);
      return response.user;
    },
    [rememberInstitution]
  );

  const adoptInstitution = useCallback(
    (institution: InstitutionOption): void => {
      rememberInstitution(institution.id, institution.name);
    },
    [rememberInstitution]
  );

  const switchInstitution = useCallback(
    async (institutionId: string): Promise<void> => {
      const response = await authApi.switchInstitution(institutionId);
      const active = response.institutions.find(
        (institution) => institution.id === response.active_institution_id
      );
      queryClient.clear();
      if (active !== undefined) {
        rememberInstitution(active.id, active.name);
      }
    },
    [queryClient, rememberInstitution]
  );

  useEffect(() => {
    return onUnauthorized(() => {
      clearToken();
      clearStoredUser();
      forgetInstitution();
      setUser(null);
      queryClient.clear();
    });
  }, [queryClient, forgetInstitution]);

  useEffect(() => {
    return onInstitutionSwitchedInAnotherTab(() => window.location.assign("/students"));
  }, []);

  const logout = useCallback(async (): Promise<void> => {
    try {
      await authApi.logout();
    } finally {
      clearToken();
      clearStoredUser();
      forgetInstitution();
      setUser(null);
      queryClient.clear();
    }
  }, [queryClient, forgetInstitution]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      institutionName,
      activeInstitutionId,
      isAuthenticated: user !== null,
      switchInstitution,
      adoptInstitution,
      login,
      logout,
    }),
    [
      user,
      institutionName,
      activeInstitutionId,
      switchInstitution,
      adoptInstitution,
      login,
      logout,
    ]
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
