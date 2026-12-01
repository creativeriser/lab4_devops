# DevOps Lab 4

Practical implementation of five advanced DevOps topics using Docker, Docker Compose,
NGINX, Kubernetes (kind), Argo CD, HashiCorp Vault and Git/GitHub. Everything was built and
tested on a local machine (Docker Desktop on macOS).

## Task Status

| Task | Experiment | Type | Status |
|---|---|---|---|
| 1 | Disaster Recovery | Practical | Completed |
| 2 | GitOps-based Delivery | Practical | Completed |
| 3 | Advanced Deployment Strategies | Report / comparison | Completed (in the lab PDF) |
| 4 | Secret Management | Practical | Completed |
| 5 | Canary Deployment | Practical | Completed |

Task 3 is a written comparison of Blue-Green, Canary, GitOps, Secret Management and
Disaster Recovery. It has no code of its own. The comparison is part of the lab report PDF.
Of these five techniques, Blue-Green was only discussed, not implemented.

## Technologies

- Docker, Docker Compose, NGINX, Python 3.12 (`http.server`)
- Kubernetes (kind), kubectl, Helm
- Argo CD (GitOps controller)
- HashiCorp Vault (KV v2, Kubernetes auth, Vault Agent Injector)
- Git and GitHub

## Project Structure

```
lab4_devops/
├── Task-1-Disaster-Recovery/
│   ├── app/                  Python application and Dockerfile
│   ├── nginx/nginx.conf      Reverse proxy with primary and backup upstream
│   ├── data/                 Persistent data (primary/ and recovery/)
│   └── docker-compose.yml
├── Task-2-GitOps/
│   ├── argocd/application.yaml   Argo CD Application (automated sync)
│   └── kubernetes/               Deployment and Service watched by Argo CD
├── Task-4-Secret-Management/
│   ├── vault/app-readonly.hcl    Read-only Vault policy
│   └── kubernetes/vault-demo.yaml  Demo app with Vault Agent injection
├── Task-5-Canary-Deployment/
│   └── kubernetes/               Stable, canary and Service manifests
└── README.md
```

Screenshots, generated backups, the local Kubernetes CA certificate and the lab PDF are kept
on the local machine only and are excluded by `.gitignore`.
Task 3 has no source files.

## What Was Implemented

### Task 1 - Disaster Recovery
- Docker Compose runs a **primary** and a **recovery** copy of a small Python JSON API,
  behind an **NGINX** reverse proxy published on port 8080.
- NGINX sends traffic to `primary`. `recovery` is declared as a `backup` upstream, so it
  only receives traffic when the primary fails.
- Each instance keeps its data in a bind-mounted folder (`data/primary`, `data/recovery`),
  so data survives container restarts.
- Backup: `tar.gz` archive of the primary data. Restore: extract it into the recovery data folder.
- Verified **failover** (stop `dr-primary` and the responses come from the Recovery instance)
  and **failback** (start it again and responses come from the Primary again).

### Task 2 - GitOps-based Delivery
- A local **kind** cluster (`gitops-lab`) with **Argo CD** installed.
- An Argo CD `Application` tracks `Task-2-GitOps/kubernetes` on the `main` branch of this
  repository, with **automated sync, prune and self-heal** enabled.
- The `Deployment` (NGINX 1.27) and `Service` (ClusterIP) are created from Git.
- Changing `replicas` from 2 to 3 in Git and pushing made Argo CD scale the Deployment.
- After manually scaling the Deployment down with `kubectl scale`, Argo CD restored
  the desired three replicas (self-healing).

### Task 3 - Advanced Deployment Strategies (report)
Comparison of Blue-Green, Canary, GitOps, Secret Management and Disaster Recovery:
advantages, disadvantages, risks and use cases, clearly marked as *implemented in this lab*
or *discussed only*.

### Task 4 - Secret Management
- **Vault** installed in the kind cluster with the official Helm chart, including the
  Vault Agent Injector.
