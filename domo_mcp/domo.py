import logging
import os
from typing import Any
import requests
from dotenv import load_dotenv
from mcp.server import Server

# Load environment variables
load_dotenv()

# Get Domo credentials from environment variables
DOMO_HOST = os.getenv("DOMO_HOST")
DOMO_DEVELOPER_TOKEN = os.getenv("DOMO_DEVELOPER_TOKEN")
# Constants
DOMO_API_BASE = f"https://{DOMO_HOST}/api"

app = Server("domo-mcp-server")


class DomoClient:
    def __init__(self, logger: logging.Logger):
        """Initialize the DomoClient with environment variables and constants."""
        self.DOMO_HOST = os.getenv("DOMO_HOST", "api.domo.com")
        self.DOMO_DEVELOPER_TOKEN = os.getenv("DOMO_DEVELOPER_TOKEN")
        self.DOMO_CLIENT_ID = os.getenv("DOMO_CLIENT_ID")
        self.DOMO_CLIENT_SECRET = os.getenv("DOMO_CLIENT_SECRET")
        # OAuth uses api.domo.com; developer token uses the instance host
        if self.DOMO_CLIENT_ID and self.DOMO_CLIENT_SECRET:
            self.DOMO_API_BASE = "https://api.domo.com"
            self._access_token = self._fetch_oauth_token()
        else:
            self.DOMO_API_BASE = f"https://{self.DOMO_HOST}/api"
            self._access_token = None
        self.logger = logger

    def _fetch_oauth_token(self) -> str:
        """Exchange client credentials for an OAuth access token."""
        resp = requests.post(
            "https://api.domo.com/oauth/token?grant_type=client_credentials",
            auth=(self.DOMO_CLIENT_ID, self.DOMO_CLIENT_SECRET),
        )
        resp.raise_for_status()
        return resp.json()["access_token"]

    async def make_request(
        self, url: str, method: str, data: dict = None
    ) -> dict[str, Any] | None:
        """Make a request to the Domo API with proper error handling."""
        if self._access_token:
            headers = {
                "Authorization": f"bearer {self._access_token}",
                "Accept": "application/json",
            }
        else:
            headers = {
                "X-DOMO-Developer-Token": self.DOMO_DEVELOPER_TOKEN,
                "Accept": "application/json",
            }

        full_url = f"{self.DOMO_API_BASE}{url}"

        try:
            if method.upper() == "GET":
                response = requests.get(full_url, headers=headers)
            elif method.upper() == "POST":
                response = requests.post(full_url, headers=headers, json=data)
            elif method.upper() == "DELETE":
                response = requests.delete(full_url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            self.logger.error(f"HTTP request failed: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error: {e}")
            return None

    async def get_dataset_metadata(self, dataset_id: str) -> str:
        """Get metadata for a Domo dataset."""
        try:
            url = f"/v1/datasets/{dataset_id}"
            data = await self.make_request(url, "GET")

            if not data:
                self.logger.warning("No data returned for dataset metadata.")
                return "Unable to fetch dataset metadata."

            return data
        except Exception as e:
            self.logger.error(f"Error fetching dataset metadata: {str(e)}")
            return f"Error fetching dataset metadata: {str(e)}"

    async def get_dataset_schema(self, dataset_id: str) -> str:
        """Get the schema of a Domo dataset."""
        try:
            url = f"/v1/datasets/{dataset_id}"
            data = await self.make_request(url, "GET")

            if not data:
                self.logger.warning("No data returned for dataset schema.")
                return "Unable to fetch dataset schema."

            return data.get("schema", data)
        except Exception as e:
            self.logger.error(f"Error fetching dataset schema: {str(e)}")
            return f"Error fetching dataset schema: {str(e)}"

    async def query_dataset(self, dataset_id: str, sql: str) -> str:
        """Query a Domo dataset using SQL."""
        try:
            url = f"/v1/datasets/query/execute/{dataset_id}"
            data = await self.make_request(url, "POST", data={"sql": sql})

            if not data:
                self.logger.warning("No data returned for dataset query.")
                return "Unable to execute query on the dataset."

            return data
        except Exception as e:
            self.logger.error(f"Error executing query on dataset: {str(e)}")
            return f"Error executing query on dataset: {str(e)}"

    async def search_datasets(self, query: str) -> str:
        """Search for datasets in a Domo instance by name."""
        try:
            url = f"/v1/datasets?limit=50&nameLike={query}"
            data = await self.make_request(url, "GET")

            if not data:
                self.logger.warning("No data returned for dataset search.")
                return "Unable to search datasets."

            datasets = [{"id": ds["id"], "name": ds["name"]} for ds in data]
            return datasets
        except Exception as e:
            self.logger.error(f"Error searching datasets: {str(e)}")
            return f"Error searching datasets: {str(e)}"

    async def list_roles(self) -> str:
        """List all roles in the Domo instance."""
        try:
            url = "/v1/roles"
            data = await self.make_request(url, "GET")

            if not data:
                self.logger.warning("No data returned for role list.")
                return "Unable to fetch role list."

            return data
        except Exception as e:
            self.logger.error(f"Error fetching role list: {str(e)}")
            return f"Error fetching role list: {str(e)}"

    async def create_role(self, role_data: dict) -> str:
        """Create a new role in the Domo instance."""
        try:
            url = "/v1/roles"
            data = await self.make_request(url, "POST", data=role_data)

            if not data:
                self.logger.warning("No data returned for role creation.")
                return "Unable to create role."

            return data
        except Exception as e:
            self.logger.error(f"Error creating role: {str(e)}")
            return f"Error creating role: {str(e)}"

    async def list_role_authorities(self, role_id: str) -> str:
        """List all authorities for a given role."""
        try:
            url = f"/v1/roles/{role_id}/authorities"
            data = await self.make_request(url, "GET")

            if not data:
                self.logger.warning("No data returned for role authorities.")
                return "Unable to fetch role authorities."

            return data
        except Exception as e:
            self.logger.error(f"Error fetching role authorities: {str(e)}")
            return f"Error fetching role authorities: {str(e)}"
