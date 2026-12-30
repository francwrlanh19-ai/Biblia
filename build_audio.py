"""Gera aos poucos os áudios da Bíblia com edge-tts (mesma ideia do app de inglês).

Mantém em audio/ só os capítulos da janela de dias perto de hoje
(DIAS_ANTES antes e DIAS_DEPOIS depois, no horário de Brasília) e apaga os outros,
para o site do GitHub Pages ficar leve.

Entrada:
  plano.json         -> [[primeiro, último], ...] capítulos de cada um dos 365 dias
  texto/almeida.json -> lista com os 1.189 capítulos, cada um uma lista de versículos
Saída:
  audio/c0000.mp3 ... (um arquivo por capítulo, número = posição do capítulo na Bíblia)
  audio/index.json    (lista dos capítulos que têm áudio agora)
"""
import asyncio
import hashlib
import datetime
import json
import os
import re
import subprocess
import tempfile
import sys
import unicodedata
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

# Voz masculina e firme: Antonio, um pouco mais grave e mais devagar.
VOZ = os.environ.get("VOZ", "pt-BR-AntonioNeural")
RATE = os.environ.get("RATE", "-15%")
PITCH = os.environ.get("PITCH", "-6Hz")
PAUSA_VERSICULO = float(os.environ.get("PAUSA_VERSICULO", "0.8"))  # segundos de silêncio entre versículos
PAUSA_TITULO = float(os.environ.get("PAUSA_TITULO", "1.3"))        # depois do "Gênesis, capítulo 1"
AJUSTE = f"{VOZ}|{RATE}|{PITCH}|{PAUSA_VERSICULO}|{PAUSA_TITULO}|pausas2"
DIAS_ANTES = int(os.environ.get("DIAS_ANTES", "2"))
DIAS_DEPOIS = int(os.environ.get("DIAS_DEPOIS", "14"))

LIVROS = [("Gênesis",50),("Êxodo",40),("Levítico",27),("Números",36),("Deuteronômio",34),("Josué",24),("Juízes",21),("Rute",4),("1 Samuel",31),("2 Samuel",24),("1 Reis",22),("2 Reis",25),("1 Crônicas",29),("2 Crônicas",36),("Esdras",10),("Neemias",13),("Ester",10),("Jó",42),("Salmos",150),("Provérbios",31),("Eclesiastes",12),("Cantares",8),("Isaías",66),("Jeremias",52),("Lamentações",5),("Ezequiel",48),("Daniel",12),("Oseias",14),("Joel",3),("Amós",9),("Obadias",1),("Jonas",4),("Miqueias",7),("Naum",3),("Habacuque",3),("Sofonias",3),("Ageu",2),("Zacarias",14),("Malaquias",4),("Mateus",28),("Marcos",16),("Lucas",24),("João",21),("Atos",28),("Romanos",16),("1 Coríntios",16),("2 Coríntios",13),("Gálatas",6),("Efésios",6),("Filipenses",4),("Colossenses",4),("1 Tessalonicenses",5),("2 Tessalonicenses",3),("1 Timóteo",6),("2 Timóteo",4),("Tito",3),("Filemom",1),("Hebreus",13),("Tiago",5),("1 Pedro",5),("2 Pedro",3),("1 João",5),("2 João",1),("3 João",1),("Judas",1),("Apocalipse",22)]
FALADO = {
    "1 Samuel": "Primeiro livro de Samuel", "2 Samuel": "Segundo livro de Samuel",
    "1 Reis": "Primeiro livro dos Reis", "2 Reis": "Segundo livro dos Reis",
    "1 Crônicas": "Primeiro livro das Crônicas", "2 Crônicas": "Segundo livro das Crônicas",
    "1 Coríntios": "Primeira carta aos Coríntios", "2 Coríntios": "Segunda carta aos Coríntios",
    "1 Tessalonicenses": "Primeira carta aos Tessalonicenses", "2 Tessalonicenses": "Segunda carta aos Tessalonicenses",
    "1 Timóteo": "Primeira carta a Timóteo", "2 Timóteo": "Segunda carta a Timóteo",
    "1 Pedro": "Primeira carta de Pedro", "2 Pedro": "Segunda carta de Pedro",
    "1 João": "Primeira carta de João", "2 João": "Segunda carta de João", "3 João": "Terceira carta de João",
}
CAPS = [(nome, c) for nome, n in LIVROS for c in range(1, n + 1)]
assert len(CAPS) == 1189


