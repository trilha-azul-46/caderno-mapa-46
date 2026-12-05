"""Download dos arquivos de cotações históricas da B3.

Nomes dos arquivos (todos .ZIP, na pasta InstDados/SerHist):
  COTAHIST_A2026.ZIP      ano inteiro
  COTAHIST_M112026.ZIP    mês (M + mês com 2 dígitos + ano)
  COTAHIST_D27112026.ZIP  um dia (D + dia, mês e ano)

Dia sem pregão: a B3 responde 200 com um zip vazio (cerca de 22 bytes).
Tratamos isso como "não há arquivo" e devolvemos None.
"""
import os
import time
import urllib.error
import urllib.request
import zipfile

BASE = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/"
USER_AGENT = "Mozilla/5.0 (compatible; swing-b3-pessoal/1.0)"


class DownloadError(Exception):
    """Falha de rede ou da B3 (diferente de 'não existe arquivo')."""


def _zip_is_empty(path):
    try:
        with zipfile.ZipFile(path) as z:
            return len(z.namelist()) == 0
    except zipfile.BadZipFile:
        return False  # arquivo corrompido não é "vazio": o chamador decide


def fetch_zip(name, dest_dir, tries=3, timeout=180, pause=5):
    """Baixa `name` para `dest_dir`. Devolve o caminho do arquivo ou None.

    None = a B3 respondeu, mas não há dados (404 ou zip vazio).
    Levanta DownloadError se a rede falhar depois das tentativas.
    """
    os.makedirs(dest_dir, exist_ok=True)
    url = BASE + name
    dest = os.path.join(dest_dir, name)
    last_error = None
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp, open(dest, "wb") as out:
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
            if os.path.getsize(dest) < 100 and _zip_is_empty(dest):
                os.remove(dest)
                return None
            if not zipfile.is_zipfile(dest):
                raise DownloadError(f"{name}: a resposta não é um zip (a B3 pode ter pedido captcha)")
            return dest
        except urllib.error.HTTPError as e:
            if os.path.exists(dest):
                os.remove(dest)
            if e.code == 404:
                return None
            last_error = f"HTTP {e.code}"
        except (urllib.error.URLError, TimeoutError, ConnectionError, DownloadError) as e:
            if os.path.exists(dest):
                os.remove(dest)
            last_error = str(e)
        if attempt < tries:
            time.sleep(pause * attempt)
    raise DownloadError(f"{name}: {last_error}")
