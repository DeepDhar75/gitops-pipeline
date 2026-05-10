#!/usr/bin/env python3
"""
Drift Detection Script — GitOps Pipeline
Compares desired state (Git) vs actual state (simulated)
and reports any configuration drift.
"""

import json
import sys
import os
from datetime import datetime

# ── Desired State (from Git / k8s manifests) ──────────────────
DESIRED_STATE = {
    "deployment": {
        "name": "gitops-app",
        "namespace": "default",
        "replicas": 2,
        "image": "python:3.11-slim",
        "resources": {
            "requests": {"cpu": "100m", "memory": "128Mi"},
            "limits":   {"cpu": "250m", "memory": "256Mi"},
        },
        "security": {
            "runAsNonRoot": True,
            "runAsUser": 1000,
            "allowPrivilegeEscalation": False,
            "readOnlyRootFilesystem": True,
        }
    },
    "service": {
        "name": "gitops-app-service",
        "namespace": "default",
        "type": "ClusterIP",
        "port": 80,
        "targetPort": 8080,
    },
    "hpa": {
        "name": "gitops-app-hpa",
        "minReplicas": 2,
        "maxReplicas": 10,
        "cpuThreshold": 70,
    }
}

# ── Simulated Actual State (what's running in cluster) ─────────
# In a real setup this would come from:
# kubectl get deployment gitops-app -o json
# Here we simulate two scenarios: clean and drifted

def get_actual_state(scenario="clean"):
    """
    Simulates fetching actual cluster state.
    In production: replace with kubectl/k8s API calls.
    """
    if scenario == "clean":
        return {
            "deployment": {
                "name": "gitops-app",
                "namespace": "default",
                "replicas": 2,
                "image": "python:3.11-slim",
                "resources": {
                    "requests": {"cpu": "100m", "memory": "128Mi"},
                    "limits":   {"cpu": "250m", "memory": "256Mi"},
                },
                "security": {
                    "runAsNonRoot": True,
                    "runAsUser": 1000,
                    "allowPrivilegeEscalation": False,
                    "readOnlyRootFilesystem": True,
                }
            },
            "service": {
                "name": "gitops-app-service",
                "namespace": "default",
                "type": "ClusterIP",
                "port": 80,
                "targetPort": 8080,
            },
            "hpa": {
                "name": "gitops-app-hpa",
                "minReplicas": 2,
                "maxReplicas": 10,
                "cpuThreshold": 70,
            }
        }
    elif scenario == "drifted":
        # Simulates someone manually changed replicas and image
        return {
            "deployment": {
                "name": "gitops-app",
                "namespace": "default",
                "replicas": 5,                    # DRIFT: was 2
                "image": "python:3.9-slim",       # DRIFT: was 3.11-slim
                "resources": {
                    "requests": {"cpu": "100m", "memory": "128Mi"},
                    "limits":   {"cpu": "250m", "memory": "256Mi"},
                },
                "security": {
                    "runAsNonRoot": True,
                    "runAsUser": 0,               # DRIFT: was 1000 (now root!)
                    "allowPrivilegeEscalation": True,  # DRIFT: security weakened
                    "readOnlyRootFilesystem": True,
                }
            },
            "service": {
                "name": "gitops-app-service",
                "namespace": "default",
                "type": "LoadBalancer",           # DRIFT: was ClusterIP
                "port": 80,
                "targetPort": 8080,
            },
            "hpa": {
                "name": "gitops-app-hpa",
                "minReplicas": 1,                 # DRIFT: was 2
                "maxReplicas": 10,
                "cpuThreshold": 70,
            }
        }


def detect_drift(desired, actual, path=""):
    """Recursively compares desired vs actual state, returns list of drifts."""
    drifts = []

    if isinstance(desired, dict):
        for key in desired:
            current_path = f"{path}.{key}" if path else key
            if key not in actual:
                drifts.append({
                    "path": current_path,
                    "type": "MISSING",
                    "desired": desired[key],
                    "actual": "NOT FOUND",
                    "severity": "HIGH"
                })
            else:
                drifts.extend(detect_drift(desired[key], actual[key], current_path))
    else:
        if desired != actual:
            # Determine severity
            severity = "HIGH"
            if "security" in path.lower() or "user" in path.lower():
                severity = "CRITICAL"
            elif "replicas" in path.lower():
                severity = "MEDIUM"

            drifts.append({
                "path": path,
                "type": "VALUE_CHANGED",
                "desired": desired,
                "actual": actual,
                "severity": severity
            })

    return drifts


def run_drift_check(scenario="clean"):
    print("=" * 60)
    print("  GitOps Drift Detection Report")
    print(f"  Timestamp: {datetime.utcnow().strftime('%Y-%m-%d %Human:%M:%S')} UTC")
    print(f"  Scenario:  {scenario.upper()}")
    print("=" * 60)
    print()

    actual = get_actual_state(scenario)
    drifts = detect_drift(DESIRED_STATE, actual)

    if not drifts:
        print("✅ NO DRIFT DETECTED")
        print("   Cluster state matches Git (desired) state exactly.")
        print("   ArgoCD: All resources in sync.")
        return 0
    else:
        print(f"🚨 DRIFT DETECTED — {len(drifts)} issue(s) found\n")

        critical = [d for d in drifts if d["severity"] == "CRITICAL"]
        high     = [d for d in drifts if d["severity"] == "HIGH"]
        medium   = [d for d in drifts if d["severity"] == "MEDIUM"]

        for severity, items in [("CRITICAL", critical), ("HIGH", high), ("MEDIUM", medium)]:
            if items:
                print(f"  [{severity}]")
                for d in items:
                    print(f"    Path:    {d['path']}")
                    print(f"    Type:    {d['type']}")
                    print(f"    Desired: {d['desired']}")
                    print(f"    Actual:  {d['actual']}")
                    print()

        print("-" * 60)
        print(f"  Summary: {len(critical)} CRITICAL | {len(high)} HIGH | {len(medium)} MEDIUM")
        print()
        print("  Recommended Action:")
        print("  → ArgoCD selfHeal=true will auto-correct this drift")
        print("  → Or run: argocd app sync gitops-app --force")
        print("=" * 60)

        # Exit with error code if CRITICAL drift found
        if critical:
            return 2
        return 1


if __name__ == "__main__":
    scenario = os.getenv("DRIFT_SCENARIO", "clean")
    exit_code = run_drift_check(scenario)
    sys.exit(exit_code)