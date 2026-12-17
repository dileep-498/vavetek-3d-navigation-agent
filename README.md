# VAVETEK Autonomous 3D Navigation AI Agent

## 1. Project Overview

This project implements an AI-assisted 3D navigation agent that interprets natural-language navigation requests, generates candidate routes, validates them against environmental constraints, and recommends the most suitable valid route.

The system combines an LLM-based interface with deterministic Python navigation algorithms. Route generation, geometric collision checking, constraint validation, and route ranking are handled by Python to ensure predictable results.

### Key Features

- Natural-language request interpretation using an LLM.
- Support for local Ollama and OpenAI-compatible providers.
- Deterministic 3D route generation.
- Obstacle collision and clearance checking.
- Validation of altitude, distance, bounds, and route constraints.
- Generation of up to three distinct valid routes.
- Route ranking by shortest distance or maximum clearance.
- Maximum planning budget of 12 attempts per request.
- Session persistence and constraint-aware replanning.
- JSON output validation using the supplied schema.
- Automated tests that can run without a live LLM API.

## 2. Technology Stack

- **Language:** Python
- **LLM providers:** Ollama and OpenAI-compatible API
- **Libraries:** OpenAI SDK, python-dotenv, jsonschema, requests
- **Testing:** pytest
- **Output:** JSON

## 3. Project Setup

### Prerequisites

- Python 3.10 or later.
- Git (optional).
- Ollama for local LLM execution, or an OpenAI-compatible API key.

### Windows PowerShell Installation

Clone or extract the project and navigate to its root directory.

Create a virtual environment:

```powershell
py -3 -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create the environment file:

```powershell
Copy-Item .env.example .env
```

## 4. LLM Configuration

### Option A: Ollama (Local Execution)

The default provider is Ollama. It allows the project to run locally without an OpenAI API key.

Install Ollama and download the configured model:

```powershell
ollama pull qwen2.5:1.5b
```

Make sure the Ollama service is running.

Configure `.env`:

```env
LLM_PROVIDER=ollama
LLM_BASE_URL=http://localhost:11434
LLM_MODEL=qwen2.5:1.5b
LLM_API_KEY=
```

### Option B: OpenAI-Compatible Provider

To use an OpenAI-compatible API, configure `.env`:

```env
LLM_PROVIDER=openai
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=your_api_key
OPENAI_MODEL=gpt-4.1-mini
```

Replace the API key and model with values supported by your provider.

**Note:** Live OpenAI API execution requires a valid API key. The OpenAI provider interface has been implemented, but live API execution depends on valid credentials and was not part of the offline test run.

Never commit `.env` or expose API keys.

## 5. Running the Application

The application requires a scene, a natural-language request, and optionally an output path and session file.

General command:

```powershell
python run.py --scene datasets/case_a.json --request "Find three valid routes and recommend the shortest route." --out results/result_A.json
```

### Assignment Scenarios

**Case A — Shortest Route**

```powershell
python run.py --scene datasets/case_a.json --request "Find three valid routes and recommend the shortest route." --out results/result_A.json
```

**Case B — Obstacle-Aware Replanning**

```powershell
python run.py --scene datasets/case_b.json --request "Find three valid routes with maximum altitude 4 meters and recommend the shortest route." --out results/result_B.json --session results/case_b_demo_session.json
```

**Case B — Maximum Clearance Follow-up**

Use the same session file to preserve session context:

```powershell
python run.py --scene datasets/case_b.json --request "Recommend the route with maximum clearance." --out results/result_B_clearance.json --session results/case_b_demo_session.json
```

**Case C — Infeasible Route**

```powershell
python run.py --scene datasets/case_c.json --request "Find three valid routes to the goal." --out results/result_C.json
```

The program writes the result to the specified JSON file and displays the execution summary in the terminal.

## 6. Architecture

The application separates LLM interaction, tool orchestration, deterministic navigation, and output validation.

```text
                 Natural Language Request
                           |
                           v
                  Navigation Agent
                           |
                           v
                    LLM Provider
                  /              \
              Ollama        OpenAI-compatible
                  \              /
                           |
                           v
                  Intent Interpretation
                           |
                           v
                    Tool Executor
                           |
             +-------------+-------------+
             |             |             |
             v             v             v
        Feasibility    Route         Validation
          Checker    Generator        Checker
             |             |             |
             +-------------+-------------+
                           |
                           v
                    Route Ranking
                           |
                           v
                  Session Management
                           |
                           v
                   JSON Result Output
                           |
                           v
                   Schema Validation
