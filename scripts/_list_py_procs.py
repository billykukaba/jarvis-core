import subprocess

out = subprocess.check_output(
    ["wmic", "process", "where", "name='python.exe'", "get", "ProcessId,CommandLine", "/FORMAT:LIST"],
    text=True,
    errors="ignore",
)
for block in out.split("\n\n"):
    line = " ".join(block.split())
    if not line.strip():
        continue
    if any(token in line for token in ("download_olmo", "hf_hub_download", "Olmo-3-7B", "artifacts")):
        print(line[:400])
