"""
Configuration settings for the Context Studio Local Server.
"""

import copy
import json
import logging
import os
import secrets
from enum import Enum
from typing import Any, List, Optional, Sequence
from urllib.parse import urlsplit

from dotenv import load_dotenv
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)

# Configure a dedicated logger for config module to avoid circular dependencies
_config_logger = logging.getLogger(__name__)


class LogLevel(str, Enum):
    """Log level options"""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class SyncAdapterType(str, Enum):
    """Sync adapter type options"""

    S3 = "s3"
    DUCKDB = "duckdb"
    NONE = "none"


class TelemetryProtocol(str, Enum):
    """OTLP transport protocol options"""

    GRPC = "grpc"
    HTTP = "http"


class TelemetryConfig(BaseModel):
    """Telemetry configuration section"""

    enabled: bool = Field(default=False, description="Enable telemetry export to OTLP collector")
    service_name: str = Field(
        default="context-studio-backend", description="Service name for telemetry"
    )
    service_version: str = Field(default="1.0.0", description="Service version for telemetry")
    environment: str = Field(
        default="development",
        description="Deployment environment (development, staging, production)",
    )
    otlp_endpoint_grpc: str = Field(
        default="http://localhost:4317", description="OTLP gRPC collector endpoint"
    )
    otlp_endpoint_http: str = Field(
        default="http://localhost:4318", description="OTLP HTTP collector endpoint"
    )
    protocol: TelemetryProtocol = Field(
        default=TelemetryProtocol.GRPC, description="OTLP transport protocol"
    )
    export_logs: bool = Field(default=True, description="Enable log export to OTLP collector")
    export_traces: bool = Field(default=True, description="Enable trace export to OTLP collector")
    sample_rate: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Sampling rate for traces (0.0 to 1.0)",
    )


_DEFAULT_PORTS = {"http": 80, "https": 443}


def url_origin(url: Optional[str]) -> Optional[str]:
    """
    The origin of a URL as a browser sends it in an Origin header:
    scheme://host, plus :port unless it is the scheme's default. Any path,
    query or trailing slash is dropped. None when the URL has no origin.
    """
    if not url:
        return None
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    if not scheme or not parts.hostname:
        return None
    try:
        port = parts.port
    except ValueError:
        return None
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    if port is not None and port != _DEFAULT_PORTS.get(scheme):
        host = f"{host}:{port}"
    return f"{scheme}://{host}"


def default_cors_origins(ui_base_url: Optional[str]) -> List[str]:
    """The CORS origins used when none are configured: the UI's own origin."""
    origin = url_origin(ui_base_url)
    return [origin] if origin else []


class ServerConfig(BaseModel):
    """Server configuration section"""

    host: str = Field(default="127.0.0.1", description="Server host address")
    port: int = Field(default=8000, ge=1024, le=65535, description="Server port")
    ui_base_url: Optional[str] = Field(
        default="http://localhost:3100",
        description=(
            "Base URL of the UI, used to give MCP clients links to entity pages;"
            " null leaves links out"
        ),
    )
    ui_dir: Optional[str] = Field(
        default=None,
        description=(
            "Folder with the built UI (ux/dist); when set, the server serves it at its own"
            " address, with index.html for client-side routes. null serves no UI"
        ),
    )
    # Declared after ui_base_url: its default is built from that validated value.
    # Left out of config.json while defaulted, so it keeps following ui_base_url.
    cors_origins: List[str] = Field(
        default_factory=lambda data: default_cors_origins(data.get("ui_base_url")),
        description=(
            "Browser origins allowed to call the API (with ui_base_url's origin);"
            " defaults to the UI origin. '*' is ignored"
        ),
    )

    def ui_origins(self) -> frozenset[str]:
        """
        Origins the app's own UI may call from: ui_base_url's origin and each
        listed CORS origin, normalised. A '*' entry is never included.
        """
        origins = (url_origin(o) for o in [self.ui_base_url, *self.cors_origins] if o != "*")
        return frozenset(o for o in origins if o)


