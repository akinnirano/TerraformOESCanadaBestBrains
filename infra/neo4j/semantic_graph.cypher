CREATE CONSTRAINT level_id IF NOT EXISTS FOR (l:Level) REQUIRE l.id IS UNIQUE;
CREATE CONSTRAINT subject_name IF NOT EXISTS FOR (s:Subject) REQUIRE s.name IS UNIQUE;
CREATE CONSTRAINT hurdle_id IF NOT EXISTS FOR (h:Hurdle) REQUIRE h.id IS UNIQUE;
CREATE CONSTRAINT powerup_id IF NOT EXISTS FOR (p:PowerUp) REQUIRE p.id IS UNIQUE;
CREATE CONSTRAINT role_name IF NOT EXISTS FOR (r:Role) REQUIRE r.name IS UNIQUE;
CREATE CONSTRAINT plan_name IF NOT EXISTS FOR (p:SubscriptionPlan) REQUIRE p.name IS UNIQUE;

UNWIND [
  {id: 4, name: "Forest Gate", stage: "forest", difficulty: "basic"},
  {id: 5, name: "Deep Forest", stage: "forest", difficulty: "intermediate"},
  {id: 6, name: "River Path", stage: "river", difficulty: "elementary"},
  {id: 8, name: "Boat Boarding", stage: "island", difficulty: "elementary 8"},
  {id: 9, name: "Navigator Challenge", stage: "island", difficulty: "elementary 9"},
  {id: 10, name: "XR Hill", stage: "hill", difficulty: "advanced"}
] AS level
MERGE (l:Level {id: level.id})
SET l += level;

UNWIND ["Mathematics", "Science", "Navigation", "Environment", "Technology"] AS subject
MERGE (:Subject {name: subject});

UNWIND [
  {id: "forest_math", description: "Solve math hurdle to open the forest path", level: 4, subject: "Mathematics"},
  {id: "forest_science", description: "Send away dynazor birds with science", level: 5, subject: "Science"},
  {id: "boat_pass", description: "Earn boat access across the river", level: 8, subject: "Mathematics"},
  {id: "navigator", description: "Choose the correct island direction", level: 9, subject: "Navigation"},
  {id: "animal_shield", description: "Activate animal shield for the final hill", level: 10, subject: "Science"}
] AS hurdle
MATCH (l:Level {id: hurdle.level})
MERGE (s:Subject {name: hurdle.subject})
MERGE (h:Hurdle {id: hurdle.id})
SET h.description = hurdle.description
MERGE (l)-[:HAS_HURDLE]->(h)
MERGE (h)-[:ASKS_SUBJECT]->(s);

UNWIND [
  {id: "flying_carpet", description: "Speed boost after solving a tough question"},
  {id: "animal_shield", description: "Protects player from animals on the final hill"}
] AS powerup
MERGE (p:PowerUp {id: powerup.id})
SET p.description = powerup.description;

UNWIND [
  {name: "student", description: "Can play subscribed/free levels and track score"},
  {name: "teacher", description: "Can supervise group learning"},
  {name: "admin", description: "Can manage users and subscriptions"}
] AS role
MERGE (r:Role {name: role.name})
SET r.description = role.description;

UNWIND [
  {name: "free", maxLevel: 6},
  {name: "school", maxLevel: 10},
  {name: "premium", maxLevel: 10},
  {name: "enterprise", maxLevel: 10}
] AS plan
MERGE (p:SubscriptionPlan {name: plan.name})
SET p.maxLevel = plan.maxLevel;

MATCH (student:Role {name: "student"}), (free:SubscriptionPlan {name: "free"})
MERGE (student)-[:DEFAULT_PLAN]->(free);

MATCH (admin:Role {name: "admin"}), (enterprise:SubscriptionPlan {name: "enterprise"})
MERGE (admin)-[:MANAGES]->(enterprise);
