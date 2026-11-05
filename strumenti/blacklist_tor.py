import csv, json, subprocess, time, sys
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36 visibilita-pa/1.2 (+https://github.com/mxmap-it)"
rows = [r for r in csv.DictReader(open("diagnosi/confronto.csv", encoding="utf-8"))
        if r["meccanismo_1_2"] == "TCP accettato, nessuna risposta HTTP"]
def curl(url, proxy=None):
    cmd = ["curl", "-s", "-o", "/dev/null", "-w", "%{http_code} %{time_total} %{remote_ip}", "-L", "--max-redirs", "5",
           "--max-time", "45", "-A", UA, url]
    if proxy: cmd[1:1] = ["--socks5-hostname", proxy]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return {"rc": r.returncode, "out": r.stdout.strip()}
exit_ip = subprocess.run(["curl", "-s", "--max-time", "30", "--socks5-hostname", "127.0.0.1:9050",
                          "https://check.torproject.org/api/ip"], capture_output=True, text=True).stdout
print(json.dumps({"tor_exit": exit_ip}), flush=True)
for r in rows:
    url = r["at_url"]
    d = curl(url); time.sleep(6)
    t = curl(url, "127.0.0.1:9050"); time.sleep(6)
    print(json.dumps({"cf": r["cf"], "host": r["host"], "url": url, "server": d, "tor": t}), flush=True)
