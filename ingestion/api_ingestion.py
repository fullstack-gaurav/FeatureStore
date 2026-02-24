import httpx
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from database import CustomerFeature, get_db
from config import settings

logger = logging.getLogger(__name__)


class APIIngestion:
    
    def __init__(self, api_base_url: Optional[str] = None, api_key: Optional[str] = None):
        self.api_base_url = api_base_url or settings.external_api_base_url
        self.api_key = api_key or settings.external_api_key
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def fetch_customer_data(self, customer_id: str) -> Dict[str, Any]:
        if not self.api_base_url:
            raise ValueError("API base URL not configured")
        
        headers = {}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        try:
            # Example API endpoint - adjust based on your API structure
            url = f"{self.api_base_url}/customers/{customer_id}"
            response = await self.client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Error fetching data from API for customer {customer_id}: {e}")
            raise
    
    def normalize_feature_value(self, value: Any) -> Tuple[str, str]:
        if value is None:
            return ("", "null")
        elif isinstance(value, (int, float)):
            return (str(value), "numeric")
        elif isinstance(value, bool):
            return (str(value), "boolean")
        elif isinstance(value, dict):
            import json
            return (json.dumps(value), "json")
        elif isinstance(value, list):
            import json
            return (json.dumps(value), "json")
        else:
            return (str(value), "text")
    
    async def ingest_customer_data(self, customer_id: str, db: Session) -> int:
        try:
            # Fetch data from API
            customer_data = await self.fetch_customer_data(customer_id)
            
            ingested_count = 0
            ingestion_time = datetime.utcnow()
            
            # Flatten nested dictionary and store features
            def flatten_dict(d: Dict, parent_key: str = "", sep: str = "."):
                items = []
                for k, v in d.items():
                    new_key = f"{parent_key}{sep}{k}" if parent_key else k
                    if isinstance(v, dict):
                        items.extend(flatten_dict(v, new_key, sep=sep).items())
                    else:
                        items.append((new_key, v))
                return dict(items)
            
            flattened_data = flatten_dict(customer_data)
            
            for feature_name, feature_value in flattened_data.items():
                normalized_value, feature_type = self.normalize_feature_value(feature_value)
                
                # Check if feature already exists for this customer
                existing = db.query(CustomerFeature).filter(
                    CustomerFeature.customer_id == customer_id,
                    CustomerFeature.feature_name == feature_name
                ).first()
                
                if existing:
                    # Update existing feature
                    existing.feature_value = normalized_value
                    existing.feature_type = feature_type
                    existing.ingestion_timestamp = ingestion_time
                    existing.metadata = {"source_data": customer_data}
                else:
                    # Create new feature
                    feature = CustomerFeature(
                        customer_id=customer_id,
                        feature_name=feature_name,
                        feature_value=normalized_value,
                        feature_type=feature_type,
                        source="api",
                        source_timestamp=ingestion_time,
                        ingestion_timestamp=ingestion_time,
                        metadata={"source_data": customer_data}
                    )
                    db.add(feature)
                
                ingested_count += 1
            
            db.commit()
            logger.info(f"Successfully ingested {ingested_count} features for customer {customer_id} from API")
            return ingested_count
            
        except Exception as e:
            db.rollback()
            logger.error(f"Error ingesting data for customer {customer_id}: {e}")
            raise
    
    async def close(self):
        await self.client.aclose()

