# API Reference

Full machine-readable spec: `https://api.primeintellect.ai/openapi.json`. Three distinct surfaces:

- **Inference API** -- host `api.pinference.ai`
- **Compute API** -- host `api.primeintellect.ai` (pods, disks, availability, ssh keys, teams, images, secrets, tunnel)
- **Sandboxes API** -- accessed via the `prime_sandboxes` Python SDK and the `prime sandbox` CLI rather than a directly documented REST host

## Authentication (all three)

One Prime API key (generated at `app.primeintellect.ai/dashboard/tokens`), sent as `Authorization: Bearer your_api_key`. Keys have **fine-grained permission scopes** set at creation time (e.g. `Availability -> Read`, `Instances -> Read`/`Read and write`, `Disks -> Read and write`, `Teams -> Read`, `Inference`) and an optional (strongly recommended) expiration. The key value is shown only once at creation.

Team billing/scoping always requires an explicit per-request signal: `X-Prime-Team-ID` header for Inference/direct API calls, `team.teamId` in the request body for Compute POSTs, `--team-id` for CLI. The CLI's `prime config set-team-id` does **not** propagate to direct API/OpenAI-client calls -- set the header explicitly.

---

## 1. Inference API

Base URL: `https://api.pinference.ai/api/v1`

### `GET /models` -- list available models
```bash
curl -X GET https://api.pinference.ai/api/v1/models -H "Authorization: Bearer $API_KEY"
```
```json
{"object": "list", "data": [
  {"id": "meta-llama/llama-3.1-70b-instruct", "object": "model", "owned_by": "meta", "created": 1693721698},
  {"id": "anthropic/claude-3-5-sonnet-20241022", "object": "model", "owned_by": "anthropic", "created": 1693721698}
]}
```

### `GET /models/{model_id}` -- get model details
Same shape as a single list item.

### `POST /chat/completions` -- create chat completion
```bash
curl -X POST https://api.pinference.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $API_KEY" -H "Content-Type: application/json" \
  -d '{"model": "meta-llama/llama-3.1-70b-instruct", "messages": [{"role":"user","content":"What is the capital of France?"}]}'
```
Request params: `model` (required), `messages` (required), `max_tokens`, `temperature` (0-2), `stream` (bool), `stop` (string/array), plus standard OpenAI params `top_p`, `frequency_penalty`, `presence_penalty`, `logprobs`, `top_logprobs`.

Response:
```json
{"id": "chatcmpl-123", "object": "chat.completion", "created": 1693721698,
 "model": "meta-llama/llama-3.1-70b-instruct",
 "choices": [{"index":0,"message":{"role":"assistant","content":"The capital of France is Paris."},"finish_reason":"stop"}],
 "usage": {"prompt_tokens":12,"completion_tokens":8,"total_tokens":20}}
```
Streaming: `"stream": true`, consume SSE chunks (`chunk.choices[0].delta.content`). Extended usage/cost metadata: pass `extra_body={"usage": {"include": True}}` (Python) to get `input_tokens`, `output_tokens`, `cost` (float) in the response.

### Error responses
| Code | Example |
|---|---|
| 429 | rate_limit_error / rate_limit_exceeded |
| 400 | invalid_request_error / invalid_model, context_length_exceeded |
| 404 | invalid_request_error / model_not_found |
| 401 | authentication_error / invalid_api_key |
| insufficient_funds | `insufficient_quota`: "Insufficient balance (including overdraft). Please add funds to continue." |

### SDK usage
Fully OpenAI-client compatible:
```python
import openai
client = openai.OpenAI(api_key="your-api-key-here", base_url="https://api.pinference.ai/api/v1")
# Team account:
client = openai.OpenAI(api_key=..., base_url=..., default_headers={"X-Prime-Team-ID": "your-team-id-here"})
response = client.chat.completions.create(model="meta-llama/llama-3.1-70b-instruct", messages=[...])
```
Also via CLI: `prime inference models`.

