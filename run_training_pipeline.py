import subprocess
import json
import re
from datetime import datetime

base = "/config/suenzhausen_ki"
venv = f"{base}/venv/bin/python"

try:
    # 1. Daten exportieren
    subprocess.run([venv, f"{base}/export_data.py"], check=True, capture_output=True)
    # 2. Modell trainieren
    # FIX K5: Modell nach /config/unwetter_ki_daten (wird von der Komponente gelesen)
    subprocess.run([venv, f"{base}/train.py", f"{base}/daten.csv", "/config/unwetter_ki_daten/model.json"], check=True, capture_output=True)
    # 3. AUC berechnen
    res = subprocess.run([venv, f"{base}/evaluate.py", f"{base}/daten.csv"], check=True, capture_output=True, text=True)
    
    output = res.stdout
    # AUC und kritische Tage aus dem Output filtern
    auc_match = re.search(r'AUC (0\.\d+)', output)
    auc = auc_match.group(1) if auc_match else "0.00"
    
    crit_match = re.search(r'(\d+) kritisch', output)
    crit = crit_match.group(1) if crit_match else "0"

    log_data = {
        "info": f"KI trainiert am {datetime.now().strftime('%d.%m.%Y um %H:%M')} Uhr. {crit} kritische Tage.",
        "auc": float(auc),
        "raw_output": output, # Die komplette Tabelle für Home Assistant
        "timestamp": datetime.now().isoformat()
    }
    with open("/config/.storage/unwetter_ki_lern_log.json", "w") as f:
        json.dump(log_data, f, indent=2)
        
except Exception as e:
    log_data = {"info": f"Fehler: {e}", "auc": 0.0, "raw_output": str(e)}
    with open("/config/.storage/unwetter_ki_lern_log.json", "w") as f:
        json.dump(log_data, f, indent=2)
