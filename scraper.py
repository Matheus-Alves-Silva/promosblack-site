"""
scraper.py
----------
Módulo de busca/filtragem de ofertas na Amazon, baseado no script original
(gemini-code-1785642766982.py) enviado pelo usuário.

Mantém a mesma lógica de negócio (cálculo de desconto, filtro mínimo de 20%,
montagem do texto de post para WhatsApp), mas:
  - lê as credenciais de variáveis de ambiente (nunca deixe chaves reais
    hardcoded em um arquivo que vai para um repositório ou site público)
  - devolve os dados como dicionários prontos para a API do site (Flask),
    em vez de só imprimir no console
  - tem tratamento de erro para funcionar mesmo sem credenciais da Amazon
    configuradas ainda (modo DEMO), para você conseguir ver o site funcionando
    antes de colocar as chaves reais.
"""

import os
import time

DESCONTO_MINIMO_PERCENTUAL = float(os.environ.get("DESCONTO_MINIMO_PERCENTUAL", 20.0))

AMAZON_KEY = os.environ.get("AMAZON_KEY", "")
AMAZON_SECRET = os.environ.get("AMAZON_SECRET", "")
AMAZON_TAG = os.environ.get("AMAZON_TAG", "matheusalv0a2-20")
COUNTRY = os.environ.get("AMAZON_COUNTRY", "BR")

WHATSAPP_API_URL = os.environ.get("WHATSAPP_API_URL", "")
WHATSAPP_API_KEY = os.environ.get("WHATSAPP_API_KEY", "")
WHATSAPP_GROUP_ID = os.environ.get("WHATSAPP_GROUP_ID", "")

_amazon_client = None
_amazon_import_error = None

try:
    from amazon_paapi import AmazonApi
except Exception as e:  # biblioteca pode não estar instalada no ambiente do site
    AmazonApi = None
    _amazon_import_error = str(e)


def _get_client():
    """Cria (uma única vez) o cliente da Amazon, se houver credenciais."""
    global _amazon_client
    if _amazon_client is not None:
        return _amazon_client

    if AmazonApi is None:
        raise RuntimeError(
            f"Biblioteca amazon_paapi não disponível: {_amazon_import_error}"
        )
    if not AMAZON_KEY or not AMAZON_SECRET:
        raise RuntimeError("AMAZON_KEY / AMAZON_SECRET não configurados.")

    _amazon_client = AmazonApi(AMAZON_KEY, AMAZON_SECRET, AMAZON_TAG, COUNTRY)
    return _amazon_client


def calcular_desconto(preco_antigo_num, preco_atual_num):
    """Calcula a porcentagem exata de desconto entre dois valores."""
    if not preco_antigo_num or preco_antigo_num <= preco_atual_num:
        return 0.0
    desconto = ((preco_antigo_num - preco_atual_num) / preco_antigo_num) * 100
    return round(desconto, 1)


def buscar_e_filtrar_oferta(asin):
    """
    Consulta a API da Amazon e devolve o produto somente se atingir o
    desconto mínimo configurado (padrão 20%). Retorna None se não encontrado,
    se o desconto for insuficiente, ou se der erro na consulta.
    """
    try:
        client = _get_client()
        items = client.get_items([asin])
        if not items:
            return None

        item = items[0]

        titulo = (
            item.item_info.title.display_value
            if item.item_info and item.item_info.title
            else "Produto em Oferta"
        )
        link_afiliado = item.detail_page_url

        imagem_url = None
        if item.images and item.images.primary and item.images.primary.large:
            imagem_url = item.images.primary.large.url

        preco_str = "N/A"
        preco_antigo_str = "N/A"
        preco_num = 0.0
        preco_antigo_num = 0.0

        if item.offers and item.offers.listings:
            listing = item.offers.listings[0]
            if listing.price:
                preco_str = listing.price.display_amount
                preco_num = float(listing.price.amount)
            if listing.saving_basis:
                preco_antigo_str = listing.saving_basis.display_amount
                preco_antigo_num = float(listing.saving_basis.amount)

        pct_desconto = calcular_desconto(preco_antigo_num, preco_num)

        if pct_desconto < DESCONTO_MINIMO_PERCENTUAL:
            return None

        return {
            "asin": asin,
            "titulo": titulo,
            "preco": preco_str,
            "preco_antigo": preco_antigo_str,
            "desconto_pct": pct_desconto,
            "link_afiliado": link_afiliado,
            "imagem_url": imagem_url,
        }

    except Exception as e:
        print(f"Erro ao consultar ASIN {asin}: {e}")
        return None


