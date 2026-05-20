# MLOps Batch Job: Rolling Mean Signal Generator

A minimal MLOps-style batch job demonstrating reproducibility, observability, and deployment readiness.

## Overview

This program reads OHLCV trading data, computes a rolling mean on the close price, generates binary buy/sell signals, and outputs structured metrics with comprehensive logging.

**Key Features:**
- **Reproducibility**: Deterministic runs via config files and seeded randomness
- **Observability**: Structured logging and machine-readable JSON metrics
- **Deployment Ready**: Fully Dockerized with one-command execution

## Quick Start

### Local Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the job:
```bash
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

3. View results:
```bash
cat metrics.json  # Machine-readable metrics
cat run.log       # Detailed execution log
```

### Docker

Build the image:
```bash
docker build -t mlops-task .
```

Run the container:
```bash
docker run --rm mlops-task
```

The container will:
- Process the data
- Write `metrics.json` and `run.log` to `/app`
- Print final metrics to stdout
- Exit with code 0 (success) or non-zero (failure)

## File Structure

```
├── run.py           # Main execution script
├── config.yaml      # Configuration (seed, window, version)
├── data.csv         # Input OHLCV data (10,000 rows)
├── requirements.txt # Python dependencies
├── Dockerfile       # Container definition
├── README.md        # This file
├── metrics.json     # Sample output (metrics)
└── run.log          # Sample output (logs)
```

## Configuration

**config.yaml:**
```yaml
seed: 42           # Random seed for reproducibility
window: 5          # Rolling mean window size
version: "v1"      # Version identifier
```

## Input Data

**data.csv** must contain OHLCV columns:
- `timestamp`: Time identifier (any format)
- `open`: Opening price
- `high`: High price
- `low`: Low price
- `close`: Closing price (required for calculations)
- `volume`: Trading volume

## Processing Logic

1. **Load Config**: Parse YAML, validate required fields (seed, window, version)
2. **Set Seed**: `np.random.seed(seed)` for reproducibility
3. **Load Data**: Read CSV, validate presence of `close` column
4. **Rolling Mean**: Compute rolling mean with specified window
   - First `window-1` rows have NaN values (handled gracefully)
   - Signal computation skips NaN rows
5. **Generate Signals**: 
   - Signal = 1 if `close > rolling_mean`
   - Signal = 0 otherwise
6. **Compute Metrics**:
   - `rows_processed`: Total rows in dataset
   - `signal_rate`: Mean of signal (proportion of 1s)
   - `latency_ms`: Total execution time in milliseconds

## Output

### metrics.json (Success)
```json
{
  "version": "v1",
  "rows_processed": 10000,
  "metric": "signal_rate",
  "value": 0.4990,
  "latency_ms": 127.45,
  "seed": 42,
  "status": "success"
}
```

### metrics.json (Error)
```json
{
  "version": "v1",
  "status": "error",
  "error_message": "Description of what went wrong"
}
```

### run.log
Structured logs with:
- Job start/end timestamps
- Config validation details
- Data loading information
- Processing steps (rolling mean, signals)
- Metrics summary
- Any errors or validation issues

Example:
```
2024-01-15 10:30:45 - INFO - ============================================================
2024-01-15 10:30:45 - INFO - Job started at 2024-01-15T10:30:45.123456
2024-01-15 10:30:45 - INFO - ============================================================
2024-01-15 10:30:45 - INFO - Loading config from config.yaml
2024-01-15 10:30:45 - INFO - Config validated: seed=42, window=5, version=v1
2024-01-15 10:30:45 - INFO - Random seed set to 42
2024-01-15 10:30:45 - INFO - Loading dataset from data.csv
2024-01-15 10:30:45 - INFO - Dataset loaded: 10000 rows
2024-01-15 10:30:45 - INFO - Computing rolling mean with window=5
2024-01-15 10:30:45 - INFO - Rolling mean computed
2024-01-15 10:30:45 - INFO - Generating binary signals
2024-01-15 10:30:45 - INFO - Signals generated: 4990 positive signals
2024-01-15 10:30:45 - INFO - ============================================================
2024-01-15 10:30:45 - INFO - METRICS SUMMARY
2024-01-15 10:30:45 - INFO -   Rows processed: 10000
2024-01-15 10:30:45 - INFO -   Signal rate: 0.4990
2024-01-15 10:30:45 - INFO -   Latency: 127.45 ms
2024-01-15 10:30:45 - INFO - ============================================================
2024-01-15 10:30:45 - INFO - Metrics written to metrics.json
2024-01-15 10:30:45 - INFO - Job completed successfully
```

## Error Handling

The program gracefully handles:
- Missing input file
- Invalid CSV format
- Empty dataset
- Missing `close` column
- Non-numeric values in `close`
- Invalid YAML format
- Missing config fields

All errors are:
1. Logged with full tracebacks
2. Written to `metrics.json` with error message
3. Reported with appropriate exit codes (0=success, 1=failure)

## Design Principles

### Reproducibility
- Seeded random number generation
- Configuration-driven parameters
- Deterministic rolling mean calculation

### Observability
- Comprehensive logging at DEBUG level to file
- INFO level to console
- Timestamped log entries
- Machine-readable JSON metrics

### Deployment Readiness
- No hardcoded paths (all via CLI arguments)
- Containerized with Dockerfile
- Self-contained with all dependencies
- Clear exit codes for CI/CD integration

## Example Commands

### Local with custom paths
```bash
python run.py \
  --input /path/to/data.csv \
  --config /path/to/config.yaml \
  --output /path/to/metrics.json \
  --log-file /path/to/run.log
```

### Docker with volume mount
```bash
docker build -t mlops-task .
docker run --rm -v $(pwd)/output:/app mlops-task
```

## Testing Determinism

Run the job twice with the same config—metrics should be identical:
```bash
python run.py --input data.csv --config config.yaml --output m1.json --log-file l1.log
python run.py --input data.csv --config config.yaml --output m2.json --log-file l2.log
diff m1.json m2.json  # Should be identical
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `No module named 'yaml'` | Run `pip install -r requirements.txt` |
| `FileNotFoundError: data.csv` | Ensure input file exists and path is correct |
| `KeyError: 'close'` | Verify CSV has `close` column |
| Docker build fails | Ensure `Dockerfile`, `requirements.txt`, and source files are in same directory |
| Exit code 1 | Check `run.log` for detailed error message |

## Requirements

- Python 3.9+
- See [requirements.txt](requirements.txt) for dependencies

## Version

- **Program version**: 1.0.0
- **Config version**: v1
