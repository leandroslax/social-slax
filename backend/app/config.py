from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, model_validator
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    editor_alibaba_enabled: bool = False
    editor_alibaba_authorized: bool = False
    editor_alibaba_key_file: str = ""
    editor_alibaba_endpoint: str = "https://ws-v6xcv5jppmdyen20.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1"
    editor_alibaba_model: str = "qwen-flash"
    editor_alibaba_budget_micro_usd: int = Field(default=0, ge=0, le=500000)
    editor_alibaba_daily_calls: int = Field(default=20, ge=1, le=20)
    editor_chat_qwen_authorized: bool = False
    ai_vault_key_file: str = '/run/secrets/ai_vault_key'
    publish_daily_limit: int = Field(default=0, ge=0, le=1000)
    instagram_graph_enabled: bool = False
    instagram_app_id: str = ''
    instagram_business_id: str = ''
    instagram_token_file: str = '/run/secrets/instagram_graph_token'
    instagram_app_secret_file: str = '/run/secrets/instagram_app_secret'
    longcuts_root: str = '/data/media/longcuts'
    longcuts_max_gb: int = Field(default=8, ge=1, le=32)
    local_ai_base_url: str = 'http://ollama:11434'
    local_ai_model: str = 'qwen2.5:1.5b'
    editor_opencode_authorized: bool = False
    editor_opencode_socket: str = ""
    editor_opencode_model: str = ""
    pro_evolution_enabled: bool = False
    pro_production_authorized: bool = False
    pro_youtube_read_enabled: bool = False
    pro_youtube_search_daily: int = Field(default=10, ge=1, le=100)
    pro_youtube_read_daily: int = Field(default=200, ge=1, le=10000)
    pro_asr_model_dir: str = ""
    pro_asr_authorized: bool = False
    public_signup_enabled: bool = False
    registration_smtp_file: str = '/run/secrets/registration_smtp.json'
    registration_profile_limit: int = Field(default=20,ge=1,le=100)
    accounts_enabled: bool = False
    db_host: str = "db"
    db_name: str = "slax_social"
    db_user: str = "slax_social"
    environment: str = "production"
    origin: str = "https://social.slax.com.br"
    database_url: str = ""
    postgres_password_file: str = "/run/secrets/app_password"
    redis_url: str = "redis://redis:6379/0"
    redis_password_file: str = ""
    redis_host: str = ""
    bootstrap_token_file: str = "/run/secrets/bootstrap_token"
    session_hours: int = 12
    login_account_limit: int = Field(default=8, ge=1, le=100)
    qwen_socket: str = "/run/qwen/social.sock"
    qwen_timeout: int = 90
    qwen_max_tokens: int = 512
    qwen_daily_calls: int = 32
    media_root: str = "/data/media"
    media_quota_mb: int = 2048
    media_temp_hours: int = 72
    av_monthly_budget_micro_usd: int = Field(default=0, ge=0, le=100_000_000_000)
    pro_paid_enabled: bool = False
    pro_secret_dir: str = "/run/secrets"
    pro_media_root: str = "/data/media/professional"
    pro_upload_max_mb: int = Field(default=64, ge=1, le=200)
    pro_storage_quota_mb: int = Field(default=512, ge=64, le=4096)
    pro_elevenlabs_voice_id: str = ""
    pro_openai_model: str = "gpt-4.1-mini"
    pro_download_hosts: str = "dnznrvs05pmza.cloudfront.net"
    av_local_fixture_render: bool = False
    av_generation_root: str = "/data/media/audiovisual-test"
    av_qwen_enabled: bool = False
    av_qwen_real_authorized: bool = False
    av_qwen_timeout: int = Field(default=30, ge=1, le=90)
    av_qwen_max_tokens: int = Field(default=512, ge=32, le=640)
    av_qwen_context_chars: int = Field(default=4000, ge=500, le=6000)
    # Phase 3.1 is hard-gated to simulation, regardless of these descriptors.
    av_llm_provider: str = "mock-local"
    av_visual_provider: str = "mock-local"
    av_voice_provider: str = "mock-local"
    av_per_video_budget_micro_usd: int = Field(default=0, ge=0, le=1_000_000_000)
    av_daily_budget_micro_usd: int = Field(default=0, ge=0, le=10_000_000_000)
    av_script_micro_usd: int | None = Field(default=None, ge=0, le=1_000_000_000)
    av_image_micro_usd: int | None = Field(default=None, ge=0, le=1_000_000_000)
    av_video_second_micro_usd: int | None = Field(default=None, ge=0, le=1_000_000_000)
    av_voice_minute_micro_usd: int | None = Field(default=None, ge=0, le=1_000_000_000)

    instagram_mode: str = "disabled"
    instagram_vault_key_file: str = "/run/secrets/instagram_vault_keys"
    editorial_planner_enabled: bool = False

    av35_enabled: bool = False
    av35_root: str = "/data/media/production35"
    av35_ffmpeg: str = "ffmpeg"
    av35_ffprobe: str = "ffprobe"
    av35_tts: str = "disabled"
    av35_quota_mb: int = Field(default=512, ge=64, le=1024)

    # Phase 3.9: provider-independent video generation API. Simulated adapters only.
    videoapi_enabled: bool = False
    videoapi_daily_limit: int = Field(default=3, ge=1, le=50)
    videoapi_monthly_budget_micro_usd: int = Field(default=0, ge=0, le=10_000_000_000)
    videoapi_max_attempts: int = Field(default=3, ge=1, le=5)
    videoapi_max_generation_micro_usd: int = Field(
        default=5_000_000, ge=0, le=100_000_000
    )
    videoapi_root: str = "/data/media/videoapi"
    videoapi_simulate: str = "ok"

    # Phase 4.6: YouTube Data API v3 boundary (mock until credentials exist).
    youtube_enabled: bool = False
    youtube_vault_key_file: str = "/run/secrets/youtube_vault_keys"
    youtube_oauth_minutes: int = Field(default=10, ge=5, le=60)
    youtube_token_days: int = Field(default=30, ge=1, le=180)
    youtube_daily_quota: int = Field(default=10_000, ge=1_600, le=100_000)

    # Phase 4.7: viral intelligence weights (calibrate with real results later).
    viral_w_growth: int = Field(default=25, ge=0, le=100)
    viral_w_engagement: int = Field(default=20, ge=0, le=100)
    viral_w_debate: int = Field(default=15, ge=0, le=100)
    viral_w_adaptation: int = Field(default=15, ge=0, le=100)
    viral_w_novelty: int = Field(default=10, ge=0, le=100)
    viral_w_curiosity: int = Field(default=10, ge=0, le=100)
    viral_w_audience: int = Field(default=5, ge=0, le=100)

    # Phase 4.8: reshare pipeline.
    reshare_root: str = "/data/media/reshare"
    reshare_max_mb: int = Field(default=200, ge=1, le=2048)

    # Phase 4.0: social connections and publication adapters (mock only).
    social_enabled: bool = False
    social_vault_key_file: str = "/run/secrets/social_vault_keys"
    social_oauth_minutes: int = Field(default=10, ge=5, le=60)
    social_token_days: int = Field(default=30, ge=1, le=180)

    @model_validator(mode="after")
    def private_redis(self):
        if self.redis_password_file:
            from urllib.parse import quote

            password = Path(self.redis_password_file).read_text().strip()
            if not self.redis_host or not password:
                raise ValueError("Redis privado não configurado")
            self.redis_url = (
                "redis://:"
                + quote(password, safe="")
                + "@"
                + self.redis_host
                + ":6379/0"
            )
        return self

    def db_url(self):
        if self.database_url:
            return self.database_url
        password = Path(self.postgres_password_file).read_text().strip()
        return URL.create(
            "postgresql+psycopg",
            username=self.db_user,
            password=password,
            host=self.db_host,
            database=self.db_name,
        )


@lru_cache
def base_settings():
    return Settings()


def settings():
    from .accounts18.context import current_workspace

    context = current_workspace.get()
    return context.config if context else base_settings()


settings.cache_clear = base_settings.cache_clear
