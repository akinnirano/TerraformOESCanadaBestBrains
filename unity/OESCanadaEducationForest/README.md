# OESCanada Education Forest — Unity HDRP Project

Unity is the **primary game engine** for cinematic forest environments, WebGL deployment, VR/XR/MR, and multiplayer gameplay.

## Requirements

- Unity 2022.3 LTS or newer
- **HDRP** (High Definition Render Pipeline) for ultra-realistic forest rendering
- Input System package
- Netcode for GameObjects (multiplayer)
- XR Interaction Toolkit (VR/MR)
- Addressables (WebGL streaming)

## HDRP Environment Stack

| System | Script | Purpose |
|--------|--------|---------|
| Procedural terrain | `Environment/ProceduralTerrainDirector.cs` | Forest floor, river banks, island hills |
| Weather | `Environment/WeatherDirector.cs` | Rain, storms, fog density |
| Day/night | `Environment/DayNightCycle.cs` | Sun, moon, volumetric lighting |
| Wildlife AI | `Gameplay/WildlifeDirector.cs` | Dynazor birds, animal attacks |
| Water | `Environment/RiverStreamController.cs` | Streams, waterfalls, boat zones |
| Audio | `Environment/ForestAmbienceDirector.cs` | Immersive spatial audio |
| XR | `XR/XRLearningPortal.cs` | Holographic STEM panels |
| API bridge | `Networking/OESApiClient.cs` | FastAPI questions, tutor, MCP |
| Multiplayer | `Networking/MultiplayerSync.cs` | Redis-backed room sync |
| WebGL | `Platform/WebGLBridge.cs` | React portal integration |

## Setup

1. Create a new **3D HDRP** project or migrate `My project/` from URP:
   - Window → Rendering → Render Pipeline Converter → URP to HDRP
2. Copy `Assets/Scripts/` from this folder into your Unity project.
3. Set API base URL in `OESApiClient`:
   ```csharp
   public string apiBaseUrl = "http://localhost:8000/api/v1";
   ```
4. Build **WebGL**:
   - File → Build Settings → WebGL
   - Output to `frontend/public/unity/`
   - Enable **Decompression Fallback** and **Wasm2020** for modern browsers

## Scene Flow (Level 4 → 10)

```
Forest Gate (L4) → Deep Forest (L5) → River Path (L6)
  → Boat Boarding (L8) → Navigator Island (L9) → XR Hill (L10)
```

## Backend Integration

All gameplay events call the FastAPI platform:

- `POST /question/{level}/{subject}` — JSON / OES / Claude questions
- `POST /answer/validate` — rewards, hazards, unlocks
- `POST /tutor/hint` — Claude adaptive hints
- `POST /mcp/tools` — LangGraph + MCP coordination
- `POST /multiplayer/sync` — classroom competitions

## Web Portal

The React portal at `http://localhost:8080` embeds the Unity WebGL build in an iframe and provides login, admin, and WebXR fallback when Unity is unavailable.

## Existing Project

A Unity project exists at `My project/` (URP template). Use the HDRP migration steps above or create `OESCanadaEducationForest` as a dedicated HDRP project and import these scripts.
