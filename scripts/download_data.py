"""Download PreScam (and, optionally, the synthetic phone-call test set)."""
import argparse

from huggingface_hub import hf_hub_download, snapshot_download

a = argparse.ArgumentParser()
a.add_argument("--calls", action="store_true", help="also fetch the false-alarm test set")
a = a.parse_args()
print(hf_hub_download("Sweson/PreScam", "data/prescam_full.json", repo_type="dataset", local_dir="."))
if a.calls:
    print(snapshot_download("BothBosu/multi-agent-scam-conversation", repo_type="dataset",
                            local_dir="data/calls", allow_patterns=["*.csv", "*.md"]))