- Secret stored in the **KV v2** engine; a **read-only policy** (`app-readonly`) limits access to that one path.
- A restricted token could read the secret but got `403 permission denied` when writing
  or enabling an auth method.
- **Kubernetes authentication** with a service account (`vault-demo`) bound to a Vault role.
- The demo NGINX Deployment uses **Vault Agent Injector** annotations, and the secret is
  rendered as a file inside the pod (`/vault/secrets/app.txt`).

### Task 5 - Canary Deployment
- Namespace `canary-lab` with **3 stable** replicas (NGINX 1.27) and **1 canary** replica (NGINX 1.28).
  Each version serves its own page, so the two are easy to tell apart.
- One Service selects `app=canary-demo`, so it covers both Deployments (4 endpoints).
- A temporary pod inside the cluster called the Service repeatedly, and the responses
  came from both versions.
- **Rollback:** the canary was scaled to 0 replicas and only stable responses remained. It was then scaled back to 1.

## Important Limitations

- **Vault runs in development mode** (`server.dev.enabled=true`). It uses ephemeral in-memory
  storage, starts unsealed, has a pre-set root token and no TLS. All data is lost when the pod
  restarts. This was a laboratory demonstration and is **not production-ready**. A production
  setup needs persistent storage (for example Raft), TLS, auto-unseal, audit logging,
  high availability and no use of the root token. The stored secret is a demo value.
- **Canary traffic split is approximate.** The Service uses native Kubernetes endpoint
  load balancing. The 3:1 replica ratio influences the expected share of traffic (around 25%
  to the canary), but it does **not** guarantee an exact 75:25 split. Balancing happens per
  connection, so short tests can differ from the ratio. Exact percentages would need an
  Ingress controller, a service mesh or Argo Rollouts.
- `kubectl port-forward` to a Service connects to a single pod, so it is not a valid way to
  measure the traffic split. That is why the traffic test ran from inside the cluster.
- **Disaster recovery** runs on a single Docker host. It shows the failover and restore
  procedure, not protection against loss of the whole site. The recovery copy is restored from a
  point-in-time backup and is not replicated continuously.
- **Argo CD pruning** is enabled in the Application manifest, but deleting a resource from Git
  was not demonstrated separately.
- Everything runs on a local kind cluster, accessed through `kubectl port-forward`.

## Security Notes

No credentials, tokens, private keys or kubeconfig files are stored in this repository.
Vault tokens and Kubernetes service account tokens were used only in the terminal during the
experiments and are not committed. Credential-like files are excluded through `.gitignore`.

## Running the Experiments

Prerequisites: Docker Desktop, kubectl, kind, Helm and the Vault CLI.

```bash
# Task 1 - Disaster Recovery
docker compose -f Task-1-Disaster-Recovery/docker-compose.yml up -d --build
curl http://localhost:8080/health
docker compose -f Task-1-Disaster-Recovery/docker-compose.yml stop primary   # failover
docker compose -f Task-1-Disaster-Recovery/docker-compose.yml start primary  # failback

# Task 2 - GitOps (after installing Argo CD in the argocd namespace)
kind create cluster --name gitops-lab
kubectl apply -f Task-2-GitOps/argocd/application.yaml

# Task 4 - Secret Management (Vault dev mode, demo only)
helm repo add hashicorp https://helm.releases.hashicorp.com
helm install vault hashicorp/vault --namespace vault --set "server.dev.enabled=true"
vault policy write app-readonly Task-4-Secret-Management/vault/app-readonly.hcl
kubectl apply -f Task-4-Secret-Management/kubernetes/vault-demo.yaml

# Task 5 - Canary Deployment
kubectl create namespace canary-lab
kubectl apply -f Task-5-Canary-Deployment/kubernetes/
kubectl scale deployment canary-app --replicas=0 -n canary-lab   # rollback
kubectl scale deployment canary-app --replicas=1 -n canary-lab   # restore
```

The Vault Kubernetes authentication setup (auth method, API server address, CA certificate and
role) is described step by step in the lab report.
