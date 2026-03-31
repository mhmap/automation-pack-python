"""
═══════════════════════════════════════════════════════════
  GESTOR DE INTEGRAÇÕES API
  Conecta serviços: Notion, Airtable, Google Sheets,
  OpenAI, Slack, Webhooks e mais
═══════════════════════════════════════════════════════════

  INSTALAÇÃO:
    pip install requests python-dotenv

  CONFIGURAÇÃO:
    Cria um ficheiro .env com as tuas API keys (ver abaixo)

  UTILIZAÇÃO:
    python api_integrations.py
"""

import os
import json
import requests
from datetime import datetime
from pathlib import Path


# ─── CONFIGURAÇÃO ────────────────────────────────────────
# Coloca as tuas keys no ficheiro .env (nunca no código!)
# Cria um ficheiro ".env" na mesma pasta:
#   NOTION_TOKEN=secret_xxx
#   OPENAI_API_KEY=sk-xxx
#   SLACK_WEBHOOK_URL=https://hooks.slack.com/...
#   AIRTABLE_TOKEN=patXXX

def load_env(path=".env"):
    """Carrega variáveis do ficheiro .env sem dependências externas."""
    env_path = Path(path)
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))

load_env()
# ─────────────────────────────────────────────────────────


# ═══════════════════════════════════════════════════════════
#  NOTION API
# ═══════════════════════════════════════════════════════════

class NotionAPI:
    """Integração com o Notion — lê e cria entradas em bases de dados."""

    BASE = "https://api.notion.com/v1"
    VERSION = "2022-06-28"

    def __init__(self):
        token = os.getenv("NOTION_TOKEN")
        if not token:
            raise ValueError("NOTION_TOKEN não encontrado no .env")
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Notion-Version": self.VERSION,
        }

    def query_database(self, database_id: str, filter_body: dict = None) -> list[dict]:
        """Lê todas as entradas de uma base de dados Notion."""
        url = f"{self.BASE}/databases/{database_id}/query"
        body = filter_body or {}
        results, cursor = [], None

        while True:
            if cursor:
                body["start_cursor"] = cursor
            resp = requests.post(url, headers=self.headers, json=body)
            resp.raise_for_status()
            data = resp.json()
            results.extend(data.get("results", []))
            if not data.get("has_more"):
                break
            cursor = data.get("next_cursor")

        print(f"  ✓ Notion: {len(results)} entradas lidas")
        return results

    def create_page(self, database_id: str, properties: dict) -> dict:
        """Cria uma nova entrada numa base de dados Notion."""
        url = f"{self.BASE}/pages"
        body = {
            "parent": {"database_id": database_id},
            "properties": properties,
        }
        resp = requests.post(url, headers=self.headers, json=body)
        resp.raise_for_status()
        print(f"  ✓ Notion: página criada")
        return resp.json()

    @staticmethod
    def text_prop(value: str) -> dict:
        """Helper: propriedade de texto rico."""
        return {"rich_text": [{"text": {"content": value}}]}

    @staticmethod
    def title_prop(value: str) -> dict:
        """Helper: propriedade de título."""
        return {"title": [{"text": {"content": value}}]}

    @staticmethod
    def select_prop(value: str) -> dict:
        """Helper: propriedade de seleção."""
        return {"select": {"name": value}}


# ═══════════════════════════════════════════════════════════
#  AIRTABLE API
# ═══════════════════════════════════════════════════════════

class AirtableAPI:
    """Integração com o Airtable — lê e escreve registos."""

    BASE_URL = "https://api.airtable.com/v0"

    def __init__(self, base_id: str):
        token = os.getenv("AIRTABLE_TOKEN")
        if not token:
            raise ValueError("AIRTABLE_TOKEN não encontrado no .env")
        self.base_id = base_id
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def list_records(self, table: str, max_records: int = 100) -> list[dict]:
        """Lista registos de uma tabela."""
        url = f"{self.BASE_URL}/{self.base_id}/{table}"
        all_records, offset = [], None

        while True:
            params = {"maxRecords": max_records}
            if offset:
                params["offset"] = offset
            resp = requests.get(url, headers=self.headers, params=params)
            resp.raise_for_status()
            data = resp.json()
            all_records.extend(data.get("records", []))
            offset = data.get("offset")
            if not offset:
                break

        print(f"  ✓ Airtable: {len(all_records)} registos lidos")
        return all_records

    def create_record(self, table: str, fields: dict) -> dict:
        """Cria um novo registo."""
        url = f"{self.BASE_URL}/{self.base_id}/{table}"
        resp = requests.post(url, headers=self.headers, json={"fields": fields})
        resp.raise_for_status()
        print(f"  ✓ Airtable: registo criado")
        return resp.json()

    def update_record(self, table: str, record_id: str, fields: dict) -> dict:
        """Atualiza um registo existente."""
        url = f"{self.BASE_URL}/{self.base_id}/{table}/{record_id}"
        resp = requests.patch(url, headers=self.headers, json={"fields": fields})
        resp.raise_for_status()
        print(f"  ✓ Airtable: registo {record_id} atualizado")
        return resp.json()


