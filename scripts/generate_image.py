#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "google-genai>=1.0.0",
#     "pillow>=10.0.0",
# ]
# ///
"""
Generate images using Google's Nano Banana Pro image API.

Usage:
    uv run generate_image.py --prompt "your image description" --filename "output.png" [--resolution 1K|2K|4K] [--api-key KEY]
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path


DEFAULT_IMAGE_MODEL = "gemini-3.1-flash-image-preview"
LOG_PATH = (
    Path.home()
    / ".codex"
    / "skills"
    / "nano-banana-pro"
    / "logs"
    / "generate-image.jsonl"
)


def get_env_first(*names: str) -> str | None:
    """Return the first non-empty environment variable."""
    for name in names:
        value = os.environ.get(name)
        if value:
            return value
    return None


def normalize_provider_name(provider: str | None) -> str | None:
    """Normalize provider aliases to a stable internal name."""
    if not provider:
        return None
    normalized = provider.strip().lower()
    if normalized in {"google", "gemini", "official"}:
        return "google"
    if normalized in {"aihubmix", "aimixhub"}:
        return "aihubmix"
    return normalized


def detect_provider(args) -> str | None:
    """Infer provider from CLI args and environment."""
    provider = normalize_provider_name(args.provider)
    if provider:
        return provider

    provider = normalize_provider_name(
        get_env_first("NANO_BANANA_PROVIDER", "GEMINI_PROVIDER")
    )
    if provider:
        return provider

    base_url = args.base_url or get_env_first(
        "AIHUBMIX_BASE_URL",
        "AIMIXHUB_BASE_URL",
        "AIHUBMIX_API_BASE",
        "AIMIXHUB_API_BASE",
        "GEMINI_BASE_URL",
        "GEMINI_API_BASE",
    )
    if base_url and "aihubmix.com" in base_url:
        return "aihubmix"

    if get_env_first(
        "AIHUBMIX_API_KEY",
        "AIMIXHUB_API_KEY",
        "AIHUBMIX_APP_CODE",
        "AIMIXHUB_APP_CODE",
    ):
        return "aihubmix"

    return None


def get_api_key(provided_key: str | None, provider: str | None) -> str | None:
    """Get API key from argument first, then environment."""
    if provided_key:
        return provided_key

    env_names = [
        "AIHUBMIX_API_KEY",
        "AIMIXHUB_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "GOOGLE_GENERATIVE_AI_API_KEY",
    ]
    if provider == "google":
        env_names = [
            "GEMINI_API_KEY",
            "GOOGLE_API_KEY",
            "GOOGLE_GENERATIVE_AI_API_KEY",
            "AIHUBMIX_API_KEY",
            "AIMIXHUB_API_KEY",
        ]

    for env_name in env_names:
        env_value = os.environ.get(env_name)
        if env_value:
            return env_value
    return None


def parse_header_values(header_args: list[str] | None) -> dict[str, str]:
    """Parse repeated KEY=VALUE headers from CLI and env."""
    headers: dict[str, str] = {}

    raw_values: list[str] = []
    if header_args:
        raw_values.extend(header_args)

    env_json = get_env_first(
        "GEMINI_EXTRA_HEADERS_JSON",
        "AIHUBMIX_EXTRA_HEADERS_JSON",
        "AIMIXHUB_EXTRA_HEADERS_JSON",
    )
    if env_json:
        try:
            env_headers = json.loads(env_json)
        except json.JSONDecodeError as exc:
            raise ValueError(
                "GEMINI_EXTRA_HEADERS_JSON is not valid JSON"
            ) from exc
        if not isinstance(env_headers, dict):
            raise ValueError("GEMINI_EXTRA_HEADERS_JSON must be a JSON object")
        for key, value in env_headers.items():
            headers[str(key)] = str(value)

    for raw_value in raw_values:
        if "=" not in raw_value:
            raise ValueError(
                f"Invalid --header value: {raw_value!r}. Expected KEY=VALUE."
            )
        key, value = raw_value.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Invalid --header value: {raw_value!r}. Empty key.")
        headers[key] = value.strip()

    return headers


def prompt_hash(prompt: str) -> str:
    """Return a short stable hash for correlating log entries."""
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]


def prompt_preview(prompt: str, limit: int = 160) -> str:
    """Shorten prompt text for logs."""
    normalized = " ".join(prompt.split())
    if len(normalized) <= limit:
        return normalized
    return normalized[:limit] + "..."


def format_exception(exc: Exception) -> str:
    """Render an exception consistently for logs and stderr."""
    return f"{type(exc).__name__}: {exc}"


def log_event(event: str, **fields) -> None:
    """Append a structured JSON log line for each generation attempt."""
    payload = {
        "ts": datetime.now().astimezone().isoformat(timespec="seconds"),
        "event": event,
        **fields,
    }
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def build_client(api_key: str, args):
    """Build a google-genai client with optional third-party gateway config."""
    from google import genai
    from google.genai import types

    provider = detect_provider(args)
    app_code = args.app_code or get_env_first("AIHUBMIX_APP_CODE", "AIMIXHUB_APP_CODE")
    aihubmix_base_url = get_env_first(
        "AIHUBMIX_BASE_URL",
        "AIMIXHUB_BASE_URL",
        "AIHUBMIX_API_BASE",
        "AIMIXHUB_API_BASE",
    )
    if not aihubmix_base_url and provider == "aihubmix":
        if app_code:
            aihubmix_base_url = "https://api.aihubmix.com/gemini"
        else:
            aihubmix_base_url = "https://aihubmix.com/gemini"

    base_url = args.base_url or aihubmix_base_url or get_env_first(
        "GEMINI_BASE_URL",
        "GEMINI_API_BASE",
    )
    api_version = args.api_version or os.environ.get("GEMINI_API_VERSION")
    auth_mode = (
        args.auth_mode
        or os.environ.get("GEMINI_AUTH_MODE")
        or "google"
    ).lower()
    auth_header = args.auth_header or os.environ.get("GEMINI_AUTH_HEADER") or "Authorization"
    auth_prefix = (
        args.auth_prefix
        if args.auth_prefix is not None
        else os.environ.get("GEMINI_AUTH_PREFIX", "Bearer ")
    )

    try:
        headers = parse_header_values(args.header)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    if app_code:
        headers.setdefault("APP-Code", app_code)

    if auth_mode not in {"google", "bearer"}:
        print(
            "Error: --auth-mode must be either 'google' or 'bearer'.",
            file=sys.stderr,
        )
        sys.exit(1)

    if auth_mode == "bearer":
        headers[auth_header] = f"{auth_prefix}{api_key}"

    http_options = None
    if base_url or api_version or headers:
        http_options = types.HttpOptions(
            base_url=base_url,
            api_version=api_version,
            headers=headers or None,
        )

    client = genai.Client(api_key=api_key, http_options=http_options)

    # google-genai 会默认补 x-goog-api-key。第三方 Bearer 网关通常不需要它，显式移除更稳妥。
    if auth_mode == "bearer":
        client._api_client._http_options.headers.pop("x-goog-api-key", None)

    return client


def main():
    parser = argparse.ArgumentParser(
        description="Generate images using Nano Banana Pro"
    )
    parser.add_argument(
        "--prompt", "-p",
        required=True,
        help="Image description/prompt"
    )
    parser.add_argument(
        "--filename", "-f",
        required=True,
        help="Output filename (e.g., sunset-mountains.png)"
    )
    parser.add_argument(
        "--input-image", "-i",
        help="Optional input image path for editing/modification"
    )
    parser.add_argument(
        "--resolution", "-r",
        choices=["1K", "2K", "4K"],
        default="1K",
        help="Output resolution: 1K (default), 2K, or 4K"
    )
    parser.add_argument(
        "--api-key", "-k",
        help="Gemini/AiHubMix API key (overrides environment variables)"
    )
    parser.add_argument(
        "--provider",
        choices=["google", "official", "gemini", "aihubmix", "aimixhub"],
        help="Provider preset. Use aihubmix/aimixhub to auto-apply the AiHubMix Gemini gateway."
    )
    parser.add_argument(
        "--base-url",
        help="Custom Gemini-compatible gateway base URL (or set AIHUBMIX_BASE_URL / GEMINI_BASE_URL)"
    )
    parser.add_argument(
        "--api-version",
        help="Override API version (or set GEMINI_API_VERSION)"
    )
    parser.add_argument(
        "--auth-mode",
        choices=["google", "bearer"],
        help="Authentication mode: official Gemini x-goog-api-key or third-party Bearer"
    )
    parser.add_argument(
        "--auth-header",
        help="Header name used for Bearer auth (default: Authorization)"
    )
    parser.add_argument(
        "--auth-prefix",
        help="Bearer auth prefix, default 'Bearer '. Set empty string if your gateway needs raw token."
    )
    parser.add_argument(
        "--header",
        action="append",
        help="Extra HTTP header in KEY=VALUE format. Can be repeated."
    )
    parser.add_argument(
        "--app-code",
        help="Optional AiHubMix APP-Code discount header."
    )
    parser.add_argument(
        "--model",
        default=get_env_first(
            "AIHUBMIX_IMAGE_MODEL",
            "AIMIXHUB_IMAGE_MODEL",
            "GEMINI_IMAGE_MODEL",
        ) or DEFAULT_IMAGE_MODEL,
        help=f"Model name to use. Defaults to AIHUBMIX_IMAGE_MODEL / GEMINI_IMAGE_MODEL or {DEFAULT_IMAGE_MODEL}."
    )

    args = parser.parse_args()
    provider = detect_provider(args)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")

    # Get API key
    api_key = get_api_key(args.api_key, provider)
    if not api_key:
        print("Error: No API key provided.", file=sys.stderr)
        print("Please either:", file=sys.stderr)
        print("  1. Provide --api-key argument", file=sys.stderr)
        print(
            "  2. Set AIHUBMIX_API_KEY / AIMIXHUB_API_KEY / GEMINI_API_KEY environment variable",
            file=sys.stderr,
        )
        sys.exit(1)

    # Import here after checking API key to avoid slow import on error
    from google.genai import types
    from PIL import Image as PILImage

    # Initialise client
    client = build_client(api_key, args)

    # Set up output path
    output_path = Path(args.filename)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    log_event(
        "request_started",
        run_id=run_id,
        provider=provider or "auto",
        model=args.model,
        resolution=args.resolution,
        filename=str(output_path.resolve()),
        input_image=str(args.input_image) if args.input_image else None,
        prompt_hash=prompt_hash(args.prompt),
        prompt_preview=prompt_preview(args.prompt),
    )

    # Load input image if provided
    input_image = None
    output_resolution = args.resolution
    if args.input_image:
        try:
            input_image = PILImage.open(args.input_image)
            print(f"Loaded input image: {args.input_image}")

            # Auto-detect resolution if not explicitly set by user
            if args.resolution == "1K":  # Default value
                width, height = input_image.size
                max_dim = max(width, height)
                if max_dim >= 3000:
                    output_resolution = "4K"
                elif max_dim >= 1500:
                    output_resolution = "2K"
                else:
                    output_resolution = "1K"
                print(f"Auto-detected resolution: {output_resolution} (from input {width}x{height})")
        except Exception as e:
            print(f"Error loading input image: {e}", file=sys.stderr)
            sys.exit(1)

    # Build contents (image first if editing, prompt only if generating)
    if input_image:
        contents = [input_image, args.prompt]
        print(f"Editing image with resolution {output_resolution}...")
    else:
        contents = args.prompt
        print(f"Generating image with resolution {output_resolution}...")

    try:
        response = client.models.generate_content(
            model=args.model,
            contents=contents,
            config=types.GenerateContentConfig(
                response_modalities=["TEXT", "IMAGE"],
                image_config=types.ImageConfig(
                    image_size=output_resolution
                )
            )
        )

        image_saved = False
        for part in response.parts:
            if part.text is not None:
                print(f"Model response: {part.text}")
            else:
                image = None

                if hasattr(part, "as_image"):
                    try:
                        image = part.as_image()
                    except Exception:
                        image = None

                if image is None and part.inline_data is not None:
                    from io import BytesIO

                    image_data = part.inline_data.data
                    if isinstance(image_data, str):
                        import base64
                        image_data = base64.b64decode(image_data)

                    image = PILImage.open(BytesIO(image_data))

                if image is None:
                    continue

                if hasattr(image, "mode"):
                    if image.mode == "RGBA":
                        rgb_image = PILImage.new("RGB", image.size, (255, 255, 255))
                        rgb_image.paste(image, mask=image.split()[3])
                        rgb_image.save(str(output_path), "PNG")
                    elif image.mode == "RGB":
                        image.save(str(output_path), "PNG")
                    else:
                        image.convert("RGB").save(str(output_path), "PNG")
                elif hasattr(image, "save"):
                    image.save(str(output_path))
                else:
                    print(
                        f"Error: Unsupported image object returned: {type(image).__name__}",
                        file=sys.stderr,
                    )
                    sys.exit(1)

                image_saved = True

        if image_saved:
            full_path = output_path.resolve()
            print(f"\nImage saved: {full_path}")
            log_event(
                "request_succeeded",
                run_id=run_id,
                provider=provider or "auto",
                model=args.model,
                resolution=output_resolution,
                filename=str(full_path),
                input_image=str(args.input_image) if args.input_image else None,
            )
        else:
            log_event(
                "request_failed",
                run_id=run_id,
                provider=provider or "auto",
                model=args.model,
                resolution=output_resolution,
                filename=str(output_path.resolve()),
                input_image=str(args.input_image) if args.input_image else None,
                error="No image was generated in the response.",
            )
            print("Error: No image was generated in the response.", file=sys.stderr)
            sys.exit(1)

    except Exception as e:
        log_event(
            "request_failed",
            run_id=run_id,
            provider=provider or "auto",
            model=args.model,
            resolution=output_resolution,
            filename=str(output_path.resolve()),
            input_image=str(args.input_image) if args.input_image else None,
            error=format_exception(e),
        )
        print(f"Error generating image: {e}", file=sys.stderr)
        print(f"Generation log: {LOG_PATH}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
