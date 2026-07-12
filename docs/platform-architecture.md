# OESCanada Education Forest — Platform Architecture

Globally scalable AI educational metaverse combining Unity XR gameplay, adaptive AI learning, semantic graph intelligence, multiplayer collaboration, and immersive STEM education.

## System Layers

```
┌─────────────────────────────────────────────────────────────────┐
│  Clients: Unity WebGL │ Unity VR/XR/MR │ React WebXR Portal   │
└───────────────────────────────┬─────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────┐
│  FastAPI Platform API                                           │
│  Game │ Tutor │ Multiplayer │ MCP │ Semantic │ Auth             │
└───────┬─────────────┬──────────────┬────────────┬───────────────┘
        │             │              │            │
   ┌────▼────┐   ┌────▼────┐   ┌─────▼─────┐ ┌───▼────┐
   │ MySQL   │   │ Redis   │   │ Neo4j     │ │ Qdrant │
   │ scores  │   │ cache   │   │ semantic  │ │ vector │
   │ users   │   │ rooms   │   │ graph     │ │ memory │
   └─────────┘   └─────────┘   └───────────┘ └────────┘
                        │
              ┌─────────▼──────────┐
              │ Claude + LangGraph │
              │ MCP Coordinator    │
              └────────────────────┘
```

## Game Engines

| Engine | Role |
|--------|------|
| **Unity HDRP** | Primary cinematic forest, rivers, wildlife AI, boats, carpets, XR |
| **React** | Web portal, login, admin, WebXR fallback, Unity iframe host |

## Educational Progression (Level 4 → 10)

| Level | Region | Subjects |
|-------|--------|----------|
| 4 | Forest Gate | Mathematics |
| 5 | Deep Forest | Science |
| 6 | River Path | Mathematics, STEM |
| 8 | Boat Boarding | Mathematics |
| 9 | Navigator Island | Navigation, Geography |
| 10 | XR Hill | Science, Logic |

## Question Sources

1. OES WebApp JSON — `applications.oes.com.ng/OESWebApp/`
2. Claude AI generation — adaptive difficulty
3. LangGraph question agent — orchestrated fallback pipeline

## Answer Outcomes

**Correct:** speed boosts, shields, pathways, boats, flying carpets, XR tools

**Incorrect:** wildlife attacks, storms, movement delay, puzzle locks, knowledge gaps recorded in Neo4j

## AI Stack

### Claude
- Question generation
- Hints and explanations
- NPC dialogue
- Dynamic scenarios
- Learning analysis

### LangGraph
- `question_agent` — inspect → generate → fallback
- `education_orchestrator` — question, hint, analysis, scenario agents

### MCP Coordinator
Tools exposed at `POST /api/v1/mcp/tools`:

| Tool | Purpose |
|------|---------|
| `generate_question` | Claude + fallback questions |
| `tutor_hint` | Adaptive hints |
| `analyze_learning` | Mastery and gap analysis |
| `generate_scenario` | Dynamic educational scenarios |
| `npc_dialogue` | In-character forest NPCs |
| `semantic_learning_path` | Neo4j curriculum paths |
| `multiplayer_room` | Classroom room sync |
| `fetch_oes_question` | OES WebApp source |

## Neo4j Semantic Model

- **Student** — learner identity
- **Subject** — Mathematics, Science, STEM, Logic, Geography, Navigation
- **Level / Region / LearningPath** — educational progression
- **Hurdle / PowerUp** — gameplay gates and rewards
- **KnowledgeGap** — wrong-answer remediation tracking
- **Difficulty** — beginner → expert

Bootstrap:

```bash
curl -X POST http://localhost:8000/api/v1/semantic/bootstrap
```

Extended graph: `infra/neo4j/extended_graph.cypher`

## Multiplayer

Redis-backed room state:

- `POST /api/v1/multiplayer/join`
- `POST /api/v1/multiplayer/sync`
- `GET /api/v1/multiplayer/rooms/{room_id}/leaderboard`

Unity `MultiplayerSync.cs` publishes player transforms every 500ms.

## Unity HDRP Environment Systems

Located in `unity/OESCanadaEducationForest/`:

- Procedural terrain and river streams
- Dynamic weather (fog, rain, storms)
- Day/night volumetric lighting
- Wildlife AI (dynazor birds, attacks)
- Boat and flying carpet navigation
- XR holographic STEM panels
- Immersive spatial audio

Build WebGL output to `frontend/public/unity/` for browser deployment.

## Deployment

```bash
docker compose up -d --build
```

| Service | URL |
|---------|-----|
| React + Unity portal | http://localhost:8080 |
| FastAPI | http://localhost:8000/docs |
| Neo4j | http://localhost:7474 |
| Qdrant | http://localhost:6333 |

## Environment Variables

```text
ANTHROPIC_API_KEY=
QDRANT_URL=http://qdrant:6333
UNITY_WEBGL_URL=/unity/index.html
```

## Scalability Path

1. CDN in front of Unity WebGL + React static assets
2. Kubernetes HPA for FastAPI (`k8s/`)
3. Managed MySQL / Neo4j / Redis in production
4. Unity dedicated servers or Netcode relay for large classrooms
5. Regional Qdrant clusters for AI memory
