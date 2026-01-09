# Hoppscotch Collection Generator

Convert YAML files into Hoppscotch collection JSON format. Perfect for version-controlling and managing Hoppscotch collections as code.

## 🚀 Quick Start

### 1. Install

```bash
make setup
```

This installs dependencies and creates template files (`src/files/config.yaml` and `src/files/requests.yaml`).

### 2. Edit Your Files

**src/files/config.yaml** - Collection settings:
```yaml
version: 11
name: "My API Collection"
folders: []
headers: []
variables: []
```

**src/files/requests.yaml** - Your API requests (auth is optional):
```yaml
requests:
  - name: "Login"
    method: "POST"
    endpoint: "<<base_url>>/auth/login"
    headers:
      - key: "Content-Type"
        value: "application/json"
    body:
      body: |
        {
          "email": "user@example.com",
          "password": "password123"
        }
    auth:
      authType: "bearer"
      token: "<<admin_jwt>>"
      authActive: true
    testScript: |
      pw.test("Status is 200", () => {
        pw.expect(pw.response.status).toBe(200);
      });
```

### 3. Generate & Import

```bash
make generate    # Creates output.json
```

Then import `output.json` into Hoppscotch:
1. Open [Hoppscotch](https://hoppscotch.io)
2. Go to Collections → Import from file
3. Select `output.json`

**Import Environment Variables:**
1. Go to Environments → Import from file
2. Select `environment.json`
3. Update `base_url` if your API runs on a different host/port
4. The `run_id` variable can be set to a unique value (e.g., timestamp) for test isolation

## 🛠️ Commands

```bash
make help          # Show all commands
make setup         # Install and initialize
make init          # Create template files
make validate      # Check YAML files
make generate      # Generate output.json
make all           # Validate + generate
make clean         # Remove generated files
```

**Custom files:**
```bash
make generate-custom OUTPUT=my-collection.json
make generate-with-files CONFIG=config1.yaml REQUESTS=req1.yaml OUTPUT=out.json
```

## 📝 YAML Structure

### src/files/config.yaml

**Required:**
- `version` (integer) - Collection version (11)
- `name` (string) - Collection name
- `folders` (array) - Folder structure

**Optional:**
- `headers` - Collection-level headers
- `variables` - Collection-level variables

### src/files/requests.yaml

**Required per request:**
- `name` (string) - Request name
- `method` (string) - HTTP method (GET, POST, etc.)
- `endpoint` (string) - Request URL

**Optional:**
- `auth` (object) - Authentication settings (if omitted, defaults to no auth)
  - `authType` (string) - Auth type (bearer, basic, none, etc.)
  - `token` (string) - Token or credentials
  - `authActive` (boolean) - Whether auth is active
- `params` - Query parameters
- `headers` - Request-specific headers (use Content-Type header for body content type)
- `body` - Request body (`body` field only; Content-Type comes from headers)
- `testScript` - Post-request test script
- `preRequestScript` - Pre-request script
- `description` - Request description

## 💡 Examples

### Test Scripts
```yaml
testScript: |
  pw.test("Status is 200", () => {
    pw.expect(pw.response.status).toBe(200);
  });
  pw.test("Has user ID", () => {
    pw.expect(pw.response.body.id).toBeDefined();
  });
```

### Environment Variables
```yaml
endpoint: "<<base_url>>/users/{{user_id}}"
```

### Auth Examples
```yaml
# Bearer token
auth:
  authType: "bearer"
  token: "<<admin_jwt>>"
  authActive: true

# No auth - can be omitted entirely, or explicitly set:
auth:
  authType: "none"
  authActive: false
```

### Request Body
```yaml
# Use Content-Type in headers, not in body
headers:
  - key: "Content-Type"
    value: "application/json"
body:
  body: |
    {
      "key": "value"
    }
```

## 📂 Project Structure

```
├── src/
│   ├── generator.py       # Main script
│   └── files/
│       ├── config.yaml    # Collection config
│       └── requests.yaml  # Request definitions
├── output.json            # Generated collection
└── environment.json       # Hoppscotch environment variables
```

## ❓ Common Issues

**File not found:** Ensure you're in the project root directory and that `src/files/config.yaml` and `src/files/requests.yaml` exist.

**YAML errors:** Use 2 spaces for indentation, quote strings with special characters.

**Invalid method:** Use uppercase (GET, POST, not get, post).

## 🔧 Alternative Installation

If you don't have `make`:

```bash
# Using uv
uv sync
uv run python src/generator.py --init
uv run python src/generator.py --generate

# Using pip
pip install -r requirements.txt
python src/generator.py --init
python src/generator.py --generate
```

---

**Requirements:** Python 3.7+, PyYAML 6.0+