class McpConfig(BaseModel):
    """MCP server configuration section"""

    auth_token: str = Field(
        default="",
        description=(
            "Bearer token MCP clients must send; generated and saved on startup when empty"
        ),
    )


class DatabaseConfig(BaseModel):
    """Database configuration section"""

    local_db_path: str = Field(default="./local.db", description="Main workspace database path")
    operations_db_path: str = Field(
        default="./operations.db", description="Operations database path"
    )


class LoggingConfig(BaseModel):
    """Logging configuration section"""

    log_level: LogLevel = Field(default=LogLevel.INFO, description="Log level")
    max_bytes: int = Field(default=10 * 1024 * 1024, description="Max log file size in bytes")
    backup_count: int = Field(default=5, description="Number of backup log files")


# LLM key fields that fall back to an environment variable when config.json leaves them empty.
LLM_KEY_ENV_FALLBACKS = {
    "openai_api_key": "OPENAI_API_KEY",
    "anthropic_api_key": "ANTHROPIC_API_KEY",
    "openrouter_api_key": "OPENROUTER_API_KEY",
}


def _warn_unusable_llm_key(field_name: str, value: Any) -> None:
    """Log that an LLM key in config.json is not a string and counts as not set."""
    kind = "null" if value is None else f"a {type(value).__name__}, not a string"
    _config_logger.warning(
        f"llm.{field_name} in config.json is {kind}; treating it as not set"
        f" (the {LLM_KEY_ENV_FALLBACKS[field_name]} environment variable applies,"
        " if set). Features that call a model stay disabled until a key is set."
    )


def _drop_unusable_llm_keys(config_data: Any) -> None:
    """
    Warn once for each LLM key that is not a string and remove it, so it is not
    warned about again on each validation pass.
    """
    llm = config_data.get("llm") if isinstance(config_data, dict) else None
    if not isinstance(llm, dict):
        return
    for field_name in LLM_KEY_ENV_FALLBACKS:
        if field_name in llm and not isinstance(llm[field_name], str):
            _warn_unusable_llm_key(field_name, llm.pop(field_name))


class LLMConfig(BaseModel):
    """LLM provider configuration section"""

    openai_api_key: str = Field(default="", description="OpenAI API key")
    anthropic_api_key: str = Field(default="", description="Anthropic API key")
    openrouter_api_key: str = Field(default="", description="OpenRouter API key")

    @field_validator("openai_api_key", "anthropic_api_key", "openrouter_api_key", mode="before")
    @classmethod
    def unusable_key_is_not_set(cls, value: Any, info: ValidationInfo) -> Any:
        """
        Treat a null (or otherwise non-string) key as not set, with a warning.

        null is the natural way to write "no key", and an unusable key must not
        cost the rest of config.json. The environment fallback then applies, and
        the features that call a model stay disabled until a key is set.
        """
        if isinstance(value, str):
            return value
        _warn_unusable_llm_key(str(info.field_name), value)
        return ""

    @model_validator(mode="after")
    def apply_env_fallbacks(self) -> "LLMConfig":
        for field_name, env_var in LLM_KEY_ENV_FALLBACKS.items():
            if not getattr(self, field_name):
                setattr(self, field_name, os.environ.get(env_var, ""))
        return self


def without_env_derived_keys(settings_dump: dict) -> dict:
    """
    Blank LLM keys whose value came from the environment, before writing config.json.

    The env fallback fills empty keys at load time; writing those values back
    would copy secrets from .env into config.json (which may be committed).
    """
    llm = settings_dump.get("llm")
    if isinstance(llm, dict):
        for field_name, env_var in LLM_KEY_ENV_FALLBACKS.items():
            value = llm.get(field_name)
            if value and value == os.environ.get(env_var):
                llm[field_name] = ""
    return settings_dump


