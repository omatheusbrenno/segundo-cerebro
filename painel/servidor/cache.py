"""Cache pequeno: serve o valor velho na hora e atualiza em segundo plano."""
import json
import re
import threading
import time
from pathlib import Path
from typing import Any, Callable


class Cache:
    def __init__(self, pasta: Path | None):
        self.pasta = Path(pasta) if pasta else None
        self._itens: dict[str, tuple[float, Any]] = {}
        self._atualizando: set[str] = set()
        self._trava = threading.Lock()

    def _arquivo(self, chave: str) -> Path | None:
        if not self.pasta:
            return None
        return self.pasta / (re.sub(r"[^A-Za-z0-9_.-]", "_", chave) + ".json")

    def _ler(self, chave: str):
        if chave in self._itens:
            return self._itens[chave]
        arq = self._arquivo(chave)
        if arq and arq.is_file():
            try:
                d = json.loads(arq.read_text(encoding="utf-8"))
                self._itens[chave] = (d["quando"], d["valor"])
                return self._itens[chave]
            except (ValueError, KeyError, OSError):
                return None
        return None

    def _gravar(self, chave: str, valor: Any) -> None:
        agora = time.time()
        with self._trava:
            self._itens[chave] = (agora, valor)
        arq = self._arquivo(chave)
        if arq:
            try:
                arq.parent.mkdir(parents=True, exist_ok=True)
                tmp = arq.with_suffix(".tmp")
                tmp.write_text(json.dumps({"quando": agora, "valor": valor}, ensure_ascii=False), encoding="utf-8")
                tmp.replace(arq)
            except (OSError, TypeError):
                pass

    def invalidar(self, prefixo: str = "") -> None:
        with self._trava:
            for k in [k for k in self._itens if k.startswith(prefixo)]:
                del self._itens[k]
        if self.pasta and self.pasta.is_dir():
            base = re.sub(r"[^A-Za-z0-9_.-]", "_", prefixo)
            for arq in self.pasta.glob(base + "*.json"):
                arq.unlink(missing_ok=True)

    def _atualizar(self, chave: str, produtor: Callable[[], Any]) -> None:
        try:
            self._gravar(chave, produtor())
        except Exception:
            pass  # mantém o velho
        finally:
            with self._trava:
                self._atualizando.discard(chave)

    def obter(self, chave: str, ttl: float, produtor: Callable[[], Any]) -> tuple[Any, float]:
        with self._trava:
            item = self._ler(chave)
        if item is None:
            valor = produtor()
            self._gravar(chave, valor)
            return valor, 0.0
        quando, valor = item
        idade = time.time() - quando
        if idade > ttl:
            with self._trava:
                if chave in self._atualizando:
                    return valor, idade
                self._atualizando.add(chave)
            threading.Thread(target=self._atualizar, args=(chave, produtor), daemon=True).start()
        return valor, idade