### LoRA adapter deployments
```bash
prime deployments list                  # ID, Name, Base Model, Status
prime deployments create <adapter_id>   # NOT_DEPLOYED -> DEPLOYING -> DEPLOYED
prime deployments delete <adapter_id>   # -> UNLOADING
```
Query via model string `base_model:adapter_id`, e.g. `"Qwen/Qwen3-4B-Instruct-2507:gw3zytpj9den6zgp4w9xosnk"`. Status values: `NOT_DEPLOYED, DEPLOYING, DEPLOYED, UNLOADING, DEPLOY_FAILED, UNLOAD_FAILED`.

---

## 2. Compute API

Base URL: `https://api.primeintellect.ai` (all endpoints under `/api/v1/...`).

Standard errors: `401` = auth failure. `422` = invalid request data: `{"errors": [{"param": "...", "details": "..."}]}`.

### 2.1 Availability

**`GET /api/v1/availability/gpus`** -- params: `regions` (list), `gpu_count` (int), `gpu_type` (enum, e.g. `H100_80GB`, `A100_80GB`), `socket` (`PCIe`/`SXM2`-`SXM6`), `security` (`secure_cloud`/`community_cloud`), `data_center_id`, `cloud_id`, `disks` (list of disk IDs -- co-locate with existing disks), `page` (default 1), `page_size` (default 100, max 100).
```bash
curl --url 'https://api.primeintellect.ai/api/v1/availability/gpus?regions=united_states&regions=canada&gpu_count=1&gpu_type=H100_80GB' \
  --header 'Authorization: Bearer your_api_key'
```
Response item includes `cloudId`, `gpuType`, `socket`, `provider`, `region`, `dataCenter`, `gpuCount`, `gpuMemory`, `disk`/`vcpu`/`memory` specs (each with `minCount`/`defaultCount`/`maxCount`/`pricePerUnit`/`step`/`defaultIncludedInPrice`), `stockStatus`, `security`, `prices` (`onDemand`, `isVariable`, `currency`), `images` (available OS/template images). Cost model: `total = gpu_price + vcpu_cost + memory_cost + disk_cost`, each = `chosen_count * pricePerUnit` unless the resource's default count is included in the base price. `isVariable: true` means dynamic pricing -- set `maxPrice` when provisioning.

**`GET /api/v1/availability/disks`** -- params `regions`, `data_center_id`, `cloud_id`, `page`, `page_size`. Response item: `spec` (min/default/max/pricePerUnit/step), `stockStatus`, `security`, `isMultinode`. Cost = `size_gb * pricePerUnit`/hr.

Additional (less-documented) endpoints: `GET /availability/gpu-summary`, `GET /availability/multinode`, `GET /availability/multinode-summary`.

### 2.2 Pods

**`POST /api/v1/pods/`** -- create pod. Requires `Instances -> Read and write`.
```json
{
  "pod": { "name": "My first pod", "cloudId": "n3-H100x1", "gpuType": "H100_80GB", "socket": "PCIe",
           "gpuCount": 1, "image": "ubuntu_22_cuda_12", "dataCenterId": "CANADA-1", "country": "CA",
           "security": "secure_cloud" },
  "provider": { "type": "hyperstack" },
  "disks": ["diskId1", "diskId2"],
  "team": {"teamId": "..."},
  "team_member_ids": ["userId1"],
  "shared_with_team": false
}
```
`PodRequestConfig` fields (required: `cloudId`, `gpuType`, `socket`, `gpuCount`): `name`, `diskSize`, `vcpus`, `memory`, `maxPrice` (cap for variable pricing), `image` (default `ubuntu_22_cuda_12`), `customTemplateId` (required if `image="custom_template"`), `dataCenterId`, `country`, `security`, `envVars` (`[{key, value}]`), `jupyterPassword`, `sshKeyId`, `autoRestart` (default false), `prepaidForHr`.