```

### Main Components

| Directory | Responsibility |
|---|---|
| `agent/` | Agent workflow, tool execution, registry, and session management. |
| `llm/` | Ollama and OpenAI-compatible provider integrations. |
| `navigation/` | Geometry, route generation, collision detection, validation, metrics, and ranking. |
| `datasets/` | Input 3D navigation scenarios. |
| `schema/` | JSON output schema. |
| `tests/` | Automated unit and scenario tests. |
| `results/` | Generated scenario outputs and session data. |
| `logs/` | Scenario execution logs. |
| `examples/` | Example result files. |

## 7. Navigation and Validation

The navigation subsystem performs deterministic route planning and validation.

The main operations include:

1. Generate candidate routes using the scene geometry.
2. Check route segments against obstacles.
3. Check clearance from obstacles.
4. Verify scene boundaries and altitude constraints.
5. Verify maximum route distance.
6. Remove duplicate routes.
7. Rank valid routes according to the requested preference.

The system supports two ranking preferences:

- `shortest`: prioritizes minimum route length.
- `clearance`: prioritizes maximum obstacle clearance.

The route generator uses a shared planning budget with a maximum of 12 planning attempts per request.

## 8. Session Management

Sessions preserve the navigation scene, constraints, previous route information, and request history.

The system supports follow-up requests without requiring the user to repeat all previous constraints.

Constraint updates are conservative:

- Maximum altitude can be reduced.
- Maximum distance can be reduced.
- Required clearance can be increased.
- Route preference can be changed.

The session manager persists session data in JSON files.

## 9. Testing

Run the automated test suite:

```powershell
python -m pytest -v
```

The tests cover:

- Geometry and collision detection.
- Route generation and deduplication.
- Route metrics and ranking.
- Route validation.
- Planning attempt limits.
- Natural-language intent handling.
- Case B replanning.
- Case C infeasibility.
- Session behavior and persistence.
- Agent workflow.

The tests use controlled inputs and do not require a live OpenAI API key.

### Validate Scenario Output Files

Run:

```powershell
python -c "import json,jsonschema; s=json.load(open('schema/result.schema.json')); jsonschema.Draft202012Validator.check_schema(s); files=['results/result_A.json','results/result_B.json','results/result_B_clearance.json','results/result_C.json']; [(jsonschema.validate(json.load(open(f,encoding='utf-8')),s),print(f,'PASS')) for f in files]; print('ALL SCENARIOS: PASS')"
```

## 10. Execution Logs

The `logs/` directory contains scenario execution records.

Generate the logs from the saved scenario outputs:

```powershell
python logs/generate_logs.py
```

This creates:

```text
logs/
├── generate_logs.py
└── scenario_execution_log.json
```

The generated log records:

- Scenario name and status.
- Number of generated routes.
- Planning attempts.
- Tool calls and arguments.
- Retry counts.
- Route validation outcomes.
- Recommended route.

These records are generated from the saved scenario result files.

## 11. Assumptions

- Scene geometry and obstacle definitions are provided as structured JSON data.
- Route generation is deterministic for a given scene and configuration.
- The route generator explores a finite set of candidate corridor patterns.
- A planning attempt represents one route-generator invocation followed by validation.
- The maximum planning budget is 12 attempts per request.
- The system returns no more than three distinct valid routes.
- A route is recommended only after validation and ranking.
- Session updates preserve stricter existing constraints.

## 12. Limitations

- The route generator explores predefined candidate patterns rather than every possible continuous 3D trajectory.
- Failure to find a route within the candidate search does not always prove that no feasible route exists.
- Infeasibility proofs depend on supported geometric checks and scene structure.
- Route quality depends on the candidate paths generated for the supplied scene.
- Live OpenAI-compatible execution requires valid provider credentials.
- The LLM assists with request interpretation and tool selection; deterministic Python components perform the core navigation calculations and validation.

## 13. Important Files

```text
Vavetek-3D-Navigation-Agent/
|
|-- agent/
|-- datasets/
|-- examples/
|-- llm/
|-- logs/
|-- navigation/
|-- results/
|-- schema/
|-- tests/
|
|-- .env.example
|-- .gitignore
|-- README.md
|-- requirements.txt
|-- run.py
```

## 14. Security

- API keys must be stored in `.env`.
- `.env` must not be committed to version control.
- `.env.example` contains configuration placeholders only.
- No API credentials should be included in generated result or log files.

## 15. Project Status

The implementation includes the agent workflow, local and OpenAI-compatible provider interfaces, deterministic navigation modules, session persistence, scenario result generation, JSON schema validation, and automated tests.

The four assignment scenario outputs are:

- `results/result_A.json`
- `results/result_B.json`
- `results/result_B_clearance.json`
- `results/result_C.json`

The scenario execution log is available at:

- `logs/scenario_execution_log.json`
