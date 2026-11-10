import json
import os
import re
import urllib.request

job_name = os.environ.get("JOB_NAME", "")
build_num = os.environ.get("BUILD_NUMBER", "")
status = os.environ.get("BUILD_STATUS", "FAILURE")
dev_branch = os.environ.get("DEV_BRANCH", "main")
base_url = os.environ.get("BUILD_URL", "")
console_url = f"{base_url}console"
webhook_url = os.environ.get("DISCORD_WEBHOOK")

if status == "SUCCESS":
    title = "✅ Build & Deploy Geslaagd"
    color = 3066993
    description = (
        f"**Job:** {job_name} (#{build_num})\n"
        f"**Branch:** {dev_branch}\n"
        f"**Status:** SUCCESS\n\n"
        f"🔍 **[Klik hier om naar de console output te gaan]({console_url})**"
    )
elif status == "UNSTABLE":
    title = "⚠️ Build & Deploy Geslaagd (met waarschuwingen)"
    color = 16776960
    description = (
        f"**Job:** {job_name} (#{build_num})\n"
        f"**Branch:** {dev_branch}\n"
        f"**Status:** UNSTABLE\n\n"
        f"De applicatie is gedeployed, maar `dotnet format` vond stijlfouten in de code.\n\n"
        f"🔍 **[Klik hier om naar de console output te gaan]({console_url})**"
    )
else:
    title = "❌ Build of Deploy Gefaald"
    color = 15158332
    log_path = f"/var/lib/jenkins/jobs/{job_name}/builds/{build_num}/log"
    log_snippet = "Geen log gevonden."
    if os.path.exists(log_path):
        with open(log_path, "r", errors="replace") as f:
            raw_content = f.read()
            clean_content = re.sub(r"\x1b\[8mha:.*?\x1b\[0m", "", raw_content)
            clean_content = re.sub(r"\x1b\[[0-9;]*[a-zA-Z]", "", clean_content)
            
            lines = []
            for line in clean_content.splitlines():
                s = line.strip()
                if not s:
                    continue
                if (
                    s.startswith("[Pipeline]")
                    or "skipped due to earlier failure" in s
                    or "Masking supported pattern matches" in s
                    or "discord_notify.py" in s
                ):
                    continue
                lines.append(s)
            log_snippet = "\n".join(lines[-12:])[-800:]

    description = (
        f"**Job:** {job_name} (#{build_num})\n"
        f"**Branch:** {dev_branch}\n"
        f"**Status:** FAILURE\n\n"
        f"🔍 **[Klik hier om direct naar de console output te gaan]({console_url})**\n\n"
        f"**Laatste logregels:**\n```text\n{log_snippet}\n```"
    )

payload = {
    "embeds": [{
        "title": title,
        "url": console_url,
        "description": description,
        "color": color
    }]
}

if webhook_url:
    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "Jenkins-CI"}
    )
    urllib.request.urlopen(req)
