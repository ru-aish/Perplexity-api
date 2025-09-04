"""
Configuration management for VNC-Perplexity API Server
"""
import os
from pathlib import Path
from typing import Optional
try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings


class ServerConfig(BaseSettings):
    """Server configuration with environment variable support"""
    
    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # VNC settings
    display: str = ":99"
    vnc_port: int = 1001
    vnc_geometry: str = "1920x1080"
    use_download_mode: bool = True  # Use download mode instead of clipboard
    use_pattern_extraction: bool = True  # Use pattern extraction for clean answers
    
    # Color detection timing settings
    initial_wait_before_detection: int = 5  # Wait 5 seconds before starting color detection
    color_detection_timeout: int = 120  # 2 minutes timeout for color detection
    fallback_to_download: bool = True  # Fallback to download if color detection fails
    
    # Directory paths
    base_dir: Path = Path(__file__).parent.parent
    temp_dir: Path = base_dir / "temp"
    logs_dir: Path = base_dir / "logs"
    scripts_dir: Path = base_dir / "scripts"
    
    # Worker settings
    max_workers: int = 5
    worker_timeout: int = 120
    response_wait_time: int = 10
    
    # Response processing
    max_response_size: int = 1000000  # 1MB
    cleanup_interval: int = 3600  # 1 hour
    max_responses_stored: int = 10  # Maximum responses to keep
    
    # API settings
    api_title: str = "VNC-Perplexity API Server"
    api_version: str = "1.0.0"
    api_description: str = "OpenAI/Anthropic compatible API using VNC + Perplexity automation"
    
    # Logging settings
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Request/Response limits
    max_prompt_length: int = 10000
    max_response_length: int = 50000
    response_timeout: int = 120
    
    # Derived properties
    @property
    def vnc_display(self) -> str:
        return self.display
        
    @property 
    def logs_path(self) -> Path:
        return self.logs_dir
    
    def ensure_directories(self) -> None:
        """Ensure all required directories exist"""
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
    
    class Config:
        env_prefix = "PERPLEXITY_API_"
        env_file = ".env"


# Global config instance
config = ServerConfig()

# Ensure directories exist on import
config.ensure_directories()