# ═══════════════════════════════════════════════════════════
#  OPENAI API
# ═══════════════════════════════════════════════════════════

class OpenAIHelper:
    """Helpers para a API da OpenAI — chat, embeddings, classificação."""

    BASE = "https://api.openai.com/v1"

    def __init__(self):
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise ValueError("OPENAI_API_KEY não encontrado no .env")
        self.headers = {
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        }

    def chat(self, prompt: str, system: str = "És um assistente útil.",
             model: str = "gpt-4o-mini", temperature: float = 0.7) -> str:
        """Envia uma mensagem e recebe resposta."""
        body = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        resp = requests.post(f"{self.BASE}/chat/completions",
                             headers=self.headers, json=body)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    def classify(self, text: str, categories: list[str]) -> str:
        """Classifica um texto numa das categorias fornecidas."""
        cats = ", ".join(categories)
        prompt = (f"Classifica o seguinte texto numa destas categorias: {cats}.\n"
                  f"Responde APENAS com o nome da categoria.\n\nTexto: {text}")
        return self.chat(prompt, temperature=0)


# ═══════════════════════════════════════════════════════════
#  SLACK WEBHOOKS
# ═══════════════════════════════════════════════════════════

class SlackNotifier:
    """Envia mensagens para canais Slack via Incoming Webhook."""

    def __init__(self):
        self.webhook = os.getenv("SLACK_WEBHOOK_URL")
        if not self.webhook:
            raise ValueError("SLACK_WEBHOOK_URL não encontrado no .env")

    def send(self, text: str, channel: str = None, username: str = "Bot Python") -> bool:
        """Envia mensagem simples."""
        body = {"text": text, "username": username}
        if channel:
            body["channel"] = channel
        resp = requests.post(self.webhook, json=body)
        ok = resp.status_code == 200
        print(f"  {'✓' if ok else '✗'} Slack: mensagem {'enviada' if ok else 'falhou'}")
        return ok

    def send_rich(self, title: str, fields: list[dict], color: str = "#00cc88") -> bool:
        """Envia mensagem formatada com attachment."""
        body = {
            "attachments": [{
                "color": color,
                "title": title,
                "fields": [{"title": f["label"], "value": f["value"],
                             "short": f.get("short", True)} for f in fields],
                "footer": f"Python Bot · {datetime.now().strftime('%H:%M')}",
            }]
        }
        resp = requests.post(self.webhook, json=body)
        ok = resp.status_code == 200
        print(f"  {'✓' if ok else '✗'} Slack: mensagem rich {'enviada' if ok else 'falhou'}")
        return ok


# ═══════════════════════════════════════════════════════════
#  WEBHOOK GENÉRICO
# ═══════════════════════════════════════════════════════════

class WebhookSender:
    """Envia dados para qualquer endpoint via webhook."""

    def post(self, url: str, data: dict, headers: dict = None) -> dict:
        h = {"Content-Type": "application/json"}
        if headers:
            h.update(headers)
        resp = requests.post(url, json=data, headers=h, timeout=15)
        resp.raise_for_status()
        print(f"  ✓ Webhook enviado para {url} — status {resp.status_code}")
        try:
            return resp.json()
        except Exception:
            return {"status": resp.status_code, "text": resp.text}


# ═══════════════════════════════════════════════════════════
#  EXEMPLO DE PIPELINE COMPLETO
# ═══════════════════════════════════════════════════════════

def exemplo_pipeline():
    """
    Exemplo: lê dados do Airtable, processa com OpenAI
    e envia resumo para Slack.
    """
    print("\n  → Exemplo de pipeline multi-API\n")

    # 1. Lê leads do Airtable
    # airtable = AirtableAPI("appXXXXXXXXXXXXXX")
    # leads = airtable.list_records("Leads")

    # 2. Classifica cada lead com IA
    # ai = OpenAIHelper()
    # for lead in leads:
    #     categoria = ai.classify(
    #         lead["fields"].get("mensagem", ""),
    #         ["Quente", "Morno", "Frio"]
    #     )
    #     airtable.update_record("Leads", lead["id"], {"Categoria": categoria})

    # 3. Notifica no Slack
    # slack = SlackNotifier()
    # slack.send_rich(
    #     title="📊 Leads Processados",
    #     fields=[
    #         {"label": "Total", "value": str(len(leads))},
    #         {"label": "Data", "value": datetime.now().strftime("%d/%m/%Y")},
    #     ]
    # )

    print("  Pipeline de exemplo — descomenta o código para usar.\n")


if __name__ == "__main__":
    print("\n═══════════════════════════════════════")
    print("  GESTOR DE INTEGRAÇÕES API")
    print("═══════════════════════════════════════\n")
    print("  Classes disponíveis:")
    print("    • NotionAPI       — lê/cria páginas e bases de dados")
    print("    • AirtableAPI     — lê/cria/atualiza registos")
    print("    • OpenAIHelper    — chat e classificação com IA")
    print("    • SlackNotifier   — envia mensagens e alertas")
    print("    • WebhookSender   — envia dados a qualquer endpoint")
    print()
    exemplo_pipeline()
