import yaml
from pathlib import Path
from app.schemas.config_schema import AppConfig


class Config:
    _instance = None
    _config: AppConfig = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance

    def load_config(self, config_path: str = "config/config.yaml") -> AppConfig:
        """Load and validate configuration from YAML file"""
        config_file = Path(config_path)

        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_file, "r") as f:
            config_data = yaml.safe_load(f)

        self._config = AppConfig(**config_data)
        return self._config

    @property
    def config(self) -> AppConfig:
        """Get the current configuration"""
        if self._config is None:
            self.load_config()
        return self._config

    def get_enabled_judges(self) -> list:
        """Get list of enabled judge configurations"""
        return [judge for judge in self.config.judges if judge.enabled]

    def get_judge_by_model_name(self, model_name: str):
        """Get judge configuration by model name"""
        for judge in self.config.judges:
            if judge.model == model_name:
                return judge
        return None

    def is_judge_enabled(self, model_name: str) -> bool:
        """Check if a judge is enabled"""
        judge = self.get_judge_by_model_name(model_name)
        return judge is not None and judge.enabled


# Global config instance
config = Config()