`GPUType` enum (partial): `CPU_NODE, A10_24GB, A100_80GB, A100_40GB, A30_24GB, A40_48GB, B200_180GB, B300_262GB, GB200, GB300, RTX3090_24GB, H100_80GB, H200_96GB, H200_141GB, GH200_*, L4_24GB, L40_48GB, L40S_48GB, V100_16GB/32GB, T4_16GB, RTX_PRO_6000B_96GB`, plus consumer RTX cards.

`EnvironmentTypeEnum` (images): `ubuntu_22_cuda_12, ubuntu_26, cuda_12_1_pytorch_2_2/2_3/2_4, cuda_12_4_pytorch_2_4/2_5/2_6, cuda_12_6_pytorch_2_7, stable_diffusion, axolotl, bittensor, hivemind, petals_llama, vllm_llama_8b/70b/405b, custom_template, flux, prime_rl`.

`ProviderTypeEnum`: `runpod, fluidstack, lambdalabs, hyperstack, oblivus, cudocompute, scaleway, tensordock, datacrunch, latitude, crusoecloud, massedcompute, akash, primeintellect, primecompute, nebius, vultr, denvr`, plus several `dc_*` datacenter-specific providers.

Response (`APIPodConfig`) includes `id`, `status` (`PROVISIONING, PENDING, ACTIVE, STOPPED, ERROR, DELETING, UNKNOWN, TERMINATED`), `installationStatus` (`PENDING, ACTIVE, FINISHED, ERROR, TERMINATED`), `priceHr`, `primePortMapping` (SSH on 22 by default), `sshConnection`, `ip`, `resources` (memory/disk/vcpus), `attachedResources` (each disk with lifecycle `UNATTACHED -> ATTACHED -> MOUNTED`, mounted at `/data`; the ephemeral disk is always at `/ephemeral`).

**`GET /api/v1/pods/`** -- list (paginated: `offset` default 0, `limit` default 100). **`GET /api/v1/pods/{pod_id}`** -- get one. **`GET /api/v1/pods/status?pod_ids=id1&pod_ids=id2`** -- batch status (`sshConnection`, `costPerHr`, `installationFailure/Progress`). **`GET /api/v1/pods/{pod_id}/log?tail=100`** -- logs. **`GET /api/v1/pods/history`** -- terminated pods (`sort_by` `terminatedAt`|`createdAt`, `sort_order`, `offset`, `limit`). **`DELETE /api/v1/pods/{pod_id}`** -- terminate, response `{"status": "TERMINATED"}`; pod then only visible via history.

### 2.3 Disks

**`POST /api/v1/disks/`**:
```json
{"disk": {"size": 500, "name": "training-dataset", "dataCenterId": "US-1"}, "provider": {"type": "hyperstack"}, "team": {"teamId":"..."}}
```
`disk.size` (GB, required, within availability min/max), `disk.name` (optional, auto-generated if omitted), `provider.type` (required). Response `201` includes `id`, `status` (`PROVISIONING, PENDING, ACTIVE, STOPPED, ERROR, DELETING, TERMINATED, UNKNOWN`), `priceHr`, `pods`/`clusters` (attached resource IDs).

**`GET /api/v1/disks/?limit=50&offset=0`** (default limit 50, max 200). **`GET /api/v1/disks/{disk_id}`**. **`PATCH /api/v1/disks/{disk_id}`** -- name only: `{"name": "..."}`. **`DELETE /api/v1/disks/{disk_id}`** -- permanent, `{"status": "TERMINATED"}`. Disk detachment can take longer than instance termination -- wait before reuse/delete. Disks are billed continuously from creation to termination regardless of attachment, and cannot be resized after creation.

