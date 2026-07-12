import { useEffect, useState } from "react";
import { Gamepad2, Globe } from "lucide-react";

type PlatformInfo = {
  name: string;
  unity_webgl_url: string;
  engines: string[];
  deployment: string[];
};

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api/v1";

type UnityPortalProps = {
  playerId?: string;
  sessionId?: string;
  fallback: React.ReactNode;
};

export function UnityPortal({ playerId, sessionId, fallback }: UnityPortalProps) {
  const [mode, setMode] = useState<"react" | "unity">("react");
  const [platform, setPlatform] = useState<PlatformInfo | null>(null);
  const [unityReady, setUnityReady] = useState(false);

  useEffect(() => {
    fetch(`${API_URL}/platform/info`)
      .then((response) => response.json())
      .then(setPlatform)
      .catch(() => setPlatform(null));
  }, []);

  useEffect(() => {
    (window as Window & { oesUnityReady?: () => void }).oesUnityReady = () => setUnityReady(true);
    return () => {
      delete (window as Window & { oesUnityReady?: () => void }).oesUnityReady;
    };
  }, []);

  const unityUrl = platform?.unity_webgl_url ?? "/unity/index.html";

  return (
    <div className="unity-portal">
      <div className="unity-portal-toolbar">
        <button className={mode === "react" ? "active" : ""} onClick={() => setMode("react")}>
          <Globe size={16} /> React Forest
        </button>
        <button className={mode === "unity" ? "active" : ""} onClick={() => setMode("unity")}>
          <Gamepad2 size={16} /> Unity HDRP / WebGL
        </button>
      </div>
      {mode === "unity" ? (
        <div className="unity-frame-wrap">
          <iframe
            className="unity-frame"
            src={`${unityUrl}?player=${encodeURIComponent(playerId ?? "guest")}&session=${encodeURIComponent(sessionId ?? "")}`}
            title="OESCanada Unity Education Forest"
            allow="xr-spatial-tracking; fullscreen"
          />
          {!unityReady && (
            <p className="unity-placeholder">
              Build Unity WebGL to <code>frontend/public/unity/</code> for cinematic HDRP gameplay.
              Showing React fallback below.
            </p>
          )}
        </div>
      ) : (
        fallback
      )}
    </div>
  );
}
