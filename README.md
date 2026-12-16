# GraphRAG

A graph-based question-answering system that combines semantic retrieval, controlled graph expansion and LLM-generated Cypher queries to explore Neo4j knowledge graphs in natural language.

The system works with an existing graph rather than constructing one from documents. It uses a sentence embedding model for retrieval and a local large language model for query and answer generation.

## Architecture

1. **Graph extraction.** Retrieve node labels, properties, relationships and node degrees from Neo4j.
2. **Question rewriting.** Reformulate the question as an explicit retrieval goal using the LLM.
3. **Semantic retrieval.** Represent nodes as text, compute sentence embeddings and identify relevant nodes using cosine similarity on the original question and its individual words.
4. **Controlled expansion.** Explore nearby nodes through graph relationships, filtering neighbors using a node-degree heuristic.
5. **Schema enrichment.** Combine graph structure, property names and relevant node examples into a contextual schema.
6. **Cypher generation.** Use a local LLM with few-shot prompts to translate the question into a Cypher query.
7. **Query execution.** Execute read queries in Neo4j, applying fallback transformations when the generated query cannot retrieve useful results.
8. **Answer generation.** Use the retrieved records to generate a natural language answer grounded in the graph.

## Technologies

- Python
- Neo4j and Cypher
- Ollama (Qwen3 4B by default)
- Sentence Transformers (all-MiniLM-L6-v2 by default)
- NumPy and scikit-learn

## Getting started

### Prerequisites

- Python 3.11 or 3.12 recommended.
- A running local Neo4j 5 instance with an empty disposable database.
- Neo4j Cypher Shell, or access to Neo4j Browser, to load the example graph.
- Ollama installed locally.
- Internet access for the initial dependency and model downloads, and sufficient memory and disk space to run the selected models.

Open a terminal in the project directory (the directory containing `main.py` and `requirements.txt`). Create a virtual environment and install the Python dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell, use `py -3.12 -m venv .venv` (or select Python 3.11 instead), then activate the environment using `.\.venv\Scripts\Activate.ps1` and run the same installation command.

Copy the example configuration:

```bash
cp .env.example .env
```

Set `NEO4J_PASSWORD` in your local `.env` file to match the password configured on your Neo4j instance. The example configuration uses the default local database and a local Ollama server. Adjust these connection settings if needed, but use only disposable or non-sensitive data. Never commit `.env`.

Start the Ollama service if it is not already running (use the Ollama desktop application or run `ollama serve` in a separate terminal), then download the default model:

```bash
ollama pull qwen3:4b
```

The embedding model downloads automatically on first use if it is not already cached.

### Load the demonstration graph

The primary example represents a fictional smart home with rooms, devices, sensors, class hierarchies and state information.

Load `examples/smart_home.cypher` into an empty demonstration database using Neo4j's Cypher Shell:

```bash
cypher-shell -a bolt://localhost:7687 -u neo4j -d neo4j -f examples/smart_home.cypher
```

Use the local password when prompted and adjust the URI, username and database if your configuration differs. Alternatively, execute the two semicolon-delimited statements separately in Neo4j Browser.

The second dataset, `examples/person_company_project.cypher`, contains fictional people, companies and projects. It can be used to explore a different graph structure. Load it into a separate empty demo database and change the connection configuration accordingly. The supplied evaluation questions are specific to the smart-home dataset.

### Ask questions

Start the interactive command-line interface:

```bash
python main.py
```

Alternatively, run a single question:

```bash
python main.py --question "Which rooms contain dimmable lights?"
```

The interface reports when fallback transformations were applied. Use `--verbose` to inspect the rewritten goal, generated Cypher, fallback stage and retrieved records. Enter `/quit` to exit interactive mode. The original retrieval examples and prompts were written in English. Restart the interface if the database changes, since the graph snapshot and embeddings are prepared at initialization.

Other example questions:

- What's the current temperature in the kitchen?
- Which devices are currently on in the house?
- Which rooms contain occupancy sensors?
- What is the setting of Lamp 2?

