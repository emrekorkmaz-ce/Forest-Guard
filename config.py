"""
Forest Guard — Configuration Module
====================================
Centralized configuration for the Forest Fire Monitoring IoT Dashboard.
All settings can be overridden via environment variables where applicable.
"""

import os


class Config:
    """Application-wide configuration constants."""

    # ── Database ──────────────────────────────────────────────────────
    DB_PATH = os.path.join(os.path.dirname(__file__), 'forest_guard.db')

    # ── Sensor Nodes ──────────────────────────────────────────────────
    # Each node maps to a physical ESP32-S3 station.
    # Expand this dictionary to add more nodes in the future.
    NODES = {
        'node_1': {
            'name': 'Alpha Station',
            'location': 'Forest Zone A',
            'serial_port': os.environ.get('FG_SERIAL_PORT', ''),
        }
    }

    # ── Alert Thresholds ──────────────────────────────────────────────
    SMOKE_THRESHOLD = 2000   # MQ-2 ADC value above which smoke is critical
    TEMP_WARNING = 40.0      # Temperature warning level (°C)
    TEMP_CRITICAL = 55.0     # Temperature critical level (°C)
    HUMIDITY_LOW = 20.0      # Low humidity alarm (%)

    # ── Voice Assistant ───────────────────────────────────────────────
    OLLAMA_URL = os.environ.get('OLLAMA_URL', 'http://localhost:11434/api/generate')
    OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL', 'llama3')
    SERVER_PORT = 5000
