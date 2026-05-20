#!/usr/bin/env python3
"""
MLOps batch job: Rolling mean signal generator.
Demonstrates reproducibility, observability, and deployment readiness.
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

import numpy as np
import pandas as pd
import yaml


def setup_logging(log_file: str) -> logging.Logger:
    """Configure logging to both file and console."""
    logger = logging.getLogger(__name__)
    logger.setLevel(logging.DEBUG)
    
    # File handler
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    
    # Formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def load_and_validate_config(config_path: str) -> Dict[str, Any]:
    """Load and validate configuration from YAML file."""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Validate required fields
        required_fields = ['seed', 'window', 'version']
        for field in required_fields:
            if field not in config:
                raise ValueError(f"Missing required config field: {field}")
        
        # Validate field types and values
        if not isinstance(config['seed'], int):
            raise ValueError("seed must be an integer")
        if not isinstance(config['window'], int) or config['window'] <= 0:
            raise ValueError("window must be a positive integer")
        if not isinstance(config['version'], str):
            raise ValueError("version must be a string")
        
        return config
    
    except FileNotFoundError:
        raise FileNotFoundError(f"Config file not found: {config_path}")
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML format in {config_path}: {e}")
    except Exception as e:
        raise RuntimeError(f"Error loading config: {e}")


def load_and_validate_dataset(input_path: str) -> pd.DataFrame:
    """Load and validate CSV dataset."""
    try:
        # Check file exists
        if not Path(input_path).exists():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        # Load CSV
        df = pd.read_csv(input_path)
        
        # Check not empty
        if df.empty:
            raise ValueError("Input CSV is empty")
        
        # Check required column exists
        if 'close' not in df.columns:
            raise ValueError("Missing required column: 'close'")
        
        # Validate close column has numeric data
        try:
            df['close'] = pd.to_numeric(df['close'])
        except (ValueError, TypeError):
            raise ValueError("Column 'close' contains non-numeric data")
        
        return df
    
    except FileNotFoundError as e:
        raise e
    except pd.errors.ParserError as e:
        raise ValueError(f"Invalid CSV format: {e}")
    except Exception as e:
        raise RuntimeError(f"Error loading dataset: {e}")


def compute_rolling_mean(df: pd.DataFrame, window: int) -> pd.Series:
    """Compute rolling mean on close column."""
    return df['close'].rolling(window=window, min_periods=1).mean()


def generate_signals(close: pd.Series, rolling_mean: pd.Series) -> pd.Series:
    """Generate binary signals: 1 if close > rolling_mean, else 0."""
    signals = (close > rolling_mean).astype(int)
    return signals


def compute_metrics(signals: pd.Series, latency_ms: float) -> Dict[str, Any]:
    """Compute metrics from signals and timing."""
    rows_processed = len(signals)
    signal_rate = float(signals.mean())
    
    return {
        'rows_processed': rows_processed,
        'signal_rate': round(signal_rate, 4),
        'latency_ms': int(latency_ms)
    }


def write_metrics_json(
    output_path: str,
    config: Dict[str, Any],
    metrics: Dict[str, Any],
    success: bool,
    error_message: str = None
) -> None:
    """Write metrics to JSON file."""
    output = {
        'version': config['version'],
        'rows_processed': metrics.get('rows_processed'),
        'metric': 'signal_rate',
        'value': metrics.get('signal_rate'),
        'latency_ms': metrics.get('latency_ms'),
        'seed': config['seed'],
        'status': 'success' if success else 'error'
    }
    
    if error_message:
        output['error_message'] = error_message
        # Remove None values for error case
        output = {k: v for k, v in output.items() if v is not None or k in ['version', 'status', 'error_message']}
    
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description='MLOps batch job: Rolling mean signal generator'
    )
    parser.add_argument('--input', type=str, required=True,
                       help='Path to input CSV file')
    parser.add_argument('--config', type=str, required=True,
                       help='Path to config YAML file')
    parser.add_argument('--output', type=str, required=True,
                       help='Path to output metrics JSON file')
    parser.add_argument('--log-file', type=str, required=True,
                       help='Path to log file')
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging(args.log_file)
    
    start_time = time.time()
    logger.info('='*60)
    logger.info(f'Job started at {datetime.now().isoformat()}')
    logger.info('='*60)
    
    try:
        # Load and validate config
        logger.info(f'Loading config from {args.config}')
        config = load_and_validate_config(args.config)
        logger.info(f'Config validated: seed={config["seed"]}, window={config["window"]}, version={config["version"]}')
        
        # Set random seed for reproducibility
        np.random.seed(config['seed'])
        logger.info(f'Random seed set to {config["seed"]}')
        
        # Load and validate dataset
        logger.info(f'Loading dataset from {args.input}')
        df = load_and_validate_dataset(args.input)
        rows_loaded = len(df)
        logger.info(f'Dataset loaded: {rows_loaded} rows')
        
        # Compute rolling mean
        logger.info(f'Computing rolling mean with window={config["window"]}')
        rolling_mean = compute_rolling_mean(df, config['window'])
        logger.info('Rolling mean computed')
        
        # Generate signals
        logger.info('Generating binary signals')
        signals = generate_signals(df['close'], rolling_mean)
        logger.info(f'Signals generated: {signals.sum()} positive signals')
        
        # Compute metrics
        latency_ms = (time.time() - start_time) * 1000
        metrics = compute_metrics(signals, latency_ms)
        
        logger.info('='*60)
        logger.info('METRICS SUMMARY')
        logger.info(f'  Rows processed: {metrics["rows_processed"]}')
        logger.info(f'  Signal rate: {metrics["signal_rate"]:.4f}')
        logger.info(f'  Latency: {metrics["latency_ms"]} ms')
        logger.info('='*60)
        
        # Write metrics JSON
        write_metrics_json(args.output, config, metrics, success=True)
        logger.info(f'Metrics written to {args.output}')
        
        logger.info(f'Job completed successfully at {datetime.now().isoformat()}')
        logger.info('='*60)
        
        # Print final metrics to stdout
        with open(args.output, 'r') as f:
            final_metrics = json.load(f)
        print(json.dumps(final_metrics, indent=2))
        
        return 0
    
    except Exception as e:
        error_msg = str(e)
        logger.error(f'Error: {error_msg}', exc_info=True)
        logger.info(f'Job failed at {datetime.now().isoformat()}')
        
        # Write error metrics
        with open(args.output, 'w') as f:
            json.dump({
                "version": config["version"] if 'config' in locals() else "v1",
                "status": "error",
                "error_message": error_msg
            }, f, indent=2)
        
        print(json.dumps({"version": "v1", "status": "error", "error_message": error_msg}, indent=2))
        return 1


if __name__ == '__main__':
    sys.exit(main())