# ---------- Leituras humanas do LibriVox (domínio público) ----------
# Onde o LibriVox tem um livro da Almeida gravado por gente de verdade, o robô usa essa
# gravação no lugar da voz sintética. Os itens abaixo são conhecidos; a busca no archive.org
# acha livros novos que forem publicados depois.
LIBRIVOX = {
    "Gênesis": "biblia_alm_genesis_librivox",
    "Rute": "livro_de_ruth_1811_librivox",
    "Eclesiastes": "biblia_almeida_21_ecclesiastes_2202_librivox",
}
INGLES = {"Gênesis": "genesis", "Rute": "ruth", "Provérbios": "proverbs", "Eclesiastes": "ecclesiastes",
          "Cantares": "song of", "Salmos": "psalms", "Êxodo": "exodus", "Jó": "job", "Jonas": "jonah"}
CORTE = "fala2"  # muda quando o jeito de recortar os capítulos muda: o robô refaz as leituras humanas
USAR_LIBRIVOX = os.environ.get("USAR_LIBRIVOX", "1") == "1"


def sem_acento(t):
    return "".join(ch for ch in unicodedata.normalize("NFD", t) if unicodedata.category(ch) != "Mn").lower()


def baixar_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "biblia-em-um-ano/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def livro_do_titulo(titulo):
    t = sem_acento(re.sub(r"^.*?\)\s*\d*\s*:?\s*", "", titulo) if ")" in titulo else titulo)
    t = t.replace("ruth", "rute")
    for nome, _ in LIVROS:
        n = sem_acento(nome)
        if re.search(r"\b" + re.escape(n) + r"\b", t) or (nome in INGLES and INGLES[nome] in t):
            return nome
    return None


def faixas_do_item(ident, n_caps):
    """Devolve {capítulo: (url, primeiro, último)}: a faixa que tem aquele capítulo.

    Alguns livros têm uma faixa por capítulo; outros (como Gênesis) têm uma faixa para
    vários capítulos ("Capítulos 01 a 05"). Nesse caso o capítulo é recortado da faixa.
    """
    meta = baixar_json(f"https://archive.org/metadata/{ident}")
    fs = sorted((f for f in meta.get("files", []) if f["name"].lower().endswith("64kb.mp3")), key=lambda f: f["name"])
    url = lambda f: f"https://archive.org/download/{ident}/{urllib.parse.quote(f['name'])}"
    if len(fs) == n_caps + 1:  # uma faixa de introdução a mais
        fs = fs[1:]
    if len(fs) == n_caps:
        return {i + 1: (url(f), i + 1, i + 1) for i, f in enumerate(fs)}
    out = {}
    for f in fs:
        m = re.search(r"(\d+)\s*(?:a|-|–|ao?)\s*(\d+)", f.get("title", ""))
        if not m:
            print(f"  LibriVox {ident}: não entendi a faixa {f['name']} ({f.get('title')}), não uso.", flush=True)
            return {}
        i, j = int(m.group(1)), int(m.group(2))
        for c in range(i, j + 1):
            out[c] = (url(f), i, j)
    if sorted(out) != list(range(1, n_caps + 1)):
        print(f"  LibriVox {ident}: as faixas não cobrem os {n_caps} capítulos, não uso.", flush=True)
        return {}
    return out


