# Industrial SQL Agent

> **LinkedIn Case Study**: Can LLMs safely query enterprise-style databases?

A LangChain SQL Agent that answers natural language questions about synthetic industrial manufacturing data. Built to explore whether AI agents can reliably and safely interact with production databases.

## Architecture

```
+---------------+    +----------------+    +--------------+
|   Streamlit   |--->|   LangChain    |--->|  PostgreSQL  |
|   Frontend    |<---|   SQL Agent    |<---|   Database   |
+---------------+    +----------------+    +--------------+
                           |
                     +-----v-----+
                     |  gpt-4o   |
                     |   -mini   |
                     +-----------+
```

## Database Schema

| Table | Description | Rows |
|---|---|---|
| `machines` | 10 press machines with specs | 10 |
| `production_logs` | Hourly production metrics (temp, pressure, cycle time) | ~43,800 |
| `maintenance_records` | Scheduled & unscheduled maintenance events | ~500 |
| `quality_checks` | Quality inspection results & defect tracking | ~4,380 |

## Quick Start

### 1. Generate Synthetic Data
```bash
pip install -r requirements.txt
python generate_data.py
```

### 2. Start PostgreSQL
```bash
docker-compose up -d
```

### 3. Run the Agent
```bash
export OPENAI_API_KEY=your-key-here
streamlit run app.py
```

### 4. Run Tests
```bash
python3 test_queries.py
```

## Safety Features

- **Read-only access**: Agent is restricted to SELECT queries only
- **Query validation**: DELETE, UPDATE, DROP, INSERT, ALTER, TRUNCATE are blocked
- **Transparent SQL**: Every generated query is displayed before results

## Tech Stack

- **LLM**: OpenAI gpt-4o-mini
- **Agent Framework**: LangChain SQL Agent
- **Database**: PostgreSQL 16 (Docker)
- **Frontend**: Streamlit
- **Data Generation**: Python (Faker, NumPy, Pandas)

## Project Structure

```
industrial-sql-agent/
├── generate_data.py       # Synthetic data generator
├── init.sql               # Database schema + data loader
├── docker-compose.yml     # PostgreSQL container
├── agent.py               # LangChain SQL Agent
├── app.py                 # Streamlit frontend
├── test_queries.py        # 10 test questions
├── requirements.txt       # Python dependencies
└── .env.example           # Environment variables template
```

## License

MIT -- Built for educational and demonstration purposes.
