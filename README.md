A production-inspired GitOps pipeline demonstrating Git as the single source of truth for Kubernetes deployments, with automated drift detection and ArgoCD-based self-healing.

 Core Concept — What is GitOps?
Traditional DevOps: Push code → pipeline → deploy directly to cluster
GitOps: Push code → Git state changes → ArgoCD detects → auto-syncs cluster
Developer pushes to Git
        │
        ▼
GitHub Actions validates manifests + IaC
        │
        ▼
ArgoCD watches Git repo continuously
        │
        ├── Cluster == Git?  → ✅ In Sync
        │
        └── Cluster != Git? →  Drift Detected
                    │
                    ▼
             Auto-heal (selfHeal: true)
             Cluster reverted to Git state

 Tech Stack
LayerToolPurposeSource of TruthGitHubAll desired state lives hereGitOps ControllerArgoCDWatches Git, syncs KubernetesOrchestrationKubernetesContainer orchestrationAutoscalingHPAAuto-scales pods on CPU/memoryIaCTerraform + AzureInfrastructure provisioningCI ValidationGitHub ActionsValidates manifests on every pushDrift DetectionPython + GitHub ActionsDetects config driftSecurity ScanningCheckovIaC + K8s manifest scanning

 Project Structure
gitops-pipeline/
├── .github/
│   └── workflows/
│       ├── gitops-ci.yml         # Validates K8s + Terraform on push
│       └── drift-detection.yml   # Drift detection (scheduled + on-demand)
├── k8s/
│   ├── deployment.yml            # Hardened Kubernetes deployment
│   ├── service.yml               # ClusterIP service
│   └── hpa.yml                   # Horizontal Pod Autoscaler (2-10 pods)
├── argocd/
│   └── application.yml           # ArgoCD app — automated sync + selfHeal
├── infra/
│   ├── main.tf                   # Azure AKS + ACR + Resource Group
│   └── variables.tf              # Configurable variables
├── scripts/
│   └── drift_check.py            # Drift detection engine
└── README.md

 Security Hardening Applied
Kubernetes Manifests

Non-root user (runAsUser: 1000, runAsNonRoot: true)
Read-only root filesystem
Privilege escalation blocked (allowPrivilegeEscalation: false)
All Linux capabilities dropped (drop: [ALL])
Resource limits defined (prevents noisy-neighbour attacks)
Liveness + readiness probes configured

GitOps Security

Direct kubectl changes auto-reverted by ArgoCD
All changes must go through Git (PR + review)
Full audit trail via Git history


 Drift Detection — How It Works
The scripts/drift_check.py compares desired state (Git manifests) against actual state (cluster) and reports drift by severity:
SeverityExampleCRITICALSecurity context changed (runAsUser: root)HIGHResource type changed (ClusterIP → LoadBalancer)MEDIUMReplica count changed manually
Run Locally
bash# No drift
DRIFT_SCENARIO=clean python scripts/drift_check.py

# Simulate drift
DRIFT_SCENARIO=drifted python scripts/drift_check.py
Sample Drifted Output
 DRIFT DETECTED — 5 issue(s) found

  [CRITICAL]
    Path:    deployment.security.runAsUser
    Desired: 1000
    Actual:  0   ← someone set it to root!

  [HIGH]
    Path:    service.type
    Desired: ClusterIP
    Actual:  LoadBalancer  ← accidentally exposed!

  Summary: 1 CRITICAL | 2 HIGH | 2 MEDIUM

  → ArgoCD selfHeal=true will auto-correct this drift

 Pipeline Stages
gitops-ci.yml (runs on every push)
JobWhat It Doesvalidate-k8skubectl apply --dry-run on all manifestsvalidate-terraformterraform validate on infra/security-scanCheckov on Terraform + Kubernetes manifestsgitops-readinessVerifies ArgoCD config and GitOps principles
drift-detection.yml (scheduled daily + on-demand)
JobWhat It Doesdrift-cleanRuns drift check — shows no drift (green)drift-driftedSimulates drift — shows detection outputterraform-driftShows how terraform plan detects IaC drift

 Key Concepts Demonstrated

GitOps — Git as single source of truth for cluster state
Drift Detection — automated comparison of desired vs actual state
Self-Healing — ArgoCD auto-corrects manual cluster changes
IaC — Terraform-defined Azure infrastructure (AKS + ACR)
K8s Security — hardened manifests with non-root, read-only FS
Autoscaling — HPA scales pods between 2 and 10 based on CPU/memory


 Author
Deep Dhar
DevOps / CloudOps Engineer | RHCSA | RHCSC | AWS CCP
GitHub • LinkedIn