class ReferenceUpstreamConfig(BaseModel):
    """One reference API behind the reference proxy"""

    upstream: str = Field(description="The API's base URL")
    requests_per_hour: int = Field(
        default=3600, gt=0, description="Most requests per hour the proxy sends upstream"
    )


class ConceptNetUpstreamConfig(ReferenceUpstreamConfig):
    upstream: str = Field(default="https://api.conceptnet.io", description="The API's base URL")


class DBpediaUpstreamConfig(ReferenceUpstreamConfig):
    upstream: str = Field(default="https://lookup.dbpedia.org", description="The API's base URL")


class WikidataUpstreamConfig(ReferenceUpstreamConfig):
    upstream: str = Field(default="https://www.wikidata.org", description="The API's base URL")


class WikipediaUpstreamConfig(ReferenceUpstreamConfig):
    """Wikipedia pages added as sources (Data › Sources) are fetched through the proxy"""

    upstream: str = Field(default="https://en.wikipedia.org", description="The site's base URL")


class ReferenceUpstreamsConfig(BaseModel):
    """The reference APIs the reference proxy fronts"""

    conceptnet: ConceptNetUpstreamConfig = Field(default_factory=ConceptNetUpstreamConfig)
    dbpedia: DBpediaUpstreamConfig = Field(default_factory=DBpediaUpstreamConfig)
    wikidata: WikidataUpstreamConfig = Field(default_factory=WikidataUpstreamConfig)
    wikipedia: WikipediaUpstreamConfig = Field(default_factory=WikipediaUpstreamConfig)


class ReferenceProxyConfig(BaseModel):
    """Caching, rate-limiting proxy for reference API calls (reference-api-buddy)"""

    enabled: bool = Field(
        default=True,
        description="Send reference API calls through the proxy; off calls the APIs directly",
    )
    cache_db_path: str = Field(
        default="./reference_api_cache.db", description="Proxy response cache database path"
    )
    cache_ttl_hours: int = Field(
        default=168, gt=0, description="How long a cached response is reused (default: 1 week)"
    )
    sources: ReferenceUpstreamsConfig = Field(default_factory=ReferenceUpstreamsConfig)


class ReferenceConfig(BaseModel):
    """Reference data configuration section"""

    reference_db_path: str = Field(
        default="./reference.db", description="Reference data database path"
    )
    conceptnet_timeout: int = Field(
        default=30, description="ConceptNet API request timeout in seconds"
    )
    proxy: ReferenceProxyConfig = Field(default_factory=ReferenceProxyConfig)


class RecognitionConfig(BaseModel):
    """Individual recognition configuration section"""

    individual_match_threshold: float = Field(
        default=0.90,
        ge=0.0,
        le=1.0,
        description=(
            "Default minimum similarity (0.0-1.0) a candidate must clear to be "
            "recognized as an existing individual. Kept independent of the "
            "class-grounding similarity_threshold used elsewhere in extraction; "
            "overridable per apply call via the recognition_threshold query param."
        ),
    )


class ChatConfig(BaseModel):
    """Chat assistant configuration section"""

    model: str = Field(
        default="claude-sonnet-5-5",
        min_length=1,
        description=(
            "Model the chat assistant uses. A bare Claude id routes to Anthropic"
            " when its key works, else to OpenRouter; OpenRouter ids"
            " ('vendor/model') route to OpenRouter."
        ),
    )
    max_tool_rounds: int = Field(
        default=8,
        ge=1,
        le=50,
        description="Maximum model-to-tools round trips in one chat turn",
    )


class PipelinesConfig(BaseModel):
    """Pipeline execution configuration section"""

    background_workers: int = Field(
        default=1,
        ge=1,
        le=8,
        description="Pipeline runs the background executor runs at once",
    )