def leituras_humanas():
    """{índice do capítulo na Bíblia: url} de tudo que o LibriVox tem da Almeida."""
    if not USAR_LIBRIVOX:
        return {}
    itens = dict(LIBRIVOX)
    try:
        q = 'collection:(librivoxaudio) AND (title:(Almeida) OR title:(Bíblia) OR title:(Biblia) OR subject:(Almeida))'
        url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(
            {"q": q, "fl[]": ["identifier", "title"], "rows": 200, "output": "json"}, doseq=True)
        for d in baixar_json(url)["response"]["docs"]:
            livro = livro_do_titulo(d.get("title", ""))
            print(f"  achei no LibriVox: {d['identifier']} = {d.get('title')} -> {livro}", flush=True)
            if livro and livro not in itens:
                itens[livro] = d["identifier"]
    except Exception as e:
        print(f"  busca no archive.org falhou ({e}); uso só a lista conhecida.", flush=True)
    inicio = {}
    i = 0
    for nome, n in LIVROS:
        inicio[nome] = (i, n)
        i += n
    out = {}
    for livro, ident in itens.items():
        try:
            base, n = inicio[livro]
            for cap, u in faixas_do_item(ident, n).items():
                out[base + cap - 1] = (u, base)
            print(f"  {livro}: leitura humana de {ident}", flush=True)
        except Exception as e:
            print(f"  {livro} ({ident}) falhou: {e}", flush=True)
    return out


_cache_faixas = {}


def baixar_faixa(url):
    if url in _cache_faixas:
        return _cache_faixas[url]
    tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
    req = urllib.request.Request(url, headers={"User-Agent": "biblia-em-um-ano/1.0"})
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
                f.write(r.read())
            break
        except Exception as e:
            print(f"  download falhou ({e}), tentando de novo…", flush=True)
            import time
            time.sleep(5 * (tentativa + 1))
    else:
        raise RuntimeError(f"não consegui baixar {url}")
    _cache_faixas[url] = tmp
    return tmp


