# OESCanada Education Forest — Extended Semantic Graph
# Run after semantic_graph.cypher

CREATE CONSTRAINT student_id IF NOT EXISTS FOR (s:Student) REQUIRE s.id IS UNIQUE;
CREATE CONSTRAINT region_id IF NOT EXISTS FOR (r:Region) REQUIRE r.id IS UNIQUE;
CREATE CONSTRAINT path_id IF NOT EXISTS FOR (p:LearningPath) REQUIRE p.id IS UNIQUE;
CREATE CONSTRAINT gap_id IF NOT EXISTS FOR (g:KnowledgeGap) REQUIRE g.id IS UNIQUE;
CREATE CONSTRAINT difficulty_name IF NOT EXISTS FOR (d:Difficulty) REQUIRE d.name IS UNIQUE;

UNWIND [
  {id: "forest", description: "Cinematic forest exploration with STEM hurdles"},
  {id: "river", description: "River crossings, boats, and water navigation"},
  {id: "island", description: "Navigator island classroom competitions"},
  {id: "xr_hill", description: "XR holographic learning summit"}
] AS region
MERGE (r:Region {id: region.id})
SET r.description = region.description;

MATCH (forest:Region {id: "forest"}), (river:Region {id: "river"})
MERGE (forest)-[:LEADS_TO]->(river);
MATCH (river:Region {id: "river"}), (island:Region {id: "island"})
MERGE (river)-[:LEADS_TO]->(island);
MATCH (island:Region {id: "island"}), (hill:Region {id: "xr_hill"})
MERGE (island)-[:LEADS_TO]->(hill);

UNWIND ["Mathematics", "Science", "STEM", "Logic", "Geography", "Navigation"] AS subject
MERGE (:Subject {name: subject});

UNWIND ["beginner", "standard", "advanced", "expert"] AS difficulty
MERGE (:Difficulty {name: difficulty});

UNWIND [4, 5, 6, 8, 9, 10] AS level
MATCH (l:Level {id: level})
MERGE (p:LearningPath {id: "path_level_" + toString(level)})
SET p.name = "Level " + toString(level) + " progression"
MERGE (l)-[:ON_PATH]->(p);
