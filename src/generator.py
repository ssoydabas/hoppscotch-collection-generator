#!/usr/bin/env python3
"""
Hoppscotch Collection Generator
Converts structured YAML files into Hoppscotch v11 collection JSON format.
"""

import json
import os
import sys
import argparse
import uuid
from pathlib import Path
from typing import Dict, List, Tuple, Any

import yaml


# ============================================================================
# YAML Loading and Parsing
# ============================================================================

def load_yaml(filepath: str) -> Dict[str, Any]:
    """
    Load and parse a YAML file.

    Args:
        filepath: Path to the YAML file

    Returns:
        Parsed YAML data as dictionary

    Raises:
        FileNotFoundError: If file doesn't exist
        yaml.YAMLError: If YAML parsing fails
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
            return data if data else {}
    except FileNotFoundError:
        raise FileNotFoundError(f"File not found: {filepath}")
    except yaml.YAMLError as e:
        raise yaml.YAMLError(f"YAML parsing error in {filepath}: {e}")


def save_yaml(filepath: str, data: Dict[str, Any]) -> None:
    """Save data to a YAML file."""
    os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def save_json(filepath: str, data: Dict[str, Any]) -> None:
    """Save data to a JSON file with indentation."""
    os.makedirs(os.path.dirname(filepath) or '.', exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


# ============================================================================
# Validation Functions
# ============================================================================

def validate_config(config: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    Validate collection configuration.

    Args:
        config: Configuration dictionary from config.yaml

    Returns:
        Tuple of (is_valid: bool, error_messages: List[str])
    """
    errors = []

    # Check required fields
    if "version" not in config:
        errors.append("Missing required field: 'version'")
    elif not isinstance(config["version"], int):
        errors.append(f"'version' must be an integer, got: {type(config['version']).__name__}")

    if "name" not in config:
        errors.append("Missing required field: 'name'")
    elif not isinstance(config["name"], str) or not config["name"].strip():
        errors.append("'name' must be a non-empty string")

    if "folders" not in config:
        errors.append("Missing required field: 'folders'")
    elif not isinstance(config["folders"], list):
        errors.append(f"'folders' must be an array, got: {type(config['folders']).__name__}")

    # Validate optional fields
    if "headers" in config and config["headers"] is not None:
        if not isinstance(config["headers"], list):
            errors.append(f"'headers' must be an array, got: {type(config['headers']).__name__}")

    if "variables" in config and config["variables"] is not None:
        if not isinstance(config["variables"], list):
            errors.append(f"'variables' must be an array, got: {type(config['variables']).__name__}")

    return len(errors) == 0, errors


def validate_requests(requests: Any) -> Tuple[bool, List[str]]:
    """
    Validate requests array.

    Args:
        requests: Requests list from requests.yaml

    Returns:
        Tuple of (is_valid: bool, error_messages: List[str])
    """
    errors = []

    if not isinstance(requests, list):
        return False, [f"'requests' must be an array, got: {type(requests).__name__}"]

    valid_methods = {'GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS', 'TRACE', 'CONNECT'}

    for i, request in enumerate(requests):
        prefix = f"Request {i + 1}"

        if not isinstance(request, dict):
            errors.append(f"{prefix}: must be an object, got: {type(request).__name__}")
            continue

        # Validate required fields
        if "name" not in request:
            errors.append(f"{prefix}: missing required field 'name'")
        elif not isinstance(request["name"], str) or not request["name"].strip():
            errors.append(f"{prefix}: 'name' must be a non-empty string")

        if "method" not in request:
            errors.append(f"{prefix}: missing required field 'method'")
        elif request["method"].upper() not in valid_methods:
            errors.append(f"{prefix}: invalid HTTP method '{request['method']}'")

        if "endpoint" not in request:
            errors.append(f"{prefix}: missing required field 'endpoint'")
        elif not isinstance(request["endpoint"], str) or not request["endpoint"].strip():
            errors.append(f"{prefix}: 'endpoint' must be a non-empty string")

        # Validate optional auth field
        if "auth" in request:
            if not isinstance(request["auth"], dict):
                errors.append(f"{prefix}: 'auth' must be an object")
            else:
                if "authType" not in request["auth"]:
                    errors.append(f"{prefix}: 'auth' missing required field 'authType'")
                if "authActive" not in request["auth"]:
                    errors.append(f"{prefix}: 'auth' missing required field 'authActive'")

        # Validate optional fields
        if "params" in request and not isinstance(request["params"], list):
            errors.append(f"{prefix}: 'params' must be an array")

        if "headers" in request and not isinstance(request["headers"], list):
            errors.append(f"{prefix}: 'headers' must be an array")

        if "body" in request and request["body"] is not None:
            if not isinstance(request["body"], dict):
                errors.append(f"{prefix}: 'body' must be an object")

        if "testScript" in request and not isinstance(request["testScript"], str):
            errors.append(f"{prefix}: 'testScript' must be a string")

        if "preRequestScript" in request and not isinstance(request["preRequestScript"], str):
            errors.append(f"{prefix}: 'preRequestScript' must be a string")

    return len(errors) == 0, errors


