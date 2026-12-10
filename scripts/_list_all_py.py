import subprocess

out = subprocess.check_output(
    ["wmic", "process", "where", "name='python.exe'", "get", "ProcessId,CommandLine", "/FORMAT:LIST"],
    text=True,
    errors="ignore",
)
cur = {}
rows = []
for raw in out.splitlines() + [""]:
    line = raw.strip()
    if not line:
        if cur.get("ProcessId"):
            rows.append(cur)
        cur = {}
        continue
    if "=" in line:
        k, v = line.split("=", 1)
        cur[k.strip()] = v.strip()
for row in rows:
    print(row.get("ProcessId"), (row.get("CommandLine") or "")[:180])
