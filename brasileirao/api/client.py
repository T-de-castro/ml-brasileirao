"""
==========================================
Cliente da API BSD Sports
==========================================
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import API_BASE_URL
from config import API_TOKEN


class BSDClient:
    """
    Cliente responsável por toda comunicação
    com a API BSD Sports.
    """

    def __init__(self):

        self.base_url = API_BASE_URL.rstrip("/")

        self.session = requests.Session()

        retries = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[
                429,
                500,
                502,
                503,
                504
            ]
        )

        adapter = HTTPAdapter(max_retries=retries)

        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

        self.session.headers.update({

            "Authorization": f"Token {API_TOKEN}",

            "Accept": "application/json"

        })

    # =====================================================
    # GET
    # =====================================================

    def get(self, endpoint, params=None):
        """
        Executa uma requisição GET.

        Exemplo:

        client.get("/events/")

        client.get(
            "/events/",
            params={
                "league_id":9
            }
        )
        """

        url = f"{self.base_url}{endpoint}"

        response = self.session.get(
            url,
            params=params,
            timeout=30
        )

        self._check_response(response)

        return response.json()

    # =====================================================
    # Download de páginas completas
    # =====================================================

    def get_all_pages(
        self,
        endpoint,
        params=None
    ):
        """
        Percorre automaticamente
        todas as páginas da API.

        Retorna uma lista única.

        """

        if params is None:
            params = {}

        offset = 0

        limit = 50

        results = []

        while True:

            params["offset"] = offset

            params["limit"] = limit

            data = self.get(
                endpoint,
                params
            )

            page = data.get(
                "results",
                []
            )

            results.extend(page)

            if data.get("next") is None:
                break

            offset += limit

        return results

    # =====================================================
    # Tratamento de erros
    # =====================================================

    @staticmethod
    def _check_response(response):

        if response.status_code == 401:
            print("Resposta API:", response.text)
            raise Exception("API Key inválida.")

        elif response.status_code == 403:
            raise Exception(
                "Acesso negado."
            )

        elif response.status_code == 404:
            raise Exception(
                "Endpoint não encontrado."
            )

        elif response.status_code >= 500:
            raise Exception(
                "Erro interno da API."
            )

        response.raise_for_status()