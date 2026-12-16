# GraphRAG

Python-based question-answering system for knowledge graphs, combining semantic retrieval, graph expansion and LLM-powered Cypher query generation.

## Overview

GraphRAG is designed to enable natural language interaction with knowledge graphs stored in Neo4j.

The system combines semantic information retrieval, graph exploration and Large Language Models (LLMs) to identify relevant graph entities, generate executable Cypher queries and produce natural language answers based on the retrieved information.

The project explores how the integration of semantic and structural graph information can support the translation of natural language questions into structured database queries.

## Key Features

- Natural language querying of Neo4j knowledge graphs.
- LLM-powered question reformulation.
- Semantic node retrieval using sentence embeddings and cosine similarity.
- Whole-question and word-level semantic matching.
- Controlled graph expansion based on relationships and node degree.
- Dynamic graph schema enrichment.
- Few-shot prompting for Cypher query generation.
- Query execution and heuristic fallback mechanisms.
- Natural language answer generation based on retrieved graph data.
- Local LLM integration through Ollama.
- Interactive querying and batch evaluation.
- Configurable retrieval parameters and language models.

## Architecture

The project is organized into four main components:

### Graph Management

The graph management component handles the connection to Neo4j, extraction of graph entities and relationships, schema analysis and exploration of neighboring nodes.

### Semantic Retrieval

The retrieval component represents graph nodes through textual descriptions and sentence embeddings. Relevant nodes are identified through semantic similarity with the original question and its individual words, and subsequently expanded using graph relationships.

### Query Generation and Execution

The query generation component combines the reformulated question with an enriched graph schema to generate Cypher queries using a local Large Language Model.

Heuristic fallback mechanisms are included to handle selected cases of unsuccessful query execution or empty results.

### Answer Generation

The answer generation component processes the information retrieved from Neo4j and uses the language model to formulate a natural language response grounded in the available graph data.

### Processing Workflow

```
Natural Language Question
          |
          v
Question Reformulation
          |
          v
Semantic Node Retrieval
          |
          v
Controlled Graph Expansion
          |
          v
Graph Schema Enrichment
          |
          v
LLM-powered Cypher Generation
          |
          v
Query Execution and Fallback
          |
          v
Natural Language Answer
```

## Retrieval and Query Generation

The retrieval pipeline combines several techniques to provide relevant contextual information to the language model.

| Technique | Purpose |
|---|---|
| Question Reformulation | Convert natural language questions into explicit information retrieval goals |
| Sentence Embeddings | Represent graph entities and questions in a semantic vector space |
| Cosine Similarity | Identify semantically relevant graph nodes |
| Whole-Question and Word-Level Matching | Retrieve entities based on both overall question meaning and individual words |
| Graph Expansion | Retrieve additional contextual information through graph relationships |
| Node Degree Analysis | Guide the expansion of relevant graph neighborhoods |
| Schema Enrichment | Provide structural information and relevant entity examples |
| Few-Shot Prompting | Guide natural language to Cypher translation |
| Query Fallback | Attempt alternative query formulations when necessary |

Two retrieval configurations, `standard` and `broad`, are available to explore different retrieval parameters.

## Example Knowledge Graphs

The project includes two synthetic knowledge graphs for experimentation.

| Dataset | Description |
|---|---|
| Smart Home | Rooms, devices, sensors, device classifications and state information |
| Person-Company-Project | People, companies, projects and their relationships |

Both datasets contain fictional information and can be loaded into a local Neo4j database using the provided Cypher scripts.

The smart home knowledge graph is used as the reference dataset for the evaluation framework.

## Evaluation

The project includes an experimental evaluation framework based on 66 natural language questions and corresponding reference answers associated with the smart home knowledge graph.

Three evaluation datasets are provided:

| Dataset | Questions |
|---|---:|
| sample_queries_micro.json | 1 |
| sample_queries_mini.json | 5 |
| sample_queries.json | 66 |

The evaluation framework allows users to:

- Execute predefined question datasets.
- Compare generated answers with reference answers.
- Inspect generated Cypher queries and retrieved records.
- Analyze execution errors and fallback mechanisms.
- Compare different retrieval configurations.
- Export evaluation results in JSON format.

Answer quality is evaluated through manual comparison rather than an automatically calculated accuracy score. Some reference answers require interpretation according to the information available in the graph.

## Technologies

| Technology | Purpose |
|---|---|
| Python | Application development and workflow orchestration |
| Neo4j | Knowledge graph storage and management |
| Cypher | Graph database querying |
| Ollama | Local language model integration |
| Qwen3 | Default language model for query and answer generation |
| Sentence Transformers | Semantic text embeddings |
| all-MiniLM-L6-v2 | Default sentence embedding model |
| NumPy | Numerical operations and similarity computation |
| scikit-learn | Embedding normalization |
| python-dotenv | Environment variable management |

## Project Structure

