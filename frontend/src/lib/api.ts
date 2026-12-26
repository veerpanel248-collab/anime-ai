import type {
  AnimeStyle,
  AppCapabilities,
  AuthResponse,
  ConversionJob,
  DashboardSummary,
  ResolutionOption,
  User,
  VideoAsset,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
  "http://localhost:8000/api/v1";

const TOKEN_STORAGE_KEY = "anime_ai_access_token";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        message = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // keep default message
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}

export const api = {
  getCapabilities: () => request<AppCapabilities>("/capabilities"),
  getStyles: () => request<AnimeStyle[]>("/styles"),

  register: async (full_name: string, email: string, password: string) => {
    const res = await request<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name, email, password }),
    });
    setStoredToken(res.access_token);
    return res;
  },

  login: async (email: string, password: string) => {
    const res = await request<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setStoredToken(res.access_token);
    return res;
  },

  logout: async () => {
    try {
      await request<{ ok: boolean }>("/auth/logout", { method: "POST" });
    } finally {
      setStoredToken(null);
    }
  },

  me: () => request<User>("/auth/me"),

  uploadVideoWithProgress: (
    file: File,
    onProgress: (percent: number) => void
  ): Promise<VideoAsset> => {
    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      const formData = new FormData();
      formData.append("file", file);

      xhr.open("POST", `${API_BASE}/videos/upload`, true);
      xhr.withCredentials = true;
      const token = getStoredToken();
      if (token) {
        xhr.setRequestHeader("Authorization", `Bearer ${token}`);
      }

      xhr.upload.onprogress = (evt) => {
        if (evt.lengthComputable) {
          onProgress(Math.min(100, Math.round((evt.loaded / evt.total) * 100)));
        }
      };

      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            resolve(JSON.parse(xhr.responseText) as VideoAsset);
          } catch {
            reject(new Error("Invalid response received from upload endpoint."));
          }
          return;
        }
        try {
          const parsed = JSON.parse(xhr.responseText);
          reject(new Error(parsed.detail || `Upload failed (${xhr.status})`));
        } catch {
          reject(new Error(`Upload failed (${xhr.status})`));
        }
      };

      xhr.onerror = () => reject(new Error("Network error during upload."));
      xhr.send(formData);
    });
  },

  listVideos: () => request<VideoAsset[]>("/videos"),
  getVideo: (id: string) => request<VideoAsset>(`/videos/${id}`),

  createJob: (payload: {
    video_id: string;
    style_id: string;
    prompt: string;
    target_resolution: ResolutionOption;
    preserve_audio: boolean;
    trim_start: number;
    trim_end: number | null;
  }) =>
    request<ConversionJob>("/jobs", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listJobs: () => request<ConversionJob[]>("/jobs"),
  getJob: (id: string) => request<ConversionJob>(`/jobs/${id}`),
  retryJob: (id: string) => request<ConversionJob>(`/jobs/${id}/retry`, { method: "POST" }),
  deleteJob: (id: string) => request<{ ok: boolean }>(`/jobs/${id}`, { method: "DELETE" }),

  getDashboardSummary: () => request<DashboardSummary>("/dashboard/summary"),

  startCheckout: () =>
    request<{ checkout_url: string | null; mode: "stripe" | "not_configured"; message: string }>(
      "/billing/checkout",
      { method: "POST", body: JSON.stringify({ plan: "premium" }) }
    ),

  jobEventsUrl: (jobId: string) => {
    const token = getStoredToken() || "";
    return `${API_BASE}/jobs/${jobId}/events?token=${encodeURIComponent(token)}`;
  },
};