# ============================================================================
# Request Processing
# ============================================================================

def merge_defaults(request: Dict[str, Any], collection_defaults: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge collection-level defaults with request-specific settings.

    Args:
        request: Individual request from requests.yaml
        collection_defaults: Dictionary with 'headers', 'variables' (auth is per-request)

    Returns:
        Merged request dictionary
    """
    merged = request.copy()

    # Auth is optional per request, no merging from collection

    # Merge headers: collection headers + request headers
    collection_headers = collection_defaults.get("headers", [])
    request_headers = merged.get("headers", [])
    if collection_headers and request_headers:
        merged["headers"] = collection_headers + request_headers
    elif collection_headers:
        merged["headers"] = collection_headers
    elif request_headers:
        merged["headers"] = request_headers
    else:
        merged["headers"] = []

    return merged


def convert_request_to_hoppscotch_format(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert simplified request structure to Hoppscotch v17 format.

    Args:
        request: Request dictionary (after merging defaults)

    Returns:
        Request in Hoppscotch v17 format
    """
    # Extract Content-Type from headers if present
    headers = request.get("headers", [])
    content_type = None
    
    # Look for Content-Type in headers
    for header in headers:
        if isinstance(header, dict) and header.get("key", "").lower() == "content-type":
            content_type = header.get("value")
            break
    
    # Handle body - use Content-Type from headers, fallback to body.contentType if no header
    body = request.get("body", {})
    if body and isinstance(body, dict):
        # Use Content-Type from headers if found, otherwise use body.contentType, otherwise default
        body_content_type = content_type or body.get("contentType", "application/json")
        formatted_body = {
            "contentType": body_content_type,
            "body": body.get("body", "")
        }
    else:
        formatted_body = {
            "contentType": content_type,  # Use header Content-Type even if no body
            "body": None
        }

    # Default auth to none if not provided
    auth = request.get("auth")
    if auth is None:
        auth = {
            "authType": "none",
            "authActive": False
        }

    # Format the request
    formatted_request = {
        "id": str(uuid.uuid4()),
        "v": "17",
        "name": request.get("name", ""),
        "method": request.get("method", "GET"),
        "endpoint": request.get("endpoint", ""),
        "params": request.get("params", []),
        "headers": headers,
        "preRequestScript": request.get("preRequestScript", ""),
        "testScript": request.get("testScript", ""),
        "auth": auth,
        "body": formatted_body,
        "requestVariables": [],
        "responses": {},
        "description": request.get("description", None)
    }

    return formatted_request


# ============================================================================
# Collection Generation
# ============================================================================

def generate_collection(config_path: str, requests_path: str, output_path: str) -> Tuple[bool, str]:
    """
    Generate Hoppscotch collection JSON from YAML files.

    Args:
        config_path: Path to config.yaml
        requests_path: Path to requests.yaml
        output_path: Path for output JSON file

    Returns:
        Tuple of (success: bool, message: str)
    """
    try:
        # Load files
        print("📂 Loading configuration files...")
        config = load_yaml(config_path)
        requests_data = load_yaml(requests_path)

        # Validate
        print("✓ Validating configuration...")
        config_valid, config_errors = validate_config(config)
        if not config_valid:
            error_msg = "Configuration validation failed:\n" + "\n".join(f"  ✗ {e}" for e in config_errors)
            return False, error_msg

        print("✓ Validating requests...")
        requests_list = requests_data.get("requests", [])
        requests_valid, request_errors = validate_requests(requests_list)
        if not requests_valid:
            error_msg = "Requests validation failed:\n" + "\n".join(f"  ✗ {e}" for e in request_errors)
            return False, error_msg

        # Build collection
        print(f"🔧 Processing {len(requests_list)} requests...")
        collection_defaults = {
            "headers": config.get("headers", []),
            "variables": config.get("variables", [])
        }

        converted_requests = []
        for i, request in enumerate(requests_list, 1):
            merged = merge_defaults(request, collection_defaults)
            formatted = convert_request_to_hoppscotch_format(merged)
            converted_requests.append(formatted)
            if i % 10 == 0:
                print(f"  ⏳ Processed {i}/{len(requests_list)} requests...")

        # Build final collection
        collection = {
            "v": config.get("version", 11),
            "name": config.get("name", ""),
            "folders": config.get("folders", []),
            "requests": converted_requests,
            "headers": collection_defaults.get("headers", []),
            "variables": collection_defaults.get("variables", []),
            "description": ""
        }

        # Save collection
        print(f"💾 Writing collection to {output_path}...")
        save_json(output_path, collection)

        return True, f"✓ Generated {output_path} successfully with {len(requests_list)} requests.\nYou can now import it into Hoppscotch!"

    except FileNotFoundError as e:
        return False, f"✗ File error: {e}"
    except yaml.YAMLError as e:
        return False, f"✗ YAML parsing error: {e}"
    except Exception as e:
        return False, f"✗ Unexpected error: {e}"


# ============================================================================
# Example File Generation
# ============================================================================

def init_project():
    """Generate template config.yaml and requests.yaml files in src/files/."""
    script_dir = Path(__file__).parent
    files_dir = script_dir / "files"
    
    # Create files directory if it doesn't exist
    files_dir.mkdir(exist_ok=True)

    # Create config.yaml in src/files/
    config_content = {
        "version": 11,
        "name": "My API Collection",
        "folders": [],
        "headers": [],
        "variables": []
    }

    save_yaml(str(files_dir / "config.yaml"), config_content)
    print("✓ Generated src/files/config.yaml")

    # Create requests.yaml in src/files/
    requests_content = {
        "requests": [
            {
                "name": "Example GET Request",
                "method": "GET",
                "endpoint": "<<base_url>>/api/endpoint",
                "params": [],
                "headers": [],
                "auth": {
                    "authType": "bearer",
                    "token": "<<admin_jwt>>",
                    "authActive": True
                },
                "testScript": 'pw.test("Status code is 200", () => {\n    pw.expect(pw.response.status).toBe(200);\n});'
            },
            {
                "name": "Example POST Request",
                "method": "POST",
                "endpoint": "<<base_url>>/api/endpoint",
                "headers": [
                    {
                        "key": "Content-Type",
                        "value": "application/json"
                    }
                ],
                "body": {
                    "body": '{\n  "key": "value"\n}'
                },
                "auth": {
                    "authType": "bearer",
                    "token": "<<admin_jwt>>",
                    "authActive": True
                },
                "testScript": 'pw.test("Status code is 201", () => {\n    pw.expect(pw.response.status).toBe(201);\n});'
            },
            {
                "name": "Example Request Without Auth",
                "method": "GET",
                "endpoint": "<<base_url>>/api/public",
                "headers": [],
                "testScript": 'pw.test("Status code is 200", () => {\n    pw.expect(pw.response.status).toBe(200);\n});'
            }
        ]
    }

    save_yaml(str(files_dir / "requests.yaml"), requests_content)
    print("✓ Generated src/files/requests.yaml")

    print("\n📝 Next steps:")
    print("  1. Edit src/files/config.yaml with your collection name")
    print("  2. Edit src/files/requests.yaml to add your API requests (auth is optional)")
    print("  3. Run: make generate (or python src/generator.py --generate)")
    print("  4. Import the generated output.json into Hoppscotch")


# ============================================================================
# CLI Commands
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Hoppscotch Collection Generator - Convert YAML to Hoppscotch JSON",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python generator.py --init                    # Create template files
  python generator.py --validate                # Validate YAML files
  python generator.py --generate                # Generate collection.json
  python generator.py --generate --output out.json  # Custom output file
        """
    )

    parser.add_argument(
        '--init',
        action='store_true',
        help='Initialize project with template files'
    )

    parser.add_argument(
        '--validate',
        action='store_true',
        help='Validate YAML files without generating JSON'
    )

    parser.add_argument(
        '--generate',
        action='store_true',
        help='Generate Hoppscotch collection JSON'
    )

    parser.add_argument(
        '--output',
        type=str,
        default='output.json',
        help='Output file path (default: output.json)'
    )

    parser.add_argument(
        '--config',
        type=str,
        default='src/files/config.yaml',
        help='Config file path (default: src/files/config.yaml)'
    )

    parser.add_argument(
        '--requests',
        type=str,
        default='src/files/requests.yaml',
        help='Requests file path (default: src/files/requests.yaml)'
    )

    args = parser.parse_args()

    # Handle commands
    if args.init:
        init_project()
        sys.exit(0)

    if args.validate:
        print("🔍 Validating YAML files...\n")
        try:
            config = load_yaml(args.config)
            requests_data = load_yaml(args.requests)

            config_valid, config_errors = validate_config(config)
            requests_valid, request_errors = validate_requests(requests_data.get("requests", []))

            if config_valid:
                print(f"✓ {args.config} is valid")
            else:
                print(f"✗ {args.config} has errors:")
                for error in config_errors:
                    print(f"  - {error}")

            if requests_valid:
                print(f"✓ {args.requests} is valid")
            else:
                print(f"✗ {args.requests} has errors:")
                for error in request_errors:
                    print(f"  - {error}")

            if config_valid and requests_valid:
                print("\n✅ All validations passed!")
                sys.exit(0)
            else:
                sys.exit(1)
        except Exception as e:
            print(f"✗ Validation error: {e}")
            sys.exit(1)

    if args.generate:
        print("🚀 Generating Hoppscotch collection...\n")
        success, message = generate_collection(args.config, args.requests, args.output)
        print(message)
        sys.exit(0 if success else 1)

    # If no command specified, show help
    parser.print_help()
    sys.exit(0)


if __name__ == "__main__":
    main()
