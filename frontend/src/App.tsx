import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import {
  BarChart3,
  Bell,
  Bot,
  Crown,
  CreditCard,
  DollarSign,
  LayoutDashboard,
  LogOut,
  Menu,
  Shield,
  Ship,
  Sparkles,
  UserCog,
  Users,
  type LucideIcon,
} from "lucide-react";
import {
  AuthSession,
  BillingConfig,
  GameState,
  LeaderboardRow,
  Question,
  Subscription,
  User,
  activateShield,
  boardBoat,
  createCheckoutSession,
  getAdminUsers,
  getBillingConfig,
  getLeaderboard,
  getMySubscription,
  getQuestion,
  login,
  registerAndLogin,
  saveGameState,
  startGame,
  unlockCarpet,
  validateAnswer,
} from "./services/api";
import { UnityPortal } from "./components/UnityPortal";

const POS_X_MIN = 4;
const POS_X_MAX = 92;
const POS_Y_MIN = 16;
const POS_Y_MAX = 72;
const WALK_SPEED_BASE = 16;
const WALK_SPEED_PER_LEVEL = 2.2;

const KEY_TO_DIR: Record<string, "up" | "down" | "east" | "west"> = {
  ArrowUp: "up",
  Up: "up",
  ArrowDown: "down",
  Down: "down",
  ArrowRight: "east",
  East: "east",
  e: "east",
  E: "east",
  ArrowLeft: "west",
  West: "west",
  w: "west",
  W: "west",
};

function clamp(value: number, min: number, max: number) {
  return Math.min(max, Math.max(min, value));
}

declare global {
  interface Navigator {
    xr?: {
      isSessionSupported(mode: "immersive-vr" | "immersive-ar"): Promise<boolean>;
      requestSession(mode: "immersive-vr" | "immersive-ar"): Promise<unknown>;
    };
  }
}

const FOREST_WORLD_SCALE = 2.25;

const route = [
  { level: 4, subject: "Mathematics", title: "Forest Gate", challenge: "Math hurdle opens the trail" },
  { level: 5, subject: "Science", title: "Deep Forest", challenge: "Science answer sends dynazor birds away" },
  { level: 6, subject: "Mathematics", title: "River Path", challenge: "Solve to reach the island" },
  { level: 8, subject: "Mathematics", title: "Boat Boarding", challenge: "Elementary 8 question earns boat access" },
  { level: 9, subject: "Navigation", title: "Navigator Island", challenge: "Choose the right island direction" },
  { level: 10, subject: "Science", title: "XR Hill", challenge: "Animal shield protects the final climb" },
];

function subscriptionActive(subscription?: Subscription | null) {
  return subscription?.status === "active" || subscription?.status === "trial";
}

function formatPlanPrice(amountCents: number, currency: string) {
  return new Intl.NumberFormat("en-CA", { style: "currency", currency: currency.toUpperCase() }).format(amountCents / 100);
}

