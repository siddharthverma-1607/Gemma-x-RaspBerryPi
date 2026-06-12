from functools import lru_cache

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    app_env: str = Field(default="dev", alias="APP_ENV")
    model_mode: str = Field(default="mock", alias="MODEL_MODE")
    sheets_mode: str = Field(default="mock", alias="SHEETS_MODE")
    local_model_path: str = Field(
        default="models/gemma-3-1b-it-Q4_K_M.gguf", alias="LOCAL_MODEL_PATH"
    )
    google_service_account_json: str = Field(default="", alias="GOOGLE_SERVICE_ACCOUNT_JSON")
    google_sheet_url: str = Field(default="", alias="GOOGLE_SHEET_URL")
    google_sheet_id: str = Field(default="", alias="GOOGLE_SHEET_ID")
    google_worksheet_name: str = Field(default="Interview Tracker", alias="GOOGLE_WORKSHEET_NAME")
    apps_script_webhook_url: str = Field(default="", alias="APPS_SCRIPT_WEBHOOK_URL")
    apps_script_token: str = Field(default="", alias="APPS_SCRIPT_TOKEN")
    allow_partial_updates: bool = Field(default=False, alias="ALLOW_PARTIAL_UPDATES")
    wiz_enabled: bool = Field(default=False, alias="WIZ_ENABLED")
    wiz_config_path: str = Field(default="config/wiz_bulbs.yaml", alias="WIZ_CONFIG_PATH")
    wiz_udp_port: int = Field(default=38899, alias="WIZ_UDP_PORT")
    wiz_timeout_seconds: float = Field(default=1.0, alias="WIZ_TIMEOUT_SECONDS")
    wiz_default_room: str = Field(default="", alias="WIZ_DEFAULT_ROOM")
    wiz_status_light_enabled: bool = Field(default=False, alias="WIZ_STATUS_LIGHT_ENABLED")
    wiz_status_light_room: str = Field(default="", alias="WIZ_STATUS_LIGHT_ROOM")
    wiz_status_success_color: str = Field(default="green", alias="WIZ_STATUS_SUCCESS_COLOR")
    wiz_status_error_color: str = Field(default="red", alias="WIZ_STATUS_ERROR_COLOR")
    wiz_status_clarification_color: str = Field(
        default="warm_white", alias="WIZ_STATUS_CLARIFICATION_COLOR"
    )
    wiz_status_brightness: int = Field(default=70, alias="WIZ_STATUS_BRIGHTNESS")
    api_token: str = Field(default="change-me", alias="API_TOKEN")
    default_timezone: str = "Asia/Kolkata"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
