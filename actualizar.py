"""Publica en Discord y avisa a @everyone cuando sale una versión nueva."""
import json
import os
import pathlib
import urllib.error
import urllib.request

# Para añadir una app: "Canal": ("autor/repositorio", "variable del webhook")
APPS = {
    "Apollo Save": ("bucanero/apollo-ps4", "WEBHOOK_APOLLO"),
    "OrbisWeb": ("iHaiDeeZ/OrbisWeb", "WEBHOOK_ORBISWEB"),
    "Bluetooth Audio": ("XB-01/ps4-bt-audio", "WEBHOOK_BLUETOOTH"),
    "WinePS4": ("iHaiDeeZ/WinePS4", "WEBHOOK_WINEPS4"),
    "Dolphin": ("iHaiDeeZ/DolphinPS4", "WEBHOOK_DOLPHIN"),
    "Crema": ("iHaiDeeZ/Crema", "WEBHOOK_CREMA"),
    "SMW": ("iHaiDeeZ/SMW", "WEBHOOK_SMW"),
}

ESTADO = pathlib.Path("estado.json")


def pedir(url, datos=None, metodo="GET", cabeceras=None):
    cuerpo = json.dumps(datos).encode() if datos else None
    todas = {"User-Agent": "actualizador-ps4", "Content-Type": "application/json"}
    todas.update(cabeceras or {})
    req = urllib.request.Request(url, data=cuerpo, headers=todas, method=metodo)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def ultima_version(repo):
    cabeceras = {}
    if os.getenv("GITHUB_TOKEN"):
        cabeceras["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    lista = pedir(f"https://api.github.com/repos/{repo}/releases?per_page=20", cabeceras=cabeceras)
    # Ignora borradores y paquetes auxiliares como "sdk-1"
    for r in lista:
        if not r["draft"] and r["tag_name"].lower().startswith("v"):
            return r
    return None


def main():
    estado = json.loads(ESTADO.read_text()) if ESTADO.exists() else {}
    fallos = []
    for nombre, (repo, variable) in APPS.items():
        webhook = os.getenv(variable)
        if not webhook:
            continue
        try:
            r = ultima_version(repo)
            if r is None:
                continue
            previo = estado.get(nombre, {})
            if previo.get("version") == r["tag_name"]:
                continue
            texto = f"**{nombre}** {r['tag_name']}"
            if r["prerelease"]:
                texto += " (versión preliminar)"
            texto += f"\n{r['html_url']}"
            # La primera publicación de cada app no menciona a nadie
            menciones = []
            if previo:
                texto = f"@everyone {texto}"
                menciones = ["everyone"]
            pedir(f"{webhook}?wait=true",
                  {"content": texto, "allowed_mentions": {"parse": menciones}}, "POST")
            estado[nombre] = {"version": r["tag_name"]}
            ESTADO.write_text(json.dumps(estado, indent=2))
        except (urllib.error.URLError, KeyError) as e:
            fallos.append(f"{nombre}: {e}")
    if fallos:
        raise SystemExit("\n".join(fallos))


if __name__ == "__main__":
    main()