class SourcesConfig(BaseModel):
    """Sources extraction reads: uploaded files, web pages and text"""

    max_bytes: int = Field(
        default=50 * 1024 * 1024,
        ge=1,
        description="Largest file upload or fetched web page a source may have, in bytes",
    )
    allowed_roots: List[str] = Field(
        default_factory=list,
        description="Folders a client may add a source from by path (over MCP); nothing else",
    )
    allow_private_urls: bool = Field(
        default=False,
        description=(
            "Let a URL source fetch loopback, private-network and link-local addresses "
            "(a file server on this machine, an intranet page). Off, the server refuses them, "
            "so a URL from an agent or a document can't reach services behind the firewall"
        ),
    )

    @field_validator("allowed_roots")
    @classmethod
    def validate_allowed_roots(cls, roots: List[str]) -> List[str]:
        """
        Every root absolute (after ~ expands), so none can mean the server's
        working directory, which holds config.json and .env.
        """
        expanded = []
        for root in roots:
            path = os.path.expanduser(root.strip())
            if not root.strip() or not os.path.isabs(path):
                raise ValueError(
                    f"sources.allowed_roots entries must be absolute folder paths, not {root!r}"
                )
            expanded.append(path)
        return expanded


class DecisionModelInstanceConfig(BaseModel):
    """
    One named decision-model instance: which adapter serves it and how.

    The fields here apply to every adapter. Adapter-specific settings (an
    account id, a token, a base URL) go in `options`, which the adapter
    validates itself; e.g. workers_ai reads account_id, api_token,
    request_model and base_url from it.

    Unknown keys are kept (so saving config.json never drops them) and named in
    a warning when the instances are built. Validation errors never echo input
    values, which can include credentials.
    """

    model_config = ConfigDict(extra="allow", hide_input_in_errors=True)

    adapter: str = Field(description="Adapter that serves the instance, e.g. 'workers_ai' or 'llm'")
    model: str = Field(min_length=1, description="Model id the adapter calls")
    fallback: Optional[str] = Field(
        default=None,
        description="Instance to use when this one is unconfigured or unavailable",
    )
    concurrency: int = Field(default=4, ge=1, le=64, description="Maximum calls in flight at once")
    timeout_seconds: float = Field(default=60.0, gt=0, description="Request timeout")
    price_per_mtok_in: Optional[float] = Field(
        default=None, ge=0.0, description="USD per million input tokens, for cost_usd"
    )
    price_per_mtok_out: Optional[float] = Field(
        default=None, ge=0.0, description="USD per million output tokens, for cost_usd"
    )
    options: dict[str, Any] = Field(
        default_factory=dict, description="Adapter-specific settings, validated by the adapter"
    )


class DecisionModelsConfig(BaseModel):
    """Named decision-model instances; callers ask by name or take the default."""

    model_config = ConfigDict(hide_input_in_errors=True)

    default: Optional[str] = Field(default=None, description="Instance used when none is named")
    models: dict[str, DecisionModelInstanceConfig] = Field(default_factory=dict)


class LitmusConfig(BaseModel):
    """
    Litmus tests: which decision model answers them, when they are measured
    (#1994) and when extraction types individuals (#1997), and the keep rule. A measured test is kept at keep_agreement or better on at least
    keep_min_examples examples, else it stays a draft. Both start where the
    design put them and are meant to be tuned once there are numbers.
    """

    decision_model: Optional[str] = Field(
        default=None,
        description="Decision-model instance that measures tests and answers them when"
        " extraction types individuals; null uses decision_models.default",
    )
    keep_agreement: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Share of examples (0-1) the decision model must answer as expected",
    )
    keep_min_examples: int = Field(
        default=10, ge=1, description="Fewest examples a test is kept on"
    )


class S3Config(BaseModel):
    """S3 synchronization configuration section"""

    s3_bucket: Optional[str] = Field(default=None, description="S3 bucket name")
    s3_prefix: Optional[str] = Field(default=None, description="S3 key prefix for changes")
    s3_access_key: Optional[str] = Field(default=None, description="AWS access key ID")
    s3_secret_key: Optional[str] = Field(default=None, description="AWS secret access key")
    s3_region: Optional[str] = Field(default="us-east-1", description="AWS region")


