#!/usr/bin/env bash
# Re-provision the MATS RunPod pod after a Stop/Start.
# WHY: only /workspace persists across stop/start. The container disk (system
# Python site-packages, /root/.ssh, /etc/ssh) is reset to the base image on every
# start -- so torch + JupyterLab come back automatically (they're in the image),
# but our pip extras and our SSH key do NOT. This script restores them (~1-2 min).
#
# HOW TO RUN after a pod start:
#   Open the pod's Jupyter (Connect -> Port 8888) -> New -> Terminal, then:
#     bash /workspace/setup_env.sh
#   That restores the SSH key so the laptop's Claude Code can SSH back in.
set -e
export PIP_BREAK_SYSTEM_PACKAGES=1 PIP_ROOT_USER_ACTION=ignore
export PIP_CACHE_DIR=/workspace/pip-cache
export HF_HOME=/workspace/hf

# 1) Restore SSH public key (persisted on the volume) so laptop SSH works again.
mkdir -p /root/.ssh && chmod 700 /root/.ssh
cp -f /workspace/.ssh/authorized_keys /root/.ssh/authorized_keys
chmod 600 /root/.ssh/authorized_keys
echo "[ok] ssh key restored"

# 2) Reinstall Python extras (cached on /workspace after first run -> fast).
python -m pip install -q transformers accelerate nnsight huggingface_hub hf_transfer \
    pandas pyarrow matplotlib openai python-dotenv sentencepiece bitsandbytes ipykernel
echo "[ok] python extras installed"

# 3) Make HF_HOME the default for interactive shells (model cache on volume).
grep -q 'HF_HOME=/workspace/hf' /root/.bashrc 2>/dev/null || \
    echo 'export HF_HOME=/workspace/hf' >> /root/.bashrc

echo "[done] pod ready | model cache: $(du -sh /workspace/hf 2>/dev/null | cut -f1) | GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader)"
