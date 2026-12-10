"""Persistência e consulta de avaliações individuais em data/avaliacoes.csv."""
import csv
import logging
import threading
from pathlib import Path
from projeto.models import carregar_usuarios

# Armazenamento das avaliações (configuração)
CAMINHO_AVALIACOES = Path(__file__).resolve().parent.parent / 'data' / 'avaliacoes.csv'
CAMPOS = ['id', 'jogo_id', 'usuario_id', 'nota']
_log = logging.getLogger(__name__)
_trava = threading.Lock()


#Validação das avaliações
NOTA_MINIMA = 0
NOTA_MAXIMA = 5

class NotaInvalida(ValueError):
    pass


def converter_nota(valor):
    """Aceita inteiro de 0 a 5 ou texto correspondente; rejeita booleanos e decimais."""
    if isinstance(valor, bool):
        raise NotaInvalida(valor)
    if isinstance(valor, str):
        texto = valor.strip()
        if len(texto) > len(str(NOTA_MAXIMA)) or not texto.isascii() or not texto.isdigit():
            raise NotaInvalida(valor)
        valor = int(texto)
    if not isinstance(valor, int) or not NOTA_MINIMA <= valor <= NOTA_MAXIMA:
        raise NotaInvalida(valor)
    return valor


# Armazenamento das avaliações

def _converter(registro):
    return {campo: int(registro[campo]) for campo in CAMPOS}

def carregar_avaliacoes():
    """Carrega registros válidos; linhas inválidas são registradas no log."""
    if not CAMINHO_AVALIACOES.exists():
        return []
    carregadas = []
    with CAMINHO_AVALIACOES.open(encoding='utf-8-sig', newline='') as arquivo:
        for numero, registro in enumerate(csv.DictReader(arquivo), start=2):
            try:
                avaliacao = _converter(registro)
                converter_nota(avaliacao['nota'])
            except (KeyError, TypeError, ValueError):
                _log.warning('avaliacoes.csv, linha %s ignorada: %r', numero, registro)
                continue
            carregadas.append(avaliacao)
    return carregadas

def _salvar_avaliacoes(avaliacoes):
    CAMINHO_AVALIACOES.parent.mkdir(parents=True, exist_ok=True)
    with CAMINHO_AVALIACOES.open('w', encoding='utf-8', newline='') as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS, lineterminator='\n')
        escritor.writeheader()
        escritor.writerows(avaliacoes)

def _acrescentar(avaliacao):
    CAMINHO_AVALIACOES.parent.mkdir(parents=True, exist_ok=True)
    vazio = not CAMINHO_AVALIACOES.exists() or CAMINHO_AVALIACOES.stat().st_size == 0
    sem_quebra_final = False
    if not vazio:
        with CAMINHO_AVALIACOES.open('rb') as arquivo:
            arquivo.seek(-1, 2)
            sem_quebra_final = arquivo.read(1) != b'\n'
    with CAMINHO_AVALIACOES.open('a', encoding='utf-8', newline='') as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS, lineterminator='\n')
        if vazio:
            escritor.writeheader()
        elif sem_quebra_final:
            arquivo.write('\n')
        escritor.writerow(avaliacao)

def registrar_avaliacao(jogo_id, usuario_id, nota):
    """Registra uma nova avaliação ou atualiza uma existente.

    Mantém apenas uma avaliação por usuário para cada jogo.
    Retorna uma tupla (avaliacao, atualizada), em que avaliacao
    representa o registro armazenado e atualizada indica se
    uma avaliação existente foi modificada.
    """
    nota = converter_nota(nota)
    with _trava:
        
        existentes = carregar_avaliacoes()
        for avaliacao in existentes:
            if (
                avaliacao["jogo_id"] == jogo_id
                and avaliacao["usuario_id"] == usuario_id
            ):
                avaliacao["nota"] = nota
                _salvar_avaliacoes(existentes)
                return avaliacao, True
            
        nova = {
            "id": max(
                (a["id"] for a in existentes), default=0
            ) + 1,
            "jogo_id": jogo_id,
            "usuario_id": usuario_id,
            "nota": nota,
        }
        _acrescentar(nova)
        return nova, False


# Consulta de avaliações

def avaliacoes_do_jogo(jogo_id):
    return [a for a in carregar_avaliacoes() if a['jogo_id'] == jogo_id]

def buscar_avaliacao(jogo_id, usuario_id):
    for avaliacao in carregar_avaliacoes():
        if avaliacao['jogo_id'] == jogo_id and avaliacao['usuario_id'] == usuario_id:
            return avaliacao
    return None

def avaliacoes_com_autor(jogo_id):
    nomes = {usuario['id']: usuario['nome'] for usuario in carregar_usuarios()}
    return [{**a, 'autor': nomes.get(a['usuario_id'], 'Usuário removido')}
            for a in sorted(avaliacoes_do_jogo(jogo_id), key=lambda a: a['id'], reverse=True)]

def resumo_avaliacoes():
    somas = {}
    for a in carregar_avaliacoes():
        soma, quantidade = somas.get(a['jogo_id'], (0, 0))
        somas[a['jogo_id']] = (soma + a['nota'], quantidade + 1)
    return {jogo_id: (soma / quantidade, quantidade)
            for jogo_id, (soma, quantidade) in somas.items()}

def resumo_do_jogo(jogo_id):
    return resumo_avaliacoes().get(jogo_id, (0.0, 0))


# Remove as avaliações de um jogo excluído do catálogo

def remover_avaliacoes_do_jogo(jogo_id):
    with _trava:
        existentes = carregar_avaliacoes()
        restantes = [a for a in existentes if a['jogo_id'] != jogo_id]
        if len(restantes) != len(existentes):
            _salvar_avaliacoes(restantes)
        return len(existentes) - len(restantes)