class DuckDBConfig(BaseModel):
    """DuckDB synchronization configuration section"""

    output_dir: str = Field(description="Local directory for Parquet files")


class SyncConfig(BaseModel):
    """Synchronization configuration with adapter selection"""

    adapter: SyncAdapterType = Field(
        default=SyncAdapterType.NONE,
        description="Sync adapter type: 's3', 'duckdb', or 'none'",
    )
    s3: Optional[S3Config] = Field(default=None, description="S3-specific configuration")
    duckdb: Optional[DuckDBConfig] = Field(
        default=None, description="DuckDB-specific configuration"
    )

    @field_validator("adapter", mode="before")
    @classmethod
    def validate_adapter(cls, v: str | SyncAdapterType) -> str | SyncAdapterType:
        """Validate adapter type and convert to lowercase for case-insensitive matching"""
        if isinstance(v, str):
            v = v.lower()
        return v

    @model_validator(mode="after")
    def validate_adapter_config(self) -> "SyncConfig":
        """
        Validate that adapter-specific sub-config is present when required.

        Ensures:
        - If adapter=s3, then s3 configuration must be provided
        - If adapter=duckdb, then duckdb configuration must be provided

        Returns:
            The validated SyncConfig instance

        Raises:
            ValueError: If adapter-specific configuration is missing
        """
        if self.adapter == SyncAdapterType.S3 and self.s3 is None:
            raise ValueError(
                "S3 adapter selected but s3 configuration is missing. "
                "Provide 'sync.s3' section with required S3 settings."
            )
        if self.adapter == SyncAdapterType.DUCKDB and self.duckdb is None:
            raise ValueError(
                "DuckDB adapter selected but duckdb configuration is missing. "
                "Provide 'sync.duckdb' section with 'output_dir'."
            )
        return self


class EmbeddingProvider(str, Enum):
    """Which embedding service the back end runs."""

    SENTENCE_TRANSFORMER = "sentence_transformer"
    FAKE = "fake"


class EmbeddingConfig(BaseModel):
    """Embedding service configuration."""

    provider: EmbeddingProvider = Field(
        default=EmbeddingProvider.SENTENCE_TRANSFORMER,
        description=(
            "'sentence_transformer' loads the real model (downloaded from huggingface.co "
            "on first use); 'fake' uses a deterministic hash embedding with no semantic "
            "similarity, for tests and the E2E back end"
        ),
    )
    model_path: Optional[str] = Field(
        default=None,
        description=(
            "Folder holding the sentence-transformer model, loaded from disk instead of "
            "downloaded from huggingface.co; null downloads it on first use. The desktop "
            "app sets it to the model in its bundle"
        ),
    )


