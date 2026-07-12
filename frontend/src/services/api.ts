const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

export type GameState = {
  session_id: string;
  player_id: string;
  group_id?: string | null;
  level: number;
  stage: string;
  score: number;
  speed: number;
  position: Record<string, number>;
  inventory: Record<string, unknown>;
  active_powerups: Record<string, unknown>;
};

export type Question = {
  id: string;
  level: number;
  subject: string;
  prompt: string;
  options: string[];
  answer?: string | null;
  explanation?: string | null;
  difficulty: string;
  source: string;
};

export type LeaderboardRow = {
  player_id: string;
  player_name: string;
  group_id?: string | null;
  score: number;
  level: number;
  stage: string;
};

export type UserRole = "student" | "teacher" | "admin";

export type User = {
  id: string;
  email: string;
  phone?: string | null;
  display_name: string;
  role: UserRole;
};

export type Subscription = {
  id: string;
  user_id: string;
  plan: "free" | "school" | "premium" | "enterprise";
  status: "trial" | "active" | "past_due" | "cancelled";
  current_period_end?: string | null;
};

export type AuthSession = {
  user: User;
  subscription?: Subscription | null;
  token: string;
};

function normalizeLoginUsername(username: string): string {
  const cleaned = username.trim();
  if (cleaned.includes("@")) return cleaned.toLowerCase();
  const digits = cleaned.replace(/\D/g, "");
  return digits || cleaned;
}

export type BillingPlan = {
  plan: Subscription["plan"];
  label: string;
  amount_cents: number;
  currency: string;
  interval: string;
};

export type BillingConfig = {
  enabled: boolean;
  publishable_key?: string | null;
  currency: string;
  plans: BillingPlan[];
};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });
  if (!response.ok) {
    const body = await response.text();
    let message = body || "Request failed";
    try {
      const parsed = JSON.parse(body) as { detail?: string | Array<{ msg?: string }> };
      if (typeof parsed.detail === "string") {
        message = parsed.detail;
      } else if (Array.isArray(parsed.detail) && parsed.detail[0]?.msg) {
        message = parsed.detail[0].msg;
      }
    } catch {
      /* use raw body */
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export function saveGameState(state: GameState): Promise<GameState> {
  return request<GameState>("/game/state", {
    method: "POST",
    body: JSON.stringify({
      session_id: state.session_id,
      player_id: state.player_id,
      group_id: state.group_id,
      level: state.level,
      stage: state.stage,
      score: state.score,
      speed: state.speed,
      position: state.position,
      inventory: state.inventory,
      active_powerups: state.active_powerups,
    }),
  });
}

export function startGame(playerName: string, groupId: string): Promise<GameState> {
  const playerId = playerName.trim().toLowerCase().replace(/\s+/g, "-") || `player-${Date.now()}`;
  return request<GameState>("/game/start", {
    method: "POST",
    body: JSON.stringify({ player_id: playerId, player_name: playerName || "Explorer", group_id: groupId || null, start_level: 4 }),
  });
}

export function login(username: string, password: string): Promise<AuthSession> {
  return request<AuthSession>("/auth/login", {
    method: "POST",
    body: JSON.stringify({
      username: normalizeLoginUsername(username),
      password: password.trim(),
    }),
  });
}

export function createStudentAccess(phone: string, password: string, displayName: string): Promise<User> {
  const normalizedPhone = phone.replace(/\D/g, "") || `student${Date.now()}`;
  return request<User>("/users", {
    method: "POST",
    body: JSON.stringify({
      email: `${normalizedPhone}@oescanada.ca`,
      phone: normalizedPhone,
      password: password.trim(),
      display_name: displayName || "OES Student",
      role: "student",
    }),
  });
}

export async function registerAndLogin(phone: string, password: string, displayName: string): Promise<AuthSession> {
  await createStudentAccess(phone, password, displayName);
  return login(phone, password);
}

export function getAdminUsers(session: AuthSession): Promise<User[]> {
  return request<User[]>("/admin/users", {
    headers: {
      "X-Role": session.user.role,
      "X-User-Id": session.user.id,
    },
  });
}

export function getQuestion(level: number, subject: string, session?: AuthSession | null): Promise<Question> {
  const headers: Record<string, string> = {};
  if (session?.user.id) {
    headers["X-User-Id"] = session.user.id;
  }
  return request<Question>(`/question/${level}/${encodeURIComponent(subject)}`, { headers });
}

export function getBillingConfig(): Promise<BillingConfig> {
  return request<BillingConfig>("/billing/config");
}

export function getMySubscription(session: AuthSession): Promise<Subscription | null> {
  return request<Subscription | null>("/billing/subscription", {
    headers: {
      "X-User-Id": session.user.id,
    },
  });
}

export function createCheckoutSession(
  session: AuthSession,
  plan: Subscription["plan"],
  successUrl: string,
  cancelUrl: string,
): Promise<{ checkout_url: string; session_id: string }> {
  return request<{ checkout_url: string; session_id: string }>("/billing/checkout", {
    method: "POST",
    headers: {
      "X-User-Id": session.user.id,
    },
    body: JSON.stringify({
      plan,
      success_url: successUrl,
      cancel_url: cancelUrl,
    }),
  });
}

export function validateAnswer(state: GameState, question: Question, answer: string) {
  return request<{
    correct: boolean;
    points: number;
    score: number;
    speed: number;
    stage: string;
    level: number;
    message: string;
    unlocked_powerups: string[];
  }>("/answer/validate", {
    method: "POST",
    body: JSON.stringify({
      session_id: state.session_id,
      player_id: state.player_id,
      group_id: state.group_id,
      question_id: question.id,
      level: question.level,
      subject: question.subject,
      prompt: question.prompt,
      answer,
      expected_answer: question.answer,
    }),
  });
}

export function boardBoat(state: GameState) {
  return request<GameState>("/boat/board", {
    method: "POST",
    body: JSON.stringify({ session_id: state.session_id, player_id: state.player_id, answer_correct: true }),
  });
}

export function unlockCarpet(state: GameState) {
  return request<GameState>("/carpet/unlock", {
    method: "POST",
    body: JSON.stringify({ session_id: state.session_id, player_id: state.player_id, answer_correct: true, subject: "Mathematics" }),
  });
}

export function activateShield(state: GameState) {
  return request<GameState>("/shield/activate", {
    method: "POST",
    body: JSON.stringify({ session_id: state.session_id, player_id: state.player_id, answer_correct: true, subject: "Science" }),
  });
}

export function getLeaderboard(): Promise<LeaderboardRow[]> {
  return request<LeaderboardRow[]>("/leaderboard");
}