```
GraphRAG/
├── examples/
│   ├── person_company_project.cypher
│   ├── smart_home.cypher
│   ├── sample_queries.json
│   ├── sample_queries_micro.json
│   └── sample_queries_mini.json
├── graphrag/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   ├── graph.py
│   ├── neo4j_client.py
│   ├── ollama_client.py
│   ├── pipeline.py
│   ├── prompts.py
│   ├── query_generation.py
│   └── retrieval.py
├── tests/
│   ├── test_cli.py
│   ├── test_clients.py
│   ├── test_dataset.py
│   ├── test_graph.py
│   ├── test_pipeline.py
│   ├── test_query_generation.py
│   ├── test_retrieval.py
│   └── test_workflow.py
├── .env.example
├── .gitignore
├── AUTHORS.md
├── LICENSE
├── README.md
├── evaluate.py
├── main.py
└── requirements.txt
```

The `graphrag` directory contains the main application components, while the `examples` and `tests` directories provide demonstration datasets and automated unit tests.

## Installation

### Prerequisites

- Python 3.11 or 3.12 recommended
- Git
- Neo4j 5
- Neo4j Browser or Cypher Shell
- Ollama
- Sufficient memory and disk space to run the selected models
- Internet access for initial dependency and model downloads

### Clone the Repository

```bash
git clone https://github.com/michelesvn/GraphRAG.git
cd GraphRAG
```

### Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the virtual environment on macOS or Linux:

```bash
source .venv/bin/activate
```

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure the Environment

Create a local `.env` file using the provided configuration template.

On macOS or Linux:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the environment variables according to your local setup:

```env
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_neo4j_password
NEO4J_DATABASE=neo4j
NEO4J_TIMEOUT=30
NEO4J_MAX_RECORDS=1000

OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=qwen3:4b
OLLAMA_TIMEOUT=300

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

Additional retrieval parameters can be adjusted in `graphrag/config.py`.

Never commit passwords or other sensitive credentials to the repository.

### Configure Ollama

Start the local Ollama service and download the default language model:

```bash
ollama pull qwen3:4b
```

The sentence embedding model is downloaded automatically on first execution if it is not already available locally.

### Load the Example Knowledge Graph

Start Neo4j and prepare an empty demonstration database.

Load the smart home knowledge graph using Cypher Shell:

```bash
cypher-shell -a bolt://localhost:7687 -u neo4j -d neo4j -f examples/smart_home.cypher
```

Alternatively, execute the two statements contained in `examples/smart_home.cypher` separately through Neo4j Browser.

The second demonstration graph can be loaded into a separate empty database for additional experimentation.

## Usage

Run the following commands from the project root directory after installing the dependencies and completing the configuration.

### Interactive Querying

```bash
python main.py
```

The interactive workflow allows users to submit natural language questions about the selected knowledge graph.

Example questions include:

- Which rooms contain dimmable lights?
- What's the current temperature in the kitchen?
- Which devices are currently on in the house?
- Which rooms contain occupancy sensors?
- What is the setting of Lamp 2?

Enter `/quit` to exit the interactive session.

Restart the application if the underlying knowledge graph changes, since graph information and embeddings are prepared during initialization.

### Single Question

```bash
python main.py --question "Which rooms contain dimmable lights?"
```

### Batch Evaluation

Run a preliminary evaluation using the five-question subset:

```bash
python evaluate.py --dataset examples/sample_queries_mini.json
```

Execute the complete evaluation dataset:

```bash
python evaluate.py --dataset examples/sample_queries.json
```

### Retrieval Configuration

Run the application using the broader retrieval configuration:

```bash
python main.py --retrieval-profile broad
```

Both interactive querying and batch evaluation support the `--retrieval-profile` option.

Use the `--verbose` option to inspect generated Cypher queries, retrieved records and fallback information.

### Output

The system produces natural language answers based on information retrieved from the knowledge graph.

Evaluation results can also be exported in JSON format:

```bash
python evaluate.py --dataset examples/sample_queries.json --output results/evaluation.json
```

The exported results include generated and reference answers, retrieved graph data, Cypher queries, execution errors and evaluation timing.

Evaluation exports containing private or sensitive graph data should not be published.

### Testing

Run the offline unit tests:

```bash
python -m unittest discover -s tests -v
```

Full integration testing requires a running Neo4j instance, Ollama and the configured models.

## Limitations

The project is an experimental implementation designed primarily for small knowledge graphs.

Semantic retrieval is performed in memory, while graph expansion and query fallback rely on heuristic techniques. The accuracy of generated queries and answers may vary depending on graph complexity, retrieval settings and language model capabilities.

Fallback transformations may broaden query results and reduce precision. Large graph schemas and query results may also exceed the language model's available context window.

The evaluation dataset preserves the original reference answers for comparison. Historical performance measurements should not be interpreted as verified results of the current implementation.

Use an isolated demonstration database and, where available, a read-only database account. Application-level query restrictions should not be considered a complete security mechanism.

## Academic Context

GraphRAG was developed as part of the Formal Languages and Compilers course in the Master's degree programme in Computer Engineering at Politecnico di Bari.

The project explores the integration of semantic information retrieval, knowledge graphs and Large Language Models for the translation of natural language questions into structured database queries.

It is intended for educational and experimental purposes.

## Authors

See [AUTHORS.md](AUTHORS.md).

## License

This project is licensed under the Apache License 2.0.

See the [LICENSE](LICENSE) file for details.
