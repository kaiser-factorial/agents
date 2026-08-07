# Compute: GPUs and infrastructure

The raw compute layer underlying everything else on the platform -- Hosted Training GPUs, Sandbox containers, and Inference serving nodes all ultimately run on Prime Intellect Compute or its multi-provider marketplace (providers include runpod, hyperstack, crusoecloud, and others, chosen dynamically from the Availability API). For the REST API and CLI details behind everything in this file, see `api-reference.md` and `cli-reference.md`.

## On-Demand Cloud

Deploy single GPU instances ("Pods") in under a minute across the marketplace.

**Deploying a custom Docker image**: to enable SSH, either (a) build your own image on top of a base (e.g. `pytorch/pytorch:2.9.0-cuda12.8-cudnn9-runtime`) with `openssh-server` installed and push to Docker Hub, (b) add the same install steps to an existing Dockerfile, or (c) install at runtime via the container start script (slow, not recommended). The template needs a **Container Start Script** that injects `$PUBLIC_KEY` into `/root/.ssh/authorized_keys` and sets `$SSH_PORT` before launching `sshd -D`. Relevant env vars: `SSH_PORT`, `PUBLIC_KEY`. Cross-platform builds need `--platform linux/amd64`. Local testing: `docker run --privileged --ipc=host --shm-size=8G -p 22:22 ...`.

## Multi-Node Clusters

Up to 64+ multi-node H100 clusters on-demand. Deploy via dashboard (`app.primeintellect.ai/dashboard/clusters`) -> pick a 16-64+ H100 config -> "Deploy Cluster" -> email notification when ready -> one public IP per 8xH100 node for SSH.

### Slurm orchestration
Deploying with shared storage + the Slurm orchestrator gives a fully configured HPC scheduler. The controller node is the sole place to run Slurm commands: `ssh ubuntu@<controller-ip>`. Key commands: `sinfo`, `sinfo -Nel`, `srun --gpus=1 --pty bash`, `sbatch job.sh`, `squeue`, `scancel`, `scontrol show job`.

**Important gotcha**: batch scripts must use `#SBATCH --gres=gpu:8` (not `--gpus-per-node=8`), or they fail with `InvalidAccount` -- Prime clusters intentionally run without Slurm's accounting plugin (single-tenant, dedicated resources, no quota management). Job output is written to the CWD of the `sbatch` invocation -- always submit from shared storage. Job arrays are supported for parameter sweeps (`--array=1-10`).

## Storage

**Create persistent storage**: Storage tab -> "Create Disk" -> choose provider + datacenter -> set size -> disk becomes `Active` once provisioned; only `Active` disks can be attached.

**Cluster storage** -- two shared-storage options for multi-node clusters: **Persistent** (survives cluster termination, reusable, requires a pre-created `Active` disk matching provider/location) vs **Ephemeral** (auto-created for the cluster's lifetime only, deleted on termination -- no backups, meaning data loss on termination).

**Using persistent storage with instances**: filter instance/cluster deployment by "Filter by your existing disks"; only providers with an "Add Shared Filesystem" button are disk-compatible; the same disk can be attached to multiple instances simultaneously (subject to `isMultinode` support).

## Reserved Clusters

Dedicated GPU clusters with production monitoring. Ship with **ClusterMAX(TM)**-standard monitoring (SemiAnalysis benchmark) out of the box: preconfigured Grafana dashboards (credentials delivered at handover), proactive alerting (Slack/Teams/webhooks), GPU health/XID error detection.

Metric sources: GPU (DCGM Exporter -- utilization, memory, temp, power, PCIe/NVLink throughput), Node (Node Exporter -- CPU/mem/disk/net), InfiniBand (Node Exporter -- throughput/port errors/discards), Slurm (custom `PrimeIntellect-ai/slurm-exporter` -- node states, utilization, jobs).

Troubleshooting workflow: check XID alerts first (map to NVIDIA's XID Error Catalog) -> check InfiniBand port errors/throughput -> check GPU temp (>80C = cooling issue) / utilization drops / Slurm node "down" states. Custom Grafana alert rules are supported.

## Pricing & FAQ highlights

- **On-Demand vs Spot**: Spot instances get up to a 90% discount but are interruptible.
- Billing is per-minute, deducted from credits (enable auto-top-up to avoid interruption).
- Pause/resume is supported on some providers (e.g. RunPod), with data persisted only in a special directory (e.g. `/workspace`). **Terminating (as opposed to pausing) always destroys all data irrecoverably.**
- Custom Docker images are supported via Templates.
- Multi-Node cluster specs: Premium config (3.2Tbps InfiniBand, 104 CPU cores/node, 16TB storage/node, ~$52.80/hr) vs Value config (100Gbps Ethernet, 104 cores, 12TB storage, ~$40.80/hr, the cheapest cluster option); all US-hosted, ~30 min spin-up. A "Custom GPU Quote" feature exists for longer-term reservations.

## Cross-link

Compute is the substrate: Hosted Training's Trainer/Inference GPUs, Sandboxes' containers, and self-hosted `prime-rl` SLURM multi-node runs (see `libraries.md`'s `[slurm]`/`[deployment]` config) all provision against this same Compute/Availability/Pods API and the same Multi-Node/Storage/Reserved-Cluster infrastructure. Full endpoint/payload reference: `api-reference.md`. Full CLI flags: `cli-reference.md`.
