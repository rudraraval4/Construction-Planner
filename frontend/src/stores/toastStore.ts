import { create } from "zustand";

export type ToastType = "error" | "success" | "info";

export interface Toast {
  id: number;
  type: ToastType;
  message: string;
}

interface ToastState {
  toasts: Toast[];
  push: (message: string, type?: ToastType) => void;
  dismiss: (id: number) => void;
}

let nextId = 1;

export const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  push: (message, type = "info") => {
    const id = nextId++;
    set((s) => ({ toasts: [...s.toasts, { id, type, message }] }));
    setTimeout(() => {
      set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) }));
    }, 5000);
  },
  dismiss: (id) => set((s) => ({ toasts: s.toasts.filter((t) => t.id !== id) })),
}));

// Imperative helper usable outside React (e.g. the axios interceptor).
export const toast = {
  error: (m: string) => useToastStore.getState().push(m, "error"),
  success: (m: string) => useToastStore.getState().push(m, "success"),
  info: (m: string) => useToastStore.getState().push(m, "info"),
};
