# OESCanada Education Forest Architecture

OESCanada Education Forest is a web-first AI learning game that can extend into VR/XR/MR through WebXR-capable browsers and headsets.

## Runtime Flow

1. A player or group starts a session with `POST /api/v1/game/start`.
2. The game requests JSON questions by level and subject with `GET /api/v1/question/{level}/{subject}`.
3. The backend tries the OES question source first, then Claude through the LangGraph question agent, then a local fallback bank.
4. Correct answers are persisted as score events in MySQL and advance the route from forest to river, island, navigator, and XR hill.
5. Neo4j stores the semantic graph for levels, subjects, hurdles, and powerups, allowing the API to recommend subjects and expand adaptive learning logic.
6. Redis caches public questions and leaderboard responses, and backs request rate limiting across API replicas.
7. Users, roles, and subscriptions are persisted in MySQL. Admin-only endpoints currently use `X-Role: admin` and `X-User-Id` headers as a lightweight scaffold for a future JWT/OAuth provider.

## Game Route

- Level 4: Forest Gate, Mathematics.
- Level 5: Deep Forest, Science, dynazor bird defense.
- Level 6: River Path, Mathematics.
- Level 8: Boat Boarding, elementary 8 challenge.
- Level 9: Navigator Island, direction challenge.
- Level 10: XR Hill, Science shield challenge and final education secrets key.

## Data Stores

- MySQL stores `game_sessions` and `score_events`.
- MySQL also stores `users` and `subscriptions`.
- Neo4j stores semantic relationships: `Level -> Hurdle -> Subject` plus `PowerUp` requirements.
- Neo4j also models `Role` and `SubscriptionPlan` concepts for recommendation and governance logic.
- Redis stores short-lived question, answer-key, leaderboard, and rate-limit data.
- Claude is used only when configured with `ANTHROPIC_API_KEY`.

## Slide Endpoints Implemented

- `POST /api/v1/game/start`
- `POST /api/v1/game/state`
- `GET /api/v1/question/{level}/{subject}`
- `POST /api/v1/answer/validate`
- `GET /api/v1/scores/{player_id}`
- `GET /api/v1/leaderboard`
- `POST /api/v1/carpet/unlock`
- `POST /api/v1/shield/activate`

User and admin endpoints:

- `POST /api/v1/users`
- `GET /api/v1/admin/users`
- `POST /api/v1/admin/subscriptions`
- `PATCH /api/v1/admin/subscriptions/{subscription_id}`

Additional semantic endpoints:

- `POST /api/v1/semantic/bootstrap`
- `GET /api/v1/semantic/level/{level}/subjects`