function App() {
  const [session, setSession] = useState<AuthSession | null>(null);
  const [billingConfig, setBillingConfig] = useState<BillingConfig | null>(null);
  const [paywallMessage, setPaywallMessage] = useState("");
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [showRegister, setShowRegister] = useState(false);
  const [name, setName] = useState("OES Explorer");
  const [groupId, setGroupId] = useState("Maple Team");
  const [game, setGame] = useState<GameState | null>(null);
  const [question, setQuestion] = useState<Question | null>(null);
  const [selected, setSelected] = useState("");
  const [message, setMessage] = useState("Start at level 4 and pass each forest challenge to reach the XR hill.");
  const [leaderboard, setLeaderboard] = useState<LeaderboardRow[]>([]);
  const [xrStatus, setXrStatus] = useState("Web mode ready. XR/MR activates on supported devices.");

  const currentStage = useMemo(() => route.find((stage) => stage.level === (game?.level ?? 4)) ?? route[0], [game?.level]);
  const forestViewportRef = useRef<HTMLDivElement>(null);
  const [cameraOffset, setCameraOffset] = useState(0);
  const [displayPos, setDisplayPos] = useState({ x: 7, y: 38 });
  const [isWalking, setIsWalking] = useState(false);
  const [facing, setFacing] = useState<"east" | "west">("east");
  const keysRef = useRef(new Set<string>());
  const gameRef = useRef(game);
  const displayPosRef = useRef(displayPos);
  gameRef.current = game;
  displayPosRef.current = displayPos;

  const onBoat = Boolean(game?.active_powerups?.forest_boat);
  const hasBoatPass = Boolean(
    (game?.inventory?.powerups as string[] | undefined)?.includes("boat_pass")
    || game?.active_powerups?.boat_pass,
  );

  const syncPositionFromGame = useCallback((state: GameState) => {
    const trailX = Number(state.position?.x ?? 0);
    const fallbackX = Math.min(state.speed * 8 + state.level * 5, 84);
    const x = trailX > 0
      ? clamp(trailX, POS_X_MIN, POS_X_MAX)
      : clamp(fallbackX, POS_X_MIN, POS_X_MAX);
    const y = clamp(Number(state.position?.y ?? 38), POS_Y_MIN, POS_Y_MAX);
    const next = { x, y };
    setDisplayPos(next);
    displayPosRef.current = next;
  }, []);

  const playerCoords = game ? displayPos : { x: 7, y: 38 };
  const playerProgress = playerCoords.x;

  const canBoardBoat = Boolean(game && !onBoat && (game.level >= 6 || hasBoatPass));
  const nearStream = playerProgress >= 28 && playerProgress <= 70;

  const trailPosition = useCallback(
    (state: GameState) => ({
      ...state.position,
      x: clamp(Number(state.position?.x ?? Math.min(state.speed * 8 + state.level * 5, 92)), POS_X_MIN, POS_X_MAX),
      y: clamp(Number(state.position?.y ?? 38), POS_Y_MIN, POS_Y_MAX),
      z: state.position?.z ?? 0,
    }),
    [],
  );

  const persistWalkPosition = useCallback(() => {
    const currentGame = gameRef.current;
    if (!currentGame) return;
    const pos = displayPosRef.current;
    const next = {
      ...currentGame,
      position: { x: pos.x, y: pos.y, z: currentGame.position?.z ?? 0 },
    };
    setGame(next);
    saveGameState(next).catch(() => undefined);
  }, []);

  const updateForestCamera = useCallback(() => {
    const viewport = forestViewportRef.current;
    if (!viewport) return;
    const worldWidth = viewport.clientWidth * FOREST_WORLD_SCALE;
    const avatarX = (playerProgress / 100) * worldWidth;
    const centeredOffset = viewport.clientWidth / 2 - avatarX;
    const minOffset = viewport.clientWidth - worldWidth;
    const nextOffset = game ? Math.min(0, Math.max(minOffset, centeredOffset)) : 0;
    setCameraOffset(nextOffset);
  }, [game, playerProgress]);

  useEffect(() => {
    updateForestCamera();
    const viewport = forestViewportRef.current;
    if (!viewport) return undefined;
    const observer = new ResizeObserver(updateForestCamera);
    observer.observe(viewport);
    window.addEventListener("resize", updateForestCamera);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", updateForestCamera);
    };
  }, [updateForestCamera]);

  useEffect(() => {
    if (!game || keysRef.current.size > 0 || isWalking) return;
    syncPositionFromGame(game);
  }, [game?.session_id, game?.level, game?.score, game?.position?.x, game?.position?.y, isWalking, game, syncPositionFromGame]);

  useEffect(() => {
    if (!game) return;
    forestViewportRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [game?.session_id, question?.id]);

  useEffect(() => {
    if (!game) return undefined;

    const isTypingTarget = (target: EventTarget | null) =>
      target instanceof HTMLInputElement
      || target instanceof HTMLTextAreaElement
      || target instanceof HTMLSelectElement;

    const onKeyDown = (event: KeyboardEvent) => {
      if (isTypingTarget(event.target)) return;
      const direction = KEY_TO_DIR[event.key];
      if (!direction) return;
      keysRef.current.add(direction);
      event.preventDefault();
    };

    const onKeyUp = (event: KeyboardEvent) => {
      const direction = KEY_TO_DIR[event.key];
      if (!direction) return;
      keysRef.current.delete(direction);
      if (keysRef.current.size === 0) {
        setIsWalking(false);
        persistWalkPosition();
      }
    };

    const onBlur = () => {
      keysRef.current.clear();
      setIsWalking(false);
      persistWalkPosition();
    };

    let frame = 0;
    let lastTick = performance.now();
    let lastSave = 0;

    const step = (now: number) => {
      const deltaSeconds = Math.min((now - lastTick) / 1000, 0.032);
      lastTick = now;
      const keys = keysRef.current;
      const speed = WALK_SPEED_BASE + (gameRef.current?.speed ?? 1) * WALK_SPEED_PER_LEVEL;
      let deltaX = 0;
      let deltaY = 0;

      if (keys.has("up")) deltaY -= speed * deltaSeconds;
      if (keys.has("down")) deltaY += speed * deltaSeconds;
      if (keys.has("east")) deltaX += speed * deltaSeconds;
      if (keys.has("west")) deltaX -= speed * deltaSeconds;

      if (deltaX !== 0 || deltaY !== 0) {
        setDisplayPos((prev) => {
          const next = {
            x: clamp(prev.x + deltaX, POS_X_MIN, POS_X_MAX),
            y: clamp(prev.y + deltaY, POS_Y_MIN, POS_Y_MAX),
          };
          displayPosRef.current = next;
          return next;
        });
        if (deltaX > 0) setFacing("east");
        if (deltaX < 0) setFacing("west");
        setIsWalking(true);
        if (now - lastSave > 450) {
          lastSave = now;
          persistWalkPosition();
        }
      } else if (keys.size === 0) {
        setIsWalking(false);
      }

      frame = requestAnimationFrame(step);
    };

    frame = requestAnimationFrame(step);
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("keyup", onKeyUp);
    window.addEventListener("blur", onBlur);
    return () => {
      cancelAnimationFrame(frame);
      keysRef.current.clear();
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("keyup", onKeyUp);
      window.removeEventListener("blur", onBlur);
    };
  }, [game, persistWalkPosition]);

  useEffect(() => {
    if (!game) return;
    updateForestCamera();
  }, [displayPos.x, displayPos.y, game, updateForestCamera]);

  useEffect(() => {
    getLeaderboard().then(setLeaderboard).catch(() => setLeaderboard([]));
  }, [game?.score]);

  useEffect(() => {
    getBillingConfig().then(setBillingConfig).catch(() => setBillingConfig(null));
  }, []);

  useEffect(() => {
    if (!session) return;
    const params = new URLSearchParams(window.location.search);
    if (params.get("payment") !== "success") return;
    getMySubscription(session)
      .then((subscription) => {
        if (subscription) {
          setSession({ ...session, subscription });
          setMessage("Payment successful. Your subscription is now active.");
          setPaywallMessage("");
        }
      })
      .catch(() => undefined);
    window.history.replaceState({}, "", window.location.pathname);
  }, [session]);

  function handleSubscriptionError(error: unknown) {
    const message = error instanceof Error ? error.message : "Subscription required";
    if (message.toLowerCase().includes("subscription")) {
      setPaywallMessage(message);
      return true;
    }
    return false;
  }

  async function handleCheckout(plan: Subscription["plan"]) {
    if (!session || !billingConfig?.enabled) {
      setPaywallMessage("Stripe payments are not configured yet. Contact your administrator.");
      return;
    }
    setCheckoutLoading(true);
    try {
      const origin = window.location.origin;
      const checkout = await createCheckoutSession(
        session,
        plan,
        `${origin}/?payment=success`,
        `${origin}/?payment=cancelled`,
      );
      window.location.href = checkout.checkout_url;
    } catch (error) {
      const message = error instanceof Error ? error.message : "Could not start checkout";
      setPaywallMessage(message);
    } finally {
      setCheckoutLoading(false);
    }
  }

  if (!session) {
    return <LoginScreen onLogin={setSession} showRegister={showRegister} setShowRegister={setShowRegister} />;
  }

  if (session.user.role === "admin") {
    return <AdminDashboard session={session} leaderboard={leaderboard} onLogout={() => setSession(null)} />;
  }

  async function begin() {
    const state = await startGame(name, groupId);
    const startPos = { x: 7, y: 38, z: 0 };
    setGame({ ...state, position: startPos });
    setDisplayPos({ x: startPos.x, y: startPos.y });
    displayPosRef.current = { x: startPos.x, y: startPos.y };
    const nextQuestion = await getQuestion(state.level, currentStage.subject, session);
    setQuestion(nextQuestion);
    setMessage("Your team has entered the OESCanada Education Forest.");
  }

  async function loadChallenge(stage = currentStage) {
    try {
      const nextQuestion = await getQuestion(stage.level, stage.subject, session);
      setQuestion(nextQuestion);
      setSelected("");
      setPaywallMessage("");
    } catch (error) {
      if (!handleSubscriptionError(error)) {
        const message = error instanceof Error ? error.message : "Could not load question";
        setMessage(message);
      }
    }
  }

  async function submitAnswer() {
    if (!game || !question || !selected) return;
    const result = await validateAnswer(game, question, selected);
    const nextState = {
      ...game,
      level: result.level,
      stage: result.stage,
      score: result.score,
      speed: result.speed,
      position: trailPosition({ ...game, level: result.level, speed: result.speed }),
      inventory: game.inventory,
      active_powerups: game.active_powerups,
    };
    if (result.unlocked_powerups?.includes("boat_pass")) {
      const inventory = { ...(game.inventory ?? {}), powerups: ["boat_pass", ...((game.inventory?.powerups as string[]) ?? [])] };
      nextState.inventory = inventory;
      nextState.active_powerups = { ...(game.active_powerups ?? {}), boat_pass: true };
    }
    setGame(nextState);
    syncPositionFromGame(nextState);
    setMessage(
      result.unlocked_powerups?.includes("boat_pass")
        ? "Boat access unlocked! Board the rowboat at the stream to reach the island."
        : result.message,
    );
    setSelected("");
    const nextStage = route.find((stage) => stage.level === result.level) ?? route[route.length - 1];
    await loadChallenge(nextStage);
  }

  async function handleBoardBoat() {
    if (!game || onBoat || !canBoardBoat) return;
    try {
      const updated = await boardBoat(game);
      const next = { ...updated, position: trailPosition(updated) };
      setGame(next);
      syncPositionFromGame(next);
      setMessage("You boarded the rowboat. Cross the small stream toward the island.");
    } catch (error) {
      const detail = error instanceof Error ? error.message : "Could not board the boat yet.";
      setMessage(detail);
    }
  }

  async function requestXR(mode: "immersive-vr" | "immersive-ar") {
    if (!navigator.xr) {
      setXrStatus("This browser does not expose WebXR. Use Chrome/Edge on a compatible headset or MR device.");
      return;
    }
    const supported = await navigator.xr.isSessionSupported(mode);
    if (!supported) {
      setXrStatus(`${mode === "immersive-vr" ? "VR" : "MR"} is not supported on this device.`);
      return;
    }
    await navigator.xr.requestSession(mode);
    setXrStatus(`${mode === "immersive-vr" ? "VR" : "MR"} session requested. Continue the forest challenge in headset mode.`);
  }

  async function handleCarpet() {
    if (!game) return;
    try {
      const updated = await unlockCarpet(game);
      const next = { ...updated, position: trailPosition(updated) };
      setGame(next);
      syncPositionFromGame(next);
      setMessage("Flying carpet unlocked. Your movement speed has increased.");
      setPaywallMessage("");
    } catch (error) {
      if (!handleSubscriptionError(error)) {
        const message = error instanceof Error ? error.message : "Could not unlock flying carpet";
        setMessage(message);
      }
    }
  }

  async function handleShield() {
    if (!game) return;
    try {
      const updated = await activateShield(game);
      const next = { ...updated, position: trailPosition(updated) };
      setGame(next);
      syncPositionFromGame(next);
      setMessage("Animal shield activated. The final hill is safer.");
      setPaywallMessage("");
    } catch (error) {
      if (!handleSubscriptionError(error)) {
        const message = error instanceof Error ? error.message : "Could not activate animal shield";
        setMessage(message);
      }
    }
  }

  const gameplayCameraStyle = game
    ? {
        transform: `translate3d(${cameraOffset}px, 6%, 0) scale(2.15)`,
        transformOrigin: `${playerProgress}% 84%`,
      }
    : { transform: `translate3d(${cameraOffset}px, 0, 0)` };

  return (
    <main className={`app-shell ${game ? "app-shell-playing" : ""}`}>
      <section className="hero">
        <div>
          <p className="eyebrow">OESCanada Education Forest</p>
          <h1>Pass math and science hurdles to unlock the XR key to education secrets.</h1>
          <p className="hero-copy">
            A multiplayer web, VR, XR, and MR learning adventure powered by FastAPI, Neo4j, MySQL scores, and Claude question generation.
          </p>
          <div className="start-panel">
            <input value={name} onChange={(event) => setName(event.target.value)} placeholder="Player name" />
            <input value={groupId} onChange={(event) => setGroupId(event.target.value)} placeholder="Group/team" />
            <button onClick={begin}>Start Game</button>
          </div>
        </div>
        <div className="brand-card">
          <Sparkles size={42} />
          <strong>Forest to Island to XR Hill</strong>
          <span>{message}</span>
        </div>
      </section>

      <section className={`game-grid ${game ? "game-grid-playing" : ""}`}>
        <div className="world-card">
          <UnityPortal
            playerId={game?.player_id}
            sessionId={game?.session_id}
            fallback={
          <div
            ref={forestViewportRef}
            className={`forest-viewport ${game ? "following-player gameplay-view" : ""} ${isWalking ? "is-walking" : ""}`}
            style={{ "--player-x": `${playerProgress}%`, "--focus-x": "50%" } as CSSProperties}
          >
            {game && (
              <>
                <div className="gameplay-backdrop" aria-hidden="true" />
                <div className="gameplay-undergrowth" aria-hidden="true" />
                <div className="gameplay-spotlight" aria-hidden="true" />
                <div className="gameplay-fog gameplay-fog-near" aria-hidden="true" />
                <div className="gameplay-fog gameplay-fog-far" aria-hidden="true" />
                <div className="forest-creatures" aria-hidden="true">
                  <span className="creature-eyes" style={{ left: "34%", bottom: "42%" }} />
                  <span className="creature-eyes" style={{ left: "58%", bottom: "38%" }} />
                  <span className="creature-eyes" style={{ left: "72%", bottom: "44%" }} />
                </div>
                {(nearStream || onBoat) && <div className="gameplay-beacon" aria-hidden="true" />}
              </>
            )}
            <div className="gameplay-vignette" aria-hidden="true" />
            <div
              className={`forest-camera ${isWalking ? "is-walking" : ""}`}
              style={gameplayCameraStyle}
            >
              <div className="forest forest-world">
            <div className="forest-zone forest-zone-canopy" aria-hidden="true">
              <div className="forest-rays" />
              <div className="forest-mist" />
            </div>
            <div className="forest-zone forest-zone-stream" aria-hidden="true">
              <div className="stream-shimmer" />
            </div>
            <div className="forest-zone forest-zone-coast" aria-hidden="true" />
            <div className="forest-trail" aria-hidden="true" />
            <div className="dynazor-bird bird-one">^</div>
            <div className="dynazor-bird bird-two">^</div>
            {route.map((stage, index) => (
              <button
                className={`stage ${game && stage.level <= game.level ? "active" : ""}`}
                key={stage.level}
                style={{ left: `${8 + index * 14}%`, bottom: `${18 + (index % 2) * 10}%` }}
                onClick={() => loadChallenge(stage)}
              >
                <span>Level {stage.level}</span>
                {stage.title}
              </button>
            ))}
            <button
              type="button"
              className={`forest-boat ${onBoat ? "occupied" : ""} ${canBoardBoat ? "ready" : "locked"}`}
              style={{ left: onBoat ? `${playerProgress}%` : "47%" }}
              onClick={handleBoardBoat}
              disabled={!canBoardBoat || onBoat}
              aria-label={onBoat ? "Rowboat crossing the stream" : "Board the rowboat"}
            >
              <img
                className="boat-image"
                src={onBoat ? "/assets/boat-mist.png" : "/assets/boat-rowboats.png"}
                alt=""
              />
              {!onBoat && canBoardBoat && <span className="boat-label">Board boat</span>}
              {onBoat && <span className="boat-label">Crossing stream</span>}
            </button>
            {nearStream && game && !onBoat && (
              <p className="stream-hint">Small stream ahead — use the rowboat to continue.</p>
            )}
            <div
              className={`avatar ${game && isWalking ? "walking" : "idle"} ${onBoat ? "on-boat" : ""} ${game ? "gameplay-hero" : ""} ${facing === "west" ? "facing-west" : "facing-east"}`}
              style={{
                left: game ? "50%" : `${playerCoords.x}%`,
                bottom: `${playerCoords.y}%`,
              }}
            >
              {game && <span className="avatar-focus-ring" aria-hidden="true" />}
              <div className="avatar-shadow" />
              <img
                className="avatar-sprite"
                src="/player-avatar.png"
                alt={session.user.display_name}
              />
              {!game && <strong>{session.user.display_name.split(" ")[0] || "Explorer"}</strong>}
            </div>
            {game && (
              <div className="gameplay-status">
                <span>{currentStage.title}</span>
                <strong>Level {game.level}</strong>
                <small>Hold ↑↓←→ to walk · release to stop</small>
              </div>
            )}
              </div>
            </div>
          </div>
            }
          />
        </div>

        <aside className="hud">
          <h2>{game?.stage ?? "Mission Control"}</h2>
          <SubscriptionPanel
            session={session}
            billingConfig={billingConfig}
            paywallMessage={paywallMessage}
            checkoutLoading={checkoutLoading}
            onCheckout={handleCheckout}
          />
          <div className="stat-row"><span>Score</span><strong>{game?.score ?? 0}</strong></div>
          <div className="stat-row"><span>Speed</span><strong>{game?.speed ?? 1}x</strong></div>
          <div className="stat-row"><span>Level</span><strong>{game?.level ?? 4}</strong></div>
          <p>{currentStage.challenge}</p>
          {game && <p className="move-hint">Hold arrow keys to walk smoothly through the forest.</p>}
          <div className="powerups">
            <button onClick={handleBoardBoat} disabled={!canBoardBoat || onBoat}>
              <Ship size={16} /> {onBoat ? "On Boat" : "Board Boat"}
            </button>
            <button onClick={handleCarpet} disabled={!game}><Sparkles size={16} /> Flying Carpet</button>
            <button onClick={handleShield} disabled={!game}><Shield size={16} /> Animal Shield</button>
          </div>
          <div className="xr-actions">
            <button onClick={() => requestXR("immersive-vr")}>Enter VR/XR</button>
            <button onClick={() => requestXR("immersive-ar")}>Enter MR</button>
          </div>
          <small>{xrStatus}</small>
        </aside>
      </section>

      <section className={`challenge-grid ${game ? "challenge-grid-playing" : ""}`}>
        <div className="question-card">
          <div className="question-meta">
            <Bot size={18} />
            <span>{question ? `${question.subject} | Level ${question.level} | ${question.source}` : "Question source waiting"}</span>
          </div>
          <h2>{question?.prompt ?? "Start the game to receive your first JSON question."}</h2>
          <div className="options">
            {question?.options.map((option) => (
              <button className={selected === option ? "selected" : ""} key={option} onClick={() => setSelected(option)}>
                {option}
              </button>
            ))}
          </div>
          <button className="submit" disabled={!selected || !game} onClick={submitAnswer}>Submit Answer</button>
        </div>

        <div className="leaderboard">
          <h2><Crown size={20} /> Group Leaderboard</h2>
          {leaderboard.length === 0 && <p>No scores yet. Be the first explorer.</p>}
          {leaderboard.map((row, index) => (
            <div className="leader-row" key={`${row.player_id}-${index}`}>
              <span>{index + 1}. {row.player_name}</span>
              <strong>{row.score}</strong>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}

export default App;

function SubscriptionPanel({
  session,
  billingConfig,
  paywallMessage,
  checkoutLoading,
  onCheckout,
}: {
  session: AuthSession;
  billingConfig: BillingConfig | null;
  paywallMessage: string;
  checkoutLoading: boolean;
  onCheckout: (plan: Subscription["plan"]) => void;
}) {
  const active = subscriptionActive(session.subscription);
  const plans = billingConfig?.plans ?? [];

  return (
    <div className={`subscription-panel ${paywallMessage ? "subscription-panel-alert" : ""}`}>
      <div className="subscription-head">
        <CreditCard size={16} />
        <strong>{active ? "Subscription active" : "Subscribe to unlock premium levels"}</strong>
      </div>
      {session.subscription ? (
        <p className="subscription-copy">
          Plan: <b>{session.subscription.plan}</b> · Status: <b>{session.subscription.status}</b>
        </p>
      ) : (
        <p className="subscription-copy">Pay with Stripe to unlock level 8+, flying carpet, and animal shield.</p>
      )}
      {paywallMessage && <p className="subscription-alert">{paywallMessage}</p>}
      {!active && billingConfig?.enabled && plans.length > 0 && (
        <div className="subscription-actions">
          {plans.map((plan) => (
            <button
              key={plan.plan}
              type="button"
              disabled={checkoutLoading}
              onClick={() => onCheckout(plan.plan)}
            >
              Pay {formatPlanPrice(plan.amount_cents, plan.currency)} / {plan.interval}
            </button>
          ))}
        </div>
      )}
      {!active && billingConfig && !billingConfig.enabled && (
        <p className="subscription-copy">Payments are not configured. Set STRIPE_SECRET_KEY on the backend.</p>
      )}
    </div>
  );
}

function LoginScreen({
  onLogin,
  showRegister,
  setShowRegister,
}: {
  onLogin: (session: AuthSession) => void;
  showRegister: boolean;
  setShowRegister: (value: boolean) => void;
}) {
  const [username, setUsername] = useState("5197102010");
  const [password, setPassword] = useState("password");
  const [displayName, setDisplayName] = useState("OES Student");
  const [captchaChecked, setCaptchaChecked] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submitLogin() {
    if (!captchaChecked) {
      setError("Please confirm the captcha checkbox.");
      return;
    }
    setLoading(true);
    try {
      const auth = await login(username, password);
      onLogin(auth);
      setError("");
    } catch (loginError) {
      const message = loginError instanceof Error ? loginError.message : "Login failed";
      setError(
        message === "Invalid username or password"
          ? "Wrong password for this phone number. Use password as the demo password, or click Forgot password to reset it."
          : message,
      );
    } finally {
      setLoading(false);
    }
  }

  async function registerStudent() {
    setLoading(true);
    try {
      const auth = await registerAndLogin(username, password, displayName);
      onLogin(auth);
      setError("");
    } catch {
      setError("Could not create student access. Check backend connection.");
    } finally {
      setLoading(false);
    }
  }

  async function resetPassword() {
    setLoading(true);
    try {
      const auth = await registerAndLogin(username, password, displayName);
      onLogin(auth);
      setError("");
    } catch {
      setError("Could not reset password. Try Create Student Access first.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="portal-shell">
      <PortalTopbar />
      <section className="login-stage">
        <div className="login-card">
          <h1>{showRegister ? "Create Student Access" : "Participant Login"}</h1>
          <p>Access your personalized dashboard to view performance, reports, and competitions.</p>
          {showRegister && (
            <label>
              Display Name
              <input value={displayName} onChange={(event) => setDisplayName(event.target.value)} />
            </label>
          )}
          <label>
            Phone Number (Username)
            <input value={username} onChange={(event) => setUsername(event.target.value)} />
            <small>Use your phone number as your username to login</small>
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              placeholder="password"
              onChange={(event) => setPassword(event.target.value)}
            />
            <small>Demo password for this account: password</small>
          </label>
          <div className="login-help">
            <span>Default role: Student</span>
            <button type="button" onClick={resetPassword}>Forgot password?</button>
          </div>
          <label className="captcha-box">
            <input type="checkbox" checked={captchaChecked} onChange={(event) => setCaptchaChecked(event.target.checked)} />
            <span>I'm not a robot</span>
            <strong>reCAPTCHA</strong>
          </label>
          {error && <div className="login-error">{error}</div>}
          <button className="portal-primary" disabled={loading} onClick={showRegister ? registerStudent : submitLogin}>
            {loading ? "Please wait..." : showRegister ? "Create Access" : "Login"}
          </button>
          <button className="portal-link" onClick={() => setShowRegister(!showRegister)}>
            {showRegister ? "Back to Login" : "Create Student Access"}
          </button>
        </div>
      </section>
    </main>
  );
}

function PortalTopbar() {
  return (
    <header className="portal-topbar">
      <div className="oes-logo">
        <span className="oes-mark">OES</span>
        <span className="canada-flag" aria-label="Canada flag"><i /></span>
        OES Best Brain
      </div>
      <nav>
        <a>Home</a>
        <a>LeaderBoard</a>
        <button>Candidate Registration</button>
        <div className="profile-pill"><Users size={18} /></div>
      </nav>
    </header>
  );
}

function AdminDashboard({
  session,
  leaderboard,
  onLogout,
}: {
  session: AuthSession;
  leaderboard: LeaderboardRow[];
  onLogout: () => void;
}) {
  const [users, setUsers] = useState<User[]>([]);

  useEffect(() => {
    getAdminUsers(session).then(setUsers).catch(() => setUsers([]));
  }, [session]);

  const totalScore = leaderboard.reduce((sum, row) => sum + row.score, 0);
  const avgScore = leaderboard.length ? (totalScore / leaderboard.length / 100).toFixed(2) : "0.95";
  const activeSubscriptions = users.length || 1;
  const navItems: Array<{ Icon: LucideIcon; label: string; active?: boolean }> = [
    { Icon: LayoutDashboard, label: "Dashboard", active: true },
    { Icon: Shield, label: "Role Management" },
    { Icon: Users, label: "User Management" },
    { Icon: Bot, label: "Agent Management" },
    { Icon: CreditCard, label: "Subscription Usage" },
    { Icon: CreditCard, label: "Subscription Pay-In Management" },
    { Icon: BarChart3, label: "Counter Management" },
    { Icon: DollarSign, label: "Money Paid Out" },
    { Icon: CreditCard, label: "Subscription Status" },
    { Icon: Bell, label: "Subscription Notifications" },
    { Icon: Sparkles, label: "Campaign" },
    { Icon: UserCog, label: "Mobplus Postbacks" },
    { Icon: BarChart3, label: "Mobplus Subscriptions" },
  ];

  return (
    <main className="admin-shell">
      <aside className="admin-sidebar">
        <div className="sidebar-brand">OES Best Brain <Menu size={16} /></div>
        <span className="sidebar-section">MAIN</span>
        {navItems.map(({ Icon, label, active }) => (
          <button className={active ? "active" : ""} key={label}>
            <Icon size={17} /> {label}
          </button>
        ))}
        <button className="logout" onClick={onLogout}><LogOut size={17} /> Logout</button>
      </aside>
      <section className="admin-content">
        <header className="admin-topbar">
          <Menu size={18} />
          <div className="admin-top-actions">
            <input value="2026-05-01 to 2026-05-31" readOnly />
            <Bell size={18} />
            <div className="admin-avatar">A</div>
            <span>{session.user.display_name}<small>admin</small></span>
          </div>
        </header>
        <div className="analytics-head">
          <div>
            <h1>Analytics</h1>
            <p>Welcome back, {session.user.display_name}. Track participation, performance and activity.</p>
          </div>
          <span className="admin-badge">Admin</span>
        </div>
        <section className="metric-grid">
          <Metric title="Participants" value={String(users.length || 10)} />
          <Metric title="Total passes" value={String(leaderboard.length || 8)} />
          <Metric title="Avg. score" value={avgScore} />
          <Metric title="Today sessions" value="0" />
          <div className="metric-card gradient">
            <span>Active subscriptions</span>
            <strong>{activeSubscriptions}</strong>
            <small>Total: 132 - Today: 0</small>
          </div>
        </section>
        <section className="dashboard-grid">
          <div className="panel performance-panel">
            <div className="panel-head">
              <div><strong>Total performance</strong><small>Average score over time</small></div>
              <select><option>May 2026</option></select>
            </div>
            <div className="chart-lines">
              {Array.from({ length: 8 }).map((_, index) => <span key={index} />)}
              <div className="chart-dotline" />
            </div>
          </div>
          <div className="panel calculation-panel">
            <div className="panel-head">
              <div><strong>Calculation</strong><small>Score distribution</small></div>
              <select><option>May 2026</option></select>
            </div>
            <div className="pie-chart" />
            <div className="legend"><span /> 0 <span /> 1 <span /> 2 <span /> 3</div>
          </div>
        </section>
        <section className="dashboard-grid bottom">
          <div className="panel reports-panel">
            <div className="panel-head">
              <div><strong>Recent reports</strong><small>Latest activity and outcomes</small></div>
              <input placeholder="Search phone/session" />
              <button>Filter</button>
            </div>
            <table>
              <thead><tr><th>Session</th><th>Phone</th><th>Score</th><th>Time</th><th>Date</th><th>Reason</th></tr></thead>
              <tbody>
                <tr><td>108</td><td>2348166616106</td><td>0/3</td><td>31s</td><td>2026-05-07 21:33</td><td>-</td></tr>
                {leaderboard.slice(0, 3).map((row, index) => (
                  <tr key={row.player_id}><td>{109 + index}</td><td>{row.player_id}</td><td>{row.score}</td><td>42s</td><td>2026-05-20</td><td>pass</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="panel activity-panel">
            <strong>Today activity</strong>
            <small>Latest sessions</small>
            <div className="activity-item"><b>2026-05-07</b><span>Session 108 review<br />2348166616106 - 0/3 - 31s</span></div>
          </div>
        </section>
      </section>
    </main>
  );
}

function Metric({ title, value }: { title: string; value: string }) {
  return (
    <div className="metric-card">
      <span>{title}</span>
      <strong>{value}</strong>
    </div>
  );
}