### 2.4 SSH Keys
`POST /api/v1/ssh_keys/` `{"name":..., "publicKey":...}`. `GET /api/v1/ssh_keys/?offset=0&limit=100`. `PATCH /api/v1/ssh_keys/{key_id}` e.g. `{"isPrimary": true}`. `DELETE /api/v1/ssh_keys/{key_id}`.

### 2.5 Teams
Requires `Teams -> Read`. `GET /api/v1/user/teams?offset=0&limit=100` -> `{teamId, name, slug, role, createdAt}[]`. `GET /api/v1/teams/{team_id}/members?offset=0&limit=100` -> `{userId, userName, userEmail, role (ADMIN|MEMBER), joinedAt}[]`.

### 2.6 Secrets
Global user/team secrets injectable into pods/sandboxes: `POST create-secret`, `GET list-secrets`, `GET get-secret`, `PATCH update-secret`, `DELETE delete-secret` (all under `/api-reference/secrets/*`).

### 2.7 Images (shared by Pods & Sandboxes)
Base path `/api/v1/images/...` and `/api/v1/template/...`.
- `POST /images/{image_name}/{image_tag}/vm-build` -- build a VM image from an existing container image (300 req/60s/IP+token). Requires VM sandboxes enabled + linux/amd64 image; poll `/images/build/{build_id}`.
- `POST /images/build` -- initiate build, returns a presigned upload URL for the build context tarball (150 req/60s/IP+token).
- `POST /images/build/{build_id}/start` -- start build after upload (Docker-in-Docker sandbox builds/pushes).
- `GET /images/build/{build_id}` -- build status.
- `GET /images` -- list user images; `search` filters name/tag; pagination counts *logical images* (owner/name:tag), so `len(data)` can exceed `limit`.
- `PATCH` -- batch-patch up to 100 images (visibility, rename, move to team; platform admins can promote to public).
- `DELETE /images/{...}` -- (100 req/60s/IP+token); team images only deletable by creator/team admins.
- `POST /template/check-docker-image` -- verify accessibility (optionally with registry creds). `GET /template/registry-credentials` -- list saved credentials.

### Pagination conventions
Pods/disks/ssh-keys/teams: `offset`+`limit` (`{total_count or totalCount, offset, limit, data:[...]}`). Availability: `page` (1-indexed) + `page_size` (`{items:[...], totalCount}`). No documented numeric rate limits for Pods/Disks/SSH-keys/Availability/Teams beyond generic errors (only Images and Tunnel document explicit rate limits).

---

## 3. Sandboxes API

Interacted with primarily through the Python SDK and CLI (no separately documented public REST reference page). Same platform API key; file upload/download use short-lived "gateway tokens" -- refresh with `client.clear_auth_cache()` or CLI `prime sandbox reset-cache` after key rotation.

### Pricing & limits
CPU $0.05/core/hr, Memory $0.01/GB/hr, Disk $0.001/GB/hr (e.g. 1 core + 2GB + 10GB ~= $0.08/hr). Per-sandbox: CPU 0.1-16 cores (default 1), Memory 0.1-64GB (default 2), Disk 0.1-1000GB (default 10), Timeout 1-1440 min (default 60), Idle timeout 1-1440 min (disabled by default). Per-account defaults: 512 active sandboxes, 512 CPU cores, 1024GB memory, 5120GB storage, 128 HTTP / 32 TCP port exposures. GPU sandboxes not yet supported.