class Settings(BaseModel):
    """Centralized configuration settings"""

    # Validation errors are logged; never echo input values, which can be credentials
    model_config = ConfigDict(hide_input_in_errors=True)

    server: ServerConfig = Field(default_factory=ServerConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    nlp: dict = Field(default_factory=dict, description="NLP pipeline configuration")
    embedding: EmbeddingConfig = Field(default_factory=EmbeddingConfig)
    reference: ReferenceConfig = Field(default_factory=ReferenceConfig)
    recognition: RecognitionConfig = Field(default_factory=RecognitionConfig)
    chat: ChatConfig = Field(default_factory=ChatConfig)
    pipelines: PipelinesConfig = Field(default_factory=PipelinesConfig)
    sources: SourcesConfig = Field(default_factory=SourcesConfig)
    decision_models: DecisionModelsConfig = Field(default_factory=DecisionModelsConfig)
    litmus: LitmusConfig = Field(default_factory=LitmusConfig)
    mcp: McpConfig = Field(default_factory=McpConfig)
    sync: Optional[SyncConfig] = Field(default=None, description="Synchronization configuration")
    telemetry: TelemetryConfig = Field(default_factory=TelemetryConfig)


def _settable_aside_path(loc: Sequence[Any], error_type: str) -> tuple:
    """
    The part of config.json to set aside for a validation error at `loc`.

    The invalid value itself, except that a value inside a list sets the whole
    list aside, and a missing key sets the object that lacks it aside.
    """
    path = tuple(loc)
    for index, part in enumerate(path):
        if isinstance(part, int):
            path = path[:index]
            break
    if error_type == "missing":
        path = path[:-1]
    return path


def _remove_path(data: Any, path: Sequence[Any]) -> bool:
    """Delete the value at `path` in nested dicts; False when it is not there."""
    node = data
    for part in path[:-1]:
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    if not isinstance(node, dict) or path[-1] not in node:
        return False
    del node[path[-1]]
    return True


class ConfigurationManager:
    """Manages configuration loading from config.json"""

    def __init__(self, config_file: str = "./config.json"):
        self.config_file = config_file
        self.settings: Optional[Settings] = None
        self.load()

    def load(self) -> Settings:
        """Load configuration from file with defaults"""
        load_dotenv()

        if os.path.exists(self.config_file) and os.path.getsize(self.config_file) > 0:
            try:
                with open(self.config_file, "r") as f:
                    config_data = json.load(f)
                self.settings = self._validated_settings(config_data)
                _config_logger.info(f"Successfully loaded configuration from {self.config_file}")
            except json.JSONDecodeError as e:
                _config_logger.error(
                    f"Failed to parse {self.config_file}: Invalid JSON at line"
                    f" {e.lineno}, column {e.colno}. {e.msg}. Using default"
                    " configuration. Fix the file and reload the application."
                )
                self.settings = Settings()
            except ValidationError as e:
                # Only reached when an error names nothing that can be set aside
                _config_logger.error(
                    "Configuration validation failed: Invalid values in"
                    f" {self.config_file}. Errors: {e.errors(include_input=False)}. Using default"
                    " configuration."
                )
                self.settings = Settings()
            except PermissionError as e:
                _config_logger.error(
                    f"Permission denied reading {self.config_file}: {e}. Using default"
                    " configuration."
                )
                self.settings = Settings()
            except OSError as e:
                _config_logger.error(
                    f"I/O error reading {self.config_file}: {e}. Using default" " configuration."
                )
                self.settings = Settings()
            except Exception as e:
                _config_logger.error(
                    f"Unexpected error loading configuration from {self.config_file}:"
                    f" {type(e).__name__}: {e}. Using default configuration."
                )
                self.settings = Settings()
        else:
            self.settings = Settings()
            self.save()

        return self.settings

    def _validated_settings(self, config_data: Any) -> Settings:
        """
        Build Settings from the file's content, setting aside what is invalid.

        One bad value never discards the rest of the file. Each invalid value
        is logged with its field name and left out, so the field takes its
        default, and the rest loads. Where the invalid value sits inside a list
        or a required key is missing, the whole list or the whole object that
        lacks the key is set aside, since there is no way to keep part of it.

        Raises:
            ValidationError: If an error names nothing that can be set aside
        """
        data = copy.deepcopy(config_data)
        _drop_unusable_llm_keys(data)
        # Each pass sets aside at least one value, so this ends
        while True:
            try:
                return Settings(**data)
            except ValidationError as e:
                set_aside = False
                for error in e.errors(include_input=False):
                    path = _settable_aside_path(error["loc"], error["type"])
                    if path and _remove_path(data, path):
                        field = ".".join(map(str, path))
                        reason = (
                            f"{'.'.join(map(str, error['loc']))} is missing"
                            if error["type"] == "missing"
                            else error["msg"]
                        )
                        _config_logger.error(
                            f"{self.config_file}: {field} is invalid ({reason}); using its"
                            " default. The rest of the file is loaded."
                        )
                        set_aside = True
                if not set_aside:
                    raise

    def save(self) -> bool:
        """Save current configuration to file"""
        if self.settings is None:
            _config_logger.error("Cannot save configuration: settings not initialized")
            return False

        try:
            config_dir = os.path.dirname(self.config_file)
            if config_dir:
                os.makedirs(config_dir, exist_ok=True)
            settings_dump = self.settings.model_dump()
            if "cors_origins" not in self.settings.server.model_fields_set:
                # Defaulted: leave it out so it keeps following server.ui_base_url
                settings_dump["server"].pop("cors_origins", None)
            with open(self.config_file, "w") as f:
                json.dump(without_env_derived_keys(settings_dump), f, indent=2)
            _config_logger.info(f"Successfully saved configuration to {self.config_file}")
            return True
        except PermissionError as e:
            _config_logger.error(f"Permission denied writing to {self.config_file}: {e}")
            return False
        except FileNotFoundError as e:
            _config_logger.error(f"Configuration file path not found: {e}")
            return False
        except OSError as e:
            _config_logger.error(f"I/O error writing to {self.config_file}: {e}")
            return False
        except TypeError as e:
            _config_logger.error(
                f"Failed to serialize configuration: {e}. Configuration contains"
                " non-serializable objects."
            )
            return False
        except Exception as e:
            _config_logger.error(
                f"Unexpected error saving configuration to {self.config_file}:"
                f" {type(e).__name__}: {e}"
            )
            return False

    def ensure_mcp_auth_token(self) -> str:
        """
        Return the MCP bearer token, generating and saving one if it is empty.

        Only mcp.auth_token is written: config.json is read raw, the key set and
        the file written back, so its other content is kept as it is rather than
        replaced by a dump of every default (which save() would do).
        """
        settings = self.get_settings()
        if settings.mcp.auth_token:
            return settings.mcp.auth_token

        token = secrets.token_urlsafe(32)
        settings.mcp.auth_token = token
        try:
            self._write_mcp_auth_token(token)
        except (OSError, ValueError) as e:
            # Keep the token for this run; clients must re-register after a restart
            _config_logger.error(
                f"Could not save the MCP auth token to {self.config_file}: {e}."
                " The token only lasts until the server restarts."
            )
            return token
        _config_logger.info(f"Generated an MCP auth token and saved it to {self.config_file}")
        return token

    def _write_mcp_auth_token(self, token: str) -> None:
        """Set mcp.auth_token in config.json, leaving the rest of the file as it is."""
        text = ""
        if os.path.exists(self.config_file):
            with open(self.config_file, "r") as f:
                text = f.read()
        config_data = json.loads(text) if text.strip() else {}
        if not isinstance(config_data, dict):
            raise ValueError("the file does not hold a JSON object")
        mcp_section = config_data.get("mcp")
        if not isinstance(mcp_section, dict):
            mcp_section = config_data["mcp"] = {}
        mcp_section["auth_token"] = token
        config_dir = os.path.dirname(self.config_file)
        if config_dir:
            os.makedirs(config_dir, exist_ok=True)
        with open(self.config_file, "w") as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
            if not text or text.endswith("\n"):
                f.write("\n")

    def get_settings(self) -> Settings:
        """Get the current settings"""
        if self.settings is None:
            raise RuntimeError("Settings not initialized")
        return self.settings


# Global configuration manager instance
_config_manager: Optional[ConfigurationManager] = None


def get_config_manager() -> ConfigurationManager:
    """Get the global configuration manager instance"""
    global _config_manager
    if _config_manager is None:
        config_path = os.getenv("CONFIG_PATH", "./config.json")
        _config_manager = ConfigurationManager(config_file=config_path)
    return _config_manager


def get_settings() -> Settings:
    """Get the global settings instance from configuration manager"""
    config_manager = get_config_manager()
    return config_manager.get_settings()
