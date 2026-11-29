#!/usr/bin/env python3
"""Regua do Industrial: monitor do Rio Paraibuna para o Bairro Industrial (Juiz de Fora).

Busca no Cemaden, a cada 5 minutos, o nivel do Paraibuna na estacao de Juiz de Fora
e a chuva nos pluviometros proximos, e mostra tudo numa pagina local animada.

Uso:
    python monitor_industrial.py            -> abre em http://localhost:8765
    python monitor_industrial.py --rede     -> tambem acessivel pelo celular no mesmo Wi-Fi
    python monitor_industrial.py --porta 9000
    python monitor_industrial.py --gerar _site  -> busca uma vez e gera o site estatico (GitHub Actions)

So usa a biblioteca padrao do Python. Feche com Ctrl+C.
"""
import argparse
import json
import os
import shutil
import socket
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = "https://resources.cemaden.gov.br/graficos/cemaden/hidro/resources/json"
PLUVIOS_URL = "https://resources.cemaden.gov.br/graficos/interativo/getJson2.php?uf=MG"
EST_RIO = 6625  # Cemaden: Rio Paraibuna, Juiz de Fora (313670215H)
PLUVIOS = [  # (id Cemaden, nome, grupo)
    (3605, "Chapéu d'Uvas", "rio acima"),
    (3578, "Distrito Industrial", "rio acima"),
    (6625, "Estação do rio", "cidade"),
    (3577, "Centro", "cidade"),
]
# Previsao de chuva (Open-Meteo, gratuita e sem chave): cidade e rio acima (regiao de Chapeu d'Uvas)
PREV_URL = ("https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
            "&hourly=precipitation,precipitation_probability&forecast_days=2&timeformat=unixtime")
PREV_PONTOS = [("cidade", -21.76, -43.35), ("acima", -21.60, -43.50)]
INTERVALO = 300  # segundos entre buscas
AQUI = os.path.dirname(os.path.abspath(__file__))
CABECALHO = {"User-Agent": "monitor-paraibuna/1.0"}

estado = {
    "ok": False,
    "erro": None,
    "buscado_em": None,
    "proxima_busca": None,
    "intervalo_s": INTERVALO,
    "nivel": [],
    "cotas": None,
    "estacao": None,
    "chuva_rio": [],
    "pluvios": [],
    "previsao_chuva": None,
}
trava = threading.Lock()


def baixar_json(url):
    req = urllib.request.Request(url, headers=CABECALHO)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode("utf-8"))


def ms_utc(texto, formato):
    return int(datetime.strptime(texto, formato).replace(tzinfo=timezone.utc).timestamp() * 1000)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def buscar_nivel():
    dados = baixar_json(f"{BASE}/MedidaResource.php?est={EST_RIO}&sen=20&pag=24")
    pontos = []
    for x in dados:
        offset, valor = num(x.get("offset")), num(x.get("valor"))
        # o sensor mede a distancia ate a agua; nivel = offset - distancia
        if offset is None or valor is None or valor <= 0:
            continue
        pontos.append({"t": ms_utc(x["datahora"], "%Y-%m-%d %H:%M:%S"), "v": round(offset - valor, 2)})
    pontos.sort(key=lambda p: p["t"])
    c = dados[0] if dados else {}
    cotas = {
        "atencao": num(c.get("cota_atencao")),
        "alerta": num(c.get("cota_alerta")),
        "transbordamento": num(c.get("cota_transbordamento")),
    }
    est = {"codigo": c.get("codigo"), "nome": c.get("estacao"), "cidade": c.get("cidade")}
    return pontos, cotas, est


def buscar_chuva_rio():
    dados = baixar_json(f"{BASE}/AcumuladoResource.php?est={EST_RIO}&pag=24")
    out = []
    for x in dados:
        mm = num(x.get("valor"))
        if mm is None:
            continue
        out.append({"t": ms_utc(x["datahora"], "%Y-%m-%d %H:%M:%S"), "mm": round(mm, 1)})
    out.sort(key=lambda p: p["t"])
    return out


def buscar_pluvios():
    dados = baixar_json(PLUVIOS_URL)
    por_id = {x.get("idestacao"): x for x in dados}
    out = []
    for ident, nome, grupo in PLUVIOS:
        x = por_id.get(ident)
        if not x:
            out.append({"id": ident, "nome": nome, "grupo": grupo, "t": None})
            continue
        try:
            t = ms_utc(x["datahoraUltimovalor"], "%d/%m/%y %H:%M")
        except (KeyError, ValueError):
            t = None
        out.append({
            "id": ident, "nome": nome, "grupo": grupo, "t": t,
            "acc1h": num(x.get("acc1hr")), "acc3h": num(x.get("acc3hr")),
            "acc6h": num(x.get("acc6hr")), "acc24h": num(x.get("acc24hr")),
        })
    return out