### Evaluate the pipeline

The original evaluation dataset contains 66 natural language questions and corresponding reference answers. Smaller subsets are included for faster experimentation.

Start with the five-question subset:

```bash
python evaluate.py --dataset examples/sample_queries_mini.json
```

For the full set:

```bash
python evaluate.py --dataset examples/sample_queries.json
```

To save detailed results for comparison:

```bash
python evaluate.py --dataset examples/sample_queries.json --output results/evaluation.json
```

The single-question subset is in `examples/sample_queries_micro.json`. Both interactive and evaluation commands also support `--retrieval-profile standard` (default) or `--retrieval-profile broad` to compare the original retrieval parameter configurations.

The reference questions and answer strings are preserved from the original experiment for comparison. The prompts and implementation have been refined, so historical performance measurements should not be treated as results of this version. The evaluator reports generated and reference answers; it does not calculate an automatic accuracy score. Some historical reference answers assume information not directly represented by the demonstration schema. For example, question 52 asks about device malfunctions, but the graph has no malfunction/error property; question 21 describes sensor status alongside device power states, although the sensors do not have a power-state property. Treat these cases as requiring manual interpretation rather than conclusive predictions about the graph. A missing property or record does not establish that the corresponding fact is false.

The JSON export can include generated queries and retrieved graph data. Keep exports from non-demonstration graphs private, and do not commit them to the repository. The suggested `results/` directory is ignored by Git.

## Project structure

- `graphrag/`: retrieval, graph access, prompt templates, query generation and shared pipeline.
- `main.py`: interactive and single-question interface.
- `evaluate.py`: batch evaluation and optional JSON export.
- `examples/`: graph seed scripts and question datasets.
- `tests/`: offline unit tests.

## Configuration

| Environment variable | Purpose | Example value |
| --- | --- | --- |
| `NEO4J_URI` | Bolt connection URI | `bolt://localhost:7687` |
| `NEO4J_USER` | Database user | `neo4j` |
| `NEO4J_PASSWORD` | Local database password | Required |
| `NEO4J_DATABASE` | Database name | `neo4j` |
| `NEO4J_TIMEOUT` | Read transaction timeout (seconds) | `30` |
| `NEO4J_MAX_RECORDS` | Maximum records per generated query | `1000` |
| `OLLAMA_HOST` | Ollama server URL | `http://localhost:11434` |
| `OLLAMA_MODEL` | Language model | `qwen3:4b` |
| `OLLAMA_TIMEOUT` | Language-model request timeout (seconds) | `300` |
| `EMBEDDING_MODEL` | Sentence embedding model | `sentence-transformers/all-MiniLM-L6-v2` |

## Tests

Run the offline unit tests from the project directory:

```bash
python -m unittest discover -s tests -v
```

The unit tests use controlled inputs and test doubles. Full integration with Neo4j, Ollama and downloaded model weights requires a separate local run.

## Limitations

This is an experimental implementation intended for small knowledge graphs. Embeddings are computed in memory, and graph expansion uses a degree-based heuristic. Neo4j's schema visualization reflects database metadata; the resulting view can include theoretical label-to-label relationships that are not present in the actual graph.

The generated query may be incorrect or incomplete. Fallback transformations are conservative, heuristic repairs, not a general Cypher parser, and may skip complex or multiline clauses they cannot safely handle. Some transformations can also reduce precision by broadening the result set. Review any fallback and the returned graph data when accuracy matters.

The configurable generated-query record limit bounds the number of records retrieved, not the size of their contents or the model's token budget. Large results and enriched schemas can exceed the local model's available context window. For more complex graphs, use appropriately sized context settings in Ollama and keep in mind that larger context windows require more memory.

Use a disposable local database for experimentation. Generated queries are checked to permit a restricted set of read operations, but application-level checks are not a security sandbox; use a read-only database account where available, restrict network exposure, and do not connect the demo to a privileged account on a shared or production database.

## Authors

See [AUTHORS.md](AUTHORS.md).

No open-source license is included.
