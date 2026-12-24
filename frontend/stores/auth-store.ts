"use client";

import { create } from "zustand";
import type { User } from "@/types";

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  hydrated: boolean;
  setSession: (accessToken: string, refreshToken: string, user: User) => void;
  setUser: (user: User) => void;
  clearSession: () => void;
  hydrate: () => void;
}

const STORAGE_KEY = "hackergpt_session_v1";

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  accessToken: null,
  refreshToken: null,
  hydrated: false,
  setSession: (accessToken, refreshToken, user) => {
    if (typeof window !== "undefined") {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ accessToken, refreshToken, user }));
    }
    set({ accessToken, refreshToken, user, hydrated: true });
  },
  setUser: (user) => {
    set((prev) => {
      if (typeof window !== "undefined" && prev.accessToken) {
        localStorage.setItem(
          STORAGE_KEY,
          JSON.stringify({ accessToken: prev.accessToken, refreshToken: prev.refreshToken, user })
        );
      }
      return { user };
    });
  },
  clearSession: () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem(STORAGE_KEY);
    }
    set({ user: null, accessToken: null, refreshToken: null, hydrated: true });
  },
  hydrate: () => {
    if (typeof window === "undefined") {
      set({ hydrated: true });
      return;
    }
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        set({
          accessToken: parsed.accessToken || null,
          refreshToken: parsed.refreshToken || null,
          user: parsed.user || null,
          hydrated: true,
        });
        return;
      }
    } catch {
      // ignore corrupted storage
    }
    set({ hydrated: true });
  },
}));
