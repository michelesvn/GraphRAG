// Fictional person-company-project dataset. Load into a separate empty demonstration database.
// Initial nodes
MERGE (p:Person {name: "Mario"});
MERGE (a:Company {name: "Acme S.p.A."});
MERGE (pr:Project {name: "Project X"});

// Additional example nodes
MERGE (:Person {name: "Giulia"});
MERGE (:Person {name: "Luca"});
MERGE (:Person {name: "Paolo"});
MERGE (:Person {name: "Francesca"});
MERGE (:Person {name: "Chiara"});
MERGE (:Person {name: "Sara"});
MERGE (:Person {name: "Marco"});
MERGE (:Person {name: "Elena"});
MERGE (:Person {name: "Alessandro"});
MERGE (:Person {name: "Valeria"});
MERGE (:Company {name: "Beta Ltd"});
MERGE (:Company {name: "Gamma Spa"});
MERGE (:Company {name: "Delta Ltd"});
MERGE (:Company {name: "Zeta Corp"});
MERGE (:Project {name: "Project Y"});
MERGE (:Project {name: "Project Z"});
MERGE (:Project {name: "Project W"});
MERGE (:Project {name: "Project K"});
MERGE (:Project {name: "Project J"});
MERGE (:Project {name: "Project M"});
MERGE (:Project {name: "Project T"});

// Additional nodes
// People
MERGE (:Person {name: "Federica"});
MERGE (:Person {name: "Giorgio"});
MERGE (:Person {name: "Simone"});

// Companies
MERGE (:Company {name: "Epsilon SRL"});
MERGE (:Company {name: "Omega Spa"});

// Projects
MERGE (:Project {name: "Project Q"});
MERGE (:Project {name: "Project S"});

// Initial relationships
MATCH (p:Person {name: "Mario"}), (a:Company {name: "Acme S.p.A."}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Mario"}), (pr:Project {name: "Project X"}) MERGE (p)-[:MANAGES]->(pr);

MATCH (p:Person {name: "Giulia"}), (a:Company {name: "Beta Ltd"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Luca"}), (a:Company {name: "Gamma Spa"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Paolo"}), (a:Company {name: "Delta Ltd"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Francesca"}), (a:Company {name: "Zeta Corp"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Chiara"}), (a:Company {name: "Beta Ltd"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Sara"}), (a:Company {name: "Gamma Spa"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Marco"}), (a:Company {name: "Delta Ltd"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Elena"}), (a:Company {name: "Zeta Corp"}) MERGE (p)-[:WORKS_FOR]->(a);

MATCH (p:Person {name: "Giulia"}), (pr:Project {name: "Project Y"}) MERGE (p)-[:MANAGES]->(pr);
MATCH (p:Person {name: "Luca"}), (pr:Project {name: "Project Z"}) MERGE (p)-[:MANAGES]->(pr);
MATCH (p:Person {name: "Paolo"}), (pr:Project {name: "Project W"}) MERGE (p)-[:MANAGES]->(pr);
MATCH (p:Person {name: "Francesca"}), (pr:Project {name: "Project K"}) MERGE (p)-[:MANAGES]->(pr);
MATCH (p:Person {name: "Chiara"}), (pr:Project {name: "Project J"}) MERGE (p)-[:MANAGES]->(pr);
MATCH (p:Person {name: "Sara"}), (pr:Project {name: "Project M"}) MERGE (p)-[:MANAGES]->(pr);
MATCH (p:Person {name: "Marco"}), (pr:Project {name: "Project T"}) MERGE (p)-[:MANAGES]->(pr);

MATCH (pr:Project {name: "Project Y"}), (a:Company {name: "Beta Ltd"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (pr:Project {name: "Project Z"}), (a:Company {name: "Gamma Spa"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (pr:Project {name: "Project W"}), (a:Company {name: "Delta Ltd"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (pr:Project {name: "Project K"}), (a:Company {name: "Zeta Corp"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (pr:Project {name: "Project J"}), (a:Company {name: "Beta Ltd"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (pr:Project {name: "Project M"}), (a:Company {name: "Gamma Spa"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (pr:Project {name: "Project T"}), (a:Company {name: "Delta Ltd"}) MERGE (pr)-[:BELONGS_TO]->(a);

// Collaborations between people (undirected)
MATCH (p1:Person {name: "Mario"}), (p2:Person {name: "Giulia"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);
MATCH (p1:Person {name: "Luca"}), (p2:Person {name: "Paolo"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);
MATCH (p1:Person {name: "Francesca"}), (p2:Person {name: "Chiara"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);
MATCH (p1:Person {name: "Sara"}), (p2:Person {name: "Marco"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);
MATCH (p1:Person {name: "Elena"}), (p2:Person {name: "Alessandro"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);
MATCH (p1:Person {name: "Valeria"}), (p2:Person {name: "Mario"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);

// Additional relationships
// People and companies
MATCH (p:Person {name: "Federica"}), (a:Company {name: "Epsilon SRL"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Giorgio"}), (a:Company {name: "Omega Spa"}) MERGE (p)-[:WORKS_FOR]->(a);
MATCH (p:Person {name: "Simone"}), (a:Company {name: "Epsilon SRL"}) MERGE (p)-[:WORKS_FOR]->(a);

// Project management and affiliation
MATCH (p:Person {name: "Federica"}), (pr:Project {name: "Project Q"}) MERGE (p)-[:MANAGES]->(pr);
MATCH (p:Person {name: "Giorgio"}), (pr:Project {name: "Project S"}) MERGE (p)-[:MANAGES]->(pr);

MATCH (pr:Project {name: "Project Q"}), (a:Company {name: "Epsilon SRL"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (pr:Project {name: "Project S"}), (a:Company {name: "Omega Spa"}) MERGE (pr)-[:BELONGS_TO]->(a);

// Additional collaborations
MATCH (p1:Person {name: "Federica"}), (p2:Person {name: "Giorgio"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);
MATCH (p1:Person {name: "Simone"}), (p2:Person {name: "Mario"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);
MATCH (p1:Person {name: "Simone"}), (p2:Person {name: "Elena"}) MERGE (p1)-[:COLLABORATES_WITH]-(p2);

// Cross-links between existing nodes
MATCH (pr:Project {name: "Project X"}), (a:Company {name: "Omega Spa"}) MERGE (pr)-[:BELONGS_TO]->(a);
MATCH (p:Person {name: "Simone"}), (pr:Project {name: "Project X"}) MERGE (p)-[:MANAGES]->(pr);