def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arq],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def silencios(arq):
    """Lista de (meio, duração) dos silêncios da faixa."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", arq, "-af", "silencedetect=noise=-35dB:d=0.6", "-f", "null", "-"],
                       capture_output=True, text=True)
    ini, out = None, []
    for ln in r.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", ln)
        if m:
            ini = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", ln)
        if m and ini is not None:
            out.append(((ini + float(m.group(1))) / 2, float(m.group(2))))
            ini = None
    return out


_whisper = None
NUMEROS = {1: "primeiro um", 2: "segundo dois", 3: "terceiro três tres", 4: "quarto quatro", 5: "quinto cinco",
           6: "sexto seis", 7: "sétimo setimo sete", 8: "oitavo oito", 9: "nono nove", 10: "décimo decimo dez"}


def achar_anuncio(arq, alvo, cap, depois_de, total):
    """Procura, perto de onde o capítulo deve começar, o leitor dizendo "Capítulo N"
    (reconhecimento de fala com o Whisper, só nesse trecho). Devolve o segundo ou None."""
    global _whisper
    try:
        if _whisper is None:
            from faster_whisper import WhisperModel
            _whisper = WhisperModel("base", device="cpu", compute_type="int8")
        ini = max(depois_de, alvo - 150)
        fim = min(total, alvo + 150)
        if fim - ini < 20:
            return None
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{ini:.2f}", "-to", f"{fim:.2f}", "-i", arq,
                        "-ac", "1", "-ar", "16000", tmp], check=True)
        segs, _ = _whisper.transcribe(tmp, language="pt", word_timestamps=True, vad_filter=False)
        palavras = [w for sg in segs for w in (sg.words or [])]
        os.remove(tmp)
        melhores = []
        for i, w in enumerate(palavras):
            if sem_acento(w.word).strip(" .,:;").startswith("capit"):
                prox = " ".join(sem_acento(x.word) for x in palavras[i + 1:i + 3])
                bate = str(cap) in prox or any(n in prox for n in sem_acento(NUMEROS.get(cap % 10 or 10, "")).split()) or \
                    any(n in prox for n in sem_acento(NUMEROS.get(cap, "")).split())
                melhores.append((0 if bate else 1, abs(ini + w.start - alvo), ini + w.start))
        if melhores:
            melhores.sort()
            return max(depois_de, melhores[0][2] - 0.4)
    except Exception as e:
        print(f"  reconhecimento de fala indisponível ({e}); uso as pausas.", flush=True)
    return None


_cortes = {}


def cortes_da_faixa(url, arq, primeiro, ultimo, base, texto):
    """Onde cada capítulo começa na faixa: estima pelo tamanho do texto e ajusta para a pausa
    mais longa perto dali (o leitor faz uma pausa e anuncia o capítulo seguinte)."""
    if url in _cortes:
        return _cortes[url]
    total = duracao(arq)
    tam = [sum(len(v) for v in texto[base + c - 1]) for c in range(primeiro, ultimo + 1)]
    sil = silencios(arq)
    cortes, acum = [0.0], 0
    for k, t in enumerate(tam[:-1]):
        acum += t
        alvo = total * acum / sum(tam)
        achado = achar_anuncio(arq, alvo, primeiro + k + 1, cortes[-1] + 30, total)
        if achado is not None:
            cortes.append(achado)
            continue
        janela = [x for x in sil if abs(x[0] - alvo) < total * 0.06 and x[0] > cortes[-1] + 30]
        cortes.append(max(janela, key=lambda x: x[1])[0] if janela else alvo)
    cortes.append(total)
    _cortes[url] = cortes
    print(f"  cortes {primeiro}-{ultimo}: " + ", ".join(f"{c:.0f}s" for c in cortes), flush=True)
    return cortes


def baixar_mp3(faixa, destino, cap=None, base=0, texto=None):
    url, primeiro, ultimo = faixa
    arq = baixar_faixa(url)
    corte = []
    if primeiro != ultimo:
        cs = cortes_da_faixa(url, arq, primeiro, ultimo, base, texto)
        i = cap - primeiro
        corte = ["-ss", f"{cs[i]:.2f}", "-to", f"{cs[i + 1]:.2f}"]
    # mono e 48 kbps, como os outros áudios, para o site ficar leve
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", arq] + corte + ["-ac", "1", "-ar", "24000",
                    "-c:a", "libmp3lame", "-b:a", "48k", destino + ".tmp.mp3"], check=True)
    os.replace(destino + ".tmp.mp3", destino)


def nome_falado(nome):
    return FALADO.get(nome, nome)


def com_ponto(v):
    """Garante pontuação no fim do versículo, para a voz fazer uma pausa entre eles."""
    v = v.strip()
    return v if v[-1:] in ".!?:;" else v + "."


def capitulos_da_janela(plano, hoje):
    # Antes de o plano começar, conta a partir do dia 1, para já ter as primeiras semanas.
    d0 = max(0, (hoje - datetime.date(2027, 1, 1)).days)
    quero = set()
    planos = [[[x] for x in plano]]
    if os.path.exists("plano-alternado.json"):  # o segundo plano (AT e NT juntos)
        planos.append(json.load(open("plano-alternado.json", encoding="utf-8")))
    for p in planos:
        for d in range(d0 - DIAS_ANTES, d0 + DIAS_DEPOIS + 1):
            if 0 <= d < 365:
                for a, b in p[d]:
                    quero.update(range(a, b + 1))
    return quero


def falar_pausado(t):
    """Deixa as pausas da pontuação mais claras para a voz: ponto e vírgula e dois-pontos
    viram pausas maiores, e travessões viram vírgulas."""
    t = re.sub(r"\s*;\s*", ". ", t)
    t = re.sub(r"\s*[—–]\s*", ", ", t)
    return t


async def falar(texto, destino):
    import edge_tts
    for tentativa in range(5):
        try:
            await edge_tts.Communicate(text=texto, voice=VOZ, rate=RATE, pitch=PITCH).save(destino)
            return
        except Exception as e:  # rede instável: espera e tenta de novo
            print(f"  falhou ({e}), tentando de novo…", flush=True)
            await asyncio.sleep(4 * (tentativa + 1))
    raise SystemExit(f"Não consegui gerar {destino}")


def silencio(segundos, destino):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", str(segundos), "-c:a", "libmp3lame", "-b:a", "48k", destino], check=True)


async def sintetizar_capitulo(titulo, versiculos, destino):
    """Gera cada versículo separado e junta tudo com silêncios entre eles."""
    with tempfile.TemporaryDirectory() as tmp:
        partes = [os.path.join(tmp, f"p{i:04d}.mp3") for i in range(len(versiculos) + 1)]
        sem = asyncio.Semaphore(4)

        async def um(i, t):
            async with sem:
                await falar(t, partes[i])

        await asyncio.gather(*(um(i, t) for i, t in enumerate([titulo] + [falar_pausado(com_ponto(v)) for v in versiculos])))
        pausa_v, pausa_t = os.path.join(tmp, "pv.mp3"), os.path.join(tmp, "pt.mp3")
        silencio(PAUSA_VERSICULO, pausa_v)
        silencio(PAUSA_TITULO, pausa_t)
        ordem = [partes[0], pausa_t]
        for i, parte in enumerate(partes[1:]):
            ordem.append(parte)
            if i < len(partes) - 2:
                ordem.append(pausa_v)
        lista = os.path.join(tmp, "lista.txt")
        with open(lista, "w", encoding="utf-8") as f:
            f.writelines(f"file '{x}'\n" for x in ordem)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista,
                        "-ac", "1", "-ar", "24000", "-c:a", "libmp3lame", "-b:a", "48k", destino + ".tmp.mp3"], check=True)
        os.replace(destino + ".tmp.mp3", destino)


async def main():
    plano = json.load(open("plano.json", encoding="utf-8"))
    if not os.path.exists("texto/almeida.json"):
        sys.exit("Falta texto/almeida.json (o texto da Bíblia).")
    texto = json.load(open("texto/almeida.json", encoding="utf-8"))
    assert len(texto) == 1189, "texto/almeida.json precisa ter os 1.189 capítulos"
    hoje = datetime.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
    quero = capitulos_da_janela(plano, hoje)
    os.makedirs("audio", exist_ok=True)
    apagados = 0
    # Se a voz ou o jeito de ler mudou, refaz todos os áudios.
    try:
        idx_antigo = json.load(open("audio/index.json", encoding="utf-8"))
    except Exception:
        idx_antigo = {}
    antigo = idx_antigo.get("ajuste")
    humanos_antes = set(idx_antigo.get("humanos", [])) if antigo == AJUSTE and idx_antigo.get("corte") == CORTE else set()
    humanas = leituras_humanas()
    if antigo != AJUSTE:
        for f in os.listdir("audio"):
            if f.endswith(".mp3"):
                os.remove(os.path.join("audio", f))
                apagados += 1
    for f in os.listdir("audio"):
        if f.startswith("c") and f.endswith(".mp3") and int(f[1:5]) not in quero:
            os.remove(os.path.join("audio", f))
            apagados += 1
    novos = 0
    for c in sorted(quero):
        destino = f"audio/c{c:04d}.mp3"
        nome, cap = CAPS[c]
        if c in humanas:
            if os.path.exists(destino) and c in humanos_antes:
                continue
            try:
                print(f"Baixando leitura humana de {nome} {cap}…", flush=True)
                faixa, base = humanas[c]
                baixar_mp3(faixa, destino, cap, base, texto)
                humanos_antes.add(c)
                novos += 1
                continue
            except Exception as e:
                print(f"  {e}; uso a voz sintética.", flush=True)
                humanas.pop(c, None)
        if os.path.exists(destino) and c not in humanos_antes:
            continue
        humanos_antes.discard(c)
        titulo = f"{nome_falado(nome)}." if LIVROS[[n for n, _ in LIVROS].index(nome)][1] == 1 else f"{nome_falado(nome)}, capítulo {cap}."
        print(f"Gerando {nome} {cap}…", flush=True)
        await sintetizar_capitulo(titulo, texto[c], destino)
        novos += 1
    tem = sorted(int(f[1:5]) for f in os.listdir("audio") if f.startswith("c") and f.endswith(".mp3"))
    hum = sorted(c for c in humanos_antes if c in tem)
    json.dump({"voz": VOZ, "ajuste": AJUSTE, "corte": CORTE, "humanos": hum, "versao": int(hashlib.md5(AJUSTE.encode()).hexdigest()[:6], 16), "capitulos": tem}, open("audio/index.json", "w", encoding="utf-8"))
    print(f"Pronto: {novos} novos, {apagados} apagados, {len(tem)} no site.")


if __name__ == "__main__":
    asyncio.run(main())