def buscar_previsao_chuva():
    """Chuva prevista hora a hora (mm na hora que termina em t) para as proximas ~36 h."""
    agora = time.time() * 1000
    out = {}
    for nome, lat, lon in PREV_PONTOS:
        h = baixar_json(PREV_URL.format(lat=lat, lon=lon)).get("hourly", {})
        serie = []
        for t, mm, prob in zip(h.get("time", []), h.get("precipitation", []), h.get("precipitation_probability", [])):
            t_ms = int(t) * 1000
            if agora - 3 * 3600 * 1000 <= t_ms <= agora + 36 * 3600 * 1000:
                serie.append({"t": t_ms, "mm": round(num(mm) or 0.0, 1), "prob": num(prob)})
        out[nome] = serie
    return out


def atualizar():
    novo, erros = {}, []
    try:
        novo["nivel"], novo["cotas"], novo["estacao"] = buscar_nivel()
    except Exception as e:  # noqa: BLE001
        erros.append(f"nivel do rio ({e})")
    try:
        novo["chuva_rio"] = buscar_chuva_rio()
    except Exception as e:  # noqa: BLE001
        erros.append(f"chuva da estacao ({e})")
    try:
        novo["pluvios"] = buscar_pluvios()
    except Exception as e:  # noqa: BLE001
        erros.append(f"pluviometros ({e})")
    try:
        novo["previsao_chuva"] = buscar_previsao_chuva()
    except Exception as e:  # noqa: BLE001
        erros.append(f"previsao de chuva ({e})")
    agora = int(time.time() * 1000)
    with trava:
        estado.update(novo)
        estado["ok"] = bool(estado["nivel"])
        estado["erro"] = "; ".join(erros) or None
        estado["buscado_em"] = agora
        estado["proxima_busca"] = agora + INTERVALO * 1000
        ultimo = estado["nivel"][-1] if estado["nivel"] else None
    hora = time.strftime("%H:%M")
    if ultimo:
        print(f"[{hora}] nivel {ultimo['v']:.2f} m" + (f"  (falhas: {'; '.join(erros)})" if erros else ""), flush=True)
    else:
        print(f"[{hora}] sem dados de nivel ainda: {'; '.join(erros)}", flush=True)


def ciclo():
    while True:
        atualizar()
        time.sleep(INTERVALO)


class Pagina(BaseHTTPRequestHandler):
    def do_GET(self):
        caminho = self.path.split("?")[0]
        if caminho in ("/", "/index.html"):
            with open(os.path.join(AQUI, "industrial.html"), "rb") as f:
                self.responder(200, "text/html; charset=utf-8", f.read())
        elif caminho == "/dados.json":
            with trava:
                corpo = json.dumps(estado, ensure_ascii=False).encode("utf-8")
            self.responder(200, "application/json; charset=utf-8", corpo)
        else:
            self.responder(404, "text/plain; charset=utf-8", "não encontrado".encode("utf-8"))

    def responder(self, codigo, tipo, corpo):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, *args):
        pass


def gerar_site(pasta, intervalo):
    """Modo GitHub Actions: busca uma vez e grava um site estatico em `pasta`."""
    atualizar()
    with trava:
        estado["modo"] = "site"
        estado["intervalo_s"] = intervalo
        estado["proxima_busca"] = (estado["buscado_em"] or 0) + intervalo * 1000
        ok = estado["ok"]
        dados = json.dumps(estado, ensure_ascii=False)
    if not ok:
        print("Sem dados de nivel do Cemaden; o site anterior continua no ar.", flush=True)
        sys.exit(1)
    os.makedirs(pasta, exist_ok=True)
    with open(os.path.join(pasta, "dados.json"), "w", encoding="utf-8") as f:
        f.write(dados)
    shutil.copyfile(os.path.join(AQUI, "industrial.html"), os.path.join(pasta, "index.html"))
    print(f"Site gerado em {pasta}", flush=True)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser(description="Regua do Industrial (Rio Paraibuna, Juiz de Fora)")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--rede", action="store_true", help="aceita conexoes de outros aparelhos no mesmo Wi-Fi")
    ap.add_argument("--gerar", metavar="PASTA", help="busca uma vez, grava PASTA/index.html e PASTA/dados.json e sai")
    ap.add_argument("--intervalo-site", type=int, default=600, help="intervalo (s) informado na pagina no modo --gerar")
    args = ap.parse_args()

    if args.gerar:
        gerar_site(args.gerar, args.intervalo_site)
        return

    threading.Thread(target=ciclo, daemon=True).start()
    host = "0.0.0.0" if args.rede else "127.0.0.1"
    servidor = ThreadingHTTPServer((host, args.porta), Pagina)
    print(f"Regua do Industrial rodando em http://localhost:{args.porta}", flush=True)
    if args.rede:
        try:
            ip = socket.gethostbyname(socket.gethostname())
            print(f"No celular (mesmo Wi-Fi): http://{ip}:{args.porta}", flush=True)
        except OSError:
            pass
    print("Busca dados do Cemaden a cada 5 minutos. Ctrl+C para fechar.", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("Fechado.")


if __name__ == "__main__":
    main()