### Python SDK (`prime_sandboxes`)
```python
from prime_sandboxes import SandboxClient, AsyncSandboxClient, CreateSandboxRequest, APIClient

client = SandboxClient(APIClient())
sandbox = client.create(CreateSandboxRequest(
    name="sdk-demo", docker_image="python:3.11-slim", labels=["experiment"],
    timeout_minutes=120, environment_vars={"LOG_LEVEL": "debug"}, secrets={"API_KEY": "sk-abc123"},
))
client.wait_for_creation(sandbox.id)
result = client.execute_command(sandbox.id, "python -c 'print(42)'")   # .stdout, .stderr, .exit_code
client.upload_file(sandbox.id, "/workspace/data.csv", "./data.csv")     # 200MB/file limit
client.download_file(sandbox.id, "/workspace/output.csv", "./output.csv")
exposed = client.expose(sandbox.id, port=8000, name="web")              # .url for HTTP
client.delete(sandbox.id)
```
`AsyncSandboxClient` has an identical method surface (awaited). `CreateSandboxRequest` fields: `name`, `docker_image`, `labels`, `timeout_minutes`, `idle_timeout_minutes`, `environment_vars` (plaintext), `secrets` (encrypted, never returned), `start_command` (default `tail -f /dev/null`), `network_access` (default `True`), `cpu_cores`, `memory_gb`.

Port exposure: ports 22-9000 (excluding 8080, 2222, 8081). HTTP exposures return `.url`; TCP (`protocol="TCP"`) return `.external_endpoint`/`.external_port`.

`execute_command(sandbox_id, cmd, env=..., user=..., timeout=900)` -- max 15 min per call. For longer tasks: `start_background_job()` -> `job.job_id`, poll with `get_background_job()`.

Idle timeout: any exec/upload/download/file-read resets the clock; long execs stay pinned; `1 <= idle_timeout_minutes <= timeout_minutes <= 1440`; not supported for VM-backed sandboxes; SSH sessions don't count as activity yet.

Bulk teardown: `bulk_delete(sandbox_ids=[...])` or `bulk_delete(labels=[...])` (exactly one, not both) -- returns `.succeeded`/`.failed` counts. `bulk_wait_for_creation([...ids])` polls with automatic backoff.

### Typed exceptions (from `prime_sandboxes`)
Lifecycle (subclass `SandboxNotRunningError`): `SandboxOOMError` (increase `memory_gb`), `SandboxTimeoutError`, `SandboxImagePullError`. Operation: `CommandTimeoutError`, `UploadTimeoutError`, `DownloadTimeoutError`. API: `APIError` (base) -> `UnauthorizedError` (401), `PaymentRequiredError` (402), `APITimeoutError`.

### Prime Tunnel (expose local/sandbox services publicly)
```python
from prime_tunnel import Tunnel
async with Tunnel(local_port=8000) as tunnel:
    print(tunnel.url)   # https://t-0-<id>.tunnel.pinfra.io
```
CLI: `prime tunnel start --port 8000 [--auth username]` (auto-generates a Basic Auth password, shown once), `prime tunnel list`, `prime tunnel stop <id>`. Hosted evals can create tunnels from inside a hosted sandbox by launching with `--allow-tunnel-access`.

**Rate limits** (per-user, 60s window): `POST /api/v1/tunnel` 600/60s, `GET /api/v1/tunnel` 300/60s, `GET /api/v1/tunnel/{id}` 300/60s, `DELETE /api/v1/tunnel/{id}` 100/60s, bulk `DELETE /api/v1/tunnel` 100/60s. Over limit -> `429`. Also a per-account concurrent-tunnel cap.

---

## Cross-cutting notes

- **Three hosts**: Inference = `api.pinference.ai`; Compute = `api.primeintellect.ai`; Sandboxes = SDK/CLI abstraction (tunnels resolve to `*.tunnel.pinfra.io`).
- **Images system is shared**: the same Prime Images (`/api/v1/images/*`, CLI `prime images ...`) backs both custom GPU-pod templates (`customTemplateId` on `PodRequestConfig`) and sandbox container images (`prime/<owner>/<image>:<tag>`).
- **Consistent lifecycle pattern** across Pods/Disks/Sandboxes: create -> poll status (`PROVISIONING` -> `ACTIVE`/`RUNNING`) -> use -> delete/terminate -> (pods only) moves to a separate history endpoint.
- Full OpenAPI JSON: `https://api.primeintellect.ai/openapi.json`.