def formatar_post_whatsapp(dados):
    """Formata o texto otimizado para o padrão do WhatsApp."""
    return (
        f"🚨 *OFERTAZA COM {dados['desconto_pct']}% DE DESCONTO!* 🚨\n\n"
        f"📦 *{dados['titulo']}*\n\n"
        f"❌ De: ~{dados['preco_antigo']}~\n"
        f"🔥 *Por apenas: {dados['preco']}*\n\n"
        f"🛒 *GARANTA O SEU AQUI:* {dados['link_afiliado']}\n\n"
        f"⚠️ _Estoque limitado. O preço pode alterar a qualquer momento._"
    )


def enviar_para_whatsapp(texto, imagem_url=None):
    """Envia a mensagem (e a foto, se houver) para o grupo de WhatsApp configurado."""
    import requests

    if not WHATSAPP_API_URL or not WHATSAPP_API_KEY or not WHATSAPP_GROUP_ID:
        return False, "Configuração do WhatsApp incompleta (URL / API KEY / GROUP ID)."

    headers = {"apikey": WHATSAPP_API_KEY, "Content-Type": "application/json"}

    try:
        if imagem_url:
            payload_media = {
                "number": WHATSAPP_GROUP_ID,
                "mediaOptions": {
                    "mediatype": "image",
                    "caption": texto,
                    "media": imagem_url,
                },
            }
            response = requests.post(
                f"{WHATSAPP_API_URL}/media", json=payload_media, headers=headers, timeout=15
            )
        else:
            payload = {
                "number": WHATSAPP_GROUP_ID,
                "options": {"delay": 1200, "presence": "composing"},
                "textMessage": {"text": texto},
            }
            response = requests.post(WHATSAPP_API_URL, json=payload, headers=headers, timeout=15)

        if response.status_code in (200, 201):
            return True, "Enviado com sucesso."
        return False, f"Falha ao enviar: {response.status_code} {response.text}"
    except Exception as e:
        return False, f"Erro na conexão com o serviço do WhatsApp: {e}"


# ---------------------------------------------------------------------------
# Dados de demonstração — usados automaticamente pelo site quando as
# credenciais reais da Amazon ainda não foram configuradas, só para você ver
# o layout funcionando de ponta a ponta.
# ---------------------------------------------------------------------------
_DEMO_OFERTAS = [
    {
        "asin": "B09B2CZJ3Q",
        "titulo": "Echo Dot (4ª Geração) - Smart Speaker com Alexa",
        "preco": "R$ 229,00",
        "preco_antigo": "R$ 349,00",
        "desconto_pct": 34.4,
        "link_afiliado": "https://www.amazon.com.br/dp/B09B2CZJ3Q?tag=matheusalv0a2-20",
        "imagem_url": "https://m.media-amazon.com/images/I/71Q4nnHoQaL._AC_SL1000_.jpg",
    },
    {
        "asin": "B08N5WRWNW",
        "titulo": "Fire TV Stick 4K com Controle Remoto por Voz",
        "preco": "R$ 279,00",
        "preco_antigo": "R$ 399,00",
        "desconto_pct": 30.1,
        "link_afiliado": "https://www.amazon.com.br/dp/B08N5WRWNW?tag=matheusalv0a2-20",
        "imagem_url": "https://m.media-amazon.com/images/I/51TjJOTfslL._AC_SL1000_.jpg",
    },
    {
        "asin": "B0C78N82R7",
        "titulo": "Fone de Ouvido Bluetooth com Cancelamento de Ruído",
        "preco": "R$ 149,90",
        "preco_antigo": "R$ 219,90",
        "desconto_pct": 31.8,
        "link_afiliado": "https://www.amazon.com.br/dp/B0C78N82R7?tag=matheusalv0a2-20",
        "imagem_url": "https://m.media-amazon.com/images/I/61-ojWfLtBL._AC_SL1500_.jpg",
    },
]


def buscar_ofertas(lista_asins, usar_demo_se_falhar=True):
    """
    Roda buscar_e_filtrar_oferta para uma lista de ASINs.
    Se as credenciais da Amazon não estiverem configuradas (ou tudo falhar)
    e usar_demo_se_falhar=True, devolve os dados de demonstração para o
    site não ficar vazio enquanto você configura as chaves reais.
    """
    resultados = []
    credenciais_ok = bool(AMAZON_KEY and AMAZON_SECRET and AmazonApi is not None)

    if credenciais_ok:
        for asin in lista_asins:
            produto = buscar_e_filtrar_oferta(asin)
            if produto:
                resultados.append(produto)
            time.sleep(1)

    if not resultados and usar_demo_se_falhar:
        return _DEMO_OFERTAS, (False if not credenciais_ok else True)

    return resultados, credenciais_ok
